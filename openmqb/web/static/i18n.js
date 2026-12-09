// SPDX-License-Identifier: GPL-3.0-only
// OpenMQB - Copyright (C) 2026 Pirrotto
// Lingua dell'interfaccia: italiano (testi originali nell'HTML) e inglese.
// Elementi con data-i18n (testo), data-i18n-html (HTML), data-i18n-placeholder, data-i18n-title.

const I18N = {
  en: {
    // --- pagina (index.html) ---
    connecting: "connecting…",
    platform_title: "Car platform: changes the database of ECUs and messages",
    tab_diag: "Diagnostics", tab_live: "Live data", tab_re: "Reverse engineering", tab_db: "Database",
    diag_disabled: "Listen-only mode: diagnostics are disabled. To use them connect to the OBD port and set <code>mode: diag</code> in <code>config.yaml</code>.",
    scan: "Scan ECUs", scan_hint: "Ignition on, engine off.",
    th_addr: "Addr.", th_ecu: "ECU", th_canid: "CAN ID", th_state: "Status",
    sub_ident: "Identification", sub_dtc: "Fault codes", sub_coding: "Coding", sub_did: "DID / adaptations", sub_backup: "Backup",
    reload: "Read again", dtc_clear: "Clear fault codes", th_code: "Code", th_raw: "Raw",
    write_off_coding: "Writing disabled. To enable it set <code>allow_write: true</code> in <code>config.yaml</code> (diagnostics section). Reading works anyway.",
    coding_hint: "Long coding (DID 0600). Each row is a byte: tick or untick the bits, or type the hexadecimal value. A backup is saved before writing; afterwards the value is read back and compared.",
    coding_read: "Read coding", coding_write: "Write coding", coding_reset: "Undo changes",
    write_off_did: "Writing disabled (<code>allow_write: false</code>): you can only read.",
    did_hint: "Read any identifier (DID) in hexadecimal, e.g. 0600 or F187. VW adaptation channels are DIDs: to write them you need the right number and the right value, from a reliable source.",
    read: "Read", new_value: "New value (hex)", write: "Write",
    backup_reminder: "Before changing anything, make a backup of the current state so you can go back.",
    backup_now: "Back up now", understood: "Got it",
    backup_hint: "Backups are saved automatically before every write, and you can make one yourself at any time, in the <code>backups/</code> folder. Restore checks that the ECU part number is the same. Backups contain the VIN: hide it before sharing a backup.",
    th_date: "Date", th_saved: "Saved value", th_part: "Part number", th_note: "Note",
    filter: "Filter (ID or name)", only_unknown: "unknown only", reset_changes: "Reset changed bits", clear_frames: "Clear",
    live_hint: "Click a message to see the decoded signals. Bytes changed in the last second are yellow.",
    th_name: "Name", th_data: "Data", th_period: "Period", th_count: "Count", th_changed: "Changed bits",
    th_signal: "Signal", th_value: "Value",
    re_record: "1. Record",
    re_record_hint: "Record a few captures <b>at rest</b> (touch nothing) and a few while doing <b>one single action</b> several times. The more captures you make, the fewer false positives you get.",
    rec_name: "Name (e.g. rest, seat)", rec_start: "Start recording", rec_stop: "Stop and save",
    re_compare: "2. Compare", cmp_base: "At rest (one or more)", cmp_action: "With the action (one or more)",
    compare: "Compare", ctrl_click: "Ctrl+click to select more than one.",
    cmp_hint: "Result: bits that move in <b>all</b> captures with the action and in <b>none</b> at rest. On top the \"on/off\" candidates that change many times in each capture: repeat the action at least 3 times per recording. <code>byte.bit</code> notation, bytes from 1.",
    th_bits: "Candidate bits", th_distinct: "Distinct values", th_toggles: "Changes", th_known: "Already in database",
    sf_title: "Save as a signal in the database", sf_frame_name: "Frame name (if new)", sf_name: "Signal name",
    sf_label: "Description", sf_start: "Start bit (DBC)", sf_length: "Length (bits)", sf_factor: "Factor",
    sf_units: "Units", sf_comment: "Notes",
    ph_frame: "e.g. SITZHEIZUNG_01", ph_signal: "e.g. SEAT_HEATING_DRIVER", ph_label: "e.g. Driver seat heating",
    ph_units: "e.g. km/h", ph_comment: "how you found it, on which car",
    sf_hint: "The start bit uses DBC little endian numbering: byte <i>b</i>, bit <i>k</i> → (b−1)×8 + k.",
    save: "Save", cancel: "Cancel",
    db_search: "Search signal (e.g. brake, speed, Blinker)", export_dbc: "Export DBC (SavvyCAN, CANoe…)",
    th_desc: "Description", th_pos: "Position", th_units: "Units",
    footer: "created by <b>Pirrotto</b> · open source, GPL-3.0 license", report_bug: "report a bug", report_test: "how did it go on your car?",
    known_title: "Codings tested by the community",
    known_hint: "From the OpenMQB coding database (CC BY-NC-SA 4.0 license: free to use, selling is not allowed). A coding tested on another car may not work on yours: check the part number and the tests.",
    th_coding: "Coding", th_now: "Now", th_risk: "Risk", th_tested: "Tested",
    send_coding: "Tried a coding that works? Send it",
  },
  // Testi usati da app.js: servono in tutte e due le lingue
  js: {
    simulator: { it: "SIMULATORE", en: "SIMULATOR" },
    listen: { it: "solo ascolto", en: "listen-only" },
    obd: { it: "diagnosi OBD", en: "OBD diagnostics" },
    db_info: { it: "Bus <b>{bus}</b>: {label} · <b>{n}</b> messaggi nel database. <span class=\"hint\">Fonte principale: opendbc (comma.ai, licenza MIT). Tutto da verificare sulla propria auto.</span>",
               en: "Bus <b>{bus}</b>: {label} · <b>{n}</b> messages in the database. <span class=\"hint\">Main source: opendbc (comma.ai, MIT license). Everything to be verified on your own car.</span>" },
    sim_title: { it: "Simulatore:", en: "Simulator:" },
    sim_brake: { it: "pedale freno", en: "brake pedal" },
    sim_indicator: { it: "freccia sinistra", en: "left indicator" },
    sim_door: { it: "porta conducente", en: "driver door" },
    sim_seat_heating: { it: "riscaldamento sedile (frame sconosciuto)", en: "seat heating (unknown frame)" },
    not_scanned: { it: "non cercata", en: "not scanned" },
    responds: { it: "risponde", en: "responds" },
    no_response: { it: "nessuna risposta", en: "no response" },
    id_unverified: { it: "(ID da verificare)", en: "(ID to be verified)" },
    open: { it: "Apri", en: "Open" },
    scanning: { it: "Ricerca in corso…", en: "Scanning…" },
    reading: { it: "lettura…", en: "reading…" },
    no_dtc: { it: "Nessun codice guasto", en: "No fault codes" },
    dtc_confirm: { it: "Cancellare tutti i codici guasto della centralina {ecu}?\n\nAnnota prima i codici: una volta cancellati non si recuperano.",
                   en: "Clear all fault codes of ECU {ecu}?\n\nWrite the codes down first: once cleared they cannot be recovered." },
    confirm_word: { it: "SCRIVI", en: "WRITE" },
    confirm_type: { it: "Per confermare scrivi {word}", en: "To confirm type {word}" },
    current: { it: "Attuale: {v}", en: "Current: {v}" },
    current_len: { it: "Attuale: {v} ({n} byte)", en: "Current: {v} ({n} bytes)" },
    new: { it: "Nuova: {v}", en: "New: {v}" },
    coding_confirm: { it: "Scrivere la nuova codifica nella centralina {ecu}?\n\n{diff}\n\nPrima verrà salvato un backup.",
                      en: "Write the new coding to ECU {ecu}?\n\n{diff}\n\nA backup will be saved first." },
    coding_done: { it: "Codifica scritta e verificata.\nBackup: {b}", en: "Coding written and verified.\nBackup: {b}" },
    no_change: { it: "Nessuna modifica.", en: "No changes." },
    write_failed: { it: "Scrittura non eseguita:\n{e}", en: "Write not performed:\n{e}" },
    coding_note: { it: "codifica", en: "coding" },
    did_invalid: { it: "DID non valido: 1-4 cifre esadecimali", en: "Invalid DID: 1-4 hexadecimal digits" },
    bytes: { it: "byte", en: "bytes" },
    did_confirm: { it: "Scrivere {v} nel DID {did} della centralina {ecu}?\n\nPrima verrà salvato un backup.",
                   en: "Write {v} to DID {did} of ECU {ecu}?\n\nA backup will be saved first." },
    did_done: { it: "Scritto e verificato.\nBackup: {b}", en: "Written and verified.\nBackup: {b}" },
    restore: { it: "Ripristina", en: "Restore" },
    backup_made: { it: "Backup salvato: {b}\nValore: {v}", en: "Backup saved: {b}\nValue: {v}" },
    backup_failed: { it: "Backup non riuscito:\n{e}", en: "Backup failed:\n{e}" },
    backup_last: { it: "Ultimo backup del valore attuale: {d}", en: "Last backup of the current value: {d}" },
    backup_ask: { it: "Non hai un backup dello stato attuale (DID {did}).\n\nOK = faccio il backup adesso e poi continuo.\nAnnulla = interrompo, non scrivo nulla.",
                  en: "You have no backup of the current state (DID {did}).\n\nOK = back up now, then continue.\nCancel = stop, nothing is written." },
    no_backup: { it: "Nessun backup per questa centralina", en: "No backups for this ECU" },
    restore_confirm: { it: "Ripristinare il valore salvato in {f}?", en: "Restore the value saved in {f}?" },
    restore_done: { it: "Ripristinato e verificato.\nNuovo backup del valore precedente: {b}", en: "Restored and verified.\nNew backup of the previous value: {b}" },
    restore_same: { it: "Il valore era già quello del backup.", en: "The value was already the one in the backup." },
    restore_failed: { it: "Ripristino non eseguito:\n{e}", en: "Restore not performed:\n{e}" },
    live_stats: { it: "{total} frame · {ids} ID · {s} s", en: "{total} frames · {ids} IDs · {s} s" },
    recording: { it: "Registrazione \"{name}\": {n} frame", en: "Recording \"{name}\": {n} frames" },
    unknown: { it: "sconosciuto", en: "unknown" },
    unknown_paren: { it: "(sconosciuto)", en: "(unknown)" },
    source: { it: "Fonte: {s}", en: "Source: {s}" },
    verified: { it: " · verificato", en: " · verified" },
    unverified: { it: " · da verificare", en: " · to be verified" },
    not_in_db: { it: "Non è nel database: usa il reverse engineering per scoprire cosa contiene.", en: "Not in the database: use reverse engineering to find out what it contains." },
    no_signal: { it: "Nessun segnale noto", en: "No known signals" },
    chart: { it: "grafico", en: "chart" },
    now: { it: "ora", en: "now" },
    capture: { it: "cattura", en: "capture" },
    saved_file: { it: "Salvata: {f}", en: "Saved: {f}" },
    only_action: { it: "(compare solo con l'azione)", en: "(appears only with the action)" },
    no: { it: "no", en: "no" },
    save_signal: { it: "Salva come segnale", en: "Save as signal" },
    no_diff: { it: "Nessuna differenza trovata", en: "No differences found" },
    saved_in: { it: "Salvato in {f}", en: "Saved in {f}" },
    no_results: { it: "Nessun risultato", en: "No results" },
    on: { it: "attiva", en: "on" },
    off: { it: "non attiva", en: "off" },
    changed: { it: "modificata", en: "changed" },
    enable: { it: "Attiva", en: "Enable" },
    disable: { it: "Disattiva", en: "Disable" },
    set: { it: "Imposta", en: "Set" },
    restore_orig: { it: "Valore originale", en: "Original value" },
    risk_low: { it: "basso", en: "low" },
    risk_medium: { it: "medio", en: "medium" },
    risk_high: { it: "ALTO", en: "HIGH" },
    tested_n: { it: "funziona su {n} di {total}", en: "works on {n} of {total}" },
    not_tested_yet: { it: "non ancora provata", en: "not tested yet" },
    res_works: { it: "funziona", en: "works" },
    res_partly: { it: "in parte", en: "partly" },
    res_does_not_work: { it: "non funziona", en: "does not work" },
    other_part: { it: "⚠ altro codice ricambio", en: "⚠ other part number" },
    same_part: { it: "✓ stesso codice ricambio", en: "✓ same part number" },
    risk_confirm: { it: "ATTENZIONE: stai cambiando codifiche ad ALTO RISCHIO:\n{names}\n\nPossono riguardare la sicurezza (airbag, freni, assistenza alla guida). Continua solo se sai esattamente cosa fai e hai il valore originale.",
                    en: "WARNING: you are changing HIGH-RISK codings:\n{names}\n\nThey may affect safety (airbag, brakes, driver assistance). Continue only if you know exactly what you are doing and have the original value." },
  },
};

