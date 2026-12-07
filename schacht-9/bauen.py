#!/usr/bin/env python3
"""Schacht 9 als Linux-App exportieren und als Zip packen (nur Standardbibliothek).

    python3 bauen.py            exportiert nach build/schacht-9/ und packt build/schacht-9.zip

Godot 4.7.2 samt Export-Vorlagen wird gebraucht: Pfad über $GODOT, sonst `godot` im Suchpfad.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
SPIEL = HIER / "spiel"
AUSGABE = HIER / "build" / "schacht-9"
ZIP = HIER / "build" / "schacht-9.zip"
LIESMICH = """Schacht 9 – Installation

1. Diesen Ordner irgendwo entpacken.
2. Im Ordner ein Terminal öffnen und ausführen:  python3 installieren.py
3. Danach startet das Spiel über das App-Menü oder das Symbol auf dem Schreibtisch.

Entfernen:  python3 installieren.py --entfernen   (Spielstände bleiben erhalten)
Direkt starten ohne Installation:  ./Schacht9.x86_64
"""


def godot() -> str:
    pfad = os.environ.get("GODOT") or shutil.which("godot") or shutil.which("godot4")
    if not pfad:
        raise SystemExit("Godot nicht gefunden. Pfad mit GODOT=/pfad/zu/godot angeben.")
    return pfad


def main() -> int:
    if AUSGABE.exists():
        shutil.rmtree(AUSGABE)
    AUSGABE.mkdir(parents=True)
    g = godot()
    subprocess.run([g, "--headless", "--path", str(SPIEL), "--import"], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run([g, "--headless", "--path", str(SPIEL), "--export-release", "Linux"], check=True)
    programm = AUSGABE / "Schacht9.x86_64"
    if not programm.is_file():
        raise SystemExit("Export fehlgeschlagen: keine Programmdatei erzeugt.")
    shutil.copy2(SPIEL / "icon.svg", AUSGABE / "symbol.svg")
    shutil.copy2(HIER / "installieren.py", AUSGABE / "installieren.py")
    shutil.copy2(SPIEL / "CREDITS.md", AUSGABE / "CREDITS.md")
    (AUSGABE / "LIESMICH.txt").write_text(LIESMICH, encoding="utf-8")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for datei in sorted(AUSGABE.iterdir()):
            info = zipfile.ZipInfo.from_file(datei, f"schacht-9/{datei.name}")
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(datei, "rb") as f:
                z.writestr(info, f.read())
    print(f"Fertig: {ZIP} ({ZIP.stat().st_size // 1_000_000} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
