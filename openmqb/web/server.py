# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""API web e interfaccia unica (http://127.0.0.1:8000)."""
from __future__ import annotations

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from udsoncan.exceptions import NegativeResponseException, TimeoutException

from ..app import App
from ..config import db_root, save_platform, save_setting
from ..database import Signal, list_platforms, text
from ..dbc import write_dbc
from ..diag import WriteDisabled, WriteError
from ..i18n import LanguageMiddleware, lang, tr
from ..sniffer import compare_captures, read_capture

STATIC = Path(__file__).parent / "static"
CONFIRM_WORDS = {"SCRIVI", "WRITE"}  # italiano / inglese
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")


class PlatformBody(BaseModel):
    platform: str
    save: bool = True  # ricordala in config.yaml


class LanguageBody(BaseModel):
    language: str
    save: bool = True


class RecordStart(BaseModel):
    name: str = "cattura"


class Compare(BaseModel):
    baselines: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    baseline: str | None = None  # compatibilità: una sola cattura
    action: str | None = None


class Confirm(BaseModel):
    confirm: bool = False


class WriteBody(BaseModel):
    value: str              # esadecimale, spazi ammessi
    confirm: str = ""       # deve essere "SCRIVI" (o "WRITE")
    note: str = ""
    risk_ack: bool = False  # conferma in più per le codifiche ad alto rischio


class RestoreBody(BaseModel):
    file: str
    confirm: str = ""


class SignalBody(BaseModel):
    id: int
    extended: bool = False
    frame_length: int = 8
    frame_name: str | None = None
    name: str
    start: int
    length: int
    byte_order: str = "little_endian"
    type: str = "uint"
    factor: float = 1
    offset: float = 0
    units: str = ""
    label_it: str = ""
    comment_it: str = ""


