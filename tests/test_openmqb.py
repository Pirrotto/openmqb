import json
import shutil
import time
from pathlib import Path

import can
import pytest
from fastapi.testclient import TestClient

from openmqb.app import App
from openmqb.bus import ListenOnlyError, open_bus
from openmqb.config import load_config
from openmqb.database import Signal, extract_raw, insert_raw, load_database
from openmqb.dbc import parse_dbc, write_dbc
from openmqb.dtc import describe_status, sae_code
from openmqb.sniffer import compare_captures

ROOT = Path(__file__).resolve().parent.parent


def msg(arb, data, t=0.0):
    return can.Message(arbitration_id=arb, data=bytes(data), is_extended_id=False, timestamp=t)


# ------------------------------------------------------------------ unità
def test_sae_code():
    assert sae_code(0xC14600) == "U0146-00"
    assert sae_code(0x012300) == "P0123-00"
    assert describe_status(0x09)["active"] is True


def test_bit_extraction_intel_and_motorola():
    data = bytes([0x00, 0x34, 0x12, 0x00])
    assert extract_raw(data, 8, 16, True) == 0x1234                  # Intel
    assert extract_raw(bytes([0x12, 0x34]), 7, 16, False) == 0x1234  # Motorola, start = MSB
    buf = bytearray(4)
    insert_raw(buf, 8, 16, True, 0x1234)
    assert bytes(buf) == data
    s = Signal("T", start=24, length=8, type="sint", factor=0.5, offset=-10)
    out = bytearray(4)
    s.encode(out, -20)
    assert s.physical(s.decode_raw(bytes(out))) == -20


def test_database_loaded_and_decodes_speed():
    db = load_database(ROOT / "db" / "mqb_evo")
    assert len(db.frames["ext"]) >= 130
    esp = db.frame_by_name("ext", "ESP_21")
    data = bytearray(8)
    next(s for s in esp.signals if s.name == "ESP_v_Signal").encode(data, 87.5)
    speed = next(d for d in esp.decode(bytes(data)) if d["name"] == "ESP_v_Signal")
    assert speed["value"] == 87.5 and speed["units"] == "km/h" and speed["label"] == "Velocità veicolo"


def test_dbc_roundtrip():
    db = load_database(ROOT / "db" / "mqb_evo")
    frames = [f.as_dbc_dict() for f in db.frames["ext"].values()]
    parsed = {m.arbitration_id: m for m in parse_dbc(write_dbc(frames, "ext"))}
    assert len(parsed) == len(frames)
    sig = next(s for s in parsed[0x086].signals if s.name == "LWI_Lenkradwinkel")
    assert (sig.start, sig.length, sig.factor, sig.unit) == (16, 13, 0.1, "°")


def test_compare_single_and_multi():
    baseline = [msg(0x101, [i, 0x00]) for i in range(10)]          # byte 1 = contatore (rumore)
    action = [msg(0x101, [i, 0x40 * (i % 2)]) for i in range(10)]  # byte 2 bit 6 = azione
    r = compare_captures(baseline, action)
    assert r[0]["bits"] == ["2.6"] and r[0]["distinct_values"] == 2
    assert r[0]["suggest"] == {"start": 14, "length": 1}
    # un bit che cambia solo in UNA delle due catture con l'azione non è un candidato
    action2 = [msg(0x101, [i, 0x40 * (i % 2) | 0x01 * (i % 3 == 0)]) for i in range(10)]
    r = compare_captures([baseline], [action, action2])
    assert r[0]["bits"] == ["2.6"]


def test_listen_only_blocks_send():
    bus = open_bus({"type": "virtual", "channel": "t-listen"}, listen_only=True)
    try:
        with pytest.raises(ListenOnlyError):
            bus.send(msg(0x123, [1]))
    finally:
        bus.shutdown()


