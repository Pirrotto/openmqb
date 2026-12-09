"""Auto simulata per provare il tool senza hardware (interfaccia 'virtual').

ATTENZIONE: gli ID dei frame e i valori qui sotto sono INVENTATI. Servono solo
a provare l'interfaccia; non descrivono la vera Octavia.
"""
from __future__ import annotations

import math
import threading
import time

import can
import isotp

from .database import Database

# DID simulati, uguali per tutte le centraline salvo il nome del sistema
SIM_DIDS = {
    0xF187: b"SIM000000A ",
    0xF189: b"0001",
    0xF191: b"SIM000000A ",
    0xF1A3: b"H01",
    0xF18C: b"SIMSERIAL0001",
    0xF19E: b"EV_SIMULATED_001",
    0xF1A2: b"001001",
    0x0600: bytes.fromhex("0102030405060708"),
}
ABSENT = {"16"}  # centraline che il simulatore non fa rispondere


class SimulatedCar:
    def __init__(self, channel: str, db: Database, fd: bool = False):
        self.bus = can.Bus(interface="virtual", channel=channel, fd=fd, receive_own_messages=False)
        self.notifier = can.Notifier(self.bus, [])
        self.db = db
        self.brake = False
        self.indicator = False
        self.dtcs: dict[str, list[tuple[int, int]]] = {
            "19": [(0xC14600, 0x08)],               # memorizzato
            "09": [(0x9A1B00, 0x09), (0x801500, 0x08)],
        }
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._stacks: list[tuple[str, isotp.NotifierBasedCanStack]] = []

    # --- ciclo di vita ---
    def start(self) -> None:
        for ecu in self.db.ecus:
            if ecu.address in ABSENT:
                continue
            addr = isotp.Address(isotp.AddressingMode.Normal_11bits, txid=ecu.response, rxid=ecu.request)
            stack = isotp.NotifierBasedCanStack(self.bus, self.notifier, address=addr,
                                                params={"tx_padding": 0xAA, "blocking_send": False})
            stack.start()
            self._stacks.append((ecu.address, stack))
        for target in (self._periodic, self._uds_loop):
            t = threading.Thread(target=target, daemon=True)
            t.start()
            self._threads.append(t)

    def stop(self) -> None:
        self._stop.set()
        for t in self._threads:
            t.join(timeout=1)
        for _, s in self._stacks:
            s.stop()
        self.notifier.stop()
        self.bus.shutdown()

    # --- traffico periodico (ID inventati) ---
    def _periodic(self) -> None:
        t0 = time.time()
        counter = 0
        while not self._stop.is_set():
            t = time.time() - t0
            rpm = int(800 + 400 * (1 + math.sin(t / 3)))
            speed = int(max(0, 50 + 30 * math.sin(t / 7)) * 100)
            counter = (counter + 1) & 0x0F
            frames = [
                (0x101, rpm.to_bytes(2, "big") + bytes([counter, 0, 0, 0, 0, 0])),
                (0x102, speed.to_bytes(2, "big") + bytes([0x00, 0x10, 0, 0, 0, counter])),
                (0x203, bytes([0x40 if self.brake else 0x00, 0, 0, 0])),
                (0x304, bytes([0x01 if self.indicator and int(t * 2) % 2 else 0x00, 0x80, 0, 0, 0, 0, 0, 0])),
                (0x3E0, bytes([0x5A, 0x00, 0x12, 0x34])),  # frame statico
            ]
            for arb, data in frames:
                try:
                    self.bus.send(can.Message(arbitration_id=arb, data=data, is_extended_id=False))
                except can.CanError:
                    pass
            self._stop.wait(0.02)

    # --- server UDS minimale ---
    def _uds_loop(self) -> None:
        while not self._stop.is_set():
            idle = True
            for address, stack in self._stacks:
                req = stack.recv()
                if req:
                    idle = False
                    stack.send(self.handle(address, bytes(req)))
            if idle:
                self._stop.wait(0.002)

    def handle(self, address: str, req: bytes) -> bytes:
        sid = req[0]
        neg = lambda nrc: bytes([0x7F, sid, nrc])  # noqa: E731
        if sid == 0x3E:
            return bytes([0x7E, req[1] & 0x7F]) if len(req) > 1 else neg(0x13)
        if sid == 0x10:
            return bytes([0x50, req[1], 0x00, 0x32, 0x01, 0xF4]) if len(req) > 1 else neg(0x13)
        if sid == 0x22:
            if len(req) < 3:
                return neg(0x13)
            did = int.from_bytes(req[1:3], "big")
            if did == 0xF197:
                ecu = self.db.ecu(address)
                return b"\x62" + req[1:3] + ecu.label("en")[:20].upper().encode()
            if did == 0xF190:
                if address not in ("01", "19"):
                    return neg(0x31)
                return b"\x62" + req[1:3] + b"SIMULATEDVIN00001"
            if did in SIM_DIDS:
                return b"\x62" + req[1:3] + SIM_DIDS[did]
            return neg(0x31)  # requestOutOfRange
        if sid == 0x19:
            if len(req) < 3 or req[1] != 0x02:
                return neg(0x12)
            mask = req[2]
            out = bytearray([0x59, 0x02, 0xFF])
            for code, status in self.dtcs.get(address, []):
                if status & mask:
                    out += code.to_bytes(3, "big") + bytes([status])
            return bytes(out)
        if sid == 0x14:
            self.dtcs[address] = []
            return b"\x54"
        return neg(0x11)  # serviceNotSupported
