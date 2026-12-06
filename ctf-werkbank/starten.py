#!/usr/bin/env python3
"""CTF-Werkbank per Doppelklick starten (Linux).

    python3 starten.py --verknuepfung   einmalig: Symbol im App-Menü und auf dem Schreibtisch anlegen
    python3 starten.py                  das macht das Symbol: Server starten, Fenster öffnen
    python3 starten.py --aktualisieren  vorher die neueste Version holen (git pull), dann starten
    python3 starten.py --beenden        die Werkbank samt offenen Terminals beenden
    python3 starten.py --browser        im normalen Browser öffnen statt im eigenen Fenster

Braucht nur Python 3.9+ und dessen Standardbibliothek. Mit Chrome/Chromium öffnet sich die Werkbank als
eigenes Fenster, sonst als Tab im normalen Browser. Der Server beendet sich selbst, kurz nachdem das
letzte Fenster zu ist; läuft noch ein Terminal oder Scan, wartet er zehn Minuten, damit man das Fenster
wieder öffnen und weitermachen kann. Protokoll: `~/.local/share/ctf-werkbank/start.log`.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from werkbank import stand as code_stand  # noqa: E402 – liegt neben dieser Datei, braucht nur die Standardbibliothek
DATEN = Path(os.environ.get("CTF_WERKBANK_DATEN")
             or Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "ctf-werkbank")
LOG = DATEN / "start.log"
SITZUNG = DATEN / "sitzung.json"
ICON = ROOT / "static" / "symbol.svg"
PORT = int(os.environ.get("CTF_WERKBANK_PORT", "8200"))
NAME = "CTF-Werkbank"
WM_KLASSE = "CTF-Werkbank"
APP_BROWSER = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser",
               "microsoft-edge", "microsoft-edge-stable", "vivaldi")

# Lokale Adressen nie über einen Proxy abfragen
_DIREKT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class StartFehler(Exception):
    """Der Start ist gescheitert – der Text wird in einem Dialog gezeigt."""


# ---------------------------------------------------------------------------
# Meldungen (es gibt kein Terminal, wenn man aufs Symbol klickt)
# ---------------------------------------------------------------------------

def _still(befehl: list[str], **kw) -> int:
    try:
        return subprocess.run(befehl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw).returncode
    except (OSError, subprocess.SubprocessError):
        return 1


def melden(text: str) -> None:
    print(text, flush=True)
    if shutil.which("notify-send"):
        _still(["notify-send", "-a", NAME, "-i", str(ICON), NAME, text], timeout=5)


def fehler_zeigen(text: str) -> None:
    print(text, file=sys.stderr, flush=True)
    for befehl in (["zenity", "--error", f"--title={NAME}", "--width=420", "--text", text],
                   ["kdialog", "--title", NAME, "--error", text],
                   ["notify-send", "-u", "critical", "-a", NAME, NAME, text],
                   ["xmessage", "-center", text]):
        if shutil.which(befehl[0]) and _still(befehl, timeout=600) == 0:
            return


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

def sitzung_lesen() -> dict | None:
    """Port und Schlüssel einer laufenden Werkbank – oder None, wenn keine antwortet."""
    try:
        sitzung = json.loads(SITZUNG.read_text(encoding="utf-8"))
        anfrage = urllib.request.Request(f"http://127.0.0.1:{int(sitzung['port'])}/api/kennung",
                                         headers={"X-Werkbank-Schluessel": str(sitzung["schluessel"])})
        with _DIREKT.open(anfrage, timeout=3) as antwort:
            kennung = json.loads(antwort.read(4096))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if kennung.get("app") != "ctf-werkbank" or not kennung.get("schluessel_passt"):
        return None
    sitzung["stand"] = kennung.get("stand")  # fehlt bei Servern von vor dieser Prüfung
    return sitzung


def veraltet(sitzung: dict) -> bool:
    """Läuft der Server noch mit Code von vor einem Update? Dann passt er nicht mehr zur Oberfläche."""
    return sitzung.get("stand") != code_stand()


def freier_port(wunsch: int = PORT) -> int:
    """Der Wunsch-Port oder der nächste freie danach."""
    for port in range(wunsch, wunsch + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise StartFehler(f"Zwischen Port {wunsch} und {wunsch + 19} ist nichts frei. Wähle mit CTF_WERKBANK_PORT einen anderen Bereich.")


def _log_ende(zeilen: int = 6) -> str:
    try:
        return "\n".join(LOG.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-zeilen:])
    except OSError:
        return ""


def server_starten(log) -> dict:
    port = freier_port()
    schluessel = secrets.token_urlsafe(24)
    proc = subprocess.Popen([sys.executable, "-m", "werkbank", "--port", str(port)], cwd=ROOT, stdout=log, stderr=log,
                            stdin=subprocess.DEVNULL, start_new_session=True,
                            env={**os.environ, "CTF_WERKBANK_SCHLUESSEL": schluessel, "PYTHONUNBUFFERED": "1"})
    ende = time.monotonic() + 20
    while time.monotonic() < ende:
        if proc.poll() is not None:
            raise StartFehler(f"Der Server ist beim Start abgestürzt:\n\n{_log_ende()}\n\nAlles steht in {LOG}")
        sitzung = sitzung_lesen()
        if sitzung and sitzung.get("schluessel") == schluessel:
            return sitzung
        time.sleep(0.1)
    proc.terminate()
    raise StartFehler(f"Der Server antwortet nicht. Einzelheiten stehen in\n{LOG}")


def beenden() -> bool:
    """Beendet eine laufende Werkbank samt ihren Terminals. True, wenn eine lief."""
    sitzung = sitzung_lesen()
    if not sitzung:
        return False
    anfrage = urllib.request.Request(f"http://127.0.0.1:{sitzung['port']}/api/beenden", data=b"{}", method="POST",
                                     headers={"X-Werkbank-Schluessel": sitzung["schluessel"], "Content-Type": "application/json"})
    try:
        _DIREKT.open(anfrage, timeout=5).close()
    except OSError:
        return False
    for _ in range(50):  # warten, bis der Port wieder frei ist
        if sitzung_lesen() is None:
            break
        time.sleep(0.1)
    return True


# ---------------------------------------------------------------------------
# Fenster
# ---------------------------------------------------------------------------

def app_browser() -> str | None:
    """Ein Browser, der eine Seite als eigenes Fenster ohne Adressleiste öffnen kann (Chrome und Verwandte)."""
    wunsch = os.environ.get("CTF_WERKBANK_BROWSER")
    if wunsch:
        return shutil.which(wunsch)
    return next((pfad for pfad in map(shutil.which, APP_BROWSER) if pfad), None)


def profil_ordner(browser: str) -> Path:
    """Eigenes Browser-Profil: Das Fenster der Werkbank bleibt getrennt von Lesezeichen und Erweiterungen."""
    echt = os.path.realpath(browser)
    if "/snap/" in browser or echt.endswith("/snap"):
        # Snap-Programme dürfen nur in ihren eigenen Ordner und in sichtbare Ordner im Home schreiben
        return Path.home() / "snap" / Path(browser).name / "common" / "ctf-werkbank-fenster"
    return DATEN / "fenster"


def einmal_adresse(sitzung: dict) -> str:
    """Adresse mit einem Code, der nur einmal gilt – der Schlüssel selbst taucht in keiner Befehlszeile auf."""
    anfrage = urllib.request.Request(f"http://127.0.0.1:{sitzung['port']}/api/einmalcode", data=b"{}", method="POST",
                                     headers={"X-Werkbank-Schluessel": sitzung["schluessel"], "Content-Type": "application/json"})
    try:
        with _DIREKT.open(anfrage, timeout=5) as antwort:
            code = json.loads(antwort.read(4096))["code"]
    except (OSError, ValueError, KeyError):
        raise StartFehler(f"Die Werkbank antwortet nicht mehr. Einzelheiten stehen in\n{LOG}") from None
    return f"http://127.0.0.1:{sitzung['port']}/?einmal={code}"


def fenster_oeffnen(sitzung: dict, log, nur_browser: bool = False) -> None:
    adresse = einmal_adresse(sitzung)
    browser = None if nur_browser else app_browser()
    if browser:
        profil = profil_ordner(browser)
        profil.mkdir(parents=True, exist_ok=True)
        try:
            proc = subprocess.Popen([browser, f"--app={adresse}", f"--user-data-dir={profil}", f"--class={WM_KLASSE}",
                                     "--no-first-run", "--no-default-browser-check", "--password-store=basic",
                                     "--disable-features=Translate", "--window-size=1500,950"],
                                    stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
            try:
                code = proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                return  # das Fenster ist offen
            if code == 0:
                return  # an ein schon offenes Fenster der Werkbank übergeben
            print(f"{browser} ließ sich nicht starten (Code {code}) – nehme den normalen Browser.", file=log, flush=True)
        except OSError as fehler:
            print(f"{browser} ließ sich nicht starten ({fehler}) – nehme den normalen Browser.", file=log, flush=True)
    if not webbrowser.open(adresse):
        raise StartFehler(f"Es ließ sich kein Browser öffnen. Die Werkbank läuft unter\n{adresse}")


# ---------------------------------------------------------------------------
# Neueste Version holen
# ---------------------------------------------------------------------------

def aktualisieren(log) -> None:
    """`git pull --ff-only`; scheitert es (kein Netz, eigene Änderungen im Weg), startet die vorhandene Version."""
    if not shutil.which("git"):
        return melden("Aktualisieren geht nicht: git ist nicht installiert.")
    umgebung = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    try:
        lauf = subprocess.run(["git", "-C", str(ROOT), "pull", "--ff-only"], capture_output=True, text=True, timeout=60, env=umgebung)
    except (OSError, subprocess.TimeoutExpired):
        return melden("Aktualisieren hat nicht geklappt (keine Verbindung?). Es startet die vorhandene Version.")
    print(lauf.stdout, lauf.stderr, file=log, flush=True)
    if lauf.returncode != 0:
        melden(f"Aktualisieren hat nicht geklappt. Es startet die vorhandene Version. Einzelheiten: {LOG}")
    elif "Already up to date" in lauf.stdout:
        melden("Die CTF-Werkbank ist schon auf dem neuesten Stand.")
    else:
        melden("Neue Version geholt.")


# ---------------------------------------------------------------------------
# Symbol anlegen
# ---------------------------------------------------------------------------

def _exec_wort(text: str) -> str:
    """Ein Argument für die Exec-Zeile einer .desktop-Datei (Desktop Entry Specification: Quoting, dann String-Escapes)."""
    for zeichen in '\\"`$':
        text = text.replace(zeichen, "\\" + zeichen)
    return '"' + text.replace("\\", "\\\\").replace("%", "%%") + '"'


def desktop_eintrag(python: str, starter: Path = ROOT / "starten.py", icon: Path = ICON) -> str:
    aufruf = f"{_exec_wort(python)} {_exec_wort(str(starter))}"
    return f"""[Desktop Entry]