# ------------------------------------------------------------------ applicazione con simulatore
@pytest.fixture
def core(tmp_path):
    db_copy = tmp_path / "db"
    shutil.copytree(ROOT / "db" / "mqb_evo", db_copy)
    cfg = load_config()
    cfg["mode"] = "diag"
    cfg["database"] = str(db_copy)
    app = App(cfg, simulate=True)
    app.captures_dir = tmp_path / "captures"
    app.backups_dir = tmp_path / "backups"
    app.exports_dir = tmp_path / "exports"
    app.writer.backup_dir = app.backups_dir
    yield app
    app.close()


@pytest.fixture
def client(core):
    from openmqb.web.server import create_app
    with TestClient(create_app(core)) as c:
        yield c


def test_diagnostics_flow(client):
    scan = {e["address"]: e["present"] for e in client.get("/api/ecus/scan").json()}
    assert scan["19"] and not scan["16"]
    info = {d["name"]: d for d in client.get("/api/ecus/01/info").json()}
    assert info["VIN"]["value"] == "SIMULATEDVIN00001"
    assert client.get("/api/ecus/19/dtcs").json()[0]["code"] == "U0146-00"
    assert client.post("/api/ecus/19/dtcs/clear", json={}).status_code == 400
    assert client.post("/api/ecus/19/dtcs/clear", json={"confirm": True}).status_code == 200
    assert client.get("/api/ecus/19/dtcs").json() == []
    assert client.get("/api/ecus/16/dtcs").status_code == 504


def test_coding_write_backup_restore(client, core):
    assert client.get("/api/ecus/09/did/0600").json()["raw"] == "01 02 03 04 05 06 07 08"
    # senza conferma: rifiutato
    assert client.post("/api/ecus/09/did/0600/write", json={"value": "0102030405060709"}).status_code == 400
    # lunghezza sbagliata: rifiutato prima di scrivere
    r = client.post("/api/ecus/09/did/0600/write", json={"value": "0102", "confirm": "SCRIVI"})
    assert r.status_code == 409 and "byte" in r.json()["detail"]
    r = client.post("/api/ecus/09/did/0600/write", json={"value": "01 02 03 04 05 06 07 09", "confirm": "scrivi"}).json()
    assert r["changed"] and r["old"] == "01 02 03 04 05 06 07 08"
    backup = json.loads((core.backups_dir / r["backup"]).read_text())
    assert backup["value"] == "0102030405060708" and backup["part_number"] == "SIM000000A"
    assert client.get("/api/ecus/09/did/0600").json()["raw"] == "01 02 03 04 05 06 07 09"
    # ripristino
    assert client.get("/api/backups?address=09").json()[0]["file"] == r["backup"]
    assert client.post("/api/ecus/19/restore", json={"file": r["backup"], "confirm": "SCRIVI"}).status_code == 409
    assert client.post("/api/ecus/09/restore", json={"file": r["backup"], "confirm": "SCRIVI"}).json()["changed"]
    assert client.get("/api/ecus/09/did/0600").json()["raw"] == "01 02 03 04 05 06 07 08"
    assert client.post("/api/ecus/09/restore", json={"file": "../x.json", "confirm": "SCRIVI"}).status_code == 409


def test_sfd_locked_ecu_refuses_and_nothing_changes(client):
    r = client.post("/api/ecus/17/did/0600/write", json={"value": "0102030405060709", "confirm": "SCRIVI"})
    assert r.status_code == 409 and "SFD" in r.json()["detail"]
    assert client.get("/api/ecus/17/did/0600").json()["raw"] == "01 02 03 04 05 06 07 08"


def test_manual_backup_and_status(client, core):
    st = client.get("/api/ecus/09/backup-status").json()
    assert st["saved"] is False
    r = client.post("/api/ecus/09/backup").json()
    assert r["value"] == "01 02 03 04 05 06 07 08"
    doc = json.loads((core.backups_dir / r["backup"]).read_text())
    assert doc["kind"] == "manual" and doc["did"] == "0600" and doc["value"] == "0102030405060708"
    assert client.get("/api/ecus/09/backup-status").json()["saved"] is True
    # due backup nello stesso secondo non si sovrascrivono
    r2 = client.post("/api/ecus/09/backup").json()
    assert r2["backup"] != r["backup"] and len(client.get("/api/backups?address=09").json()) == 2
    # dopo una scrittura il valore attuale non ha più un backup
    client.post("/api/ecus/09/did/0600/write", json={"value": "0102030405060709", "confirm": "SCRIVI"})
    assert client.get("/api/ecus/09/backup-status").json()["saved"] is False
    # il backup manuale si può ripristinare
    assert client.post("/api/ecus/09/restore", json={"file": r["backup"], "confirm": "SCRIVI"}).json()["changed"]


