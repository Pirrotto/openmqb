# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Lettura e scrittura di file DBC (sottoinsieme: BO_, SG_, CM_, VAL_, ciclo).

Lettore volutamente tollerante: alcuni DBC pubblici hanno ID estesi senza il bit
0x80000000, che i parser rigidi rifiutano.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

RE_BO = re.compile(r'^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+(\w+)')
RE_SG = re.compile(
    r'^\s*SG_\s+(\w+)\s*(M|m\d+)?\s*:\s*(\d+)\|(\d+)@([01])([+-])\s*'
    r'\(([^,]+),([^)]+)\)\s*\[([^|]*)\|([^\]]*)\]\s*"([^"]*)"\s*(.*)$'
)
RE_CM_SG = re.compile(r'^CM_\s+SG_\s+(\d+)\s+(\w+)\s+"((?:[^"\\]|\\.)*)"\s*;', re.S)
RE_CM_BO = re.compile(r'^CM_\s+BO_\s+(\d+)\s+"((?:[^"\\]|\\.)*)"\s*;', re.S)
RE_VAL = re.compile(r'^VAL_\s+(\d+)\s+(\w+)\s+(.*);')
RE_VAL_ITEM = re.compile(r'(-?\d+)\s+"([^"]*)"')
RE_CYCLE = re.compile(r'^BA_\s+"GenMsgCycleTime"\s+BO_\s+(\d+)\s+(\d+)\s*;')


@dataclass
class DbcSignal:
    name: str
    start: int
    length: int
    little_endian: bool
    signed: bool
    factor: float
    offset: float
    minimum: float | None
    maximum: float | None
    unit: str
    receivers: list[str]
    comment: str = ""
    values: dict[int, str] = field(default_factory=dict)
    multiplexer: str | None = None  # 'M' oppure 'm<n>'


@dataclass
class DbcMessage:
    raw_id: int
    name: str
    length: int
    sender: str
    signals: list[DbcSignal] = field(default_factory=list)
    comment: str = ""
    cycle_ms: int | None = None

    @property
    def extended(self) -> bool:
        return bool(self.raw_id & 0x80000000) or (self.raw_id & 0x7FFFFFFF) > 0x7FF

    @property
    def arbitration_id(self) -> int:
        return self.raw_id & 0x1FFFFFFF


def _num(s: str) -> float | None:
    s = s.strip()
    if not s:
        return None
    v = float(s)
    return int(v) if v.is_integer() else v


def parse_dbc(text: str) -> list[DbcMessage]:
    messages: dict[int, DbcMessage] = {}
    current: DbcMessage | None = None
    # i commenti possono andare a capo: li uniamo prima
    statements = re.split(r'\n(?=[A-Z_]+\s)', text.replace("\r\n", "\n"))
    for st in statements:
        line = st.strip("\n")
        if m := RE_BO.match(line):
            first = line.split("\n")[0]
            m = RE_BO.match(first)
            current = DbcMessage(int(m[1]), m[2], int(m[3]), m[4])
            messages[current.raw_id] = current
            for sl in line.split("\n")[1:]:
                if s := RE_SG.match(sl):
                    current.signals.append(DbcSignal(
                        name=s[1], start=int(s[3]), length=int(s[4]), little_endian=s[5] == "1",
                        signed=s[6] == "-", factor=_num(s[7]), offset=_num(s[8]),
                        minimum=_num(s[9]), maximum=_num(s[10]), unit=s[11],
                        receivers=[r for r in s[12].replace(",", " ").split() if r != "Vector__XXX"],
                        multiplexer=s[2],
                    ))
        elif m := RE_CM_SG.match(line):
            msg = messages.get(int(m[1]))
            if msg:
                for s in msg.signals:
                    if s.name == m[2]:
                        s.comment = m[3].replace('\\"', '"').strip()
        elif m := RE_CM_BO.match(line):
            if msg := messages.get(int(m[1])):
                msg.comment = m[2].strip()
        elif m := RE_VAL.match(line):
            msg = messages.get(int(m[1]))
            if msg:
                for s in msg.signals:
                    if s.name == m[2]:
                        s.values = {int(k): v for k, v in RE_VAL_ITEM.findall(m[3])}
        elif m := RE_CYCLE.match(line):
            if msg := messages.get(int(m[1])):
                msg.cycle_ms = int(m[2])
    return list(messages.values())


def write_dbc(frames: list[dict], bus_name: str) -> str:
    """Scrive un DBC dai frame del database (vedi database.Frame.as_dbc_dict)."""
    out = ['VERSION ""', "", "NS_ :", "", "BS_:", "", "BU_: XXX", ""]
    cms, vals, cycles = [], [], []
    for f in frames:
        raw_id = f["id"] | (0x80000000 if f["extended"] else 0)
        out.append(f"BO_ {raw_id} {f['name']}: {f['length']} {f.get('sender') or 'XXX'}")
        for s in f["signals"]:
            order = "1" if s["little_endian"] else "0"
            sign = "-" if s["signed"] else "+"
            mn = s.get("min") if s.get("min") is not None else 0
            mx = s.get("max") if s.get("max") is not None else 0
            out.append(
                f' SG_ {s["name"]} : {s["start"]}|{s["length"]}@{order}{sign} ({s["factor"]},{s["offset"]}) '
                f'[{mn}|{mx}] "{s.get("unit", "")}" XXX'
            )
            if s.get("comment"):
                cms.append(f'CM_ SG_ {raw_id} {s["name"]} "{s["comment"].replace(chr(34), chr(39))}";')
            if s.get("values"):
                items = " ".join(f'{k} "{v}"' for k, v in s["values"].items())
                vals.append(f"VAL_ {raw_id} {s['name']} {items} ;")
        if f.get("cycle_ms"):
            cycles.append(f'BA_ "GenMsgCycleTime" BO_ {raw_id} {f["cycle_ms"]};')
        out.append("")
    out.append(f'CM_ "OpenMQBevo - bus {bus_name}";')
    out += cms
    out.append('BA_DEF_ BO_ "GenMsgCycleTime" INT 0 65535;')
    out.append('BA_DEF_DEF_ "GenMsgCycleTime" 0;')
    out += cycles + vals
    return "\n".join(out) + "\n"
