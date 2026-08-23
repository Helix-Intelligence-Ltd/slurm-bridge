from __future__ import annotations

from argparse import ArgumentParser, Namespace
from pathlib import Path
from shlex import quote
import json
import re
import sys

from .config import BridgeConfig, ConfigError, load_config
from .manifest import build_manifest, load_manifest, verify_manifest, write_manifest
from .receipts import write_receipt
from .remote import RemoteSession, cd_and, remote_path_expr, remote_quote
from .runner import CommandError, CommandRunner, find_command


def build_parser() -> ArgumentParser:
    parser = ArgumentParser(prog="slurm-bridge", description="Bridge a controller host to an SSH-accessible Slurm cluster.")
    parser.add_argument("--config", default="bridge.toml", help="Path to bridge config. Default: bridge.toml")
    subparsers = parser.add_subparsers(dest="command", required=True)

    auth = subparsers.add_parser("auth", help="Run the configured auth adapter.")
    auth.add_argument("--create-key", action="store_true", help="Create the configured auth identity if it is missing.")
    auth.set_defaults(func=cmd_auth)

    doctor = subparsers.add_parser("doctor", help="Check local tools, SSH alias resolution, and remote Slurm commands.")
    doctor.add_argument("--receipt", action="store_true", help="Write a JSON receipt for the check.")
    doctor.set_defaults(func=cmd_doctor)

    sync = subparsers.add_parser("sync", help="Rsync a local path to a remote path.")
    sync.add_argument("local", help="Local file or directory to transfer.")
    sync.add_argument("remote", nargs="?", help="Remote destination. Defaults to cluster.remote_root.")
    sync.set_defaults(func=cmd_sync)

    submit = subparsers.add_parser("submit", help="Submit a remote Slurm script with sbatch.")
    submit.add_argument("script", help="Remote script path, relative to --workdir unless absolute.")
    submit.add_argument("script_args", nargs="*", help="Arguments passed to the Slurm script.")
    submit.add_argument("--workdir", help="Remote working directory. Defaults to cluster.remote_root.")
    submit.add_argument("--no-receipt", action="store_true", help="Do not write a submission receipt.")
    submit.set_defaults(func=cmd_submit)

    status = subparsers.add_parser("status", help="Query a Slurm job with squeue and sacct.")
    status.add_argument("job_id", help="Slurm job id.")
    status.set_defaults(func=cmd_status)

    pull = subparsers.add_parser("pull", help="Rsync a remote path back to a local path.")
    pull.add_argument("remote", help="Remote source path.")
    pull.add_argument("local", help="Local destination path.")
    pull.add_argument("--verify", help="Verify a local manifest after pull.")
    pull.set_defaults(func=cmd_pull)

    manifest = subparsers.add_parser("manifest", help="Create a SHA-256 manifest for a local directory.")
    manifest.add_argument("root", help="Directory to manifest.")
    manifest.add_argument("--output", required=True, help="Manifest JSON output path.")
    manifest.set_defaults(func=cmd_manifest)

    verify = subparsers.add_parser("verify", help="Verify a SHA-256 manifest against a local directory.")
    verify.add_argument("root", help="Directory to verify.")
    verify.add_argument("manifest", help="Manifest JSON path.")
    verify.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    except CommandError as exc:
        _print_command_error(exc)
        return exc.result.returncode or 1


def cmd_auth(args: Namespace) -> int:
    config = load_config(args.config)
    runner = CommandRunner()

    if config.auth.kind == "ssh":
        print("auth.kind is ssh; no separate auth command is required.")
        return 0

    if config.auth.kind == "command":
        result = runner.run(config.auth.command)
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        return 0

    if find_command("clifton") is None:
        print("clifton is not installed or not on PATH.", file=sys.stderr)
        return 2
    if config.auth.identity is None:
        print("auth.kind = clifton requires auth.identity.", file=sys.stderr)
        return 2

    identity = config.auth.identity
    if not identity.exists():
        if not (config.auth.create_key or args.create_key):
            print(f"identity does not exist: {identity}", file=sys.stderr)
            print("Set auth.create_key = true or pass --create-key to generate one.", file=sys.stderr)
            return 2
        identity.parent.mkdir(parents=True, exist_ok=True)
        runner.run(["ssh-keygen", "-t", "ed25519", "-f", str(identity), "-N", "", "-C", config.auth.identity_comment])

    clifton_args = [
        "clifton",
        "auth",
        "--identity",
        str(identity),
        "--open-browser",
        str(config.auth.open_browser).lower(),
        "--show-qr",
        str(config.auth.show_qr).lower(),
        "--write-config",
        str(config.auth.write_config).lower(),
    ]
    result = runner.run(clifton_args)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    if config.auth.write_config:
        runner.run(["clifton", "ssh-config", "write"])
    return 0


