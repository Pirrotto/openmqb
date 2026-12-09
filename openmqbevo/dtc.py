# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Formattazione dei codici guasto UDS (3 byte) e dello stato."""
from __future__ import annotations

STATUS_BITS = {
    0x01: "testFailed",
    0x02: "testFailedThisOperationCycle",
    0x04: "pending",
    0x08: "confirmed",
    0x10: "testNotCompletedSinceLastClear",
    0x20: "testFailedSinceLastClear",
    0x40: "testNotCompletedThisOperationCycle",
    0x80: "warningIndicatorRequested",
}

STATUS_IT = {
    "testFailed": "guasto presente ora",
    "pending": "in osservazione",
    "confirmed": "memorizzato",
    "warningIndicatorRequested": "spia accesa",
}


def sae_code(dtc_id: int) -> str:
    """0x123456 -> 'P1234-56' (primi 2 byte in formato SAE, terzo = tipo di guasto)."""
    hi = dtc_id >> 8
    letter = "PCBU"[hi >> 14 & 0x3]
    return f"{letter}{hi >> 12 & 0x3}{hi & 0xFFF:03X}-{dtc_id & 0xFF:02X}"


def describe_status(status: int) -> dict:
    flags = [name for bit, name in STATUS_BITS.items() if status & bit]
    return {
        "raw": f"{status:02X}",
        "flags": flags,
        "summary": ", ".join(STATUS_IT[f] for f in flags if f in STATUS_IT) or "—",
        "active": bool(status & 0x01),
    }
