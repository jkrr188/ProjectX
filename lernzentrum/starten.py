#!/usr/bin/env python3
"""Lernzentrum per Doppelklick starten (Linux).

    python3 starten.py --verknuepfung   einmalig: Symbol im App-Menü und auf dem Schreibtisch anlegen
    python3 starten.py                  das macht das Symbol: Server (und Ollama) starten, Fenster öffnen
    python3 starten.py --aktualisieren  vorher die neueste Version holen (git pull), dann starten
    python3 starten.py --beenden        einen Server beenden, der im Hintergrund weiterläuft
    python3 starten.py --browser        im normalen Browser öffnen statt im eigenen Fenster

Der Starter braucht nur die Standardbibliothek. Fehlen Flask, sympy & Co., legt er beim ersten
Start `.venv/` an und installiert `requirements.txt`. Mit Chrome/Chromium öffnet sich das
Lernzentrum als eigenes Fenster; wird es geschlossen, endet auch der Server. Ohne Chrome/Chromium
öffnet sich ein Tab im normalen Browser und der Server läuft weiter, bis man ihn beendet
(Rechtsklick aufs Symbol → „Lernzentrum beenden“). Protokoll: `daten/start.log`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATEN = ROOT / "daten"
LOG = DATEN / "start.log"
PIDS = DATEN / "starter.json"
ICON = ROOT / "static" / "icon.svg"
PORT = int(os.environ.get("LERNZENTRUM_PORT", "5100"))
URL = f"http://127.0.0.1:{PORT}/"
OLLAMA = os.environ.get("LERNZENTRUM_OLLAMA", "http://127.0.0.1:11434").rstrip("/")
PAKETE = ("flask", "sympy", "numpy", "pypdf")
APP_BROWSER = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser",
               "microsoft-edge", "microsoft-edge-stable", "vivaldi")
WM_KLASSE = "Lernzentrum"

# Lokale Adressen nie über einen Proxy abfragen
_DIREKT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class StartFehler(Exception):
    """Der Start ist gescheitert – der Text wird dem Nutzer in einem Dialog gezeigt."""


# ---------------------------------------------------------------------------
# Meldungen (es gibt kein Terminal, wenn man aufs Symbol klickt)
# ---------------------------------------------------------------------------

def _still(befehl: list[str], **kw) -> int:
    try:
        return subprocess.run(befehl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw).returncode
    except (OSError, subprocess.SubprocessError):
        return 1


def melden(text: str) -> None:
    """Kurze Benachrichtigung auf dem Desktop."""
    print(text, flush=True)
    if shutil.which("notify-send"):
        _still(["notify-send", "-a", "Lernzentrum", "-i", str(ICON), "Lernzentrum", text], timeout=5)


def fehler_zeigen(text: str) -> None:
    """Fehler als Dialog – man soll ihn nicht übersehen können."""
    print(text, file=sys.stderr, flush=True)
    for befehl in (["zenity", "--error", "--title=Lernzentrum", "--width=420", "--text", text],
                   ["kdialog", "--title", "Lernzentrum", "--error", text],
                   ["notify-send", "-u", "critical", "-a", "Lernzentrum", "Lernzentrum", text],
                   ["xmessage", "-center", text]):
        if shutil.which(befehl[0]) and _still(befehl, timeout=600) == 0:
            return


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

def server_zustand(port: int = PORT) -> str:
    """'aus' (Port frei), 'an' (das Lernzentrum antwortet) oder 'fremd' (etwas anderes belegt den Port)."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            pass
    except OSError:
        return "aus"
    try:
        with _DIREKT.open(f"http://127.0.0.1:{port}/", timeout=5) as antwort:
            return "an" if b"<title>Lernzentrum</title>" in antwort.read(4096) else "fremd"
    except (OSError, ValueError):
        return "fremd"


def hat_pakete(python: str | Path) -> bool:
    """Kennt dieses Python alle Pakete aus requirements.txt? (Nur nachsehen, nicht importieren – das ist schnell.)"""
    probe = "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in sys.argv[1:]))"
    return Path(python).exists() and _still([str(python), "-c", probe, *PAKETE], timeout=20) == 0


def python_finden() -> str | None:
    kandidaten = [ROOT / ".venv/bin/python", ROOT / "venv/bin/python", ROOT.parent / ".venv/bin/python",
                  ROOT.parent / "venv/bin/python", Path(sys.executable), Path(shutil.which("python3") or "")]
    return next((str(p) for p in kandidaten if p.name and hat_pakete(p)), None)


