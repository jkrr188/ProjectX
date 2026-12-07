#!/usr/bin/env python3
"""Schacht 9 installieren oder entfernen (Linux, nur Standardbibliothek).

    python3 installieren.py              App installieren: aus diesem Ordner, aus build/schacht-9 oder aus der
                                         neuesten schacht-9*.zip im Download-Ordner
    python3 installieren.py QUELLE       App aus einem Ordner oder einer Zip-Datei installieren
    python3 installieren.py --bauen      im Repo: erst aus dem Quellcode bauen (lädt bei Bedarf Godot), dann installieren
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


KEINE_APP = """Keine App gefunden.
  - Die fertige App steckt in schacht-9.zip (im Chat angehängt). Lade sie in deinen Download-Ordner
    und starte dieses Skript nochmal, es findet die Zip dann selbst.
  - Oder gib den Pfad an:  python3 installieren.py ~/Downloads/schacht-9.zip"""
KEINE_APP_REPO = KEINE_APP + """
  - Oder baue die App aus dem Quellcode:  python3 installieren.py --bauen
    (lädt einmalig Godot 4.7.2 herunter, ca. 150 MB)"""

_zwischenordner: list[Path] = []


def download_ordner() -> list[Path]:
    """Download-Ordner des Nutzers (auch auf Deutsch „Downloads“ oder „Herunterladen“)."""
    orte = []
    try:
        ausgabe = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=5).stdout.strip()
        if ausgabe:
            orte.append(Path(ausgabe))
    except (OSError, subprocess.SubprocessError):
        pass
    orte += [Path.home() / "Downloads", Path.home() / "Herunterladen"]
    eindeutig = []
    for o in orte:
        if o.is_dir() and o.resolve() != Path.home().resolve() and o.resolve() not in eindeutig:
            eindeutig.append(o.resolve())
    return eindeutig


def ist_repo() -> bool:
    return (HIER / "spiel" / "project.godot").is_file() and (HIER / "bauen.py").is_file()


def _aus_zip(datei: Path) -> Path | None:
    ziel = Path(tempfile.mkdtemp(prefix="schacht-9-"))
    _zwischenordner.append(ziel)
    with zipfile.ZipFile(datei) as z:
        z.extractall(ziel)
    treffer = list(ziel.rglob(PROGRAMM))
    return treffer[0].parent if treffer else None


def _kandidaten() -> list[Path]:
    """Mögliche Quellen ohne Angabe: Ordner mit Programm oder Zip-Dateien, die neueste zuerst."""
    gefunden: list[tuple[float, Path]] = []
    for ordner in (HIER, HIER / "build" / "schacht-9"):
        if (ordner / PROGRAMM).is_file():
            gefunden.append(((ordner / PROGRAMM).stat().st_mtime, ordner))
    for ort in [HIER, HIER / "build", Path.cwd(), *download_ordner()]:
        if ort.is_dir():
            for z in ort.glob("schacht-9*.zip"):
                if zipfile.is_zipfile(z):
                    gefunden.append((z.stat().st_mtime, z.resolve()))
    gefunden.sort(key=lambda e: e[0], reverse=True)
    eindeutig: list[Path] = []
    for _, pfad in gefunden:
        if pfad not in eindeutig:
            eindeutig.append(pfad)
    return eindeutig


def quelle_finden(angabe: str | None) -> Path:
    """Liefert einen Ordner, der das Programm enthält. Zip-Dateien werden in einen Zwischenordner entpackt."""
    if angabe:
        k = Path(angabe).expanduser().resolve()
        if k.is_file() and zipfile.is_zipfile(k):
            ordner = _aus_zip(k)
            if ordner:
                return ordner
        elif (k / PROGRAMM).is_file():
            return k
        raise SystemExit(f"Keine App gefunden in {k}.\n" + (KEINE_APP_REPO if ist_repo() else KEINE_APP))
    for k in _kandidaten():
        ordner = _aus_zip(k) if k.is_file() else k
        if ordner:
            if k != HIER:
                print(f"Nehme die App aus {k}")
            return ordner
    if ist_repo() and sys.stdin.isatty():
        antwort = input("Keine fertige App gefunden. Jetzt aus dem Quellcode bauen?\n"
                        "Das lädt einmalig Godot 4.7.2 herunter (ca. 150 MB). [J/n] ").strip().lower()
        if antwort in ("", "j", "ja", "y", "yes"):
            return bauen_und_finden()
    raise SystemExit(KEINE_APP_REPO if ist_repo() else KEINE_APP)


def bauen_und_finden() -> Path:
    if not ist_repo():
        raise SystemExit("Bauen geht nur im Repo-Ordner schacht-9/ (dort liegen spiel/ und bauen.py).")
    sys.path.insert(0, str(HIER))
    import bauen  # noqa: PLC0415 – gibt es nur im Repo, nicht in der Zip

    bauen.main()
    return HIER / "build" / "schacht-9"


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


def installieren(angabe: str | None, bauen: bool = False) -> None:
    try:
        quelle = bauen_und_finden() if bauen else quelle_finden(angabe)
        _installieren_aus(quelle)
    finally:
        for ordner in _zwischenordner:
            shutil.rmtree(ordner, ignore_errors=True)
        _zwischenordner.clear()


def _installieren_aus(quelle: Path) -> None:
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
    parser.add_argument("--bauen", action="store_true", help="erst aus dem Quellcode bauen (nur im Repo)")
    parser.add_argument("--entfernen", action="store_true", help="App und Symbole löschen")
    args = parser.parse_args(argv)
    if args.entfernen:
        entfernen()
    else:
        installieren(args.quelle, bauen=args.bauen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
