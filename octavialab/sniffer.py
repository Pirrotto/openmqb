"""Sniffer: statistiche per ID, byte che cambiano, registrazione e confronto."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import can


@dataclass
class FrameStats:
    arbitration_id: int
    is_extended: bool
    data: bytes = b""
    count: int = 0
    first_seen: float = 0.0
    last_seen: float = 0.0
    period_ms: float | None = None
    # bit cambiati almeno una volta dall'inizio (o dall'ultimo reset)
    changed_bits: bytearray = field(default_factory=bytearray)
    # quando ogni byte è cambiato l'ultima volta (per evidenziarlo nella UI)
    byte_changed_at: list[float] = field(default_factory=list)

    def update(self, msg: can.Message) -> None:
        data = bytes(msg.data)
        now = msg.timestamp or time.time()
        if self.count:
            dt = (now - self.last_seen) * 1000
            self.period_ms = dt if self.period_ms is None else self.period_ms * 0.9 + dt * 0.1
        else:
            self.first_seen = now
        n = max(len(data), len(self.data))
        if len(self.changed_bits) < n:
            self.changed_bits.extend(b"\x00" * (n - len(self.changed_bits)))
            self.byte_changed_at.extend([0.0] * (n - len(self.byte_changed_at)))
        if self.count:
            for i in range(n):
                old = self.data[i] if i < len(self.data) else 0
                new = data[i] if i < len(data) else 0
                if old != new:
                    self.changed_bits[i] |= old ^ new
                    self.byte_changed_at[i] = now
        self.data = data
        self.count += 1
        self.last_seen = now

    def as_dict(self, now: float) -> dict:
        return {
            "id": self.arbitration_id,
            "id_hex": f"{self.arbitration_id:08X}" if self.is_extended else f"{self.arbitration_id:03X}",
            "extended": self.is_extended,
            "dlc": len(self.data),
            "data": self.data.hex(" ").upper(),
            "count": self.count,
            "period_ms": round(self.period_ms, 1) if self.period_ms else None,
            "age_s": round(now - self.last_seen, 2),
            "changed_mask": self.changed_bits.hex(" ").upper(),
            "recent": [now - t < 1.0 if t else False for t in self.byte_changed_at],
        }


class Sniffer(can.Listener):
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.frames: dict[tuple[int, bool], FrameStats] = {}
        self.total = 0
        self.started = time.time()
        self._recording: list[can.Message] | None = None
        self._record_name = ""

    # --- can.Listener ---
    def on_message_received(self, msg: can.Message) -> None:
        if msg.is_error_frame or msg.is_remote_frame:
            return
        key = (msg.arbitration_id, msg.is_extended_id)
        with self._lock:
            stats = self.frames.get(key)
            if stats is None:
                stats = self.frames[key] = FrameStats(msg.arbitration_id, msg.is_extended_id)
            stats.update(msg)
            self.total += 1
            if self._recording is not None:
                self._recording.append(msg)

    # --- API ---
    def snapshot(self) -> dict:
        now = time.time()
        with self._lock:
            frames = sorted(self.frames.values(), key=lambda s: (s.is_extended, s.arbitration_id))
            return {
                "total": self.total,
                "ids": len(frames),
                "uptime_s": round(now - self.started, 1),
                "recording": self._record_name if self._recording is not None else None,
                "recorded": len(self._recording) if self._recording is not None else 0,
                "frames": [f.as_dict(now) for f in frames],
            }

    def reset_changes(self) -> None:
        """Azzera la maschera dei bit cambiati: utile prima di un'azione da studiare."""
        with self._lock:
            for s in self.frames.values():
                s.changed_bits = bytearray(len(s.changed_bits))

    def clear(self) -> None:
        with self._lock:
            self.frames.clear()
            self.total = 0
            self.started = time.time()

    def start_recording(self, name: str) -> None:
        with self._lock:
            self._recording = []
            self._record_name = name

    def stop_recording(self, directory: Path) -> Path | None:
        with self._lock:
            messages, name = self._recording, self._record_name
            self._recording = None
        if messages is None:
            return None
        directory.mkdir(parents=True, exist_ok=True)
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name) or "cattura"
        path = directory / f"{time.strftime('%Y%m%d-%H%M%S')}_{safe}.log"
        with can.Logger(str(path)) as writer:  # .log = formato candump, leggibile da SavvyCAN
            for m in messages:
                writer.on_message_received(m)
        return path


def compare_captures(baseline: list[can.Message], action: list[can.Message]) -> list[dict]:
    """Confronta due catture: quali bit si muovono durante l'azione ma non a riposo.

    Esempio: 'baseline' = auto ferma, 'action' = premo il pedale del freno.
    """

    def masks(messages: list[can.Message]) -> tuple[dict, dict]:
        changed: dict[tuple[int, bool], bytearray] = {}
        values: dict[tuple[int, bool], set[bytes]] = {}
        last: dict[tuple[int, bool], bytes] = {}
        for m in messages:
            key = (m.arbitration_id, m.is_extended_id)
            data = bytes(m.data)
            values.setdefault(key, set()).add(data)
            mask = changed.setdefault(key, bytearray(len(data)))
            if len(mask) < len(data):
                mask.extend(b"\x00" * (len(data) - len(mask)))
            prev = last.get(key)
            if prev is not None:
                for i in range(min(len(prev), len(data))):
                    mask[i] |= prev[i] ^ data[i]
            last[key] = data
        return changed, values

    base_changed, base_values = masks(baseline)
    act_changed, act_values = masks(action)
    out = []
    for key, mask in act_changed.items():
        noise = base_changed.get(key, bytearray())
        only = bytearray(
            b & ~(noise[i] if i < len(noise) else 0) & 0xFF for i, b in enumerate(mask)
        )
        new_values = len(act_values[key] - base_values.get(key, set()))
        if any(only) or key not in base_changed:
            arb, ext = key
            bits = [
                f"{i + 1}.{bit}" for i, b in enumerate(only) for bit in range(7, -1, -1) if b >> bit & 1
            ]
            out.append({
                "id_hex": f"{arb:08X}" if ext else f"{arb:03X}",
                "new_id": key not in base_changed,
                "bits": bits,  # notazione byte.bit come in PSA-RE / DBMUXEv
                "mask": only.hex(" ").upper(),
                "new_values": new_values,
            })
    out.sort(key=lambda r: (not r["new_id"], -len(r["bits"])))
    return out


def read_capture(path: str | Path) -> list[can.Message]:
    return list(can.LogReader(str(path)))
