# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Avvio: python -m openmqbevo [web|scan|dtc|sniff] [--sim]"""
from __future__ import annotations

import argparse
import logging
import sys
import threading
import time
import webbrowser

from .app import App
from .config import load_config


def setup_logging() -> None:
    """Terminale: solo messaggi importanti. File logs/openmqbevo.log: tutto, da allegare alle segnalazioni."""
    from logging.handlers import RotatingFileHandler

    from .config import ROOT

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    noisy = ("UdsClient", "Connection", "isotp", "udsoncan")  # restano nel file di log
    console.addFilter(lambda r: r.name.startswith("openmqbevo") or (r.levelno >= logging.WARNING and not r.name.startswith(noisy)))
    console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    root.addHandler(console)
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        fh = RotatingFileHandler(ROOT / "logs" / "openmqbevo.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(fh)
    except OSError:
        pass
    logging.getLogger("openmqbevo").info("OpenMQBevo %s avviato", __import__("openmqbevo").__version__)


def main() -> None:
    import openmqbevo

    p = argparse.ArgumentParser(prog="openmqbevo", epilog=f"Versione {openmqbevo.__version__} - creato da Pirrotto - GPL-3.0 - {openmqbevo.__url__}", description="OpenMQBevo: diagnosi, dati live, reverse engineering")
    p.add_argument("--config", help="file di configurazione (predefinito: config.yaml)")
    p.add_argument("--sim", action="store_true", help="usa l'auto simulata, senza hardware")
    p.add_argument("--platform", help="piattaforma: mqb_evo (Golf 8, Octavia IV...) o mqb (Golf 7, Octavia III...)")
    p.add_argument("--no-browser", action="store_true", help="non aprire il browser all'avvio")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("web", help="avvia l'interfaccia web (predefinito)")
    sub.add_parser("scan", help="cerca le centraline presenti")
    itf = sub.add_parser("interfaces", help="elenca le interfacce J2534 installate (VAS 5054A, VAS 6154...)")
    itf.add_argument("--report", action="store_true",
                     help="scrive un rapporto su J2534 e D-PDU API (VAS 6154A, ODIS) da allegare a GitHub")
    d = sub.add_parser("dtc", help="legge i codici guasto")
    d.add_argument("address", nargs="?", help="indirizzo VW, es. 19 (predefinito: tutte)")
    i = sub.add_parser("info", help="legge l'identificazione di una centralina")
    i.add_argument("address")
    s = sub.add_parser("sniff", help="mostra il traffico CAN nel terminale")
    s.add_argument("--seconds", type=float, default=0, help="durata (0 = fino a Ctrl+C)")
    args = p.parse_args()

    setup_logging()
    cmd = args.cmd or "web"
    if cmd == "interfaces" and args.report:
        from .config import ROOT
        from .report import write_report

        path = write_report(ROOT / "logs")
        print(path.read_text(encoding="utf-8"))
        print(f"Rapporto salvato in: {path}")
        print(f"Allegalo a una segnalazione: {openmqbevo.__url__}/issues/new/choose")
        return
    cfg = load_config(args.config, platform=args.platform)
    if cmd == "interfaces":
        from .j2534 import describe_devices, python_bits

        devices = describe_devices()
        print(f"OpenMQBevo {openmqbevo.__version__} ({python_bits()} bit)")
        if not devices:
            print("Nessuna interfaccia J2534 registrata in Windows.")
        for d in devices:
            ok = "OK " if d["usable"] else "-- "
            print(f"{ok} {d['name']}  [{d['vendor']}, {d['bits']} bit]  {d['dll']}  {d.get('note', '')}")
        print("\nPer usarla: in config.yaml imposta type: j2534 e channel: parte del nome (es. VAS)")
        print("Interfaccia non in elenco (es. VAS 6154A)? Esegui: OpenMQBevo.exe interfaces --report")
        return
    core = App(cfg, simulate=args.sim)
    try:
        if cmd == "web":
            import uvicorn

            from .web.server import create_app

            host, port = cfg["web"]["host"], int(cfg["web"]["port"])
            url = f"http://{host}:{port}"
            print(f"\n  OpenMQBevo {openmqbevo.__version__} - creato da Pirrotto - open source (GPL-3.0)")
            print(f"  Apri {url} nel browser (chiudi questa finestra per uscire)")
            print(f"  Bug e segnalazioni: {openmqbevo.__url__}/issues\n")
            if not args.no_browser:
                threading.Timer(1.5, webbrowser.open, [url]).start()
            uvicorn.run(create_app(core), host=host, port=port, log_level="warning")
        elif cmd == "sniff":
            end = time.time() + args.seconds if args.seconds else None
            while end is None or time.time() < end:
                time.sleep(1)
                snap = core.sniffer.snapshot()
                print(f"\n--- {snap['total']} frame, {snap['ids']} ID ---")
                for f in snap["frames"]:
                    print(f"{f['id_hex']:>8}  [{f['dlc']}]  {f['data']:<24}  {f['period_ms'] or '-':>7} ms  x{f['count']}")
        else:
            if core.diag is None:
                raise SystemExit("modalità 'listen': la diagnosi è disattivata (cambia 'mode' in config.yaml)")
            if cmd == "scan":
                for e in core.diag.scan():
                    print(f"{e['address']}  {'OK ' if e['present'] else '-- '} {e['name']}")
            elif cmd == "info":
                for r in core.diag.read_dids(core.db.ecu(args.address)):
                    print(f"{r['did']}  {r['label'] or r['name']:<22} {r.get('value', r.get('error'))}")
            elif cmd == "dtc":
                ecus = [core.db.ecu(args.address)] if args.address else [
                    core.db.ecu(e["address"]) for e in core.diag.scan() if e["present"]]
                for ecu in ecus:
                    dtcs = core.diag.read_dtcs(ecu)
                    print(f"\n{ecu.address} {ecu.label()}: {len(dtcs)} codici guasto")
                    for d in dtcs:
                        print(f"   {d['code']}  ({d['raw']})  {d['status']['summary']}")
    except KeyboardInterrupt:
        pass
    finally:
        core.close()


def run() -> None:
    """Punto di ingresso dell'eseguibile: mostra gli errori invece di chiudere la finestra."""
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print(f"\nERRORE: {e}\n")
        if "pcan" in str(e).lower() or "PCAN" in repr(e):
            print("Controlla che l'adattatore PCAN sia collegato e che i driver PEAK siano installati.")
            print("Per provare senza adattatore avvia 'OpenMQBevo - simulatore'.\n")
        if getattr(sys, "frozen", False):
            try:
                input("Premi Invio per chiudere...")
            except EOFError:
                pass
        sys.exit(1)


if __name__ == "__main__":
    run()