def test_manual_backup_works_with_write_disabled(client, core):
    core.writer.enabled = False
    assert client.post("/api/ecus/09/backup").status_code == 200


def test_write_disabled(client, core):
    core.writer.enabled = False
    r = client.post("/api/ecus/09/did/0600/write", json={"value": "0102030405060709", "confirm": "SCRIVI"})
    assert r.status_code == 403 and "allow_write" in r.json()["detail"]


def test_live_decode_series_search_export(client):
    time.sleep(0.6)
    frames = {f["id_hex"]: f for f in client.get("/api/frames").json()["frames"]}
    assert frames["0FD"]["name"] == "ESP_21" and frames["4A0"]["name"] is None
    dec = client.get("/api/frames/0FD/decode").json()
    speed = next(s for s in dec["signals"] if s["name"] == "ESP_v_Signal")
    assert 19 <= speed["value"] <= 81
    pts = client.get("/api/series", params={"id_hex": "0FD", "signal": "ESP_v_Signal"}).json()["points"]
    assert len(pts) > 5
    res = client.get("/api/signals/search", params={"q": "freno"}).json()
    assert any(r["signal"] == "MO_Fahrer_bremst" for r in res)
    dbc = client.get("/api/export/dbc")
    assert dbc.status_code == 200 and "BO_ 253 ESP_21: 8" in dbc.text


def test_reverse_engineering_finds_unknown_signal_and_saves_it(client, core):
    def record(name, on):
        client.post("/api/record/start", json={"name": name})
        if on:
            for _ in range(3):
                client.post("/api/sim", json={"seat_heating": True})
                time.sleep(0.15)
                client.post("/api/sim", json={"seat_heating": False})
                time.sleep(0.15)
        else:
            time.sleep(0.9)
        return client.post("/api/record/stop").json()["file"]

    bases = [record("riposo1", False), record("riposo2", False)]
    acts = [record("sedile1", True), record("sedile2", True)]
    r = client.post("/api/compare", json={"baselines": bases, "actions": acts}).json()
    top = r["candidates"][0]
    assert top["id_hex"] == "4A0" and top["bits"] == ["3.2"] and top["known"] == []
    assert client.post("/api/compare", json={"baselines": bases, "actions": bases}).status_code == 400

    body = {"id": top["id"], "frame_length": top["length"], "frame_name": "SEAT_SIM", "name": "SEAT_HEATING",
            "start": top["suggest"]["start"], "length": top["suggest"]["length"], "label_it": "Riscaldamento sedile"}
    assert client.post("/api/signals", json={**body, "name": "1bad"}).status_code == 400
    saved = client.post("/api/signals", json=body).json()
    assert saved["file"].endswith("4A0.yml")
    reloaded = load_database(core.db.path).frame("ext", 0x4A0, False)
    assert reloaded.signals[0].name == "SEAT_HEATING" and reloaded.signals[0].start == 18
    client.post("/api/sim", json={"seat_heating": True})
    time.sleep(0.2)
    sig = client.get("/api/frames/4A0/decode").json()["signals"][0]
    assert sig["value"] == 1 and sig["label"] == "Riscaldamento sedile"


def test_listen_mode_disables_diag():
    cfg = load_config()
    cfg["mode"] = "listen"
    core = App(cfg, simulate=True)
    try:
        from openmqb.web.server import create_app
        with TestClient(create_app(core)) as c:
            assert c.get("/api/ecus/scan").status_code == 409
            time.sleep(0.3)
            assert c.get("/api/frames").json()["ids"] >= 10
    finally:
        core.close()
