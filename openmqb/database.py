# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Database del veicolo (YAML): centraline, identificatori diagnostici, bus, frame e segnali.

Struttura (ispirata a DBMUXEv / PSA-RE):

    db/mqb_evo/ecus.yml                 centraline e indirizzi diagnostici
    db/mqb_evo/dids.yml                 identificatori UDS letti
    db/mqb_evo/buses.yml                bus del veicolo
    db/mqb_evo/buses/<bus>/<ID>.yml     un frame per file, ID esadecimale

Posizione dei segnali come nei DBC: 'start' e 'length' in bit, 'byte_order'
little_endian (Intel, il caso normale sulle VW) o big_endian (Motorola, start = MSB).
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from . import i18n


# --------------------------------------------------------------------------- YAML
class HexInt(int):
    """Intero scritto in esadecimale nel YAML (0x0FD)."""

    def __new__(cls, value: int, width: int = 3):
        obj = super().__new__(cls, value)
        obj.width = width
        return obj


class _Dumper(yaml.SafeDumper):
    pass


_Dumper.add_representer(HexInt, lambda d, v: d.represent_scalar("tag:yaml.org,2002:int", f"0x{int(v):0{v.width}X}"))
_Dumper.add_representer(tuple, lambda d, v: d.represent_list(list(v)))


def dump_yaml(doc: dict) -> str:
    doc = dict(doc)
    if "id" in doc:
        doc["id"] = HexInt(doc["id"], 8 if doc.get("extended") else 3)
    return yaml.dump(doc, Dumper=_Dumper, allow_unicode=True, sort_keys=False, width=120)


def text(d: dict | str | None, lang: str | None = None) -> str:
    """Testo nella lingua richiesta (predefinita: quella della richiesta in corso).

    In inglese non si ripiega sull'italiano: senza etichetta inglese resta il nome VW.
    """
    if not d:
        return ""
    if isinstance(d, str):
        return d
    lg = i18n.lang(lang)
    if lg == "en":
        return d.get("en") or ""
    return d.get(lg) or d.get("en") or next(iter(d.values()), "")


# --------------------------------------------------------------------------- diagnosi
@dataclass
class Ecu:
    address: str
    name: dict[str, str]
    request: int
    response: int
    verified: bool = False

    def label(self, lang: str | None = None) -> str:
        return text(self.name, lang) or self.address


@dataclass
class Did:
    did: int
    name: str
    label: dict[str, str]
    type: str = "hex"
    writable: bool = False

    def decode(self, data: bytes) -> str:
        if self.type == "ascii":
            return data.decode("ascii", errors="replace").strip(" \x00\xff")
        if self.type == "uint":
            return str(int.from_bytes(data, "big"))
        return data.hex(" ").upper()

    def text_label(self, lang: str | None = None) -> str:
        return text(self.label, lang) or self.name


