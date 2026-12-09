# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Auto simulata per provare OpenMQBevo senza hardware (interfaccia 'virtual').

I frame noti usano la struttura del database (da opendbc), ma i VALORI sono
simulati, e checksum e contatori non sono quelli veri. Il frame 0x4A0 è
inventato apposta per esercitarsi a trovare un segnale sconosciuto.
"""
from __future__ import annotations

import math
import threading
import time

import can
import isotp

from .database import Database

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
ABSENT = {"16"}            # centraline che non rispondono
SFD_LOCKED = {"17", "5F"}  # centraline che rifiutano la scrittura (come se fossero protette da SFD)
UNKNOWN_FRAME = 0x4A0      # frame non presente nel database


class SimulatedCar:
    def __init__(self, channel: str, db: Database, bus_name: str = "ext", fd: bool = False):
        self.bus = can.Bus(interface="virtual", channel=channel, fd=fd, receive_own_messages=False)
        self.notifier = can.Notifier(self.bus, [])
        self.db = db
        self.bus_name = bus_name
        # comandi simulati (dall'interfaccia)
        self.state = {"brake": False, "indicator": False, "door": False, "seat_heating": False}
        self.dtcs: dict[str, list[tuple[int, int]]] = {
            "19": [(0xC14600, 0x08)],
            "09": [(0x9A1B00, 0x09), (0x801500, 0x08)],
        }
        self.dids: dict[str, dict[int, bytes]] = {}
        self.session: dict[str, int] = {}
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._stacks: list[tuple[str, isotp.NotifierBasedCanStack]] = []

    # compatibilità con l'API precedente
    @property
    def brake(self) -> bool:
        return self.state["brake"]

    @brake.setter
    def brake(self, v: bool) -> None:
        self.state["brake"] = v

    @property
    def indicator(self) -> bool:
        return self.state["indicator"]

    @indicator.setter
    def indicator(self, v: bool) -> None:
        self.state["indicator"] = v

    # --- ciclo di vita ---
    def start(self) -> None:
        for ecu in self.db.ecus:
            if ecu.address in ABSENT:
                continue
            self.dids[ecu.address] = dict(SIM_DIDS)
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

    # --- traffico periodico ---
    def _encode(self, name: str, values: dict[str, float]) -> can.Message | None:
        try:
            frame = self.db.frame_by_name(self.bus_name, name)
        except KeyError:
            return None
        data = bytearray(frame.length)
        for s in frame.signals:
            if s.name in values:
                s.encode(data, values[s.name])
        return can.Message(arbitration_id=frame.id, data=bytes(data), is_extended_id=frame.extended)

    def frames_at(self, t: float, counter: int) -> list[can.Message]:
        st = self.state
        speed = max(0.0, 50 + 30 * math.sin(t / 7))
        rpm = 800 + 400 * (1 + math.sin(t / 3))
        angle = 45 * math.sin(t / 4)
        blink = st["indicator"] and int(t * 2.5) % 2 == 0
        spec = {
            "ESP_21": {"COUNTER": counter, "ESP_v_Signal": round(speed, 2)},
            "ESP_19": {f"ESP_{w}_Radgeschw_02": round(speed + 0.1 * i, 2) for i, w in enumerate(("HL", "HR", "VL", "VR"))},
            "LWI_01": {"COUNTER": counter, "LWI_Lenkradwinkel": round(abs(angle), 1), "LWI_VZ_Lenkradwinkel": int(angle < 0)},
            "Motor_12": {"COUNTER": counter, "MO_Drehzahl_01": round(rpm * 4) / 4},
            "Motor_14": {"MO_Fahrer_bremst": int(st["brake"]), "MO_BLS": int(st["brake"]), "MO_Motor_laeuft": 1},
            "Motor_20": {"COUNTER": counter, "MO_Fahrpedalrohwert_01": 0 if st["brake"] else 18.0},
            "Motor_07": {"MO_Oel_Temp": 92, "MO_Kuehlmittel_Temp": 89.25, "MO_Ansaugluft_Temp": 21.0},
            "Blinkmodi_02": {"Left_Turn_Exterior_Bulb_1": int(blink), "Left_Turn_Exterior_Bulb_2": int(blink)},
            "Gateway_72": {"ZV_FT_offen": int(st["door"]), "BH_Blinker_li": int(st["indicator"]),
                           "BCM1_Aussen_Temp_ungef": 7.5},
            "Klemmen_Status_01": {"COUNTER": counter, "ZAS_Kl_S": 1, "ZAS_Kl_15": 1},
            "Kombi_01": {"KBI_angez_Geschw": round(speed * 1.04 / 0.32) * 0.32},
            "Kombi_03": {"KBI_Tankfuellstand_Prozent": 63, "KBI_Tankinhalt_hochaufl": 31.5},
        }
        msgs = [m for name, values in spec.items() if (m := self._encode(name, values))]
        # frame sconosciuto: byte 3 bit 2 = riscaldamento sedile (inventato), byte 1 = contatore
        msgs.append(can.Message(arbitration_id=UNKNOWN_FRAME, is_extended_id=False,
                                data=bytes([counter, 0x00, 0x04 if st["seat_heating"] else 0x00, 0x00, 0x11, 0x00])))
        return msgs

    def _periodic(self) -> None:
        t0 = time.time()
        counter = 0
        while not self._stop.is_set():
            counter = (counter + 1) & 0x0F
            for msg in self.frames_at(time.time() - t0, counter):
                try:
                    self.bus.send(msg)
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
        dids = self.dids.setdefault(address, dict(SIM_DIDS))
        if sid == 0x3E:
            return bytes([0x7E, req[1] & 0x7F]) if len(req) > 1 else neg(0x13)
        if sid == 0x10:
            if len(req) < 2 or req[1] not in (0x01, 0x03):
                return neg(0x12)
            self.session[address] = req[1]
            return bytes([0x50, req[1], 0x00, 0x32, 0x01, 0xF4])
        if sid == 0x22:
            if len(req) < 3:
                return neg(0x13)
            did = int.from_bytes(req[1:3], "big")
            if did == 0xF197:
                return b"\x62" + req[1:3] + self.db.ecu(address).label("en")[:20].upper().encode()
            if did == 0xF190:
                if address not in ("01", "19"):
                    return neg(0x31)
                return b"\x62" + req[1:3] + b"SIMULATEDVIN00001"
            if did in dids:
                return b"\x62" + req[1:3] + dids[did]
            return neg(0x31)
        if sid == 0x2E:
            if len(req) < 4:
                return neg(0x13)
            did = int.from_bytes(req[1:3], "big")
            if self.session.get(address, 1) != 0x03:
                return neg(0x7F)
            if address in SFD_LOCKED:
                return neg(0x33)
            if did not in dids or did >= 0xF100:
                return neg(0x31)
            if len(req) - 3 != len(dids[did]):
                return neg(0x13)
            dids[did] = req[3:]
            return b"\x6E" + req[1:3]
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
        return neg(0x11)
