# SPDX-License-Identifier: GPL-3.0-only
# OpenMQBevo - Copyright (C) 2026 Pirrotto
"""Crea l'eseguibile con PyInstaller: python build_exe.py

Va eseguito sul sistema di destinazione (su Windows per ottenere OpenMQBevo.exe).
Risultato in dist/OpenMQBevo/: l'eseguibile, config.yaml, db/ e i collegamenti.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OUT = DIST / "OpenMQBevo"
sep = os.pathsep  # ';' su Windows, ':' su Linux

subprocess.run([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
    "--name", "OpenMQBevo",
    "--distpath", str(ROOT / "build" / "exe"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"),
    "--add-data", f"{ROOT / 'openmqbevo/web/static'}{sep}openmqbevo/web/static",
    "--add-data", f"{ROOT / 'db'}{sep}db",
    "--hidden-import", "can.interfaces.pcan",
    "--hidden-import", "can.interfaces.slcan",
    "--hidden-import", "can.interfaces.virtual",
    "--hidden-import", "openmqbevo.j2534",
    "--collect-submodules", "uvicorn",
    str(ROOT / "launcher.py"),
], check=True)

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
exe = "OpenMQBevo.exe" if os.name == "nt" else "OpenMQBevo"
shutil.move(str(ROOT / "build" / "exe" / exe), OUT / exe)
shutil.copy(ROOT / "config.yaml", OUT)
shutil.copytree(ROOT / "db", OUT / "db")
for d in ("captures", "backups", "logs"):
    (OUT / d).mkdir()
shutil.copy(ROOT / "README.md", OUT)
for doc in ("GUIDA_TESTER.md", "LICENSE", "THIRD_PARTY.md", "CHANGELOG.md"):
    shutil.copy(ROOT / doc, OUT)
if os.name == "nt":
    (OUT / "OpenMQBevo - simulatore.bat").write_text('@echo off\r\n"%~dp0OpenMQBevo.exe" --sim\r\n')
print(f"\nFatto: {OUT}")
