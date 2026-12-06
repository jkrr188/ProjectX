"""Was der Rechner mitbringt: Werkzeuge, VPN-Zustand, Version und Aktualisierung."""

from __future__ import annotations

import fcntl
import os
import shutil
import socket
import struct
import subprocess
from pathlib import Path

from .verbinden import netcat

ORDNER = Path(__file__).resolve().parent.parent  # ctf-werkbank/
_GIT_UMGEBUNG = {"GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}

INSTALLIEREN = {
    "nmap": "sudo apt install nmap",
    "ssh": "sudo apt install openssh-client",
    "nc": "sudo apt install netcat-openbsd",
    "openvpn": "sudo apt install openvpn",
}


def werkzeuge() -> dict:
    gefunden = {"nmap": shutil.which("nmap"), "ssh": shutil.which("ssh"), "nc": netcat(),
                "openvpn": shutil.which("openvpn")}
    return {name: {"da": bool(pfad), "installieren": INSTALLIEREN[name]} for name, pfad in gefunden.items()}


def _adresse(schnittstelle: str) -> str:
    """IPv4-Adresse einer Netzwerk-Schnittstelle (SIOCGIFADDR), leer wenn sie keine hat."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            antwort = fcntl.ioctl(s.fileno(), 0x8915, struct.pack("256s", schnittstelle[:15].encode()))
        return socket.inet_ntoa(antwort[20:24])
    except OSError:
        return ""


def vpn() -> dict:
    """Steht ein VPN-Tunnel (tun0, tap0 …)? Die Adresse braucht man später für Reverse Shells."""
    try:
        namen = sorted(n for n in os.listdir("/sys/class/net") if n.startswith(("tun", "tap", "wg")))
    except OSError:
        namen = []
    for name in namen:
        adresse = _adresse(name)
        if adresse:
            return {"an": True, "schnittstelle": name, "adresse": adresse}
    return {"an": False, "schnittstelle": "", "adresse": ""}


def _git(*argumente: str, frist: int = 10) -> subprocess.CompletedProcess | None:
    if not shutil.which("git"):
        return None
    try:
        return subprocess.run(["git", "-C", str(ORDNER), *argumente], capture_output=True, text=True, timeout=frist,
                              env={**os.environ, **_GIT_UMGEBUNG}, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


def version() -> dict:
    """Stand des Repos laut git (ein Update holt immer das ganze Repo)."""
    lauf = _git("log", "-1", "--format=%h %cs")
    if lauf is None or lauf.returncode != 0 or not lauf.stdout.strip():
        return {"stand": "", "datum": "", "git": False}
    stand, _, datum = lauf.stdout.strip().partition(" ")
    return {"stand": stand, "datum": datum, "git": True}


def aktualisieren() -> dict:
    """`git pull --ff-only`. Sagt, ob etwas Neues kam; neu gestartet wird erst auf Wunsch."""
    vorher = version()
    if not vorher["git"]:
        return {"ok": False, "neu": False, "text": "Aktualisieren geht nur, wenn die Werkbank per git geholt wurde."}
    lauf = _git("pull", "--ff-only", frist=60)
    if lauf is None:
        return {"ok": False, "neu": False, "text": "Keine Antwort von GitHub. Besteht eine Internetverbindung?"}
    if lauf.returncode != 0:
        zeilen = (lauf.stderr or lauf.stdout).strip().splitlines()
        return {"ok": False, "neu": False,
                "text": "Aktualisieren hat nicht geklappt: " + (zeilen[-1] if zeilen else "unbekannter Fehler")}
    nachher = version()
    neu = "Already up to date" not in lauf.stdout
    return {"ok": True, "neu": neu, "version": nachher,
            "text": "Neue Version geholt." if neu else "Die Werkbank ist auf dem neuesten Stand."}


def datei_waehlen() -> str | None:
    """Dateidialog des Desktops für die VPN-Datei. None, wenn es keinen gibt oder abgebrochen wurde."""
    for befehl in (["zenity", "--file-selection", "--title=VPN-Datei wählen", "--file-filter=OpenVPN | *.ovpn *.conf"],
                   ["kdialog", "--getopenfilename", str(Path.home()), "*.ovpn *.conf"]):
        if shutil.which(befehl[0]):
            try:
                lauf = subprocess.run(befehl, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                return None
            return lauf.stdout.strip() or None
    return None


def kann_datei_waehlen() -> bool:
    return bool(shutil.which("zenity") or shutil.which("kdialog"))


def im_browser_oeffnen(adresse: str) -> bool:
    """Öffnet eine http(s)-Adresse im normalen Browser des Nutzers (nicht im Fenster der Werkbank)."""
    if not adresse.startswith(("http://", "https://")):
        return False
    if shutil.which("xdg-open"):
        try:
            subprocess.Popen(["xdg-open", adresse], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL, start_new_session=True)
            return True
        except OSError:
            pass
    import webbrowser
    return webbrowser.open(adresse)