let LANG = "it";

function t(key, vars = {}) {
  const e = I18N.js[key];
  let s = e ? (e[LANG] || e.it) : LANG === "en" ? I18N.en[key] : null;
  if (s == null) {  // testi della pagina: l'italiano è quello originale dell'HTML
    const el = document.querySelector(`[data-i18n="${key}"]`);
    s = el ? (el.dataset.origText ?? el.textContent) : key;
  }
  return s.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
}

function applyLanguage(lang) {
  LANG = lang === "en" ? "en" : "it";
  document.documentElement.lang = LANG;
  const pick = (el, attr, orig) => (LANG === "en" ? I18N.en[el.getAttribute(attr)] : null) ?? orig;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    if (el.dataset.origText === undefined) el.dataset.origText = el.textContent;
    el.textContent = pick(el, "data-i18n", el.dataset.origText);
  });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => {
    if (el.dataset.origHtml === undefined) el.dataset.origHtml = el.innerHTML;
    el.innerHTML = pick(el, "data-i18n-html", el.dataset.origHtml);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    if (el.dataset.origPh === undefined) el.dataset.origPh = el.placeholder;
    el.placeholder = pick(el, "data-i18n-placeholder", el.dataset.origPh);
  });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => {
    if (el.dataset.origTitle === undefined) el.dataset.origTitle = el.title;
    el.title = pick(el, "data-i18n-title", el.dataset.origTitle);
  });
}