def einrichten(log) -> str:
    """Erster Start: eigenes .venv anlegen und die Pakete installieren."""
    melden("Erster Start: Die Pakete werden eingerichtet. Das dauert etwa eine Minute.")
    venv = ROOT / ".venv"
    python = venv / "bin" / "python"
    try:
        if subprocess.run([sys.executable, "-m", "venv", str(venv)], stdout=log, stderr=log, timeout=300).returncode != 0:
            shutil.rmtree(venv, ignore_errors=True)
            raise StartFehler("Die Python-Umgebung ließ sich nicht anlegen. Meist fehlt ein Paket:\n\n"
                              "sudo apt install python3-venv\n\nDanach das Lernzentrum noch einmal starten.")
        pip = [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")]
        if subprocess.run(pip, stdout=log, stderr=log, timeout=1800).returncode != 0 or not hat_pakete(python):
            raise StartFehler(f"Die Pakete ließen sich nicht installieren (Internet?). Einzelheiten stehen in\n{LOG}")
    except subprocess.TimeoutExpired:
        raise StartFehler(f"Das Einrichten hat zu lange gedauert. Einzelheiten stehen in\n{LOG}") from None
    return str(python)


def server_starten(python: str, log) -> subprocess.Popen:
    proc = subprocess.Popen([python, str(ROOT / "app.py")], cwd=ROOT, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                            start_new_session=True)
    ende = time.monotonic() + 60
    while time.monotonic() < ende:
        if proc.poll() is not None:
            raise StartFehler(f"Der Server ist beim Start abgestürzt:\n\n{_log_ende()}\n\nAlles steht in {LOG}")
        if server_zustand() == "an":
            return proc
        time.sleep(0.1)
    _stoppen(proc.pid)
    raise StartFehler(f"Der Server antwortet nicht. Einzelheiten stehen in\n{LOG}")


def _log_ende(zeilen: int = 6) -> str:
    try:
        return "\n".join(LOG.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-zeilen:])
    except OSError:
        return ""


# ---------------------------------------------------------------------------
# Ollama (optional – ohne laufen alle Übungen, nur der KI-Tutor nicht)
# ---------------------------------------------------------------------------

def ollama_laeuft() -> bool:
    try:
        with _DIREKT.open(OLLAMA + "/api/version", timeout=1.5):
            return True
    except (OSError, ValueError):
        return False


