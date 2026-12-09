"""Database della vettura: centraline e identificatori diagnostici (YAML)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Ecu:
    address: str
    name: dict[str, str]
    request: int
    response: int
    verified: bool = False

    def label(self, lang: str = "it") -> str:
        return self.name.get(lang) or self.name.get("en") or self.address


@dataclass
class Did:
    did: int
    name: str
    label: dict[str, str]
    type: str = "hex"

    def decode(self, data: bytes) -> str:
        if self.type == "ascii":
            return data.decode("ascii", errors="replace").strip(" \x00\xff")
        if self.type == "uint":
            return str(int.from_bytes(data, "big"))
        return data.hex(" ").upper()


@dataclass
class Database:
    architecture: str
    ecus: list[Ecu] = field(default_factory=list)
    dids: list[Did] = field(default_factory=list)

    def ecu(self, address: str) -> Ecu:
        address = address.upper()
        for ecu in self.ecus:
            if ecu.address == address:
                return ecu
        raise KeyError(f"centralina {address} non presente nel database")

    def did(self, did: int) -> Did | None:
        return next((d for d in self.dids if d.did == did), None)


def load_database(path: str | Path) -> Database:
    path = Path(path)
    with open(path / "ecus.yml", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    ecus = [Ecu(**{**e, "address": str(e["address"]).upper()}) for e in raw["ecus"]]
    dids: list[Did] = []
    if (path / "dids.yml").exists():
        with open(path / "dids.yml", encoding="utf-8") as f:
            dids = [Did(**d) for d in yaml.safe_load(f)["dids"]]
    return Database(architecture=raw.get("architecture", path.name), ecus=ecus, dids=dids)
