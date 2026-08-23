from __future__ import annotations

from dataclasses import dataclass
from shutil import which
from subprocess import CompletedProcess, run


@dataclass(frozen=True)
class CommandResult:
    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @classmethod
    def from_completed(cls, completed: CompletedProcess[str]) -> "CommandResult":
        return cls(
            args=tuple(str(part) for part in completed.args),
            returncode=completed.returncode,
            stdout=completed.stdout or "",
            stderr=completed.stderr or "",
        )


class CommandError(RuntimeError):
    def __init__(self, result: CommandResult):
        self.result = result
        command = " ".join(result.args)
        super().__init__(f"Command failed with rc={result.returncode}: {command}")


class CommandRunner:
    def run(self, args: list[str] | tuple[str, ...], check: bool = True) -> CommandResult:
        completed = run(
            [str(part) for part in args],
            text=True,
            capture_output=True,
            check=False,
        )
        result = CommandResult.from_completed(completed)
        if check and result.returncode != 0:
            raise CommandError(result)
        return result


def find_command(name: str) -> str | None:
    return which(name)