def cmd_doctor(args: Namespace) -> int:
    config = load_config(args.config)
    session = RemoteSession(config)
    checks: dict[str, object] = {
        "local": {
            "ssh": find_command("ssh"),
            "rsync": find_command("rsync"),
            "clifton": find_command("clifton") if config.auth.kind == "clifton" else None,
        },
        "ssh_g": None,
        "remote": None,
    }
    status = "PASS"

    if not checks["local"]["ssh"] or not checks["local"]["rsync"]:  # type: ignore[index]
        status = "FAIL"

    ssh_g = session.runner.run(["ssh", "-G", config.cluster.host], check=False)
    checks["ssh_g"] = {
        "returncode": ssh_g.returncode,
        "stdout_head": ssh_g.stdout.splitlines()[:40],
        "stderr": ssh_g.stderr,
    }
    if ssh_g.returncode != 0:
        status = "FAIL"

    remote_command = (
        "set -e; "
        "echo SLURM_BRIDGE_CONNECTED; "
        "hostname; "
        "whoami; "
        "command -v sbatch; "
        "command -v squeue; "
        "command -v sacct"
    )
    remote = session.run(remote_command, check=False)
    checks["remote"] = {
        "returncode": remote.returncode,
        "stdout": remote.stdout,
        "stderr": remote.stderr,
    }
    if remote.returncode != 0:
        status = "FAIL"

    checks["status"] = status
    print(json.dumps(checks, indent=2, sort_keys=True))
    if args.receipt:
        receipt = write_receipt(config, "doctor", {"status": status, "checks": checks})
        print(f"receipt: {receipt}")
    return 0 if status == "PASS" else 1


def cmd_sync(args: Namespace) -> int:
    config = load_config(args.config)
    session = RemoteSession(config)
    remote = args.remote or config.cluster.remote_root
    session.ensure_remote_dir(remote)
    result = session.rsync_to(args.local, remote)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    return 0


def cmd_submit(args: Namespace) -> int:
    config = load_config(args.config)
    session = RemoteSession(config)
    workdir = args.workdir or config.cluster.remote_root
    script = _remote_script_path(args.script)
    script_args = " ".join(remote_quote(value) for value in args.script_args)
    command = f"sbatch --parsable {script}"
    if script_args:
        command = f"{command} {script_args}"
    result = session.run(cd_and(command, workdir))
    job_id = extract_job_id(result.stdout)
    if not job_id:
        print(result.stdout, end="")
        print(result.stderr, end="", file=sys.stderr)
        print("could not parse sbatch job id", file=sys.stderr)
        return 1

    payload = {
        "job_id": job_id,
        "script": args.script,
        "script_args": args.script_args,
        "workdir": workdir,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
    print(f"job_id: {job_id}")
    if not args.no_receipt:
        receipt = write_receipt(config, "submit", payload)
        print(f"receipt: {receipt}")
    return 0


def cmd_status(args: Namespace) -> int:
    config = load_config(args.config)
    job_id = _safe_job_id(args.job_id)
    session = RemoteSession(config)
    command = (
        f"squeue -j {quote(job_id)} -h -o '%i|%T|%R|%M|%j' || true; "
        f"sacct -j {quote(job_id)} --format=JobID,State,ExitCode,Elapsed,JobName -n -P || true"
    )
    result = session.run(command)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    return 0


def cmd_pull(args: Namespace) -> int:
    config = load_config(args.config)
    session = RemoteSession(config)
    local = Path(args.local)
    local.mkdir(parents=True, exist_ok=True)
    result = session.rsync_from(args.remote, local)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    if args.verify:
        issues = verify_manifest(local, load_manifest(args.verify), exclude=[args.verify])
        _print_issues(issues)
        return 0 if not issues else 1
    return 0


def cmd_manifest(args: Namespace) -> int:
    root = Path(args.root)
    output = Path(args.output)
    manifest = build_manifest(root, exclude=[output])
    path = write_manifest(manifest, output)
    print(path)
    return 0


def cmd_verify(args: Namespace) -> int:
    issues = verify_manifest(args.root, load_manifest(args.manifest), exclude=[args.manifest])
    _print_issues(issues)
    return 0 if not issues else 1


def extract_job_id(output: str) -> str | None:
    first_line = output.strip().splitlines()[0] if output.strip() else ""
    match = re.search(r"\d+(?:_[0-9]+)?", first_line)
    return match.group(0) if match else None


def _remote_script_path(value: str) -> str:
    if value.startswith("/") or value.startswith("$"):
        return remote_path_expr(value)
    return f"./{remote_quote(value)}"


def _safe_job_id(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", value):
        raise ConfigError("job_id contains unsupported characters")
    return value


def _print_issues(issues: list[object]) -> None:
    if not issues:
        print("PASS")
        return
    print("FAIL")
    for issue in issues:
        print(f"- {issue.path}: {issue.reason}")  # type: ignore[attr-defined]


def _print_command_error(exc: CommandError) -> None:
    print(str(exc), file=sys.stderr)
    if exc.result.stdout:
        print(exc.result.stdout, end="", file=sys.stderr)
    if exc.result.stderr:
        print(exc.result.stderr, end="", file=sys.stderr)
