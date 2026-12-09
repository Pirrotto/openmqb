# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Database delle codifiche provate dagli utenti (cartella codings/).

Il CODICE di questo modulo è GPL-3.0. I DATI in codings/ hanno una licenza diversa:
CC BY-NC-SA 4.0 (uso libero e gratuito, vietato l'uso commerciale): vedi codings/LICENSE.

    codings/<piattaforma>/<indirizzo>.yml     es. codings/mqb_evo/09.yml
    codings/_simulator/<indirizzo>.yml        esempi finti, usati solo con --sim

Ogni voce descrive un bit (byte + bit) o un gruppo di bit (byte + mask + value) della
codifica lunga (DID 0600), cosa fa, quanto è rischiosa e su quali auto è stata provata.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .database import text

RISKS = ("low", "medium", "high")
RESULTS = ("works", "partly", "does_not_work")


@dataclass
class CodingEntry:
    id: str
    byte: int
    mask: int
    value: int
    name: dict
    effect: dict = field(default_factory=dict)
    risk: str = "low"
    part_numbers: list[str] = field(default_factory=list)
    tested: list[dict] = field(default_factory=list)
    did: int = 0x0600

    def applies_to(self, part_number: str | None) -> bool | None:
        """True/False se il codice ricambio è noto, None se la voce vale per tutti o non si sa."""
        if not self.part_numbers:
            return None
        if not part_number:
            return None
        pn = part_number.replace(" ", "").upper()
        return any(pn.startswith(p.replace(" ", "").upper()) for p in self.part_numbers)

    def is_set(self, coding: bytes) -> bool | None:
        if self.byte >= len(coding):
            return None
        return coding[self.byte] & self.mask == self.value

    def changed_by(self, old: bytes, new: bytes) -> bool:
        if self.byte >= min(len(old), len(new)):
            return False
        return (old[self.byte] ^ new[self.byte]) & self.mask != 0

    def as_dict(self, coding: bytes | None = None, part_number: str | None = None) -> dict[str, Any]:
        bits = [b for b in range(8) if self.mask >> b & 1]
        return {
            "id": self.id, "did": f"{self.did:04X}", "byte": self.byte, "mask": f"{self.mask:02X}",
            "value": f"{self.value:02X}", "bits": bits,
            "position": f"byte {self.byte} bit {bits[0]}" if len(bits) == 1 else f"byte {self.byte} mask {self.mask:02X}={self.value:02X}",
            "name": text(self.name), "effect": text(self.effect), "risk": self.risk,
            "part_numbers": self.part_numbers, "applies": self.applies_to(part_number),
            "tested": self.tested, "works": sum(1 for t in self.tested if t.get("result") == "works"),
            "is_set": self.is_set(coding) if coding is not None else None,
        }


def _int(v: Any) -> int:
    return int(v, 0) if isinstance(v, str) else int(v)


def parse_entry(doc: dict, did: int = 0x0600) -> CodingEntry:
    byte = _int(doc["byte"])
    if "bit" in doc:
        bit = _int(doc["bit"])
        if not 0 <= bit <= 7:
            raise ValueError("bit deve essere tra 0 e 7")
        mask = 1 << bit
        value = mask if doc.get("on", True) else 0
    else:
        mask, value = _int(doc["mask"]), _int(doc["value"])
    if not 0 < mask <= 0xFF or value & ~mask:
        raise ValueError(f"mask/value non validi in {doc.get('id')}")
    risk = doc.get("risk", "low")
    if risk not in RISKS:
        raise ValueError(f"risk deve essere uno di {RISKS}")
    for t in doc.get("tested", []):
        if t.get("result") not in RESULTS:
            raise ValueError(f"result deve essere uno di {RESULTS} in {doc.get('id')}")
        if not t.get("car"):
            raise ValueError(f"manca l'auto in tested di {doc.get('id')}")
    name = doc["name"] if isinstance(doc["name"], dict) else {"it": doc["name"]}
    return CodingEntry(
        id=str(doc["id"]), byte=byte, mask=mask, value=value, name=name, effect=doc.get("effect") or {},
        risk=risk, part_numbers=[str(p) for p in doc.get("part_numbers", [])], tested=list(doc.get("tested", [])),
        did=_int(doc.get("did", did)),
    )


def load_file(path: Path) -> tuple[str, list[CodingEntry]]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    address = str(doc.get("ecu", path.stem)).upper()
    did = _int(doc.get("did", 0x0600))
    entries = [parse_entry(e, did) for e in doc.get("entries", [])]
    ids = [e.id for e in entries]
    if len(ids) != len(set(ids)):
        raise ValueError(f"id ripetuti in {path.name}")
    return address, entries


class CodingDatabase:
    def __init__(self, root: Path, platform: str, simulate: bool = False):
        self.root = Path(root)
        self.platform = platform
        self.entries: dict[str, list[CodingEntry]] = {}
        dirs = [self.root / platform] + ([self.root / "_simulator"] if simulate else [])
        for d in dirs:
            if not d.is_dir():
                continue
            for f in sorted(d.glob("*.yml")):
                address, entries = load_file(f)
                self.entries.setdefault(address, []).extend(entries)

    def for_ecu(self, address: str, did: int = 0x0600) -> list[CodingEntry]:
        return [e for e in self.entries.get(address.upper(), []) if e.did == did]

    def high_risk_changes(self, address: str, old: bytes, new: bytes, did: int = 0x0600) -> list[CodingEntry]:
        return [e for e in self.for_ecu(address, did) if e.risk == "high" and e.changed_by(old, new)]
