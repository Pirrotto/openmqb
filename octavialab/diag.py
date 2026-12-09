"""Diagnosi UDS via presa OBD (servizi in lettura + cancellazione DTC).

Questa fase non scrive codifiche né adattamenti: la scrittura arriverà nella
fase 4, con backup obbligatorio. La cancellazione dei DTC richiede conferma
esplicita dall'interfaccia.
"""
from __future__ import annotations

import logging
import threading
from typing import Any

import can
import isotp
import udsoncan
from udsoncan import services
from udsoncan.client import Client
from udsoncan.connections import PythonIsoTpConnection
from udsoncan.exceptions import NegativeResponseException, TimeoutException

from .database import Database, Ecu
from .dtc import describe_status, sae_code

log = logging.getLogger(__name__)


class RawCodec(udsoncan.DidCodec):
    """Restituisce i byte grezzi: la decodifica la fa il database."""

    def encode(self, *args: Any) -> bytes:  # pragma: no cover - non usato (sola lettura)
        raise NotImplementedError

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
                entry["label"] = meta.label.get("it", meta.name) if meta else ""
                try:
                    resp = client.read_data_by_identifier(did)
                    raw = resp.service_data.values[did]
                    entry["raw"] = raw.hex(" ").upper()
                    entry["value"] = meta.decode(raw) if meta else raw.hex(" ").upper()
                except NegativeResponseException as e:
                    entry["error"] = e.response.code_name
                except TimeoutException:
                    entry["error"] = "nessuna risposta"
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

    def clear_dtcs(self, ecu: Ecu) -> None:
        with self._lock, self._client(ecu, float(self.cfg["request_timeout"])) as client:
            client.clear_dtc(0xFFFFFF)