def create_app(core: App) -> FastAPI:
    api = FastAPI(title="OpenMQB", docs_url=None, redoc_url=None)
    api.add_middleware(LanguageMiddleware, default=lang(core.cfg.get("language")))

    def need_diag():
        if core.diag is None:
            raise HTTPException(409, tr("listen_only"))
        return core.diag

    def ecu_or_404(address: str):
        try:
            return core.db.ecu(address)
        except KeyError as e:
            raise HTTPException(404, e.args[0]) from e

    def run_diag(fn, *args):
        try:
            return fn(*args)
        except WriteDisabled as e:
            raise HTTPException(403, e.render()) from e
        except WriteError as e:
            raise HTTPException(409, e.render()) from e
        except TimeoutException as e:
            raise HTTPException(504, tr("no_response")) from e
        except NegativeResponseException as e:
            raise HTTPException(502, tr("negative", nrc=e)) from e

    def capture_path(name: str) -> Path:
        path = (core.captures_dir / name).resolve()
        if path.parent != core.captures_dir.resolve() or not path.exists():
            raise HTTPException(404, tr("capture_missing", name=name))
        return path

    def parse_hex(value: str) -> bytes:
        try:
            return bytes.fromhex(value.replace(" ", "").replace(":", ""))
        except ValueError as e:
            raise HTTPException(400, tr("bad_hex")) from e

    def check_confirm(word: str):
        if word.strip().upper() not in CONFIRM_WORDS:
            raise HTTPException(400, tr("confirm_needed", word="WRITE" if lang() == "en" else "SCRIVI"))

    @api.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    @api.get("/api/status")
    def status():
        import openmqb

        return {
            "version": openmqb.__version__,
            "mode": "listen" if core.listen_only else "diag",
            "simulator": core.simulate,
            "sim_controls": list(core.sim.state) if core.sim else [],
            "interface": core.bus.channel_info,
            "architecture": core.db.architecture,
            "platform": core.platform,
            "platform_label": text(core.db.label) or core.db.architecture,
            "ecus": len(core.db.ecus),
            "bus": core.bus_name,
            "bus_label": text(core.db.buses.get(core.bus_name, {}).get("label")),
            "frames_in_db": len(core.db.frames.get(core.bus_name, {})),
            "write_enabled": bool(core.writer and core.writer.enabled),
            "language": lang(core.cfg.get("language")),
        }

    # --- dati live ---
    @api.get("/api/frames")
    def frames():
        snap = core.sniffer.snapshot()
        for f in snap["frames"]:
            known = core.db.frame(core.bus_name, f["id"], f["extended"])
            f["name"] = known.name if known else None
            f["label"] = text(known.label) if known else ""
        return snap

    @api.get("/api/frames/{id_hex}/decode")
    def decode(id_hex: str, ext: bool = False):
        fid = int(id_hex, 16)
        frame = core.db.frame(core.bus_name, fid, ext)
        stats = core.sniffer.frames.get((fid, ext))
        if stats is None:
            raise HTTPException(404, tr("frame_missing"))
        data = stats.data
        return {
            "id_hex": id_hex.upper(), "name": frame.name if frame else None, "label": text(frame.label) if frame else "",
            "source": frame.source if frame else "", "verified": frame.verified if frame else False,
            "data": data.hex(" ").upper(), "signals": frame.decode(data) if frame else [],
        }

    @api.get("/api/series")
    def series(id_hex: str, ext: bool = False, signal: str | None = None, start: int | None = None,
               length: int | None = None, seconds: float = 30):
        fid = int(id_hex, 16)
        points = core.sniffer.series(fid, ext, seconds)
        if signal:
            frame = core.db.frame(core.bus_name, fid, ext)
            sig = next((s for s in frame.signals if s.name == signal), None) if frame else None
            if sig is None:
                raise HTTPException(404, tr("signal_missing", name=signal))
        elif start is not None and length:
            sig = Signal(name="raw", start=start, length=length)
        else:
            raise HTTPException(400, tr("series_args"))
        out = []
        for t, data in points[-1500:]:
            raw = sig.decode_raw(data)
            if raw is not None:
                out.append([round(t, 3), sig.physical(raw)])
        return {"name": sig.name, "label": text(sig.label), "units": sig.units, "points": out}

    @api.post("/api/frames/reset-changes")
    def reset_changes():
        core.sniffer.reset_changes()
        return {"ok": True}

    @api.post("/api/frames/clear")
    def clear_frames():
        core.sniffer.clear()
        return {"ok": True}

    # --- database ---
    @api.get("/api/signals/search")
    def search(q: str):
        if len(q.strip()) < 2:
            return []
        return core.db.search(q.strip(), bus=core.bus_name)

    @api.post("/api/signals")
    def save_signal(body: SignalBody):
        if not NAME_RE.match(body.name):
            raise HTTPException(400, tr("bad_name"))
        if body.frame_name and not NAME_RE.match(body.frame_name):
            raise HTTPException(400, tr("bad_frame_name"))
        if not (1 <= body.length <= 64) or body.start < 0 or body.start + body.length > body.frame_length * 8:
            raise HTTPException(400, tr("bad_position"))
        sig = Signal(
            name=body.name, start=body.start, length=body.length, byte_order=body.byte_order,
            type="bool" if body.length == 1 else body.type, factor=body.factor, offset=body.offset,
            units=body.units, label={lang(): body.label_it} if body.label_it else None,  # nella lingua dell'interfaccia
            comment={lang(): body.comment_it} if body.comment_it else None,
        )
        frame = core.db.save_signal(core.bus_name, body.id, body.extended, body.frame_length, sig, body.frame_name)
        return {"ok": True, "frame": frame.name, "file": str(frame.path.relative_to(core.db.path))}

    @api.get("/api/export/dbc")
    def export_dbc():
        frames = sorted(core.db.frames.get(core.bus_name, {}).values(), key=lambda f: (f.extended, f.id))
        core.exports_dir.mkdir(parents=True, exist_ok=True)
        path = core.exports_dir / f"openmqb_{core.bus_name}.dbc"
        path.write_text(write_dbc([f.as_dbc_dict() for f in frames], core.bus_name), encoding="utf-8")
        return FileResponse(path, filename=path.name, media_type="text/plain")

    # --- registrazione e confronto ---
    @api.post("/api/record/start")
    def record_start(body: RecordStart):
        core.sniffer.start_recording(body.name)
        return {"ok": True}

    @api.post("/api/record/stop")
    def record_stop():
        path = core.sniffer.stop_recording(core.captures_dir)
        if path is None:
            raise HTTPException(409, tr("not_recording"))
        return {"file": path.name}

    @api.get("/api/captures")
    def captures():
        return [{"file": p.name, "size": p.stat().st_size} for p in core.capture_files()]

    @api.post("/api/compare")
    def compare(body: Compare):
        bases = body.baselines + ([body.baseline] if body.baseline else [])
        acts = body.actions + ([body.action] if body.action else [])
        if not bases or not acts:
            raise HTTPException(400, tr("compare_args"))
        if set(bases) & set(acts):
            raise HTTPException(400, tr("compare_same"))
        base = [read_capture(capture_path(b)) for b in bases]
        action = [read_capture(capture_path(a)) for a in acts]
        return {"baselines": len(base), "actions": len(action),
                "candidates": compare_captures(base, action, db=core.db, bus=core.bus_name)}

    # --- diagnosi ---
    @api.get("/api/ecus")
    def ecus():
        return [{"address": e.address, "name": e.label(), "request": f"{e.request:03X}",
                 "response": f"{e.response:03X}", "verified": e.verified} for e in core.db.ecus]

    @api.get("/api/ecus/scan")
    def scan():
        return need_diag().scan()

    @api.get("/api/ecus/{address}/info")
    def info(address: str):
        return run_diag(need_diag().read_dids, ecu_or_404(address))

    @api.get("/api/ecus/{address}/dtcs")
    def dtcs(address: str):
        return run_diag(need_diag().read_dtcs, ecu_or_404(address))

    @api.post("/api/ecus/{address}/dtcs/clear")
    def clear_dtcs(address: str, body: Confirm):
        if not body.confirm:
            raise HTTPException(400, tr("clear_confirm"))
        run_diag(need_diag().clear_dtcs, ecu_or_404(address))
        return {"ok": True}

    @api.get("/api/ecus/{address}/did/{did}")
    def read_did(address: str, did: str):
        num = int(did, 16)
        raw = run_diag(need_diag().read_did, ecu_or_404(address), num)
        meta = core.db.did(num)
        return {"did": f"{num:04X}", "raw": raw.hex(" ").upper(), "length": len(raw),
                "value": meta.decode(raw) if meta else raw.hex(" ").upper(),
                "label": meta.text_label() if meta else ""}

    @api.get("/api/ecus/{address}/codings")
    def codings(address: str, did: str = "0600", coding: str = "", part: str = ""):
        num = int(did, 16)
        current = parse_hex(coding) if coding else None
        return [e.as_dict(current, part or None) for e in core.codings.for_ecu(address, num)]

    @api.post("/api/ecus/{address}/did/{did}/write")
    def write_did(address: str, did: str, body: WriteBody):
        check_confirm(body.confirm)
        diag = need_diag()
        ecu = ecu_or_404(address)
        num, value = int(did, 16), parse_hex(body.value)
        if core.codings.for_ecu(ecu.address, num) and not body.risk_ack:
            old = run_diag(diag.read_did, ecu, num)
            risky = core.codings.high_risk_changes(ecu.address, old, value, num)
            if risky:
                raise HTTPException(428, tr("risk_ack", names=", ".join(text(e.name) or e.id for e in risky)))
        return run_diag(core.writer.write, ecu, num, value, body.note)

    @api.post("/api/ecus/{address}/backup")
    def make_backup(address: str, did: str = "0600"):
        need_diag()
        return run_diag(core.writer.snapshot, ecu_or_404(address), int(did, 16), tr("manual_backup_note"))

    @api.get("/api/ecus/{address}/backup-status")
    def backup_status(address: str, did: str = "0600"):
        need_diag()
        return run_diag(core.writer.backup_status, ecu_or_404(address), int(did, 16))

    @api.get("/api/backups")
    def backups(address: str | None = None):
        return core.writer.list_backups(address) if core.writer else []

    @api.post("/api/ecus/{address}/restore")
    def restore(address: str, body: RestoreBody):
        check_confirm(body.confirm)
        need_diag()
        return run_diag(core.writer.restore, ecu_or_404(address), body.file)

    # --- simulatore ---
    # --- lingua ---
    @api.post("/api/language")
    def set_language(body: LanguageBody):
        value = lang(body.language)
        core.cfg["language"] = value
        saved = save_setting("language", value) if body.save else False
        return {"language": value, "saved": saved}

    # --- piattaforma ---
    @api.get("/api/platforms")
    def platforms():
        return {"current": core.platform, "platforms": list_platforms(db_root())}

    @api.post("/api/platform")
    def set_platform(body: PlatformBody):
        if body.platform not in {p["id"] for p in list_platforms(db_root())}:
            raise HTTPException(404, tr("platform_missing", name=body.platform))
        try:
            db = core.set_platform(body.platform)
        except ValueError as e:
            raise HTTPException(409, str(e)) from e
        saved = save_platform(body.platform) if body.save else False
        return {"platform": core.platform, "architecture": db.architecture, "saved": saved}

    @api.post("/api/sim")
    def sim(body: dict):
        if core.sim is None:
            raise HTTPException(409, tr("sim_off"))
        for k, v in body.items():
            if k in core.sim.state:
                core.sim.state[k] = bool(v)
        return core.sim.state

    api.mount("/static", StaticFiles(directory=STATIC), name="static")
    return api
