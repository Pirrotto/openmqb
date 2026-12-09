# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Diagnosi UDS via presa OBD.

Lettura: identificazione, codici guasto, qualsiasi DID.
Scrittura (codifica 0x0600 e altri DID, es. adattamenti): solo se abilitata in
config.yaml, sempre con backup su file PRIMA di scrivere, verifica dopo la
scrittura e possibilità di ripristino. Nessun aggiramento di SFD o di accessi
protetti: se la centralina rifiuta, il rifiuto viene spiegato e basta.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Any

import can
import isotp
import udsoncan
from udsoncan import services
from udsoncan.client import Client
from udsoncan.connections import PythonIsoTpConnection
from udsoncan.exceptions import NegativeResponseException, TimeoutException

from .database import Database, Ecu  # noqa: F401
from . import i18n
from .dtc import describe_status, sae_code
from .i18n import LocalizedError, tr

log = logging.getLogger(__name__)


class RawCodec(udsoncan.DidCodec):
    """Restituisce i byte grezzi: la decodifica la fa il database."""

    def encode(self, value: bytes) -> bytes:
        return bytes(value)

    def decode(self, payload: bytes) -> bytes:
        return bytes(payload)

    def __len__(self) -> int:
        raise udsoncan.DidCodec.ReadAllRemainingData


class Diagnostics:
    def __init__(self, bus: can.BusABC, notifier: can.Notifier, db: Database, cfg: dict):
        self.bus = bus
        self.notifier = notifier
        self.db = db
        self.cfg = cfg
        self._lock = threading.Lock()  # una sola richiesta diagnostica alla volta

    def _client(self, ecu: Ecu, timeout: float):
        address = isotp.Address(isotp.AddressingMode.Normal_11bits, txid=ecu.request, rxid=ecu.response)
        stack = isotp.NotifierBasedCanStack(
            self.bus,
            self.notifier,
            address=address,
            params={"tx_padding": 0xAA, "blocking_send": False, "rx_flowcontrol_timeout": 1000},
        )
        conn = PythonIsoTpConnection(stack)
        config = dict(udsoncan.configs.default_client_config)
        config.update({
            "request_timeout": timeout,
            "p2_timeout": min(timeout, 1.0),
            "data_identifiers": {"default": RawCodec},
            "exception_on_unexpected_response": False,
        })
        return Client(conn, config=config)

    # --- operazioni ---
    def probe(self, ecu: Ecu) -> bool:
        timeout = float(self.cfg["scan_timeout"])
        with self._lock, self._client(ecu, timeout) as client:
            try:
                client.tester_present()
                return True
            except NegativeResponseException:
                return True  # risponde, anche se con un rifiuto
            except TimeoutException:
                return False

    def scan(self) -> list[dict]:
        return [
            {"address": e.address, "name": e.label(), "present": self.probe(e),
             "request": f"{e.request:03X}", "response": f"{e.response:03X}", "verified": e.verified}
            for e in self.db.ecus
        ]

    def read_dids(self, ecu: Ecu, dids: list[int] | None = None) -> list[dict]:
        dids = dids or [d.did for d in self.db.dids]
        out = []
        with self._lock, self._client(ecu, float(self.cfg["request_timeout"])) as client:
            for did in dids:
                entry: dict[str, Any] = {"did": f"{did:04X}"}
                meta = self.db.did(did)
                entry["name"] = meta.name if meta else f"DID_{did:04X}"
                entry["label"] = meta.text_label() if meta else ""
                try:
                    resp = client.read_data_by_identifier(did)
                    raw = resp.service_data.values[did]
                    entry["raw"] = raw.hex(" ").upper()
                    entry["value"] = meta.decode(raw) if meta else raw.hex(" ").upper()
                except NegativeResponseException as e:
                    entry["error"] = e.response.code_name
                except TimeoutException:
                    entry["error"] = tr("no_answer")
                out.append(entry)
        return out

    def read_dtcs(self, ecu: Ecu) -> list[dict]:
        mask = int(self.cfg["dtc_status_mask"])
        with self._lock, self._client(ecu, float(self.cfg["request_timeout"])) as client:
            resp = client.get_dtc_by_status_mask(mask)
        return [
            {"code": sae_code(d.id), "raw": f"{d.id:06X}", "status": describe_status(d.status.get_byte_as_int())}
            for d in resp.service_data.dtcs
        ]

    def read_did(self, ecu: Ecu, did: int) -> bytes:
        with self._lock, self._client(ecu, float(self.cfg["request_timeout"])) as client:
            return bytes(client.read_data_by_identifier(did).service_data.values[did])

    def clear_dtcs(self, ecu: Ecu) -> None:
        with self._lock, self._client(ecu, float(self.cfg["request_timeout"])) as client:
            client.clear_dtc(0xFFFFFF)


class WriteError(LocalizedError):
    pass


class WriteDisabled(WriteError):
    pass


def explain_nrc(e: NegativeResponseException, language: str | None = None) -> str:
    return i18n.explain_nrc(e.response.code, e.response.code_name, language)


