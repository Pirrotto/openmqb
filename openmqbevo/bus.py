# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Apertura dell'adattatore CAN e protezione della modalità solo ascolto."""
from __future__ import annotations

import logging
from typing import Any

import can

log = logging.getLogger(__name__)


class ListenOnlyError(RuntimeError):
    """Tentativo di trasmettere mentre il tool è in modalità 'listen'."""


class ListenOnlyBus(can.BusABC):
    """Avvolge un bus e rifiuta qualsiasi trasmissione.

    È una seconda protezione oltre alla modalità hardware 'listen only'
    dell'adattatore: sui bus interni dell'auto non si deve mai trasmettere.
    """

    def __init__(self, inner: can.BusABC):
        self._inner = inner
        self.channel_info = f"solo ascolto: {inner.channel_info}"
        super().__init__(channel=None)

    def send(self, msg: can.Message, timeout: float | None = None) -> None:
        raise ListenOnlyError("modalità solo ascolto: trasmissione bloccata")

    def _recv_internal(self, timeout: float | None):
        return self._inner.recv(timeout), False

    def shutdown(self) -> None:
        super().shutdown()
        self._inner.shutdown()


def open_bus(iface: dict[str, Any], listen_only: bool) -> can.BusABC:
    kind = iface["type"]
    kwargs: dict[str, Any] = {"interface": kind, "channel": iface["channel"]}

    if kind == "pcan":
        if iface.get("fd"):
            kwargs["timing"] = can.BitTimingFd.from_sample_point(
                f_clock=80_000_000,
                nom_bitrate=iface["bitrate"],
                nom_sample_point=80.0,
                data_bitrate=iface["data_bitrate"],
                data_sample_point=80.0,
            )
        else:
            kwargs["bitrate"] = iface["bitrate"]
        if listen_only:
            kwargs["state"] = can.BusState.PASSIVE  # PCAN_LISTEN_ONLY
    elif kind == "slcan":
        if iface.get("fd"):
            raise ValueError("slcan non supporta CAN FD: usa un adattatore PCAN-USB FD")
        kwargs["bitrate"] = iface["bitrate"]
        kwargs["listen_only"] = listen_only
    elif kind == "virtual":
        kwargs["fd"] = bool(iface.get("fd"))
        kwargs["receive_own_messages"] = False
    else:
        raise ValueError(f"interfaccia non supportata: {kind}")

    bus = can.Bus(**kwargs)
    log.info("adattatore aperto: %s (%s)", bus.channel_info, "solo ascolto" if listen_only else "attivo")
    return ListenOnlyBus(bus) if listen_only else bus
