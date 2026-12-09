# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Importa un file DBC nel database YAML di OpenMQB.

    python tools/import_dbc.py vw_mqbevo.dbc --bus ext --source "opendbc (vw_mqbevo.dbc, MIT)"
    python tools/import_dbc.py vw_mqb.dbc --bus ext --source "opendbc (vw_mqb.dbc, MIT)" --db db/mqb

Crea un file per frame in db/<piattaforma>/buses/<bus>/<ID>.yml. Non sovrascrive i
frame già verificati (verified: true) o creati a mano (source diversa).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from openmqb.dbc import parse_dbc  # noqa: E402
from openmqb.database import dump_yaml  # noqa: E402

UNITS = {
    "Unit_PerCent": "%", "Unit_NewtoMeter": "Nm", "Unit_DegreCelsi": "°C", "Unit_MinutInver": "1/min",
    "Unit_KiloMeterPerHour": "km/h", "Unit_MeterPerSeconSquar": "m/s²", "Unit_Secon": "s", "Unit_Volt": "V",
    "Unit_Amper": "A", "Unit_Ohm": "Ω", "Unit_KiloMeter": "km", "Unit_Month": "mesi", "Unit_MilliMeter": "mm",
    "Unit_Liter": "l", "Unit_Bar": "bar", "Unit_centiNewtoMeter": "cNm", "Unit_Minut": "min",
    "Unit_MilliLiter": "ml", "Unit_MilliBar": "mbar", "Unit_MeterPerCubicSecon": "m/s³", "Unit_Meter": "m",
    "Unit_DegreOfArcPerSecon": "°/s", "Unit_DegreOfArc": "°", "Unit_Year": "anni", "Unit_Watt": "W",
    "Unit_PerCentPerSecon": "%/s", "Unit_PerCentOfForceOfGravi": "%g", "Unit_NewtoMeterPerSecon": "Nm/s",
    "Unit_MilliSecon": "ms", "Unit_MicroLiter": "µl", "Unit_KiloWatt": "kW", "Unit_KiloNewto": "kN",
    "Unit_KiloGramMeterSquar": "kg·m²", "Unit_KiloGram": "kg", "Unit_Hours": "h", "Unit_Hertz": "Hz",
    "Unit_GramPerLiter": "g/l", "Unit_ForceOfGravi": "g", "Unit_Day": "giorni",
}

# Etichette italiane dei frame e dei segnali più utili. Il resto mantiene il nome VW (tedesco).
FRAMES_IT = {
    "ESP_21": "Velocità veicolo e interventi ESP", "ESP_19": "Velocità delle ruote",
    "LWI_01": "Angolo volante", "Motor_12": "Giri motore", "Motor_14": "Stato motore, freno, start&stop",
    "Motor_20": "Pedale acceleratore", "Motor_07": "Temperature motore", "Blinkmodi_02": "Frecce e luci d'emergenza",
    "Kombi_01": "Quadro strumenti: spie e velocità indicata", "Kombi_02": "Quadro strumenti: chilometraggio",
    "Kombi_03": "Quadro strumenti: carburante", "Gateway_72": "Porte, leve al volante, temperatura esterna",
    "Klemmen_Status_01": "Stato accensione (morsetti)", "ESP_05": "ESP: freno e retromarcia",
}
SIGNALS_IT = {
    "ESP_v_Signal": "Velocità veicolo", "ESP_QBit_v_Signal": "Velocità veicolo non valida",
    "ESP_HL_Radgeschw_02": "Velocità ruota posteriore sinistra", "ESP_HR_Radgeschw_02": "Velocità ruota posteriore destra",
    "ESP_VL_Radgeschw_02": "Velocità ruota anteriore sinistra", "ESP_VR_Radgeschw_02": "Velocità ruota anteriore destra",
    "LWI_Lenkradwinkel": "Angolo volante", "LWI_VZ_Lenkradwinkel": "Segno angolo volante (1 = negativo)",
    "LWI_Lenkradw_Geschw": "Velocità di rotazione volante", "LWI_VZ_Lenkradw_Geschw": "Segno velocità volante",
    "MO_Drehzahl_01": "Giri motore", "MO_Fahrer_bremst": "Pedale freno premuto (il conducente frena)", "MO_BLS": "Interruttore luci stop (pedale freno)",
    "MO_Motor_laeuft": "Motore in moto", "MO_Kickdown": "Kickdown", "MO_Kuppl_schalter": "Pedale frizione premuto",
    "MO_Gangposition": "Marcia", "MO_StartStopp_Status": "Stato start&stop",
    "MO_Fahrpedalrohwert_01": "Pedale acceleratore", "MO_Oel_Temp": "Temperatura olio",
    "MO_Kuehlmittel_Temp": "Temperatura liquido di raffreddamento", "MO_Ansaugluft_Temp": "Temperatura aria aspirata",
    "Hazard_Switch": "Luci d'emergenza attive", "Comfort_Signal_Left": "Freccia comfort sinistra",
    "Comfort_Signal_Right": "Freccia comfort destra", "Left_Turn_Exterior_Bulb_1": "Freccia sinistra (anteriore?)",
    "Right_Turn_Exterior_Bulb_1": "Freccia destra (anteriore?)", "Left_Turn_Exterior_Bulb_2": "Freccia sinistra (posteriore?)",
    "Right_Turn_Exterior_Bulb_2": "Freccia destra (posteriore?)",
    "KBI_ABS_Lampe": "Spia ABS", "KBI_ESP_Lampe": "Spia ESP", "KBI_Airbag_Lampe": "Spia airbag",
    "KBI_Handbremse": "Freno di stazionamento", "KBI_Tankwarnung": "Spia riserva",
    "KBI_Oeldruckwarnung": "Avviso pressione olio", "KBI_angez_Geschw": "Velocità indicata sul quadro",
    "KBI_Kilometerstand": "Chilometraggio", "KBI_Tankfuellstand_Prozent": "Livello carburante",
    "KBI_Tankinhalt_hochaufl": "Carburante nel serbatoio", "KBI_Max_Tankinhalt": "Capacità serbatoio",
    "ZV_FT_offen": "Porta conducente aperta", "ZV_BT_offen": "Porta passeggero aperta",
    "ZV_HFS_offen": "Porta posteriore sinistra aperta", "ZV_HBFS_offen": "Porta posteriore destra aperta",
    "ZV_HD_offen": "Portellone aperto", "BH_Blinker_li": "Leva freccia sinistra", "BH_Blinker_re": "Leva freccia destra",
    "BH_Fernlicht": "Leva abbaglianti", "BCM1_Rueckfahrlicht_Schalter": "Interruttore retromarcia",
    "Wischer_vorne_aktiv": "Tergicristallo anteriore attivo", "BCM1_Aussen_Temp_ungef": "Temperatura esterna (non filtrata)",
    "ZAS_Kl_S": "Chiave presente (morsetto S)", "ZAS_Kl_15": "Quadro acceso (morsetto 15)",
    "ZAS_Kl_X": "Utenze accese (morsetto X)", "ZAS_Kl_50": "Avviamento (morsetto 50)",
    "ESP_Rueckwaertsfahrt_erkannt": "Retromarcia rilevata", "CHECKSUM": "Checksum", "COUNTER": "Contatore messaggio",
}

