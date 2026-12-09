# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Sniffer: statistiche per ID, byte che cambiano, registrazione e confronto."""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import can

from .database import text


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
        # storico recente per i grafici: (timestamp, dati) per ogni ID
        self.history: dict[tuple[int, bool], deque] = {}
        self.history_len = 3000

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
            hist = self.history.get(key)
            if hist is None:
                hist = self.history[key] = deque(maxlen=self.history_len)
            hist.append((msg.timestamp or time.time(), bytes(msg.data)))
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

    def series(self, arbitration_id: int, extended: bool, seconds: float = 30) -> list[tuple[float, bytes]]:
        now = time.time()
        with self._lock:
            hist = list(self.history.get((arbitration_id, extended), ()))
        return [(t - now, d) for t, d in hist if now - t <= seconds]

    def clear(self) -> None:
        with self._lock:
            self.history.clear()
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


Key = tuple[int, bool]


def _change_masks(messages: list[can.Message]) -> tuple[dict[Key, bytearray], dict[Key, list[bytes]]]:
    changed: dict[Key, bytearray] = {}
    payloads: dict[Key, list[bytes]] = {}
    last: dict[Key, bytes] = {}
    for m in messages:
        key = (m.arbitration_id, m.is_extended_id)
        data = bytes(m.data)
        payloads.setdefault(key, []).append(data)
        mask = changed.setdefault(key, bytearray(len(data)))
        if len(mask) < len(data):
            mask.extend(b"\x00" * (len(data) - len(mask)))
        prev = last.get(key)
        if prev is not None:
            for i in range(min(len(prev), len(data))):
                mask[i] |= prev[i] ^ data[i]
        last[key] = data
    return changed, payloads


def compare_captures(baselines, actions, db=None, bus: str | None = None) -> list[dict]:
    """Trova i bit che si muovono in TUTTE le catture 'azione' e in NESSUNA cattura 'a riposo'.

    baselines / actions: liste di catture (ognuna una lista di can.Message). Per comodità
    si può passare anche una sola cattura invece di una lista.
    Esempio: riposo = auto ferma; azione = premo il freno più volte.
    """
    if baselines and isinstance(baselines[0], can.Message):
        baselines = [baselines]
    if actions and isinstance(actions[0], can.Message):
        actions = [actions]

    noise: dict[Key, bytearray] = {}
    seen_at_rest: set[Key] = set()
    rest_values: dict[Key, set[bytes]] = {}
    for cap in baselines:
        changed, payloads = _change_masks(cap)
        for key, mask in changed.items():
            acc = noise.setdefault(key, bytearray(len(mask)))
            if len(acc) < len(mask):
                acc.extend(b"\x00" * (len(mask) - len(acc)))
            for i, b in enumerate(mask):
                acc[i] |= b
            seen_at_rest.add(key)
            rest_values.setdefault(key, set()).update(payloads[key])

    result: dict[Key, bytearray] | None = None
    action_payloads: dict[Key, list[bytes]] = {}
    per_capture: list[dict[Key, list[bytes]]] = []
    for cap in actions:
        changed, payloads = _change_masks(cap)
        per_capture.append(payloads)
        current: dict[Key, bytearray] = {}
        for key, mask in changed.items():
            nz = noise.get(key, bytearray())
            current[key] = bytearray(b & ~(nz[i] if i < len(nz) else 0) & 0xFF for i, b in enumerate(mask))
            action_payloads.setdefault(key, []).extend(payloads[key])
        if result is None:
            result = current
        else:  # deve ripetersi in ogni cattura azione
            result = {
                k: bytearray(a & (current[k][i] if i < len(current[k]) else 0) for i, a in enumerate(v))
                for k, v in result.items() if k in current
            }
    out = []
    for key, mask in (result or {}).items():
        new_id = key not in seen_at_rest
        if not any(mask) and not new_id:
            continue
        arb, ext = key
        bits = [(i, bit) for i, b in enumerate(mask) for bit in range(7, -1, -1) if b >> bit & 1]
        masked = lambda d: bytes(d[i] & mask[i] for i in range(min(len(d), len(mask))))  # noqa: E731
        distinct = {masked(d) for d in action_payloads[key]}
        # quante volte cambiano i bit candidati in ogni cattura: un'azione ripetuta 3 volte = almeno 6 cambi
        toggles = []
        for payloads in per_capture:
            seq = [masked(d) for d in payloads.get(key, [])]
            toggles.append(sum(1 for a, b in zip(seq, seq[1:]) if a != b))
        min_toggles = min(toggles) if toggles else 0
        known = []
        if db is not None and bus:
            frame = db.frame(bus, arb, ext)
            if frame:
                le_bits = {i * 8 + bit for i, bit in bits}
                for s in frame.signals:
                    if s.little_endian and le_bits & set(range(s.start, s.start + s.length)):
                        label = text(s.label)
                        known.append(s.name + (f" ({label})" if label else ""))
        le = sorted(i * 8 + bit for i, bit in bits)
        out.append({
            "id": arb,
            "extended": ext,
            "id_hex": f"{arb:08X}" if ext else f"{arb:03X}",
            "length": max((len(d) for d in action_payloads[key]), default=0),
            "new_id": new_id,
            "bits": [f"{i + 1}.{bit}" for i, bit in bits],  # notazione byte.bit, byte da 1
            "mask": mask.hex(" ").upper(),
            "distinct_values": len(distinct),
            "toggles": min_toggles,
            "new_values": len(set(action_payloads[key]) - rest_values.get(key, set())),
            "known": known,
            # proposta di segnale (Intel / little endian, come sulle VW)
            "suggest": {"start": le[0], "length": le[-1] - le[0] + 1} if le else None,
        })
    # In alto: segnali "acceso/spento" (pochi valori) che cambiano molte volte in OGNI cattura
    # (l'azione ripetuta). I segnali lenti (velocità, temperature) cambiano di rado e scendono in basso.
    out.sort(key=lambda r: (r["new_id"], r["distinct_values"] > 4, r["toggles"] < 2, -r["toggles"], len(r["bits"])))
    return out


def read_capture(path: str | Path) -> list[can.Message]:
    return list(can.LogReader(str(path)))
