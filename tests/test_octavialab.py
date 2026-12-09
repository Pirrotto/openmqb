import time

import can
import pytest
from fastapi.testclient import TestClient

from octavialab.app import App
from octavialab.bus import ListenOnlyError, open_bus
from octavialab.config import load_config
from octavialab.dtc import describe_status, sae_code
from octavialab.sniffer import compare_captures
from octavialab.web.server import create_app


def msg(arb, data, t=0.0):
    return can.Message(arbitration_id=arb, data=bytes(data), is_extended_id=False, timestamp=t)


def test_sae_code():
    assert sae_code(0xC14600) == "U0146-00"
    assert sae_code(0x012300) == "P0123-00"
    assert describe_status(0x09)["active"] is True


def test_compare_finds_only_action_bits():
    baseline = [msg(0x101, [i, 0x00]) for i in range(10)]          # byte 1 = contatore (rumore)
    action = [msg(0x101, [i, 0x40 * (i % 2)]) for i in range(10)]  # byte 2 bit 6 = freno
    result = compare_captures(baseline, action)
    assert result == [{"id_hex": "101", "new_id": False, "bits": ["2.6"], "mask": "00 40", "new_values": 5}]


def test_listen_only_blocks_send():
    bus = open_bus({"type": "virtual", "channel": "t-listen"}, listen_only=True)
    try:
        with pytest.raises(ListenOnlyError):
            bus.send(msg(0x123, [1]))
    finally:
        bus.shutdown()


@pytest.fixture
def client(tmp_path):
    cfg = load_config()
    cfg["mode"] = "diag"
    core = App(cfg, simulate=True)
    core.captures_dir = tmp_path
    with TestClient(create_app(core)) as c:
        yield c
    core.close()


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


def test_reverse_engineering_flow(client):
    def record(name, brake):
        client.post("/api/sim", json={"brake": brake})
        client.post("/api/record/start", json={"name": name})
        if brake:  # premo e rilascio il freno durante la cattura
            for _ in range(3):
                time.sleep(0.15)
                client.post("/api/sim", json={"brake": False})
                time.sleep(0.15)
                client.post("/api/sim", json={"brake": True})
        else:
            time.sleep(0.9)
        return client.post("/api/record/stop").json()["file"]

    base, action = record("riposo", False), record("freno", True)
    r = client.post("/api/compare", json={"baseline": base, "action": action}).json()
    brake = next(c for c in r["candidates"] if c["id_hex"] == "203")
    assert brake["bits"] == ["1.6"]
    assert client.post("/api/compare", json={"baseline": "../config.yaml", "action": action}).status_code == 404


def test_listen_mode_disables_diag(tmp_path):
    cfg = load_config()
    cfg["mode"] = "listen"
    core = App(cfg, simulate=True)
    try:
        with TestClient(create_app(core)) as c:
            assert c.get("/api/ecus/scan").status_code == 409
            time.sleep(0.2)
            assert c.get("/api/frames").json()["ids"] >= 5
    finally:
        core.close()