Type=Application
Name={NAME}
GenericName=Werkzeuge für CTFs
Comment=Ziele, Terminal, Portscan und Kodier-Werkzeuge in einem Fenster
Exec={aufruf}
Icon={icon}
Terminal=false
Categories=Development;Security;
Keywords=ctf;overthewire;tryhackme;nmap;ssh;hacking;
StartupNotify=true
StartupWMClass={WM_KLASSE}
Actions=aktualisieren;beenden;

[Desktop Action aktualisieren]
Name=Neueste Version holen und starten
Exec={aufruf} --aktualisieren

[Desktop Action beenden]
Name=CTF-Werkbank beenden
Exec={aufruf} --beenden
"""


def _schreibtisch() -> Path | None:
    try:
        pfad = Path(subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5).stdout.strip() or "/nix")
    except (OSError, subprocess.SubprocessError):
        pfad = Path.home() / "Desktop"
    return pfad if pfad.is_dir() and pfad != Path.home() else None


def verknuepfung() -> list[Path]:
    """Legt das Symbol im App-Menü und auf dem Schreibtisch an. Nach dem Verschieben des Ordners erneut aufrufen."""
    python = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
    inhalt = desktop_eintrag(python)
    menue = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"
    ziele = [menue / "ctf-werkbank.desktop"]
    schreibtisch = _schreibtisch()
    if schreibtisch:
        ziele.append(schreibtisch / "ctf-werkbank.desktop")
    for ziel in ziele:
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(inhalt, encoding="utf-8")
        ziel.chmod(0o755)
        # Ubuntu startet Symbole auf dem Schreibtisch nur, wenn sie als vertrauenswürdig markiert sind
        _still(["gio", "set", str(ziel), "metadata::trusted", "true"], timeout=5)
    _still(["update-desktop-database", str(menue)], timeout=10)
    return ziele


# ---------------------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------------------

def starten(nur_browser: bool = False, holen: bool = False) -> None:
    DATEN.mkdir(parents=True, exist_ok=True, mode=0o700)
    DATEN.chmod(0o700)  # Passwörter, Flags und der Sitzungsschlüssel gehen nur den Besitzer etwas an
    sitzung = sitzung_lesen()
    if sitzung and holen and beenden():
        sitzung = None  # mit der neuen Version neu starten
    elif sitzung and veraltet(sitzung) and beenden():
        sitzung = None  # im Hintergrund lief noch der Stand von vor dem Update
        melden("Die CTF-Werkbank wurde aktualisiert und startet neu. Terminals von vorher sind geschlossen.")
    with LOG.open("a" if sitzung else "w", encoding="utf-8") as log:
        if sitzung is None:
            if holen:
                aktualisieren(log)
            sitzung = server_starten(log)
        fenster_oeffnen(sitzung, log, nur_browser)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CTF-Werkbank starten: Server und Fenster in einem Schritt.")
    p.add_argument("--verknuepfung", action="store_true", help="Symbol im App-Menü und auf dem Schreibtisch anlegen")
    p.add_argument("--aktualisieren", action="store_true", help="vor dem Start die neueste Version holen (git pull)")
    p.add_argument("--beenden", action="store_true", help="die laufende Werkbank samt Terminals beenden")
    p.add_argument("--browser", action="store_true", help="im normalen Browser öffnen statt im eigenen Fenster")
    args = p.parse_args(argv)
    try:
        if sys.version_info < (3, 9):
            raise StartFehler("Die CTF-Werkbank braucht Python 3.9 oder neuer.")
        if args.verknuepfung:
            ziele = verknuepfung()
            for ziel in ziele:
                print(f"Angelegt: {ziel}")
            print("Fertig. Die CTF-Werkbank steht jetzt im App-Menü" + (" und auf dem Schreibtisch." if len(ziele) > 1 else "."))
        elif args.beenden:
            melden("Die CTF-Werkbank wurde beendet." if beenden() else "Die CTF-Werkbank läuft gerade nicht.")
        else:
            starten(nur_browser=args.browser, holen=args.aktualisieren)
    except StartFehler as exc:
        fehler_zeigen(str(exc))
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
