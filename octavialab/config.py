"""Lettura della configurazione (config.yaml)."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS: dict[str, Any] = {
    "interface": {
        "type": "pcan",
        "channel": "PCAN_USBBUS1",
        "bitrate": 500000,
        "fd": False,
        "data_bitrate": 2000000,
    },
    "mode": "diag",
    "database": "db/mqb_evo",
    "diagnostics": {"dtc_status_mask": 0x0D, "request_timeout": 2.0, "scan_timeout": 0.4},
    "web": {"host": "127.0.0.1", "port": 8000},
}


def _merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULTS)
    path = Path(path) if path else ROOT / "config.yaml"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            _merge(cfg, yaml.safe_load(f) or {})
    if cfg["mode"] not in ("diag", "listen"):
        raise ValueError(f"mode deve essere 'diag' o 'listen', non {cfg['mode']!r}")
    db = Path(cfg["database"])
    cfg["database"] = str(db if db.is_absolute() else ROOT / db)
    return cfg
