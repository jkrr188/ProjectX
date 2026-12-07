#!/usr/bin/env python3
"""Schacht 9 installieren oder entfernen (Linux, nur Standardbibliothek).

    python3 installieren.py              App aus diesem Ordner (oder build/schacht-9) installieren
    python3 installieren.py QUELLE       App aus einem Ordner oder einer Zip-Datei installieren
    python3 installieren.py --entfernen  App und Symbole löschen (Spielstände bleiben)

Die App landet in ~/.local/share/schacht-9/app/, das Symbol im App-Menü und auf dem Schreibtisch.
Spielstände und Einstellungen liegen in ~/.local/share/schacht-9/ und werden nie gelöscht.
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

NAME = "Schacht 9"
PROGRAMM = "Schacht9.x86_64"
SYMBOL = "symbol.svg"
HIER = Path(__file__).resolve().parent


def daten_ordner() -> Path:
    basis = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(basis) / "schacht-9"


def app_ordner() -> Path:
    return daten_ordner() / "app"


def menue_eintrag() -> Path:
    basis = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(basis) / "applications" / "schacht-9.desktop"


def schreibtisch() -> Path | None:
    try:
        ausgabe = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        ausgabe = ""
    ordner = Path(ausgabe) if ausgabe else Path.home() / "Schreibtisch"
    if not ordner.is_dir():
        ordner = Path.home() / "Desktop"
    # nie das Home selbst als Schreibtisch nehmen
    if not ordner.is_dir() or ordner.resolve() == Path.home().resolve():
        return None
    return ordner / "schacht-9.desktop"


def quelle_finden(angabe: str | None) -> Path:
    """Liefert einen Ordner, der das Programm enthält. Zip-Dateien werden in einen Zwischenordner entpackt."""
    kandidaten = [Path(angabe)] if angabe else [HIER, HIER / "build" / "schacht-9"]
    for k in kandidaten:
        k = k.expanduser().resolve()
        if k.is_file() and zipfile.is_zipfile(k):
            ziel = Path(tempfile.mkdtemp(prefix="schacht-9-"))
            with zipfile.ZipFile(k) as z:
                z.extractall(ziel)
            treffer = list(ziel.rglob(PROGRAMM))
            if treffer:
                return treffer[0].parent
        elif (k / PROGRAMM).is_file():
            return k
    raise SystemExit("Keine App gefunden. Erst bauen (python3 bauen.py) oder Pfad zur Zip-Datei angeben.")


def desktop_datei(programm: Path, symbol: Path) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={NAME}\n"
        "Comment=Zombie-Survival-Shooter im Forschungsbunker\n"
        f'Exec="{programm}"\n'
        f"Path={programm.parent}\n"
        f"Icon={symbol}\n"
        "Terminal=false\n"
        "Categories=Game;ActionGame;\n"
        "StartupWMClass=Schacht 9\n"
    )


def installieren(angabe: str | None) -> None:
    quelle = quelle_finden(angabe)
    ziel = app_ordner()
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    shutil.copy2(quelle / PROGRAMM, ziel / PROGRAMM)
    programm = ziel / PROGRAMM
    programm.chmod(programm.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    symbol_quelle = next((p for p in (quelle / SYMBOL, HIER / "spiel" / "icon.svg", HIER / SYMBOL) if p.is_file()), None)
    symbol = ziel / SYMBOL
    if symbol_quelle:
        shutil.copy2(symbol_quelle, symbol)
    inhalt = desktop_datei(programm, symbol)
    eintraege = [menue_eintrag()]
    tisch = schreibtisch()
    if tisch:
        eintraege.append(tisch)
    for e in eintraege:
        e.parent.mkdir(parents=True, exist_ok=True)
        e.write_text(inhalt, encoding="utf-8")
        e.chmod(0o755)
        if shutil.which("gio"):
            subprocess.run(["gio", "set", str(e), "metadata::trusted", "true"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"{NAME} ist installiert: {programm}")
    print("Starten über das App-Menü oder das Symbol auf dem Schreibtisch.")


def entfernen() -> None:
    gefunden = False
    if app_ordner().exists():
        shutil.rmtree(app_ordner())
        gefunden = True
    for e in (menue_eintrag(), schreibtisch()):
        if e and e.exists():
            e.unlink()
            gefunden = True
    if gefunden:
        print(f"{NAME} wurde entfernt. Spielstände liegen weiter in {daten_ordner()}.")
    else:
        print(f"{NAME} war nicht installiert, es gibt nichts zu entfernen.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"{NAME} installieren oder entfernen")
    parser.add_argument("quelle", nargs="?", help="Ordner oder Zip-Datei mit der App")
    parser.add_argument("--entfernen", action="store_true", help="App und Symbole löschen")
    args = parser.parse_args(argv)
    if args.entfernen:
        entfernen()
    else:
        installieren(args.quelle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