def ollama_starten(log) -> subprocess.Popen | None:
    """Startet `ollama serve`, falls Ollama installiert ist, aber noch nicht läuft. Wartet nicht darauf."""
    if not shutil.which("ollama") or ollama_laeuft():
        return None
    try:
        return subprocess.Popen(["ollama", "serve"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return None


# ---------------------------------------------------------------------------
# Fenster
# ---------------------------------------------------------------------------

def app_browser() -> str | None:
    """Ein Browser, der eine Seite als eigenes Fenster ohne Adressleiste öffnen kann (Chrome und Verwandte)."""
    wunsch = os.environ.get("LERNZENTRUM_BROWSER")
    if wunsch:
        return shutil.which(wunsch)
    return next((pfad for pfad in map(shutil.which, APP_BROWSER) if pfad), None)


def profil_ordner(browser: str) -> Path:
    """Eigenes Browser-Profil, damit das Fenster ein eigener Prozess ist und sein Ende den Server beendet."""
    echt = os.path.realpath(browser)
    if "/snap/" in browser or echt.endswith("/snap"):
        # Snap-Programme dürfen nur in ihren eigenen Ordner und in sichtbare Ordner im Home schreiben
        return Path.home() / "snap" / Path(browser).name / "common" / "lernzentrum-fenster"
    return DATEN / "fenster"


def fenster_oeffnen(log, nur_browser: bool = False) -> str:
    """Öffnet die Oberfläche. 'zu': das eigene Fenster wurde geschlossen. 'offen': Fenster/Tab ist offen, wir warten nicht."""
    browser = None if nur_browser else app_browser()
    if browser:
        profil = profil_ordner(browser)
        profil.mkdir(parents=True, exist_ok=True)
        beginn = time.monotonic()
        try:
            code = subprocess.run([browser, f"--app={URL}", f"--user-data-dir={profil}", f"--class={WM_KLASSE}", "--no-first-run",
                                   "--no-default-browser-check", "--password-store=basic", "--disable-features=Translate",
                                   "--window-size=1280,900"],
                                  stdout=log, stderr=log, stdin=subprocess.DEVNULL).returncode
        except OSError:
            code = 1
        if time.monotonic() - beginn > 3:
            return "zu"
        if code == 0:
            return "offen"  # an ein schon offenes Lernzentrum-Fenster übergeben
        print(f"{browser} ließ sich nicht starten (Code {code}) – nehme den normalen Browser.", file=log, flush=True)
    webbrowser.open(URL)
    return "offen"


# ---------------------------------------------------------------------------
# Beenden
# ---------------------------------------------------------------------------

def _gehoert_uns(pid: int, merkmal: str) -> bool:
    """Schutz vor wiederverwendeten Prozessnummern: Läuft unter dieser Nummer wirklich noch unser Programm?"""
    try:
        return merkmal in Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
    except OSError:
        return False


def _stoppen(pid: int) -> None:
    """Prozess samt Kindern beenden (er wurde in einer eigenen Sitzung gestartet)."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, sig)
        except (ProcessLookupError, PermissionError):
            return
        for _ in range(30):
            try:
                if os.waitpid(pid, os.WNOHANG)[0] == pid:
                    return
            except ChildProcessError:
                if not Path(f"/proc/{pid}").exists():
                    return
            time.sleep(0.1)


def beenden() -> bool:
    """Beendet, was ein früherer Start im Hintergrund laufen ließ. True, wenn ein Server beendet wurde."""
    try:
        gemerkt = json.loads(PIDS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        gemerkt = {}
    beendet = False
    for name, merkmal in (("server", "app.py"), ("ollama", "ollama")):
        pid = gemerkt.get(name)
        if isinstance(pid, int) and _gehoert_uns(pid, merkmal):
            _stoppen(pid)
            beendet = beendet or name == "server"
    PIDS.unlink(missing_ok=True)
    return beendet


# ---------------------------------------------------------------------------
# Neueste Version holen
# ---------------------------------------------------------------------------

def aktualisieren(log) -> None:
    """`git pull --ff-only`; scheitert es (kein Netz, eigene Änderungen im Weg), startet einfach die vorhandene Version."""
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
        melden("Das Lernzentrum ist schon auf dem neuesten Stand.")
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
Name=Lernzentrum
GenericName=Übungs-App für die Uni
Comment=Startet das Lernzentrum in einem eigenen Fenster
Exec={aufruf}
Icon={icon}
Terminal=false
Categories=Education;
Keywords=lernen;uni;analysis;klausur;
StartupNotify=true
StartupWMClass={WM_KLASSE}
Actions=aktualisieren;beenden;

[Desktop Action aktualisieren]
Name=Neueste Version holen und starten
Exec={aufruf} --aktualisieren

[Desktop Action beenden]
Name=Lernzentrum beenden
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
    # Hat das gerade benutzte Python (z. B. ein aktiviertes venv) schon alle Pakete, startet das Symbol genau damit
    python = sys.executable if hat_pakete(sys.executable) or not Path("/usr/bin/python3").exists() else "/usr/bin/python3"
    inhalt = desktop_eintrag(python)
    menue = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"
    ziele = [menue / "lernzentrum.desktop"]
    if _schreibtisch():
        ziele.append(_schreibtisch() / "lernzentrum.desktop")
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
    DATEN.mkdir(exist_ok=True)
    zustand = server_zustand()
    if zustand == "an" and holen and beenden():
        zustand = "aus"  # mit der neuen Version neu starten
    with LOG.open("w" if zustand == "aus" else "a", encoding="utf-8") as log:
        if zustand == "fremd":
            raise StartFehler(f"Der Port {PORT} ist von einem anderen Programm belegt. Beende es oder wähle mit "
                              "LERNZENTRUM_PORT einen anderen Port.")
        if zustand == "an":  # läuft schon: nur ein Fenster dazu
            fenster_oeffnen(log, nur_browser)
            return
        if holen:
            aktualisieren(log)
        server = ollama = None
        aufraeumen = True
        try:
            ollama = ollama_starten(log)  # lädt nebenher, während der Server startet
            server = server_starten(python_finden() or einrichten(log), log)
            PIDS.write_text(json.dumps({"server": server.pid, "ollama": ollama.pid if ollama else None}), encoding="utf-8")
            if fenster_oeffnen(log, nur_browser) == "offen":
                aufraeumen = False
                melden("Das Lernzentrum läuft im Hintergrund weiter. Beenden: Rechtsklick aufs Symbol, „Lernzentrum beenden“.")
        finally:
            if aufraeumen:
                for proc in (server, ollama):
                    if proc:
                        _stoppen(proc.pid)
                PIDS.unlink(missing_ok=True)


def _abbruch(signum, frame):
    raise KeyboardInterrupt


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Lernzentrum starten: Server, lokale KI und Fenster in einem Schritt.")
    p.add_argument("--verknuepfung", action="store_true", help="Symbol im App-Menü und auf dem Schreibtisch anlegen")
    p.add_argument("--aktualisieren", action="store_true", help="vor dem Start die neueste Version holen (git pull)")
    p.add_argument("--beenden", action="store_true", help="einen im Hintergrund laufenden Server beenden")
    p.add_argument("--browser", action="store_true", help="im normalen Browser öffnen statt im eigenen Fenster")
    args = p.parse_args(argv)
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, _abbruch)
    try:
        if args.verknuepfung:
            ziele = verknuepfung()
            for ziel in ziele:
                print(f"Angelegt: {ziel}")
            print("Fertig. Das Lernzentrum steht jetzt im App-Menü" + (" und auf dem Schreibtisch." if len(ziele) > 1 else "."))
        elif args.beenden:
            if beenden():
                melden("Das Lernzentrum wurde beendet.")
            elif server_zustand() == "an":
                melden("Dieser Server wurde nicht über das Symbol gestartet. Beende ihn dort, wo du ihn gestartet hast.")
            else:
                melden("Das Lernzentrum läuft gerade nicht.")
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
