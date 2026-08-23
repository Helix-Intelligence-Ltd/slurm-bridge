from __future__ import annotations

from pathlib import Path
from shlex import quote
import re

from .config import BridgeConfig
from .runner import CommandResult, CommandRunner


class RemoteSession:
    def __init__(self, config: BridgeConfig, runner: CommandRunner | None = None):
        self.config = config
        self.runner = runner or CommandRunner()

    @property
    def host(self) -> str:
        return self.config.cluster.host

    def run(self, remote_command: str, check: bool = True) -> CommandResult:
        return self.runner.run(self.ssh_args(remote_command), check=check)

    def ssh_args(self, remote_command: str) -> list[str]:
        return ["ssh", *self.config.transport.ssh_options, self.host, remote_command]

    def rsync_to(self, local_path: str | Path, remote_path: str, check: bool = True) -> CommandResult:
        args = ["rsync", *self.config.transport.rsync_options, str(local_path), f"{self.host}:{remote_path}"]
        return self.runner.run(args, check=check)

    def rsync_from(self, remote_path: str, local_path: str | Path, check: bool = True) -> CommandResult:
        args = ["rsync", *self.config.transport.rsync_options, f"{self.host}:{remote_path}", str(local_path)]
        return self.runner.run(args, check=check)

    def ensure_remote_dir(self, remote_path: str) -> CommandResult:
        return self.run(f"mkdir -p {remote_path_expr(remote_path)}")


def remote_quote(value: str) -> str:
    return quote(value)


def remote_path_expr(value: str) -> str:
    """Return a shell word for a remote path, allowing simple $VAR expansion."""
    if "$" not in value:
        return quote(value)
    _validate_remote_env_path(value)
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`")
    return f'"{escaped}"'


def cd_and(command: str, workdir: str) -> str:
    return f"cd {remote_path_expr(workdir)} && {command}"


def _validate_remote_env_path(value: str) -> None:
    if any(char in value for char in "\n\r;&|<>()`"):
        raise ValueError("remote path contains unsupported shell characters")

    index = 0
    while index < len(value):
        dollar = value.find("$", index)
        if dollar == -1:
            return
        if dollar + 1 >= len(value):
            raise ValueError("remote path contains trailing '$'")
        next_char = value[dollar + 1]
        if next_char == "{":
            end = value.find("}", dollar + 2)
            if end == -1:
                raise ValueError("remote path contains an unterminated ${VAR}")
            name = value[dollar + 2 : end]
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                raise ValueError("remote path only supports simple ${VAR} expansion")
            index = end + 1
            continue
        match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", value[dollar + 1 :])
        if not match:
            raise ValueError("remote path only supports simple $VAR expansion")
        index = dollar + 1 + len(match.group(0))
