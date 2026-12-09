# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Rapporto sulle interfacce diagnostiche installate (OpenMQBevo.exe interfaces --report).

Serve per aggiungere il supporto a interfacce nuove, per esempio la VAS 6154A, senza
averle in mano: raccoglie da Windows cosa è installato e come si chiamano le funzioni
delle DLL, e lo scrive in un file di testo da allegare a una segnalazione su GitHub.

Cosa raccoglie:
  - interfacce J2534 (registro PassThruSupport.04.04) e funzioni esportate dalle loro DLL;
  - interfacce D-PDU API (ISO 22900-2, usata da ODIS e dalla VAS 6154A): il file
    "root" che le elenca, le DLL e i nomi di protocolli, bus e parametri dei file MDF;
  - programmi installati con nomi legati alla diagnosi (ODIS, VAS, Softing, PassThru...).
Non legge l'auto, non apre le interfacce e non invia nulla in rete. Il nome
dell'utente Windows viene sostituito con <utente>.
"""
from __future__ import annotations

import os
import platform
import re
import struct
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import unquote, urlparse

KEYWORDS = re.compile(r"odis|vas|6154|5054|softing|passthru|j2534|d-pdu|pdu.?api|vci|samtec|actia|bosch|diag", re.I)
PDU_ROOT_FILES = [
    r"C:\ProgramData\D-PDU API\pdu_api_root.xml",
    r"C:\Program Files\D-PDU API\pdu_api_root.xml",
    r"C:\Program Files (x86)\D-PDU API\pdu_api_root.xml",
]
MACHINES = {0x14C: "x86 (32 bit)", 0x8664: "x64 (64 bit)", 0xAA64: "ARM64", 0x1C4: "ARM"}


# --------------------------------------------------------------------------- privacy
def anonymize(text: str) -> str:
    out = str(text)
    for name in {os.environ.get("USERNAME"), os.environ.get("USER")} - {None, ""}:
        if len(name) >= 3:
            out = re.sub(re.escape(name), "<utente>", out, flags=re.I)
    return re.sub(r"(?i)(\\Users\\|/Users/|/home/)[^\\/\s]+", r"\1<utente>", out)


# --------------------------------------------------------------------------- DLL (PE)
def pe_info(path: str | Path) -> dict[str, Any]:
    """Architettura e funzioni esportate di una DLL Windows, senza caricarla."""
    data = Path(path).read_bytes()
    if data[:2] != b"MZ":
        raise ValueError("non è una DLL Windows")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("intestazione PE non valida")
    machine, nsect = struct.unpack_from("<HH", data, pe + 4)
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    dd = opt + (96 if magic == 0x10B else 112)  # data directory: export table
    exp_rva, exp_size = struct.unpack_from("<II", data, dd)
    sections = []
    sh = opt + opt_size
    for i in range(nsect):
        _, vsize, va, rsize, raw = struct.unpack_from("<8sIIII", data, sh + 40 * i)
        sections.append((va, max(vsize, rsize), raw))

    def off(rva: int) -> int:
        for va, size, raw in sections:
            if va <= rva < va + size:
                return rva - va + raw
        raise ValueError("RVA fuori dalle sezioni")

    exports: list[str] = []
    if exp_rva and exp_size:
        e = off(exp_rva)
        n_names = struct.unpack_from("<I", data, e + 24)[0]
        names = off(struct.unpack_from("<I", data, e + 32)[0])
        for i in range(n_names):
            p = off(struct.unpack_from("<I", data, names + 4 * i)[0])
            exports.append(data[p:data.index(b"\0", p)].decode("ascii", "replace"))
    return {"machine": MACHINES.get(machine, hex(machine)), "exports": exports, "size": len(data)}


def describe_dll(path: str | Path, prefix: str = "") -> list[str]:
    lines = [f"DLL: {anonymize(str(path))}"]
    p = Path(path)
    if not p.exists():
        return lines + ["  (file non trovato)"]
    try:
        info = pe_info(p)
    except (OSError, ValueError, struct.error) as e:
        return lines + [f"  non leggibile: {e}"]
    lines.append(f"  architettura: {info['machine']}, {info['size']} byte")
    names = info["exports"]
    if prefix:
        main = [n for n in names if n.lower().startswith(prefix.lower())]
        lines.append(f"  funzioni {prefix}* ({len(main)}): " + (", ".join(main) or "nessuna"))
        others = len(names) - len(main)
        if others:
            lines.append(f"  altre funzioni esportate: {others}")
    else:
        lines.append(f"  funzioni esportate ({len(names)}): " + ", ".join(names[:80]))
    return lines


# --------------------------------------------------------------------------- D-PDU API (XML)
def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _uri_path(uri: str) -> str:
    if uri.lower().startswith("file:"):
        p = unquote(urlparse(uri).path)
        return p[1:] if re.match(r"^/[A-Za-z]:", p) else p
    return uri


def parse_pdu_root(path: str | Path) -> list[dict[str, str]]:
    """Le D-PDU API elencate nel file root (ISO 22900-2): nome, fornitore, DLL, file MDF/CDF."""
    root = ET.parse(path).getroot()
    apis = []
    for el in root.iter():
        if _tag(el) != "MVCI_PDU_API":
            continue
        entry: dict[str, str] = {}
        for child in el:
            t = _tag(child)
            if child.get("URI"):
                entry[t] = _uri_path(child.get("URI", ""))
            elif (child.text or "").strip():
                entry[t] = child.text.strip()
        apis.append(entry)
    return apis


def summarize_mdf(path: str | Path) -> list[str]:
    """Nomi di moduli, protocolli, bus e parametri (ComParam) di un file MDF. Solo i nomi."""
    groups: dict[str, set[str]] = {}
    for el in ET.parse(path).getroot().iter():
        t = _tag(el)
        if t == "SHORT_NAME":
            continue
        for child in el:
            if _tag(child) == "SHORT_NAME" and (child.text or "").strip():
                groups.setdefault(t, set()).add(child.text.strip())
    out = []
    for key in ("MODULE_TYPE", "PROTOCOL", "BUSTYPE", "PROTOCOL_STACK", "PINTYPE", "COMPARAM", "IO_CTRL", "RESOURCE"):
        for name in sorted(k for k in groups if k.endswith(key)):
            values = sorted(groups.pop(name))
            out.append(f"  {name} ({len(values)}): " + ", ".join(values[:150]))
    for name in sorted(groups)[:20]:
        values = sorted(groups[name])
        out.append(f"  {name} ({len(values)}): " + ", ".join(values[:30]))
    return out


# --------------------------------------------------------------------------- registro di Windows
def _reg_walk(path: str, depth: int = 3) -> Iterator[tuple[str, str, Any, int]]:
    """(chiave, nome valore, valore, bit) sotto HKLM\\path, nelle viste 64 e 32 bit."""
    if os.name != "nt":
        return
    import winreg

    def walk(key, name: str, d: int, bits: int):
        i = 0
        while True:
            try:
                vname, value, _ = winreg.EnumValue(key, i)
            except OSError:
                break
            yield name, vname, value, bits
            i += 1
        if d <= 0:
            return
        i = 0
        while True:
            try:
                sub = winreg.EnumKey(key, i)
            except OSError:
                break
            i += 1
            try:
                with winreg.OpenKey(key, sub) as k:
                    yield from walk(k, f"{name}\\{sub}", d - 1, bits)
            except OSError:
                continue

    seen = set()
    for bits, view in ((64, winreg.KEY_WOW64_64KEY), (32, winreg.KEY_WOW64_32KEY)):
        try:
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | view)
        except OSError:
            continue
        with k:
            for item in walk(k, path, depth, bits):
                sig = (item[0].lower(), item[1].lower(), str(item[2]))
                if sig not in seen:
                    seen.add(sig)
                    yield item


def installed_programs() -> list[str]:
    progs = {}
    for key, name, value, _ in _reg_walk(r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", depth=1):
        progs.setdefault(key, {})[name] = value
    out = []
    for v in progs.values():
        title = f"{v.get('DisplayName', '')} {v.get('Publisher', '')}"
        if v.get("DisplayName") and KEYWORDS.search(title):
            out.append(f"{v['DisplayName']}  versione {v.get('DisplayVersion', '?')}  ({v.get('Publisher', '?')})")
    return sorted(set(out))


# --------------------------------------------------------------------------- rapporto
def build_report(pdu_root_files: list[str] | None = None) -> str:
    import openmqbevo

    from .j2534 import list_devices, python_bits

    L: list[str] = []
    add = L.append
    add(f"OpenMQBevo {openmqbevo.__version__} - rapporto interfacce - {datetime.now():%Y-%m-%d %H:%M}")
    add(f"Sistema: {platform.platform()} - Python {python_bits()} bit")
    if os.name != "nt":
        add("ATTENZIONE: non è Windows, il registro non si può leggere.")

    add("\n=== 1. Interfacce J2534 (PassThru 04.04) ===")
    devices = list_devices()
    if not devices:
        add("Nessuna registrata.")
    for d in devices:
        add(f"- {d.name}  [{d.vendor}, {d.bits} bit, CAN={'sì' if d.can else 'no'}]")
        L.extend("  " + x for x in describe_dll(d.dll, "PassThru"))
    for key, name, value, bits in _reg_walk(r"SOFTWARE\PassThruSupport.04.04"):
        add(f"  [reg {bits}] {anonymize(key)} : {name} = {anonymize(str(value))}")

    add("\n=== 2. Interfacce D-PDU API (ISO 22900-2: ODIS, VAS 6154A...) ===")
    roots = list(pdu_root_files or [])
    for key, name, value, bits in _reg_walk(r"SOFTWARE\D-PDU API"):
        add(f"  [reg {bits}] {anonymize(key)} : {name} = {anonymize(str(value))}")
        if isinstance(value, str) and value.lower().endswith(".xml"):
            roots.append(value)
    if pdu_root_files is None:
        roots += PDU_ROOT_FILES
    seen: set[str] = set()
    found_root = False
    for rf in roots:
        if rf.lower() in seen or not Path(rf).exists():
            continue
        seen.add(rf.lower())
        found_root = True
        add(f"File root: {anonymize(rf)}")
        try:
            apis = parse_pdu_root(rf)
        except (OSError, ET.ParseError) as e:
            add(f"  non leggibile: {e}")
            continue
        if not apis:
            add("  nessuna MVCI_PDU_API nel file")
        for api in apis:
            add(f"- {api.get('SHORT_NAME', '?')}: {api.get('DESCRIPTION', '')}  [{api.get('SUPPLIER_NAME', '')}]")
            for k, v in api.items():
                if k not in ("SHORT_NAME", "DESCRIPTION", "SUPPLIER_NAME"):
                    add(f"  {k}: {anonymize(v)}")
            if api.get("LIBRARY_FILE"):
                L.extend("  " + x for x in describe_dll(api["LIBRARY_FILE"], "PDU"))
            for k in ("MODULE_DESCRIPTION_FILE", "CABLE_DESCRIPTION_FILE"):
                f = api.get(k)
                if f and Path(f).exists():
                    add(f"  contenuto di {k} (solo i nomi):")
                    try:
                        L.extend("  " + x for x in summarize_mdf(f))
                    except (OSError, ET.ParseError) as e:
                        add(f"    non leggibile: {e}")
    if not found_root:
        add("Nessun file root D-PDU API trovato.")

    add("\n=== 3. Programmi di diagnosi installati ===")
    progs = installed_programs()
    L.extend(f"- {p}" for p in progs)
    if not progs:
        add("Nessuno trovato.")
    add("\nAllega questo file a una segnalazione su GitHub (Issues). Non contiene dati dell'auto.")
    return "\n".join(anonymize(x) for x in L) + "\n"


def write_report(out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"interfacce-{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text(build_report(), encoding="utf-8")
    return path