FRAMES_EN = {
    "ESP_21": "Vehicle speed and ESP interventions", "ESP_19": "Wheel speeds", "LWI_01": "Steering angle",
    "Motor_12": "Engine RPM", "Motor_14": "Engine status, brake, start-stop", "Motor_20": "Accelerator pedal",
    "Motor_07": "Engine temperatures", "Blinkmodi_02": "Indicators and hazard lights",
    "Kombi_01": "Instrument cluster: warning lamps and displayed speed", "Kombi_02": "Instrument cluster: mileage",
    "Kombi_03": "Instrument cluster: fuel", "Gateway_72": "Doors, steering column stalks, outside temperature",
    "Klemmen_Status_01": "Ignition status (terminals)", "ESP_05": "ESP: brake and reverse",
}
SIGNALS_EN = {
    "ESP_v_Signal": "Vehicle speed", "ESP_QBit_v_Signal": "Vehicle speed invalid",
    "ESP_HL_Radgeschw_02": "Rear left wheel speed", "ESP_HR_Radgeschw_02": "Rear right wheel speed",
    "ESP_VL_Radgeschw_02": "Front left wheel speed", "ESP_VR_Radgeschw_02": "Front right wheel speed",
    "LWI_Lenkradwinkel": "Steering angle", "LWI_VZ_Lenkradwinkel": "Steering angle sign (1 = negative)",
    "LWI_Lenkradw_Geschw": "Steering rotation speed", "LWI_VZ_Lenkradw_Geschw": "Steering speed sign",
    "MO_Drehzahl_01": "Engine RPM", "MO_Fahrer_bremst": "Brake pedal pressed (driver braking)",
    "MO_BLS": "Brake light switch (brake pedal)", "MO_Motor_laeuft": "Engine running", "MO_Kickdown": "Kickdown",
    "MO_Kuppl_schalter": "Clutch pedal pressed", "MO_Gangposition": "Gear", "MO_StartStopp_Status": "Start-stop status",
    "MO_Fahrpedalrohwert_01": "Accelerator pedal", "MO_Oel_Temp": "Oil temperature",
    "MO_Kuehlmittel_Temp": "Coolant temperature", "MO_Ansaugluft_Temp": "Intake air temperature",
    "Hazard_Switch": "Hazard lights on", "Comfort_Signal_Left": "Comfort indicator left",
    "Comfort_Signal_Right": "Comfort indicator right", "Left_Turn_Exterior_Bulb_1": "Left indicator (front?)",
    "Right_Turn_Exterior_Bulb_1": "Right indicator (front?)", "Left_Turn_Exterior_Bulb_2": "Left indicator (rear?)",
    "Right_Turn_Exterior_Bulb_2": "Right indicator (rear?)",
    "KBI_ABS_Lampe": "ABS warning lamp", "KBI_ESP_Lampe": "ESP warning lamp", "KBI_Airbag_Lampe": "Airbag warning lamp",
    "KBI_Handbremse": "Parking brake", "KBI_Tankwarnung": "Low fuel warning",
    "KBI_Oeldruckwarnung": "Oil pressure warning", "KBI_angez_Geschw": "Speed shown on the cluster",
    "KBI_Kilometerstand": "Mileage", "KBI_Tankfuellstand_Prozent": "Fuel level",
    "KBI_Tankinhalt_hochaufl": "Fuel in the tank", "KBI_Max_Tankinhalt": "Tank capacity",
    "ZV_FT_offen": "Driver door open", "ZV_BT_offen": "Passenger door open",
    "ZV_HFS_offen": "Rear left door open", "ZV_HBFS_offen": "Rear right door open",
    "ZV_HD_offen": "Tailgate open", "BH_Blinker_li": "Left indicator stalk", "BH_Blinker_re": "Right indicator stalk",
    "BH_Fernlicht": "High beam stalk", "BCM1_Rueckfahrlicht_Schalter": "Reverse light switch",
    "Wischer_vorne_aktiv": "Front wiper active", "BCM1_Aussen_Temp_ungef": "Outside temperature (unfiltered)",
    "ZAS_Kl_S": "Key present (terminal S)", "ZAS_Kl_15": "Ignition on (terminal 15)",
    "ZAS_Kl_X": "Accessories on (terminal X)", "ZAS_Kl_50": "Cranking (terminal 50)",
    "ESP_Rueckwaertsfahrt_erkannt": "Reverse detected", "CHECKSUM": "Checksum", "COUNTER": "Message counter",
}


