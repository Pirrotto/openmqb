# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Applicazione: tiene insieme bus, sniffer, diagnosi e (se richiesto) simulatore."""
from __future__ import annotations

import logging
from pathlib import Path

import can

from .bus import open_bus
from .codings import CodingDatabase
from .config import ROOT, codings_root, database_path
from .database import Database, load_database
from .diag import Diagnostics, Writer
from .simulator import SimulatedCar
from .sniffer import Sniffer

log = logging.getLogger(__name__)


class App:
    def __init__(self, cfg: dict, simulate: bool = False):
        self.cfg = cfg
        self.simulate = simulate
        self.db = load_database(cfg["database"])
        self.platform = Path(cfg["database"]).name
        self.codings = CodingDatabase(codings_root(), self.platform, simulate)
        self.bus_name = cfg.get("bus", "ext")
        self.listen_only = cfg["mode"] == "listen"
        self.captures_dir = ROOT / "captures"
        self.backups_dir = ROOT / "backups"
        self.exports_dir = ROOT / "exports"
        self.sim: SimulatedCar | None = None

        iface = dict(cfg["interface"])
        if simulate:
            iface.update(type="virtual", channel="openmqb-sim")
            self.sim = SimulatedCar(iface["channel"], self.db, self.bus_name, fd=bool(iface.get("fd")))

        self.bus: can.BusABC = open_bus(iface, listen_only=self.listen_only)
        self.sniffer = Sniffer()
        self.notifier = can.Notifier(self.bus, [self.sniffer], timeout=0.1)
        self.diag = None
        self.writer = None
        if not self.listen_only:
            self.diag = Diagnostics(self.bus, self.notifier, self.db, cfg["diagnostics"])
            allow = bool(cfg["diagnostics"].get("allow_write")) or simulate
            self.writer = Writer(self.diag, self.backups_dir, enabled=allow)
        if self.sim:
            self.sim.start()

    def set_platform(self, platform: str) -> Database:
        """Cambia piattaforma (MQB, MQB Evo...) senza riavviare: ricarica il database."""
        path = database_path(f"db/{platform}")
        db = load_database(path)
        if self.bus_name not in db.buses:
            raise ValueError(f"il bus {self.bus_name!r} non esiste nella piattaforma {platform}")
        self.db = db
        self.platform = path.name
        self.codings = CodingDatabase(codings_root(), self.platform, self.simulate)
        self.cfg["database"] = str(path)
        if self.diag:
            self.diag.db = db
        if self.sim:
            self.sim.db = db
        log.info("Piattaforma: %s (%s)", db.architecture, path)
        return db

    def close(self) -> None:
        if self.sim:
            self.sim.stop()
        self.notifier.stop()
        self.bus.shutdown()

    def capture_files(self) -> list[Path]:
        if not self.captures_dir.exists():
            return []
        return sorted(self.captures_dir.glob("*.log"), reverse=True)
