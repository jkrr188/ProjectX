"""Die Werkbank als ZIP-Datei zum Weitergeben: nur das Programm, keine Notizen, Passwörter oder Flags."""

from __future__ import annotations

import shutil
import subprocess
import time
import zipfile
from pathlib import Path

ORDNER = Path(__file__).resolve().parent.parent  # ctf-werkbank/
NAME = "ctf-werkbank"
_AUSLASSEN = {"__pycache__", ".git", "tests", "doku"}

LIESMICH = """CTF-Werkbank
============

Eine Werkzeugkiste für CTFs und Wargames: Ziele mit Notizen, Terminal für SSH und Netcat, Portscan,
Web-Abruf, Datei-Analyse, Krypto-Rechner und Spickzettel. Läuft auf Ubuntu und anderen Linux-Systemen
mit Python 3.9 oder neuer, ohne weitere Pakete.

Einrichten
----------
1. Diesen Ordner an einen festen Platz legen, zum Beispiel in den Persönlichen Ordner.
2. Ein Terminal im Ordner öffnen und einmal ausführen:

       python3 starten.py --verknuepfung

   Danach steht die CTF-Werkbank im App-Menü und auf dem Schreibtisch und startet per Doppelklick.
3. In der Werkbank unter Werkzeuge, Einrichtung nachsehen, welche Programme noch fehlen.
   Ein Klick installiert sie.

Deine Notizen, Passwörter und Flags liegen in ~/.local/share/ctf-werkbank/ und nur dort.

Benutze die Werkbank nur an Maschinen, die zum Üben da sind oder dir gehören.
"""


def dateien() -> list[Path]:
    """Alles, was zum Programm gehört, in fester Reihenfolge."""
    funde = []
    for pfad in sorted(ORDNER.rglob("*")):
        teile = pfad.relative_to(ORDNER).parts
        if pfad.is_file() and not (_AUSLASSEN & set(teile)) and not pfad.name.endswith((".pyc", ".zip")):
            funde.append(pfad)
    return funde


def downloads() -> Path:
    """Der Download-Ordner des Desktops, sonst der Persönliche Ordner."""
    if shutil.which("xdg-user-dir"):
        try:
            lauf = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=5,
                                  stdin=subprocess.DEVNULL)
            ordner = Path(lauf.stdout.strip())
            if lauf.returncode == 0 and lauf.stdout.strip() and ordner.is_dir() and ordner != Path.home():
                return ordner
        except (OSError, subprocess.TimeoutExpired):
            pass
    for name in ("Downloads", "Download"):
        if (Path.home() / name).is_dir():
            return Path.home() / name
    return Path.home()


def bauen(ziel: Path | None = None) -> Path:
    """Schreibt `ctf-werkbank.zip` nach `ziel` (Ordner) und gibt den Pfad zurück."""
    ziel = Path(ziel) if ziel else downloads()
    ziel.mkdir(parents=True, exist_ok=True)
    datei = ziel / f"{NAME}.zip"
    heute = time.localtime()[:6]
    with zipfile.ZipFile(datei, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archiv:
        for pfad in dateien():
            info = zipfile.ZipInfo(f"{NAME}/{pfad.relative_to(ORDNER).as_posix()}", heute)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if pfad.name == "starten.py" else 0o644) << 16
            archiv.writestr(info, pfad.read_bytes())
        info = zipfile.ZipInfo(f"{NAME}/LIESMICH.txt", heute)
        info.external_attr = 0o644 << 16
        archiv.writestr(info, LIESMICH)
    return datei
