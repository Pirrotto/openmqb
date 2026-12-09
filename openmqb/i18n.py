# SPDX-License-Identifier: GPL-3.0-only
# OpenMQB - Copyright (C) 2026 Pirrotto
"""Lingua dei messaggi del server (italiano / inglese).

La lingua arriva dall'interfaccia con l'intestazione HTTP X-Lang e vale per tutta la
richiesta (contextvar). I testi dell'interfaccia sono in web/static/i18n.js.
"""
from __future__ import annotations

from contextvars import ContextVar
from typing import Any

LANGUAGES = ("it", "en")
current: ContextVar[str] = ContextVar("openmqb_lang", default="it")


def lang(value: str | None = None) -> str:
    value = (value or current.get() or "it").lower()[:2]
    return value if value in LANGUAGES else "it"


MESSAGES: dict[str, dict[str, str]] = {
    # --- server ---
    "listen_only": {
        "it": "modalità solo ascolto: la diagnosi è disattivata (vedi 'mode' in config.yaml)",
        "en": "listen-only mode: diagnostics are disabled (see 'mode' in config.yaml)"},
    "ecu_missing": {"it": "centralina {address} non presente nel database", "en": "ECU {address} is not in the database"},
    "no_response": {"it": "la centralina non risponde", "en": "the ECU does not respond"},
    "no_answer": {"it": "nessuna risposta", "en": "no response"},
    "negative": {"it": "risposta negativa: {nrc}", "en": "negative response: {nrc}"},
    "capture_missing": {"it": "cattura non trovata: {name}", "en": "capture not found: {name}"},
    "bad_hex": {"it": "valore esadecimale non valido", "en": "invalid hexadecimal value"},
    "confirm_needed": {"it": "per scrivere serve la conferma: digita {word}", "en": "writing needs confirmation: type {word}"},
    "frame_missing": {"it": "frame non ricevuto", "en": "frame not received"},
    "signal_missing": {"it": "segnale {name} non trovato", "en": "signal {name} not found"},
    "series_args": {"it": "indica 'signal' oppure 'start' e 'length'", "en": "give 'signal' or 'start' and 'length'"},
    "bad_name": {"it": "nome non valido: lettere, numeri e _ (es. SEAT_HEATING_DRIVER)",
                 "en": "invalid name: letters, digits and _ (e.g. SEAT_HEATING_DRIVER)"},
    "bad_frame_name": {"it": "nome del frame non valido", "en": "invalid frame name"},
    "bad_position": {"it": "posizione o lunghezza fuori dal frame", "en": "position or length outside the frame"},
    "not_recording": {"it": "nessuna registrazione in corso", "en": "no recording in progress"},
    "compare_args": {"it": "scegli almeno una cattura a riposo e una con l'azione",
                     "en": "choose at least one capture at rest and one with the action"},
    "compare_same": {"it": "la stessa cattura non può essere sia 'a riposo' sia 'azione'",
                     "en": "the same capture cannot be both 'at rest' and 'action'"},
    "clear_confirm": {"it": "serve la conferma esplicita (confirm: true)", "en": "explicit confirmation needed (confirm: true)"},
    "platform_missing": {"it": "piattaforma {name} non trovata", "en": "platform {name} not found"},
    "sim_off": {"it": "simulatore non attivo", "en": "simulator not running"},
    # --- scritture ---
    "write_disabled": {
        "it": "scrittura disattivata: imposta 'allow_write: true' in config.yaml (sezione diagnostics)",
        "en": "writing disabled: set 'allow_write: true' in config.yaml (diagnostics section)"},
    "write_read_failed": {"it": "impossibile leggere il valore attuale, scrittura annullata: {nrc}",
                          "en": "cannot read the current value, write cancelled: {nrc}"},
    "write_length": {"it": "il nuovo valore ha {new} byte, quello attuale {old}: scrittura annullata",
                     "en": "the new value has {new} bytes, the current one {old}: write cancelled"},
    "write_refused": {"it": "la centralina ha rifiutato la scrittura: {nrc}. Nulla è cambiato.",
                      "en": "the ECU refused the write: {nrc}. Nothing has changed."},
    "write_timeout": {"it": "nessuna risposta durante la scrittura. Rileggi il valore; il backup è in {backup}",
                      "en": "no response during the write. Read the value again; the backup is in {backup}"},
    "write_verify": {"it": "verifica fallita: letto {read}. Backup: {backup}", "en": "verification failed: read {read}. Backup: {backup}"},
    "nothing": {"it": "niente", "en": "nothing"},
    "manual_backup_note": {"it": "backup manuale", "en": "manual backup"},
    "backup_missing": {"it": "backup non trovato: {name}", "en": "backup not found: {name}"},
    "backup_other_ecu": {"it": "questo backup è della centralina {other}, non della {ecu}",
                         "en": "this backup belongs to ECU {other}, not {ecu}"},
    "backup_part": {"it": "codice ricambio diverso ({current} invece di {saved}): ripristino annullato",
                    "en": "different part number ({current} instead of {saved}): restore cancelled"},
    "risk_ack": {"it": "questa modifica tocca codifiche ad alto rischio ({names}): serve la conferma in più",
                 "en": "this change touches high-risk codings ({names}): extra confirmation needed"},
    "nrc_code": {"it": "{text} (codice 0x{code:02X})", "en": "{text} (code 0x{code:02X})"},
}

