# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Database delle codifiche provate (codings/, licenza CC BY-NC-SA 4.0)."""
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openmqb.app import App
from openmqb.codings import CodingDatabase, load_file, parse_entry
from openmqb.config import load_config

ROOT = Path(__file__).resolve().parent.parent


def test_all_coding_files_are_valid():
    """Ogni file in codings/ deve essere valido: lo controlla anche la CI sulle pull request."""
    files = list((ROOT / "codings").glob("*/*.yml"))
    assert files
    for f in files:
        load_file(f)
    assert "NonCommercial" in (ROOT / "codings" / "LICENSE").read_text(encoding="utf-8")


def test_entry_logic():
    e = parse_entry({"id": "x", "byte": 3, "mask": "0x06", "value": "0x04", "name": {"it": "x"}, "risk": "high",
                     "part_numbers": ["5WA937084"], "tested": [{"car": "Octavia", "result": "works"}]})
    assert e.is_set(bytes([0, 0, 0, 0x04])) and not e.is_set(bytes([0, 0, 0, 0x06]))
    assert e.changed_by(bytes(4), bytes([0, 0, 0, 0x02])) and not e.changed_by(bytes(4), bytes([0, 0, 0, 0x01]))
    assert e.applies_to("5WA 937 084 C") is True and e.applies_to("5Q0937084") is False and e.applies_to("") is None
    with pytest.raises(ValueError):
        parse_entry({"id": "y", "byte": 0, "mask": 1, "value": 2, "name": "y"})
    with pytest.raises(ValueError):
        parse_entry({"id": "z", "byte": 0, "bit": 1, "name": "z", "tested": [{"car": "a", "result": "maybe"}]})


def test_simulator_examples_only_with_sim():
    assert not CodingDatabase(ROOT / "codings", "mqb_evo").for_ecu("09")
    assert len(CodingDatabase(ROOT / "codings", "mqb_evo", simulate=True).for_ecu("09")) == 3


def test_codings_api_and_high_risk_confirmation(tmp_path):
    db_copy = tmp_path / "db"
    shutil.copytree(ROOT / "db" / "mqb_evo", db_copy)
    cfg = load_config()
    cfg["database"] = str(db_copy)
    app = App(cfg, simulate=True)
    app.backups_dir = app.writer.backup_dir = tmp_path / "backups"
    try:
        from openmqb.web.server import create_app
        with TestClient(create_app(app)) as c:
            known = c.get("/api/ecus/09/codings", params={"coding": "0102030405060708"}).json()
            lights = next(k for k in known if k["id"] == "sim_daytime_lights")
            assert lights["is_set"] is True and lights["bits"] == [0] and lights["position"] == "byte 2 bit 0"
            en = c.get("/api/ecus/09/codings", headers={"X-Lang": "en"}).json()
            assert en[0]["name"].startswith("Daytime running lights")
            # bit a basso rischio: si scrive senza conferma in più
            r = c.post("/api/ecus/09/did/0600/write", json={"value": "0102020405060708", "confirm": "SCRIVI"})
            assert r.status_code == 200 and r.json()["changed"]
            # byte 4 bit 7 è "alto rischio": senza risk_ack la scrittura viene rifiutata prima di toccare la centralina
            r = c.post("/api/ecus/09/did/0600/write", json={"value": "0102020485060708", "confirm": "SCRIVI"})
            assert r.status_code == 428 and "alto rischio" in r.json()["detail"]
            assert c.get("/api/ecus/09/did/0600").json()["raw"] == "01 02 02 04 05 06 07 08"
            r = c.post("/api/ecus/09/did/0600/write", json={"value": "0102020485060708", "confirm": "SCRIVI", "risk_ack": True})
            assert r.status_code == 200 and r.json()["changed"]
    finally:
        app.close()