# --------------------------------------------------------------------------- segnali
def extract_raw(data: bytes, start: int, length: int, little_endian: bool) -> int | None:
    nbits = len(data) * 8
    mask = (1 << length) - 1
    if little_endian:
        if start + length > nbits:
            return None
        return int.from_bytes(data, "little") >> start & mask
    msb = (start // 8) * 8 + (7 - start % 8)  # posizione dall'inizio del frame
    if msb + length > nbits:
        return None
    return int.from_bytes(data, "big") >> (nbits - msb - length) & mask


def insert_raw(data: bytearray, start: int, length: int, little_endian: bool, raw: int) -> None:
    nbits = len(data) * 8
    mask = (1 << length) - 1
    raw &= mask
    if little_endian:
        value = int.from_bytes(data, "little")
        value = value & ~(mask << start) | raw << start
        data[:] = value.to_bytes(len(data), "little")
    else:
        msb = (start // 8) * 8 + (7 - start % 8)
        shift = nbits - msb - length
        value = int.from_bytes(data, "big")
        value = value & ~(mask << shift) | raw << shift
        data[:] = value.to_bytes(len(data), "big")


@dataclass
class Signal:
    name: str
    start: int
    length: int
    byte_order: str = "little_endian"
    type: str = "uint"
    factor: float = 1
    offset: float = 0
    min: float | None = None
    max: float | None = None
    units: str = ""
    label: dict | None = None
    comment: dict | None = None
    values: dict[int, str] = field(default_factory=dict)
    mux: str | None = None

    @property
    def little_endian(self) -> bool:
        return self.byte_order != "big_endian"

    def position(self) -> str:
        """Posizione leggibile, con la notazione byte.bit (byte da 1) usata anche dal confronto."""
        if self.little_endian:
            lsb = f"{self.start // 8 + 1}.{self.start % 8}"
            return lsb if self.length == 1 else f"{lsb} +{self.length} bit (LE)"
        return f"{self.start // 8 + 1}.{self.start % 8} +{self.length} bit (BE)"

    def decode_raw(self, data: bytes) -> int | None:
        raw = extract_raw(data, self.start, self.length, self.little_endian)
        if raw is not None and self.type == "sint" and raw >> (self.length - 1):
            raw -= 1 << self.length
        return raw

    def physical(self, raw: int) -> float | int:
        v = raw * self.factor + self.offset
        return int(v) if float(v).is_integer() else round(v, 6)

    def encode(self, data: bytearray, value: float) -> None:
        raw = round((value - self.offset) / self.factor)
        insert_raw(data, self.start, self.length, self.little_endian, raw)

    def as_dict(self) -> dict:
        d: dict[str, Any] = {"start": self.start, "length": self.length, "byte_order": self.byte_order, "type": self.type}
        for k in ("factor", "offset"):
            if getattr(self, k) != (1 if k == "factor" else 0):
                d[k] = getattr(self, k)
        for k in ("min", "max", "label", "comment", "mux"):
            if getattr(self, k) not in (None, "", {}):
                d[k] = getattr(self, k)
        if self.units:
            d["units"] = self.units
        if self.values:
            d["values"] = self.values
        return d


@dataclass
class Frame:
    id: int
    name: str
    bus: str
    length: int
    extended: bool = False
    sender: str | None = None
    label: dict | None = None
    comment: dict | None = None
    source: str = ""
    verified: bool = False
    cycle_ms: int | None = None
    signals: list[Signal] = field(default_factory=list)
    path: Path | None = None

    @property
    def id_hex(self) -> str:
        return f"{self.id:08X}" if self.extended else f"{self.id:03X}"

    def decode(self, data: bytes, lang: str | None = None) -> list[dict]:
        selector = None
        for s in self.signals:
            if s.mux == "M":
                selector = s.decode_raw(data)
        out = []
        for s in self.signals:
            if s.mux and s.mux.startswith("m") and selector != int(s.mux[1:]):
                continue
            raw = s.decode_raw(data)
            if raw is None:
                continue
            value = s.physical(raw)
            out.append({
                "name": s.name, "label": text(s.label, lang), "raw": raw, "value": value,
                "units": s.units, "text": s.values.get(raw), "position": s.position(),
            })
        return out

    def to_doc(self) -> dict:
        doc: dict[str, Any] = {"id": self.id, "name": self.name, "extended": self.extended, "length": self.length}
        for k in ("sender", "bus", "label", "comment", "source", "verified", "cycle_ms"):
            v = getattr(self, k)
            if v not in (None, "", {}) or k == "verified":
                doc[k] = v
        doc["signals"] = {s.name: s.as_dict() for s in self.signals}
        return doc

    def as_dbc_dict(self) -> dict:
        return {
            "id": self.id, "extended": self.extended, "name": self.name, "length": self.length,
            "sender": self.sender, "cycle_ms": self.cycle_ms,
            "signals": [{
                "name": s.name, "start": s.start, "length": s.length, "little_endian": s.little_endian,
                "signed": s.type == "sint", "factor": s.factor, "offset": s.offset, "min": s.min, "max": s.max,
                "unit": s.units, "comment": text(s.comment, "en") or text(s.label), "values": s.values,
            } for s in self.signals],
        }


def _frame_from_doc(doc: dict, bus: str, path: Path | None = None) -> Frame:
    signals = []
    for name, s in (doc.get("signals") or {}).items():
        s = dict(s)
        if s.get("values"):
            s["values"] = {int(k): str(v) for k, v in s["values"].items()}
        signals.append(Signal(name=name, **{k: v for k, v in s.items() if k in Signal.__dataclass_fields__}))
    return Frame(
        id=int(doc["id"]), name=doc["name"], bus=doc.get("bus", bus), length=int(doc.get("length", 8)),
        extended=bool(doc.get("extended", False)), sender=doc.get("sender"), label=doc.get("label"),
        comment=doc.get("comment"), source=doc.get("source", ""), verified=bool(doc.get("verified", False)),
        cycle_ms=doc.get("cycle_ms"), signals=signals, path=path,
    )


# --------------------------------------------------------------------------- database
@dataclass
class Database:
    architecture: str
    path: Path | None = None
    label: dict | str | None = None
    ecus: list[Ecu] = field(default_factory=list)
    dids: list[Did] = field(default_factory=list)
    buses: dict[str, dict] = field(default_factory=dict)
    frames: dict[str, dict[tuple[int, bool], Frame]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def ecu(self, address: str) -> Ecu:
        address = address.upper()
        for ecu in self.ecus:
            if ecu.address == address:
                return ecu
        raise KeyError(i18n.tr("ecu_missing", address=address))

    def did(self, did: int) -> Did | None:
        return next((d for d in self.dids if d.did == did), None)

    def frame(self, bus: str, arbitration_id: int, extended: bool) -> Frame | None:
        return self.frames.get(bus, {}).get((arbitration_id, extended))

    def frame_by_name(self, bus: str, name: str) -> Frame:
        for f in self.frames.get(bus, {}).values():
            if f.name == name:
                return f
        raise KeyError(f"frame {name} non presente sul bus {bus}")

    def search(self, query: str, bus: str | None = None, limit: int = 60) -> list[dict]:
        """Cerca nei nomi, nelle etichette italiane e nei commenti. Prima i risultati sull'etichetta."""
        q = query.lower()
        ranked = []
        for bname, frames in self.frames.items():
            if bus and bname != bus:
                continue
            for f in frames.values():
                for s in f.signals:
                    label = text(s.label)
                    if q in label.lower():
                        rank = 0
                    elif q in f"{s.name} {f.name} {f.id_hex}".lower():
                        rank = 1
                    elif q in text(s.comment).lower() or q in text(f.label).lower():
                        rank = 2
                    else:
                        continue
                    ranked.append((rank, f.id, {
                        "bus": bname, "frame": f.name, "id_hex": f.id_hex, "signal": s.name,
                        "label": label, "units": s.units, "position": s.position()}))
        ranked.sort(key=lambda r: (r[0], r[1]))
        return [r[2] for r in ranked[:limit]]

    def save_signal(self, bus: str, arbitration_id: int, extended: bool, length: int, signal: Signal,
                    frame_name: str | None = None) -> Frame:
        """Aggiunge (o sostituisce) un segnale; crea il frame se non esiste. Scrive il file YAML."""
        if self.path is None:
            raise RuntimeError("database senza percorso")
        with self._lock:
            frame = self.frame(bus, arbitration_id, extended)
            if frame is None:
                frame = Frame(id=arbitration_id, extended=extended, bus=bus, length=length,
                              name=frame_name or f"FRAME_{arbitration_id:03X}", source="OpenMQB (reverse engineering)")
                self.frames.setdefault(bus, {})[(arbitration_id, extended)] = frame
            frame.signals = [s for s in frame.signals if s.name != signal.name] + [signal]
            frame.signals.sort(key=lambda s: s.start)
            frame.path = frame.path or self.path / "buses" / bus / f"{frame.id_hex}.yml"
            frame.path.parent.mkdir(parents=True, exist_ok=True)
            frame.path.write_text(dump_yaml(frame.to_doc()), encoding="utf-8")
            return frame


def list_platforms(db_root: str | Path) -> list[dict]:
    """Piattaforme disponibili: ogni cartella di db/ con un ecus.yml."""
    out = []
    root = Path(db_root)
    if not root.is_dir():
        return out
    for d in sorted(p for p in root.iterdir() if (p / "ecus.yml").exists()):
        with open(d / "ecus.yml", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        out.append({"id": d.name, "architecture": raw.get("architecture", d.name),
                    "label": text(raw.get("label")) or d.name})
    return out


def load_database(path: str | Path) -> Database:
    path = Path(path)
    with open(path / "ecus.yml", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    ecus = [Ecu(**{**e, "address": str(e["address"]).upper()}) for e in raw["ecus"]]
    dids: list[Did] = []
    if (path / "dids.yml").exists():
        with open(path / "dids.yml", encoding="utf-8") as f:
            dids = [Did(**d) for d in yaml.safe_load(f)["dids"]]
    db = Database(architecture=raw.get("architecture", path.name), path=path, label=raw.get("label"),
                  ecus=ecus, dids=dids)
    if (path / "buses.yml").exists():
        with open(path / "buses.yml", encoding="utf-8") as f:
            db.buses = (yaml.safe_load(f) or {}).get("buses", {})
    bus_root = path / "buses"
    if bus_root.is_dir():
        for bus_dir in sorted(p for p in bus_root.iterdir() if p.is_dir()):
            db.buses.setdefault(bus_dir.name, {})
            frames = db.frames.setdefault(bus_dir.name, {})
            for fp in sorted(bus_dir.glob("*.yml")):
                with open(fp, encoding="utf-8") as f:
                    frame = _frame_from_doc(yaml.safe_load(f), bus_dir.name, fp)
                frames[(frame.id, frame.extended)] = frame
    return db
