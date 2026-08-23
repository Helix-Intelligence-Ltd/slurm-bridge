from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import re

from .config import BridgeConfig


SCHEMA = "slurm-bridge.receipt.v1"


def write_receipt(config: BridgeConfig, kind: str, payload: dict[str, Any]) -> Path:
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    receipt = {
        "schema": SCHEMA,
        "generated_at": generated_at,
        "kind": kind,
        "cluster": {
            "name": config.cluster.name,
            "host": config.cluster.host,
            "scheduler": config.cluster.scheduler,
        },
        "payload": payload,
    }
    config.receipts_dir.mkdir(parents=True, exist_ok=True)
    suffix = _safe_name(str(payload.get("job_id") or payload.get("status") or "receipt"))
    timestamp = generated_at.replace(":", "").replace("+00:00", "Z")
    output = config.receipts_dir / f"{timestamp}-{_safe_name(kind)}-{suffix}.json"
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return output


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-") or "receipt"