class Writer:
    """Scritture con backup: legge il valore attuale, lo salva su file, scrive, rilegge e confronta."""

    def __init__(self, diag: "Diagnostics", backup_dir: Path, enabled: bool):
        self.diag = diag
        self.backup_dir = backup_dir
        self.enabled = enabled

    def _identity(self, client) -> dict:
        ident = {}
        for did, key in ((0xF187, "part_number"), (0xF189, "software"), (0xF190, "vin")):
            try:
                raw = client.read_data_by_identifier(did).service_data.values[did]
                ident[key] = raw.decode("ascii", errors="replace").strip(" \x00\xff")
            except (NegativeResponseException, TimeoutException):
                pass
        return ident

    def list_backups(self, address: str | None = None) -> list[dict]:
        out = []
        for f in sorted(self.backup_dir.glob("*.json"), reverse=True):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if address and doc.get("address") != address.upper():
                continue
            out.append({"file": f.name, **{k: doc.get(k) for k in ("address", "ecu", "did", "value", "date", "part_number", "note")}})
        return out

    def _save(self, ecu: Ecu, did: int, value: bytes, ident: dict, note: str = "", new: bytes | None = None,
              kind: str = "auto") -> Path:
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        path = self.backup_dir / f"{stamp}_{ecu.address}_{did:04X}.json"
        n = 1
        while path.exists():  # due backup nello stesso secondo
            path = self.backup_dir / f"{stamp}-{n}_{ecu.address}_{did:04X}.json"
            n += 1
        doc = {"address": ecu.address, "ecu": ecu.label(), "did": f"{did:04X}", "value": value.hex().upper(),
               "date": time.strftime("%Y-%m-%d %H:%M:%S"), "note": note, "kind": kind, **ident}
        if new is not None:
            doc["new_value"] = new.hex().upper()
        path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def _read_current(self, ecu: Ecu, did: int) -> tuple[bytes, dict]:
        d = self.diag
        with d._lock, d._client(ecu, float(d.cfg["request_timeout"])) as client:
            try:
                ident = self._identity(client)
                return bytes(client.read_data_by_identifier(did).service_data.values[did]), ident
            except NegativeResponseException as e:
                raise WriteError("write_read_failed", nrc=e) from e

    def snapshot(self, ecu: Ecu, did: int = 0x0600, note: str = "") -> dict:
        """Backup manuale: legge il valore attuale e lo salva, senza scrivere nulla (funziona anche con la scrittura disattivata)."""
        value, ident = self._read_current(ecu, did)
        path = self._save(ecu, did, value, ident, note, kind="manual")
        log.info("backup manuale %s DID %04X: %s", ecu.address, did, path.name)
        return {"backup": path.name, "value": value.hex(" ").upper(), "date": time.strftime("%Y-%m-%d %H:%M:%S")}

    def backup_status(self, ecu: Ecu, did: int = 0x0600) -> dict:
        """C'è già un backup che corrisponde al valore attuale? (così si sa se si può tornare indietro)"""
        value, _ = self._read_current(ecu, did)
        for b in self.list_backups(ecu.address):  # dal più recente
            if b.get("did") == f"{did:04X}" and (b.get("value") or "").upper() == value.hex().upper():
                return {"saved": True, "date": b.get("date"), "file": b["file"], "value": value.hex(" ").upper()}
        return {"saved": False, "date": None, "file": None, "value": value.hex(" ").upper()}

    def write(self, ecu: Ecu, did: int, value: bytes, note: str = "") -> dict:
        if not self.enabled:
            raise WriteDisabled("write_disabled")
        d = self.diag
        with d._lock, d._client(ecu, float(d.cfg["request_timeout"])) as client:
            try:
                ident = self._identity(client)
                old = bytes(client.read_data_by_identifier(did).service_data.values[did])
            except NegativeResponseException as e:
                raise WriteError("write_read_failed", nrc=e) from e
            if len(old) != len(value):
                raise WriteError("write_length", new=len(value), old=len(old))
            if old == value:
                return {"changed": False, "backup": None, "old": old.hex(" ").upper(), "new": value.hex(" ").upper()}

            # 1. backup su file PRIMA di toccare la centralina
            backup = self._save(ecu, did, old, ident, note, new=value)

            # 2. sessione estesa e scrittura
            try:
                client.change_session(0x03)
                client.write_data_by_identifier(did, value)
            except NegativeResponseException as e:
                raise WriteError("write_refused", nrc=e) from e
            except TimeoutException as e:
                raise WriteError("write_timeout", backup=backup.name) from e
            finally:
                try:
                    client.change_session(0x01)
                except (NegativeResponseException, TimeoutException):
                    pass

            # 3. verifica
            try:
                now = bytes(client.read_data_by_identifier(did).service_data.values[did])
            except (NegativeResponseException, TimeoutException):
                now = None
        if now != value:
            raise WriteError("write_verify", read=now.hex(" ").upper() if now else tr("nothing"), backup=backup.name)
        log.info("scritto %s DID %04X, backup %s", ecu.address, did, backup.name)
        return {"changed": True, "backup": backup.name, "old": old.hex(" ").upper(), "new": value.hex(" ").upper()}

    def restore(self, ecu: Ecu, backup_file: str) -> dict:
        path = (self.backup_dir / backup_file).resolve()
        if path.parent != self.backup_dir.resolve() or not path.exists():
            raise WriteError("backup_missing", name=backup_file)
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc["address"] != ecu.address:
            raise WriteError("backup_other_ecu", other=doc["address"], ecu=ecu.address)
        d = self.diag
        if doc.get("part_number"):
            with d._lock, d._client(ecu, float(d.cfg["request_timeout"])) as client:
                current = self._identity(client).get("part_number")
            if current and current != doc["part_number"]:
                raise WriteError("backup_part", current=current, saved=doc["part_number"])
        return self.write(ecu, int(doc["did"], 16), bytes.fromhex(doc["value"]), note=f"ripristino di {backup_file}")
