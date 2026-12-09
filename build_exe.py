"""Crea l'eseguibile con PyInstaller: python build_exe.py

Va eseguito sul sistema di destinazione (su Windows per ottenere OctaviaLab.exe).
Risultato in dist/OctaviaLab/: l'eseguibile, config.yaml, db/ e i collegamenti.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OUT = DIST / "OctaviaLab"
sep = os.pathsep  # ';' su Windows, ':' su Linux

subprocess.run([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
    "--name", "OctaviaLab",
    "--distpath", str(ROOT / "build" / "exe"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build"),
    "--add-data", f"{ROOT / 'octavialab/web/static'}{sep}octavialab/web/static",
    "--add-data", f"{ROOT / 'db'}{sep}db",
    "--hidden-import", "can.interfaces.pcan",
    "--hidden-import", "can.interfaces.slcan",
    "--hidden-import", "can.interfaces.virtual",
    "--collect-submodules", "uvicorn",
    str(ROOT / "launcher.py"),
], check=True)

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
exe = "OctaviaLab.exe" if os.name == "nt" else "OctaviaLab"
shutil.move(str(ROOT / "build" / "exe" / exe), OUT / exe)
shutil.copy(ROOT / "config.yaml", OUT)
shutil.copytree(ROOT / "db", OUT / "db")
(OUT / "captures").mkdir()
if os.name == "nt":
    (OUT / "Octavia Lab - simulatore.bat").write_text('@echo off\r\n"%~dp0OctaviaLab.exe" --sim\r\n')
print(f"\nFatto: {OUT}")