def convert(msg, bus: str, source: str) -> dict:
    doc: dict = {
        "id": msg.arbitration_id,
        "name": msg.name,
        "extended": msg.extended,
        "length": msg.length,
        "sender": msg.sender if msg.sender != "XXX" else None,
        "bus": bus,
        "source": source,
        "verified": False,
    }
    if msg.name in FRAMES_IT:
        doc["label"] = {"it": FRAMES_IT[msg.name], "en": FRAMES_EN.get(msg.name, "")}
    if msg.comment:
        doc["comment"] = {"en": msg.comment}
    if msg.cycle_ms:
        doc["cycle_ms"] = msg.cycle_ms
    doc = {k: v for k, v in doc.items() if v is not None}
    signals = {}
    for s in msg.signals:
        sig: dict = {
            "start": s.start, "length": s.length,
            "byte_order": "little_endian" if s.little_endian else "big_endian",
            "type": "sint" if s.signed else ("bool" if s.length == 1 else "uint"),
        }
        if s.factor != 1:
            sig["factor"] = s.factor
        if s.offset != 0:
            sig["offset"] = s.offset
        if s.minimum is not None and s.maximum is not None and (s.minimum, s.maximum) != (0, 0) and s.length > 1:
            sig["min"], sig["max"] = s.minimum, s.maximum
        if s.unit:
            sig["units"] = UNITS.get(s.unit, s.unit)
        if s.name in SIGNALS_IT:
            sig["label"] = {"it": SIGNALS_IT[s.name], "en": SIGNALS_EN.get(s.name, "")}
        if s.comment:
            lang = "de" if any(w in s.comment for w in ("ä", "ö", "ü", " der ", " die ", " des ", " ist ")) else "en"
            sig["comment"] = {lang: s.comment}
        if s.values:
            sig["values"] = dict(sorted(s.values.items()))
        if s.multiplexer:
            sig["mux"] = s.multiplexer
        signals[s.name] = sig
    doc["signals"] = signals
    return doc


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("dbc")
    p.add_argument("--bus", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--db", default=str(Path(__file__).resolve().parent.parent / "db" / "mqb_evo"))
    a = p.parse_args()
    messages = parse_dbc(Path(a.dbc).read_text(encoding="utf-8", errors="replace"))
    out = Path(a.db) / "buses" / a.bus
    out.mkdir(parents=True, exist_ok=True)
    written = skipped = 0
    for msg in messages:
        fid = msg.arbitration_id
        path = out / (f"{fid:08X}.yml" if msg.extended else f"{fid:03X}.yml")
        if path.exists():
            old = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            if old.get("verified") or old.get("source") != a.source:
                skipped += 1
                continue
        path.write_text(dump_yaml(convert(msg, a.bus, a.source)), encoding="utf-8")
        written += 1
    print(f"{written} frame scritti, {skipped} lasciati invariati (verificati o modificati a mano) in {out}")


if __name__ == "__main__":
    main()
