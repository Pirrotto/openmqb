"""Applicazione: tiene insieme bus, sniffer, diagnosi e (se richiesto) simulatore."""
from __future__ import annotations

import logging
from pathlib import Path

import can

from .bus import open_bus
from .config import ROOT
from .database import load_database
from .diag import Diagnostics
from .simulator import SimulatedCar
from .sniffer import Sniffer

log = logging.getLogger(__name__)


class App:
    def __init__(self, cfg: dict, simulate: bool = False):
        self.cfg = cfg
        self.simulate = simulate
        self.db = load_database(cfg["database"])
        self.listen_only = cfg["mode"] == "listen"
        self.captures_dir = ROOT / "captures"
        self.sim: SimulatedCar | None = None

        iface = dict(cfg["interface"])
        if simulate:
            iface.update(type="virtual", channel="octavia-sim")
            self.sim = SimulatedCar(iface["channel"], self.db, fd=bool(iface.get("fd")))

        self.bus: can.BusABC = open_bus(iface, listen_only=self.listen_only)
        self.sniffer = Sniffer()
        self.notifier = can.Notifier(self.bus, [self.sniffer], timeout=0.1)
        self.diag = None if self.listen_only else Diagnostics(self.bus, self.notifier, self.db, cfg["diagnostics"])
        if self.sim:
            self.sim.start()

    def close(self) -> None:
        if self.sim:
            self.sim.stop()
        self.notifier.stop()
        self.bus.shutdown()

    def capture_files(self) -> list[Path]:
        if not self.captures_dir.exists():
            return []
        return sorted(self.captures_dir.glob("*.log"), reverse=True)
