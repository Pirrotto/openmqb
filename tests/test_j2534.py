# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Test dell'interfaccia J2534 (VAS 5054A / VAS 6154 e simili) senza hardware."""
import shutil
import subprocess
import time
from pathlib import Path

import can
import pytest

from openmqbevo import j2534
from openmqbevo.bus import ListenOnlyError, open_bus
from openmqbevo.config import load_config
from openmqbevo.database import load_database
from openmqbevo.diag import Diagnostics
from openmqbevo.simulator import SimulatedCar

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def fake_dll(tmp_path_factory):
    cc = shutil.which("gcc") or shutil.which("cc")
    if cc is None or j2534.os.name == "nt":
        pytest.skip("serve un compilatore C (solo Linux/macOS)")
    out = tmp_path_factory.mktemp("j2534") / "fake_j2534.so"
    subprocess.run([cc, "-shared", "-fPIC", "-O1", "-o", str(out), str(ROOT / "tests" / "fake_j2534.c")], check=True)
    return str(out)


def test_ctypes_layer_roundtrip(fake_dll):
    bus = j2534.J2534Bus(dll=fake_dll)
    try:
        assert "fake" in bus.channel_info and "04.04" in bus.channel_info
        bus.send(can.Message(arbitration_id=0x7E0, data=bytes([0x02, 0x3E, 0x00]), is_extended_id=False))
        bus.send(can.Message(arbitration_id=0x18DA10F1, data=bytes(range(8)), is_extended_id=True))
        a = bus.recv(0.5)
        b = bus.recv(0.5)
        assert (a.arbitration_id, a.is_extended_id, bytes(a.data)) == (0x7E0, False, b"\x02\x3e\x00")
        assert (b.arbitration_id, b.is_extended_id, bytes(b.data)) == (0x18DA10F1, True, bytes(range(8)))
        # il contatore dei tempi del driver fa il giro a 32 bit: i tempi devono restare crescenti
        assert 0 < b.timestamp - a.timestamp < 0.1
        assert bus.recv(0.05) is None
        with pytest.raises(j2534.J2534Error):
            bus.send(can.Message(arbitration_id=0x100, data=bytes(12), is_fd=True))
    finally:
        bus.shutdown()
    # una seconda apertura dopo la chiusura funziona
    j2534.J2534Bus(dll=fake_dll).shutdown()


def test_wrong_baud_is_reported(fake_dll):
    with pytest.raises(j2534.J2534Error, match="ERR_INVALID_BAUDRATE"):
        j2534.J2534Bus(dll=fake_dll, bitrate=250000)


def test_open_bus_j2534_listen_only_and_fd(fake_dll):
    iface = {"type": "j2534", "channel": "", "dll": fake_dll, "bitrate": 500000, "fd": False}
    bus = open_bus(iface, listen_only=True)
    try:
        with pytest.raises(ListenOnlyError):
            bus.send(can.Message(arbitration_id=0x123, data=b"\x01"))
    finally:
        bus.shutdown()
    with pytest.raises(ValueError, match="CAN FD"):
        open_bus({**iface, "fd": True}, listen_only=False)


def test_missing_dll_message():
    with pytest.raises(j2534.J2534Error, match="impossibile caricare"):
        j2534.PassThruApi("/non/esiste/j2534.dll")


class VirtualPassThru:
    """Finta API J2534 collegata a un bus virtuale python-can: permette di far parlare
    J2534Bus con il simulatore e provare la diagnosi completa attraverso J2534."""

    def __init__(self, channel: str):
        self.bus = can.Bus(interface="virtual", channel=channel, receive_own_messages=False)
        self.us = 0

    def open(self):
        return 1

    def close(self, device):
        self.bus.shutdown()

    def connect(self, device, protocol, flags, baud):
        assert protocol == j2534.PROTOCOL_CAN and baud == 500000
        return 2

    def disconnect(self, channel):
        pass

    def pass_all_filter(self, channel, flags):
        pass

    def clear_rx(self, channel):
        pass

    def version(self, device):
        return "virtuale"

    def read(self, channel, timeout_ms):
        m = self.bus.recv(timeout_ms / 1000)
        if m is None:
            return None
        self.us += 1000
        pm = j2534.to_passthru(m)
        pm.RxStatus = j2534.CAN_29BIT_ID if m.is_extended_id else 0
        pm.Timestamp = self.us
        return pm

    def write(self, channel, msg, timeout_ms):
        m = j2534.from_passthru(msg, 0.0, None)
        self.bus.send(m)


def test_diagnostics_through_j2534_with_simulator():
    cfg = load_config()
    db = load_database(cfg["database"])
    car = SimulatedCar("j2534-sim", db)
    car.start()
    bus = j2534.J2534Bus(api=VirtualPassThru("j2534-sim"), channel="VAS simulata")
    notifier = can.Notifier(bus, [], timeout=0.05)
    try:
        diag = Diagnostics(bus, notifier, db, cfg["diagnostics"])
        present = {e["address"]: e["present"] for e in diag.scan()}
        assert present["19"] and not present["16"]
        info = {d["name"]: d.get("value") for d in diag.read_dids(db.ecu("01"))}
        assert info["VIN"] == "SIMULATEDVIN00001"   # risposta lunga: ISO-TP multi-frame via J2534
        assert diag.read_dtcs(db.ecu("19"))[0]["code"] == "U0146-00"
    finally:
        notifier.stop()
        bus.shutdown()
        car.stop()
        time.sleep(0.05)
