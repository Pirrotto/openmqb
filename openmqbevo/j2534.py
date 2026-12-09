# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Interfacce SAE J2534 (PassThru): VAS 5054A, VAS 6154 e altre interfacce diagnostiche.

Il driver dell'interfaccia installa una DLL J2534 e la registra in Windows
(HKLM\\SOFTWARE\\PassThruSupport.04.04). OpenMQBevo apre un canale CAN "grezzo"
(protocollo CAN, 500 kbit/s) e lo presenta come un normale bus python-can: così
diagnosi, dati live e reverse engineering funzionano come con PCAN o CANable.

Limiti di J2534 04.04:
- niente CAN FD: per i bus interni delle MQB Evo serve un PCAN-USB FD;
- niente modalità "solo ascolto" standard: l'interfaccia conferma (ACK) i messaggi
  che riceve. OpenMQBevo comunque non trasmette niente in modalità listen.
- molte DLL J2534 sono a 32 bit: serve la versione a 32 bit di OpenMQBevo.
"""
from __future__ import annotations

import ctypes
import logging
import os
import struct
import sys
import time
from dataclasses import dataclass
from typing import Any

import can

log = logging.getLogger(__name__)

# --- costanti J2534 04.04 ---
PROTOCOL_CAN = 0x05
CAN_29BIT_ID = 0x00000100
CAN_ID_BOTH = 0x00000800
PASS_FILTER = 0x00000001
CLEAR_RX_BUFFER = 0x08
CLEAR_TX_BUFFER = 0x07
RX_TX_MSG_TYPE = 0x01      # eco di un messaggio trasmesso
RX_START_OF_MESSAGE = 0x02
RX_TX_DONE = 0x08          # indicazione di trasmissione completata
STATUS_NOERROR = 0x00
ERR_TIMEOUT = 0x09
ERR_BUFFER_EMPTY = 0x10
ERR_BUFFER_FULL = 0x11
MAX_DATA = 4128

ERRORS = {
    0x01: "ERR_NOT_SUPPORTED", 0x02: "ERR_INVALID_CHANNEL_ID", 0x03: "ERR_INVALID_PROTOCOL_ID",
    0x04: "ERR_NULL_PARAMETER", 0x05: "ERR_INVALID_IOCTL_VALUE", 0x06: "ERR_INVALID_FLAGS", 0x07: "ERR_FAILED",
    0x08: "ERR_DEVICE_NOT_CONNECTED", 0x09: "ERR_TIMEOUT", 0x0A: "ERR_INVALID_MSG", 0x0B: "ERR_INVALID_TIME_INTERVAL",
    0x0C: "ERR_EXCEEDED_LIMIT", 0x0D: "ERR_INVALID_MSG_ID", 0x0E: "ERR_DEVICE_IN_USE", 0x0F: "ERR_INVALID_IOCTL_ID",
    0x10: "ERR_BUFFER_EMPTY", 0x11: "ERR_BUFFER_FULL", 0x12: "ERR_BUFFER_OVERFLOW", 0x13: "ERR_PIN_INVALID",
    0x14: "ERR_CHANNEL_IN_USE", 0x15: "ERR_MSG_PROTOCOL_ID", 0x16: "ERR_INVALID_FILTER_ID",
    0x17: "ERR_NO_FLOW_CONTROL", 0x18: "ERR_NOT_UNIQUE", 0x19: "ERR_INVALID_BAUDRATE", 0x1A: "ERR_INVALID_DEVICE_ID",
}


class PASSTHRU_MSG(ctypes.Structure):
    _fields_ = [
        ("ProtocolID", ctypes.c_ulong),
        ("RxStatus", ctypes.c_ulong),
        ("TxFlags", ctypes.c_ulong),
        ("Timestamp", ctypes.c_ulong),
        ("DataSize", ctypes.c_ulong),
        ("ExtraDataIndex", ctypes.c_ulong),
        ("Data", ctypes.c_ubyte * MAX_DATA),
    ]


class J2534Error(can.CanError):
    pass


@dataclass
class J2534Device:
    name: str
    vendor: str
    dll: str
    bits: int          # 32 o 64: architettura della DLL (dal registro)
    can: bool
    usable: bool       # utilizzabile da questa versione di OpenMQBevo (stessa architettura)

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def python_bits() -> int:
    return struct.calcsize("P") * 8


def list_devices() -> list[J2534Device]:
    """Interfacce J2534 registrate in Windows (vuoto su altri sistemi)."""
    if os.name != "nt":
        return []
    import winreg

    found: list[J2534Device] = []
    for bits, view in ((64, winreg.KEY_WOW64_64KEY), (32, winreg.KEY_WOW64_32KEY)):
        try:
            root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\PassThruSupport.04.04", 0, winreg.KEY_READ | view)
        except OSError:
            continue
        with root:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                try:
                    with winreg.OpenKey(root, sub) as k:
                        def val(name: str, default: Any = "") -> Any:
                            try:
                                return winreg.QueryValueEx(k, name)[0]
                            except OSError:
                                return default
                        dll = val("FunctionLibrary")
                        if not dll or any(d.dll.lower() == str(dll).lower() for d in found):
                            continue
                        found.append(J2534Device(
                            name=str(val("Name", sub)), vendor=str(val("Vendor")), dll=str(dll), bits=bits,
                            can=bool(val("CAN", 0)), usable=bits == python_bits(),
                        ))
                except OSError:
                    continue
    return found


def find_device(selector: str | None) -> J2534Device:
    devices = list_devices()
    if not devices:
        raise J2534Error(
            "nessuna interfaccia J2534 trovata in Windows. Installa il driver dell'interfaccia "
            "(per le VAS: il pacchetto driver con la parte J2534 / PassThru)"
        )
    sel = (selector or "").lower()
    matches = [d for d in devices if not sel or sel in d.name.lower() or sel in d.vendor.lower()]
    if not matches:
        names = ", ".join(f"{d.name} ({d.bits} bit)" for d in devices)
        raise J2534Error(f"nessuna interfaccia J2534 corrisponde a '{selector}'. Installate: {names}")
    usable = [d for d in matches if d.usable]
    if not usable:
        d = matches[0]
        other = "x86 (32 bit)" if d.bits == 32 else "x64 (64 bit)"
        raise J2534Error(
            f"il driver di '{d.name}' è a {d.bits} bit, questa versione di OpenMQBevo a {python_bits()} bit: "
            f"scarica OpenMQBevo-windows-{'x86' if d.bits == 32 else 'x64'}.zip, la versione {other}"
        )
    return usable[0]


class PassThruApi:
    """Chiamate alla DLL J2534 (ctypes)."""

    def __init__(self, dll_path: str):
        try:
            loader = ctypes.WinDLL if os.name == "nt" else ctypes.CDLL
            self.dll = loader(dll_path)
        except OSError as e:
            if getattr(e, "winerror", None) == 193:
                raise J2534Error(
                    f"la DLL {dll_path} ha un'architettura diversa (32/64 bit) da OpenMQBevo ({python_bits()} bit): "
                    "usa l'altra versione di OpenMQBevo (x86 o x64)"
                ) from e
            raise J2534Error(f"impossibile caricare la DLL J2534 {dll_path}: {e}") from e
        u = ctypes.c_ulong
        p = ctypes.POINTER
        sigs = {
            "PassThruOpen": [ctypes.c_void_p, p(u)],
            "PassThruClose": [u],
            "PassThruConnect": [u, u, u, u, p(u)],
            "PassThruDisconnect": [u],
            "PassThruReadMsgs": [u, p(PASSTHRU_MSG), p(u), u],
            "PassThruWriteMsgs": [u, p(PASSTHRU_MSG), p(u), u],
            "PassThruStartMsgFilter": [u, u, p(PASSTHRU_MSG), p(PASSTHRU_MSG), p(PASSTHRU_MSG), p(u)],
            "PassThruIoctl": [u, u, ctypes.c_void_p, ctypes.c_void_p],
            "PassThruReadVersion": [u, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p],
            "PassThruGetLastError": [ctypes.c_char_p],
        }
        for name, args in sigs.items():
            fn = getattr(self.dll, name)
            fn.argtypes = args
            fn.restype = ctypes.c_long

    def check(self, ret: int, what: str) -> None:
        if ret != STATUS_NOERROR:
            buf = ctypes.create_string_buffer(256)
            try:
                self.dll.PassThruGetLastError(buf)
                detail = buf.value.decode(errors="replace")
            except OSError:
                detail = ""
            raise J2534Error(f"{what}: {ERRORS.get(ret, hex(ret))}{' - ' + detail if detail else ''}")

    def open(self) -> int:
        dev = ctypes.c_ulong()
        self.check(self.dll.PassThruOpen(None, ctypes.byref(dev)), "PassThruOpen")
        return dev.value

    def close(self, device: int) -> None:
        self.dll.PassThruClose(device)

    def connect(self, device: int, protocol: int, flags: int, baud: int) -> int:
        ch = ctypes.c_ulong()
        self.check(self.dll.PassThruConnect(device, protocol, flags, baud, ctypes.byref(ch)), "PassThruConnect")
        return ch.value

    def disconnect(self, channel: int) -> None:
        self.dll.PassThruDisconnect(channel)

    def pass_all_filter(self, channel: int, flags: int) -> None:
        mask = PASSTHRU_MSG(ProtocolID=PROTOCOL_CAN, TxFlags=flags, DataSize=4)
        pattern = PASSTHRU_MSG(ProtocolID=PROTOCOL_CAN, TxFlags=flags, DataSize=4)
        fid = ctypes.c_ulong()
        self.check(self.dll.PassThruStartMsgFilter(channel, PASS_FILTER, ctypes.byref(mask), ctypes.byref(pattern),
                                                   None, ctypes.byref(fid)), "PassThruStartMsgFilter")

    def clear_rx(self, channel: int) -> None:
        self.dll.PassThruIoctl(channel, CLEAR_RX_BUFFER, None, None)

    def read(self, channel: int, timeout_ms: int) -> PASSTHRU_MSG | None:
        msg = PASSTHRU_MSG()
        n = ctypes.c_ulong(1)
        ret = self.dll.PassThruReadMsgs(channel, ctypes.byref(msg), ctypes.byref(n), timeout_ms)
        if ret in (ERR_BUFFER_EMPTY, ERR_TIMEOUT) or n.value == 0:
            return None
        self.check(ret, "PassThruReadMsgs")
        return msg

    def write(self, channel: int, msg: PASSTHRU_MSG, timeout_ms: int) -> None:
        n = ctypes.c_ulong(1)
        self.check(self.dll.PassThruWriteMsgs(channel, ctypes.byref(msg), ctypes.byref(n), timeout_ms), "PassThruWriteMsgs")

    def version(self, device: int) -> str:
        fw, dll, api = (ctypes.create_string_buffer(80) for _ in range(3))
        if self.dll.PassThruReadVersion(device, fw, dll, api) != STATUS_NOERROR:
            return ""
        return f"firmware {fw.value.decode(errors='replace')}, DLL {dll.value.decode(errors='replace')}, API {api.value.decode(errors='replace')}"


def to_passthru(msg: can.Message) -> PASSTHRU_MSG:
    if msg.is_fd:
        raise J2534Error("J2534 04.04 non supporta CAN FD")
    if len(msg.data) > 8:
        raise J2534Error("messaggio CAN troppo lungo per J2534")
    out = PASSTHRU_MSG(ProtocolID=PROTOCOL_CAN, TxFlags=CAN_29BIT_ID if msg.is_extended_id else 0)
    payload = struct.pack(">I", msg.arbitration_id) + bytes(msg.data)
    out.DataSize = len(payload)
    ctypes.memmove(out.Data, payload, len(payload))
    return out


def from_passthru(pm: PASSTHRU_MSG, t0_host: float, t0_dev: int | None) -> can.Message | None:
    if pm.RxStatus & (RX_TX_MSG_TYPE | RX_START_OF_MESSAGE | RX_TX_DONE) or pm.DataSize < 4:
        return None
    raw = bytes(pm.Data[: pm.DataSize])
    arb = struct.unpack(">I", raw[:4])[0]
    extended = bool(pm.RxStatus & CAN_29BIT_ID) or arb > 0x7FF
    ts = time.time()
    if t0_dev is not None:
        ts = t0_host + ((pm.Timestamp - t0_dev) & 0xFFFFFFFF) / 1e6  # microsecondi, contatore a 32 bit
    return can.Message(arbitration_id=arb & 0x1FFFFFFF, is_extended_id=extended, data=raw[4:], timestamp=ts)


class J2534Bus(can.BusABC):
    """Bus python-can su un canale CAN J2534."""

    def __init__(self, channel: str | None = None, dll: str | None = None, bitrate: int = 500000,
                 api: Any = None, **kwargs: Any):
        if api is None:
            if not dll:
                device = find_device(channel)
                dll, name = device.dll, device.name
            else:
                name = os.path.basename(dll)
            api = PassThruApi(dll)
        else:
            name = channel or "J2534"
        self.api = api
        self.device = api.open()
        try:
            self.ch = api.connect(self.device, PROTOCOL_CAN, CAN_ID_BOTH, int(bitrate))
            api.pass_all_filter(self.ch, 0)
            try:
                api.pass_all_filter(self.ch, CAN_29BIT_ID)
            except J2534Error:
                pass  # alcune interfacce coprono già entrambi i tipi di ID con il primo filtro
            api.clear_rx(self.ch)
        except Exception:
            api.close(self.device)
            raise
        version = api.version(self.device)
        self.channel_info = f"J2534 {name}" + (f" ({version})" if version else "")
        self._t0_host = time.time()
        self._t0_dev: int | None = None
        log.info("interfaccia J2534 aperta: %s", self.channel_info)
        super().__init__(channel=channel, **kwargs)

    def send(self, msg: can.Message, timeout: float | None = None) -> None:
        self.api.write(self.ch, to_passthru(msg), int((timeout or 0.1) * 1000))

    def _recv_internal(self, timeout: float | None):
        deadline = None if timeout is None else time.time() + timeout
        while True:
            remaining = 0 if deadline is None else max(0, deadline - time.time())
            pm = self.api.read(self.ch, int(min(remaining, 0.05) * 1000) if deadline is not None else 50)
            if pm is not None:
                if self._t0_dev is None:
                    self._t0_dev = pm.Timestamp
                    self._t0_host = time.time()
                msg = from_passthru(pm, self._t0_host, self._t0_dev)
                if msg is not None:
                    return msg, False
                continue
            if deadline is not None and time.time() >= deadline:
                return None, False

    def shutdown(self) -> None:
        super().shutdown()
        try:
            self.api.disconnect(self.ch)
        finally:
            self.api.close(self.device)


def describe_devices() -> list[dict]:
    out = []
    for d in list_devices():
        item = d.as_dict()
        if not d.usable:
            item["note"] = f"driver a {d.bits} bit: serve OpenMQBevo-windows-{'x86' if d.bits == 32 else 'x64'}"
        out.append(item)
    return out


if __name__ == "__main__":  # pragma: no cover - diagnostica rapida
    print(f"OpenMQBevo a {python_bits()} bit su {sys.platform}")
    for d in describe_devices():
        print(d)
