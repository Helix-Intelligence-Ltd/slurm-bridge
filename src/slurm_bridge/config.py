from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import os
import tomllib


class ConfigError(ValueError):
    """Raised when a bridge config is missing required fields."""


@dataclass(frozen=True)
class AuthConfig:
    kind: str = "ssh"
    identity: Path | None = None
    identity_comment: str = "slurm-bridge"
    create_key: bool = False
    open_browser: bool = False
    show_qr: bool = True
    write_config: bool = True
    command: tuple[str, ...] = ()


@dataclass(frozen=True)
class TransportConfig:
    ssh_options: tuple[str, ...] = (
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=20",
        "-o",
        "ServerAliveInterval=10",
        "-o",
        "ServerAliveCountMax=2",
    )
    rsync_options: tuple[str, ...] = ("-az", "--partial")


@dataclass(frozen=True)
class ClusterConfig:
    name: str
    host: str
    remote_root: str
    scheduler: str = "slurm"


@dataclass(frozen=True)
class BridgeConfig:
    path: Path
    cluster: ClusterConfig
    auth: AuthConfig = field(default_factory=AuthConfig)
    transport: TransportConfig = field(default_factory=TransportConfig)
    receipts_dir: Path = Path(".slurm-bridge") / "receipts"


def load_config(path: str | Path) -> BridgeConfig:
    config_path = Path(path).expanduser().resolve()
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    with config_path.open("rb") as handle:
        data = tomllib.load(handle)

    base_dir = config_path.parent
    cluster_data = _table(data, "cluster")
    auth_data = dict(data.get("auth") or {})
    transport_data = dict(data.get("transport") or {})
    bridge_data = dict(data.get("bridge") or {})

    name = _required_str(cluster_data, "name")
    host = _required_str(cluster_data, "host")
    remote_root = _required_str(cluster_data, "remote_root")
    scheduler = str(cluster_data.get("scheduler") or "slurm").lower()
    if scheduler != "slurm":
        raise ConfigError("Only scheduler = 'slurm' is supported in this release.")

    identity = auth_data.get("identity")
    auth = AuthConfig(
        kind=str(auth_data.get("kind") or "ssh").lower(),
        identity=_local_path(identity, base_dir) if identity else None,
        identity_comment=str(auth_data.get("identity_comment") or "slurm-bridge"),
        create_key=bool(auth_data.get("create_key", False)),
        open_browser=bool(auth_data.get("open_browser", False)),
        show_qr=bool(auth_data.get("show_qr", True)),
        write_config=bool(auth_data.get("write_config", True)),
        command=tuple(str(part) for part in auth_data.get("command", ())),
    )
    if auth.kind not in {"ssh", "clifton", "command"}:
        raise ConfigError("auth.kind must be one of: ssh, clifton, command.")
    if auth.kind == "command" and not auth.command:
        raise ConfigError("auth.kind = 'command' requires auth.command.")

    transport = TransportConfig(
        ssh_options=tuple(str(part) for part in transport_data.get("ssh_options", TransportConfig.ssh_options)),
        rsync_options=tuple(str(part) for part in transport_data.get("rsync_options", TransportConfig.rsync_options)),
    )

    receipts_dir = _local_path(bridge_data.get("receipts_dir", ".slurm-bridge/receipts"), base_dir)
    return BridgeConfig(
        path=config_path,
        cluster=ClusterConfig(name=name, host=host, remote_root=remote_root, scheduler=scheduler),
        auth=auth,
        transport=transport,
        receipts_dir=receipts_dir,
    )


def _table(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"Missing [{key}] table.")
    return value


def _required_str(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"Missing required string: {key}")
    return value


def _local_path(value: Any, base_dir: Path) -> Path:
    text = os.path.expandvars(os.path.expanduser(str(value)))
    path = Path(text)
    if not path.is_absolute():
        path = base_dir / path
    return path.resolve()
