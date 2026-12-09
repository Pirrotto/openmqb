"""API web e interfaccia unica (http://127.0.0.1:8000)."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from udsoncan.exceptions import NegativeResponseException, TimeoutException

from ..app import App
from ..sniffer import compare_captures, read_capture

STATIC = Path(__file__).parent / "static"


class RecordStart(BaseModel):
    name: str = "cattura"


class Compare(BaseModel):
    baseline: str
    action: str


class Confirm(BaseModel):
    confirm: bool = False


class SimControl(BaseModel):
    brake: bool | None = None
    indicator: bool | None = None


def create_app(core: App) -> FastAPI:
    api = FastAPI(title="Octavia Lab")

    def need_diag():
        if core.diag is None:
            raise HTTPException(409, "modalità solo ascolto: la diagnosi è disattivata (vedi 'mode' in config.yaml)")
        return core.diag

    def ecu_or_404(address: str):
        try:
            return core.db.ecu(address)
        except KeyError as e:
            raise HTTPException(404, str(e)) from e

    def run_diag(fn, *args):
        try:
            return fn(*args)
        except TimeoutException as e:
            raise HTTPException(504, "la centralina non risponde") from e
        except NegativeResponseException as e:
            raise HTTPException(502, f"risposta negativa: {e.response.code_name}") from e

    def capture_path(name: str) -> Path:
        path = (core.captures_dir / name).resolve()
        if path.parent != core.captures_dir.resolve() or not path.exists():
            raise HTTPException(404, f"cattura non trovata: {name}")
        return path

    @api.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    @api.get("/api/status")
    def status():
        return {
            "mode": "listen" if core.listen_only else "diag",
            "simulator": core.simulate,
            "interface": core.bus.channel_info,
            "architecture": core.db.architecture,
            "ecus": len(core.db.ecus),
        }

    # --- dati live / sniffer ---
    @api.get("/api/frames")
    def frames():
        return core.sniffer.snapshot()

    @api.post("/api/frames/reset-changes")
    def reset_changes():
        core.sniffer.reset_changes()
        return {"ok": True}

    @api.post("/api/frames/clear")
    def clear_frames():
        core.sniffer.clear()
        return {"ok": True}

    # --- registrazione e confronto ---
    @api.post("/api/record/start")
    def record_start(body: RecordStart):
        core.sniffer.start_recording(body.name)
        return {"ok": True}

    @api.post("/api/record/stop")
    def record_stop():
        path = core.sniffer.stop_recording(core.captures_dir)
        if path is None:
            raise HTTPException(409, "nessuna registrazione in corso")
        return {"file": path.name}

    @api.get("/api/captures")
    def captures():
        return [{"file": p.name, "size": p.stat().st_size} for p in core.capture_files()]

    @api.post("/api/compare")
    def compare(body: Compare):
        base = read_capture(capture_path(body.baseline))
        action = read_capture(capture_path(body.action))
        return {"baseline_frames": len(base), "action_frames": len(action),
                "candidates": compare_captures(base, action)}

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
            raise HTTPException(400, "serve la conferma esplicita (confirm: true)")
        run_diag(need_diag().clear_dtcs, ecu_or_404(address))
        return {"ok": True}

    # --- simulatore ---
    @api.post("/api/sim")
    def sim(body: SimControl):
        if core.sim is None:
            raise HTTPException(409, "simulatore non attivo")
        if body.brake is not None:
            core.sim.brake = body.brake
        if body.indicator is not None:
            core.sim.indicator = body.indicator
        return {"brake": core.sim.brake, "indicator": core.sim.indicator}

    api.mount("/static", StaticFiles(directory=STATIC), name="static")
    return api
