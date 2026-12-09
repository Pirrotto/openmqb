# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Piattaforme (MQB, MQB Evo) e rapporto interfacce (D-PDU API / VAS 6154A)."""
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openmqbevo.app import App
from openmqbevo.config import load_config, save_platform
from openmqbevo.database import list_platforms, load_database
from openmqbevo.report import anonymize, build_report, parse_pdu_root, pe_info, summarize_mdf

ROOT = Path(__file__).resolve().parent.parent


def test_platform_databases():
    ids = {p["id"]: p for p in list_platforms(ROOT / "db")}
    assert {"mqb", "mqb_evo"} <= set(ids)
    mqb = load_database(ROOT / "db" / "mqb")
    evo = load_database(ROOT / "db" / "mqb_evo")
    assert mqb.architecture == "MQB" and evo.architecture == "MQB_EVO"
    assert len(mqb.frames["ext"]) > 100
    assert mqb.buses["ext"]["fd"] is False
    assert all(f.length <= 8 for f in mqb.frames["ext"].values())   # MQB: CAN classico
    assert any(f.length > 8 for f in evo.frames["ext"].values())    # MQB Evo: CAN FD
    assert mqb.frame_by_name("ext", "ESP_21").id == 0x0FD


def test_platform_from_config(tmp_path):
    assert Path(load_config(platform="mqb")["database"]).name == "mqb"
    assert Path(load_config()["database"]).name == "mqb_evo"
    with pytest.raises(ValueError):
        load_config(platform="pq35")
    cfg = tmp_path / "config.yaml"
    cfg.write_text("mode: diag\nplatform: mqb_evo   # commento\n", encoding="utf-8")
    assert save_platform("mqb", cfg)
    assert cfg.read_text(encoding="utf-8") == "mode: diag\nplatform: mqb   # commento\n"
    assert load_config(cfg)["platform"] == "mqb"


def test_switch_platform_with_simulator(tmp_path):
    cfg = load_config(platform="mqb")
    app = App(cfg, simulate=True)
    try:
        with TestClient(__import__("openmqbevo.web.server", fromlist=["create_app"]).create_app(app)) as c:
            st = c.get("/api/status").json()
            assert st["platform"] == "mqb" and st["architecture"] == "MQB" and "Golf 7" in st["platform_label"]
            assert c.get("/api/platforms").json()["current"] == "mqb"
            import time
            time.sleep(0.5)
            dec = c.get("/api/frames/0FD/decode").json()
            assert dec["name"] == "ESP_21"
            assert c.post("/api/platform", json={"platform": "nope", "save": False}).status_code == 404
            r = c.post("/api/platform", json={"platform": "mqb_evo", "save": False}).json()
            assert r["architecture"] == "MQB_EVO" and r["saved"] is False
            assert c.get("/api/status").json()["platform"] == "mqb_evo"
            assert c.get("/api/ecus/19/dtcs").json()[0]["code"] == "U0146-00"
    finally:
        app.close()


PDU_ROOT = """<?xml version="1.0" encoding="UTF-8"?>
<MVCI_PDU_API_ROOT xmlns="http://www.asam.net/mcd" FILE_FORMAT_VERSION="1.0">
  <MVCI_PDU_API>
    <SHORT_NAME>VAS6154A</SHORT_NAME>
    <DESCRIPTION>Test VCI</DESCRIPTION>
    <SUPPLIER_NAME>Prova</SUPPLIER_NAME>
    <LIBRARY_FILE URI="file:///{dll}"/>
    <MODULE_DESCRIPTION_FILE URI="file:///{mdf}"/>
  </MVCI_PDU_API>
</MVCI_PDU_API_ROOT>
"""
MDF = """<MVCI_MODULE_DESCRIPTION>
  <MODULE_TYPE><SHORT_NAME>VAS6154A</SHORT_NAME></MODULE_TYPE>
  <PROTOCOL><SHORT_NAME>ISO_15765_3_on_ISO_15765_2</SHORT_NAME></PROTOCOL>
  <BUSTYPE><SHORT_NAME>ISO_11898_2_DWCAN</SHORT_NAME></BUSTYPE>
  <COMPARAM><SHORT_NAME>CP_Baudrate</SHORT_NAME></COMPARAM>
  <COMPARAM><SHORT_NAME>CP_CanPhysReqId</SHORT_NAME></COMPARAM>
</MVCI_MODULE_DESCRIPTION>
"""
WINE_DLL = Path("/usr/lib/x86_64-linux-gnu/wine/i386-windows/zlib1.dll")


def test_pdu_root_and_mdf(tmp_path):
    mdf = tmp_path / "mdf.xml"
    mdf.write_text(MDF, encoding="utf-8")
    root = tmp_path / "pdu_api_root.xml"
    root.write_text(PDU_ROOT.format(dll=tmp_path / "vci.dll", mdf=mdf), encoding="utf-8")
    apis = parse_pdu_root(root)
    assert apis[0]["SHORT_NAME"] == "VAS6154A"
    assert apis[0]["LIBRARY_FILE"].endswith("vci.dll")
    summary = "\n".join(summarize_mdf(mdf))
    assert "ISO_15765_3_on_ISO_15765_2" in summary and "CP_CanPhysReqId" in summary
    report = build_report(pdu_root_files=[str(root)])
    assert "VAS6154A" in report and "file non trovato" in report and "CP_Baudrate" in report


def test_anonymize():
    assert anonymize(r"C:\Users\Mario\AppData\x.dll") == r"C:\Users\<utente>\AppData\x.dll"


@pytest.mark.skipif(not WINE_DLL.exists(), reason="nessuna DLL Windows di prova")
def test_pe_exports():
    info = pe_info(WINE_DLL)
    assert info["machine"].startswith("x86") and "inflate" in info["exports"]
