from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable
import json


SCHEMA = "slurm-bridge.manifest.v1"


@dataclass(frozen=True)
class VerificationIssue:
    path: str
    reason: str


def sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(root: str | Path, *, exclude: Iterable[str | Path] = ()) -> dict[str, Any]:
    root_path = Path(root).resolve()
    excluded = {Path(item).resolve() for item in exclude}
    files = []
    for path in sorted(_iter_files(root_path)):
        if path.resolve() in excluded:
            continue
        rel = path.relative_to(root_path).as_posix()
        files.append(
            {
                "path": rel,
                "size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )

    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "root": str(root_path),
        "files": files,
    }


def write_manifest(manifest: dict[str, Any], output: str | Path) -> Path:
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return output_path


def load_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_manifest(
    root: str | Path,
    manifest: dict[str, Any],
    *,
    exclude: Iterable[str | Path] = (),
) -> list[VerificationIssue]:
    root_path = Path(root).resolve()
    excluded = {Path(item).resolve() for item in exclude}
    issues: list[VerificationIssue] = []

    if manifest.get("schema") != SCHEMA:
        issues.append(VerificationIssue(path="<manifest>", reason="unsupported schema"))
        return issues

    seen: set[str] = set()
    for item in manifest.get("files") or []:
        rel = str(item.get("path") or "")
        expected = str(item.get("sha256") or "")
        expected_size = int(item.get("size") or 0)
        seen.add(rel)
        path = (root_path / rel).resolve()
        if not _is_relative_to(path, root_path):
            issues.append(VerificationIssue(path=rel, reason="path escapes root"))
            continue
        if not path.exists():
            issues.append(VerificationIssue(path=rel, reason="missing"))
            continue
        if not path.is_file():
            issues.append(VerificationIssue(path=rel, reason="not a file"))
            continue
        if path.stat().st_size != expected_size:
            issues.append(VerificationIssue(path=rel, reason="size mismatch"))
            continue
        actual = sha256_file(path)
        if actual != expected:
            issues.append(VerificationIssue(path=rel, reason="sha256 mismatch"))

    for path in _iter_files(root_path):
        if path.resolve() in excluded:
            continue
        rel = path.relative_to(root_path).as_posix()
        if rel not in seen:
            issues.append(VerificationIssue(path=rel, reason="unexpected file"))

    return issues


def _iter_files(root_path: Path) -> Iterable[Path]:
    for path in root_path.rglob("*"):
        if _skip(path, root_path):
            continue
        if path.is_file():
            yield path


def _skip(path: Path, root_path: Path) -> bool:
    rel = path.relative_to(root_path)
    return any(part in {".git", "__pycache__", ".pytest_cache"} for part in rel.parts)


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False