# Rifiuti più comuni delle centraline (Negative Response Code)
NRC: dict[int, dict[str, str]] = {
    0x11: {"it": "servizio non supportato da questa centralina", "en": "service not supported by this ECU"},
    0x12: {"it": "funzione non supportata", "en": "sub-function not supported"},
    0x13: {"it": "lunghezza dei dati errata: il valore deve avere la stessa lunghezza dell'originale",
           "en": "wrong data length: the value must have the same length as the original"},
    0x22: {"it": "condizioni non corrette (es. motore acceso, velocità, tensione batteria): riprova a quadro acceso e motore spento",
           "en": "conditions not correct (e.g. engine running, speed, battery voltage): retry with ignition on and engine off"},
    0x31: {"it": "identificatore non supportato o valore fuori intervallo", "en": "identifier not supported or value out of range"},
    0x33: {"it": "accesso negato: centralina protetta (SFD o codice di accesso). Serve lo sblocco ufficiale; OpenMQB non lo aggira",
           "en": "access denied: protected ECU (SFD or access code). It needs the official unlock; OpenMQB does not bypass it"},
    0x72: {"it": "errore di programmazione della centralina durante la scrittura", "en": "ECU programming failure during the write"},
    0x7E: {"it": "funzione non supportata nella sessione attuale", "en": "sub-function not supported in the active session"},
    0x7F: {"it": "servizio non supportato nella sessione attuale", "en": "service not supported in the active session"},
}

DTC_STATUS: dict[str, dict[str, str]] = {
    "testFailed": {"it": "guasto presente ora", "en": "failing now"},
    "pending": {"it": "in osservazione", "en": "pending"},
    "confirmed": {"it": "memorizzato", "en": "stored"},
    "warningIndicatorRequested": {"it": "spia accesa", "en": "warning lamp on"},
}


def explain_nrc(code: int, name: str = "", language: str | None = None) -> str:
    lg = lang(language)
    text = NRC.get(code, {}).get(lg) or name or "?"
    return tr("nrc_code", lg, text=text, code=code)


def _render(value: Any, language: str) -> Any:
    from udsoncan.exceptions import NegativeResponseException

    if isinstance(value, NegativeResponseException):
        return explain_nrc(value.response.code, value.response.code_name, language)
    if isinstance(value, LocalizedError):
        return value.render(language)
    return value


def tr(key: str, language: str | None = None, **kw: Any) -> str:
    lg = lang(language)
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    return entry.get(lg, entry["it"]).format(**{k: _render(v, lg) for k, v in kw.items()})


class LocalizedError(RuntimeError):
    """Errore con messaggio tradotto: str() dà l'italiano, render() la lingua richiesta."""

    def __init__(self, key: str, **kw: Any):
        self.key, self.kw = key, kw
        super().__init__(tr(key, "it", **kw))

    def render(self, language: str | None = None) -> str:
        return tr(self.key, language, **self.kw)


class LanguageMiddleware:
    """ASGI: legge X-Lang (o ?lang=) e imposta la lingua per la richiesta."""

    def __init__(self, app, default: str = "it"):
        self.app = app
        self.default = default

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        value = None
        for k, v in scope.get("headers", []):
            if k == b"x-lang":
                value = v.decode("latin-1")
        if value is None and b"lang=" in scope.get("query_string", b""):
            from urllib.parse import parse_qs

            value = parse_qs(scope["query_string"].decode()).get("lang", [None])[0]
        token = current.set(lang(value or self.default))
        try:
            await self.app(scope, receive, send)
        finally:
            current.reset(token)
