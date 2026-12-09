# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Lettura della configurazione (config.yaml)."""
from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import yaml

if getattr(sys, "frozen", False):
    # Eseguibile (PyInstaller): config.yaml, db/ e captures/ stanno accanto a OpenMQB.exe,
    # i file interni (interfaccia web, database di riserva) dentro l'eseguibile.
    ROOT = Path(sys.executable).resolve().parent
    BUNDLE = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    ROOT = BUNDLE = Path(__file__).resolve().parent.parent

DEFAULTS: dict[str, Any] = {
    "interface": {
        "type": "pcan",
        "channel": "PCAN_USBBUS1",
        "bitrate": 500000,
        "fd": False,
        "data_bitrate": 2000000,
        "dll": "",
    },
    "mode": "diag",
    "language": "it",
    "platform": "mqb_evo",
    "database": "",
    "bus": "ext",
    "diagnostics": {"dtc_status_mask": 0x0D, "request_timeout": 2.0, "scan_timeout": 0.4, "allow_write": False},
    "web": {"host": "127.0.0.1", "port": 8000},
}


def _merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | Path | None = None, platform: str | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULTS)
    path = Path(path) if path else ROOT / "config.yaml"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            _merge(cfg, yaml.safe_load(f) or {})
    if cfg["mode"] not in ("diag", "listen"):
        raise ValueError(f"mode deve essere 'diag' o 'listen', non {cfg['mode']!r}")
    if platform:  # da riga di comando: ha la precedenza su config.yaml
        cfg["platform"], cfg["database"] = platform, ""
    cfg["language"] = str(cfg.get("language") or "it").lower()[:2]
    if cfg["language"] not in ("it", "en"):
        cfg["language"] = "it"
    cfg["platform"] = str(cfg.get("platform") or "mqb_evo").lower().replace("-", "_").replace(" ", "_")
    cfg["database"] = str(database_path(cfg["database"] or f"db/{cfg['platform']}"))
    return cfg


def database_path(db: str | Path) -> Path:
    """Percorso di un database: prima accanto al programma, poi quello incluso nell'eseguibile."""
    db = Path(db)
    if not db.is_absolute():
        db = ROOT / db if (ROOT / db).exists() else BUNDLE / db
    if not (db / "ecus.yml").exists():
        raise ValueError(f"database non trovato: {db} (piattaforme disponibili: vedi la cartella db/)")
    return db


def codings_root() -> Path:
    return ROOT / "codings" if (ROOT / "codings").is_dir() else BUNDLE / "codings"


def db_root() -> Path:
    return ROOT / "db" if (ROOT / "db").is_dir() else BUNDLE / "db"


def save_setting(key: str, value: str, path: str | Path | None = None) -> bool:
    """Scrive una voce di primo livello in config.yaml, cambiando solo quella riga. False se non c'è la riga."""
    path = Path(path) if path else ROOT / "config.yaml"
    if not path.exists():
        return False
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith(f"{key}:"):
            comment = line[line.index("#"):].rstrip("\n") if "#" in line else ""
            lines[i] = f"{key}: {value}" + (f"   {comment}" if comment else "") + "\n"
            path.write_text("".join(lines), encoding="utf-8")
            return True
    return False


def save_platform(platform: str, path: str | Path | None = None) -> bool:
    return save_setting("platform", platform, path)
