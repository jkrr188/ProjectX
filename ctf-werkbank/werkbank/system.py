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

# Programm -> (Paket bei Ubuntu/Debian, Gruppe, wofür). Die ersten vier braucht die Werkbank selbst.
PROGRAMME = {
    "ssh": ("openssh-client", "Netzwerk", "Verbinden mit Levels und Maschinen"),
    "nc": ("netcat-openbsd", "Netzwerk", "Rohe Verbindung zu einem Port"),
    "nmap": ("nmap", "Netzwerk", "Portscan mit Diensten und Versionen"),
    "openvpn": ("openvpn", "Netzwerk", "VPN zu TryHackMe und HackTheBox"),
    "curl": ("curl", "Web", "Webseiten und APIs von der Kommandozeile abrufen"),
    "dig": ("dnsutils", "Netzwerk", "DNS-Einträge abfragen"),
    "whois": ("whois", "Netzwerk", "Wem gehört eine Domain"),
    "tshark": ("tshark", "Netzwerk", "Mitschnitte (pcap) lesen und filtern"),
    "gobuster": ("gobuster", "Web", "Versteckte Verzeichnisse und Dateien einer Übungsseite finden"),
    "whatweb": ("whatweb", "Web", "Technik hinter einer Webseite erkennen (Server, Framework, CMS)"),
    "file": ("file", "Dateien", "Dateityp am Inhalt erkennen"),
    "xxd": ("xxd", "Dateien", "Hexdump und zurück"),
    "binwalk": ("binwalk", "Dateien", "Eingebettete Dateien finden und auspacken"),
    "foremost": ("foremost", "Dateien", "Gelöschte und eingebettete Dateien herausschneiden"),
    "exiftool": ("libimage-exiftool-perl", "Dateien", "Metadaten von Bildern und Dokumenten"),
    "7z": ("p7zip-full", "Dateien", "Archive aller Art auspacken"),
    "steghide": ("steghide", "Stego", "Versteckte Daten in JPEG und WAV"),
    "pngcheck": ("pngcheck", "Stego", "PNG-Aufbau prüfen"),
    "sox": ("sox", "Stego", "Audio umwandeln und Spektrogramme zeichnen"),
    "strings": ("binutils", "Binär", "Lesbare Zeichenketten, objdump, readelf"),
    "gdb": ("gdb", "Binär", "Programme Schritt für Schritt ausführen"),
    "ltrace": ("ltrace", "Binär", "Bibliotheksaufrufe mitlesen"),
    "strace": ("strace", "Binär", "Systemaufrufe mitlesen"),
    "radare2": ("radare2", "Binär", "Disassembler für die Kommandozeile"),
    "checksec": ("checksec", "Binär", "Schutzmechanismen eines Programms anzeigen"),
    "openssl": ("openssl", "Krypto", "Schlüssel, Zertifikate, Ver- und Entschlüsseln"),
    "john": ("john", "Krypto", "Hashes aus Aufgaben gegen Wortlisten prüfen"),
    "hashcat": ("hashcat", "Krypto", "Dasselbe mit der Grafikkarte"),
    "python3": ("python3", "Skripte", "Eigene Lösungsskripte"),
    "git": ("git", "Skripte", "Aktualisieren der Werkbank"),
}
PAKETE = {paket for paket, _, _ in PROGRAMME.values()}
INSTALLIEREN = {name: f"sudo apt install {paket}" for name, (paket, _, _) in PROGRAMME.items()}


def werkzeuge() -> dict:
    ergebnis = {}
    for name, (paket, gruppe, wozu) in PROGRAMME.items():
        pfad = netcat() if name == "nc" else shutil.which(name) or (shutil.which("r2") if name == "radare2" else None)
        ergebnis[name] = {"da": bool(pfad), "installieren": INSTALLIEREN[name], "paket": paket, "gruppe": gruppe, "wozu": wozu}
    return ergebnis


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


def datei_waehlen(titel: str = "VPN-Datei wählen", filter_zenity: str = "OpenVPN | *.ovpn *.conf",
                  filter_kdialog: str = "*.ovpn *.conf") -> str | None:
    """Dateidialog des Desktops. None, wenn es keinen gibt oder abgebrochen wurde. Titel/Filter sind fest,
    kommen also nie ungeprüft aus einer Eingabe – nur aus dem Aufrufer hier im Code."""
    titel = titel if titel in _DIALOG_TITEL else "Datei wählen"
    for befehl in ([shutil.which("zenity"), "--file-selection", f"--title={titel}", f"--file-filter={filter_zenity}"],
                   [shutil.which("kdialog"), "--getopenfilename", str(Path.home()), filter_kdialog]):
        if befehl[0]:
            try:
                lauf = subprocess.run(befehl, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                return None
            return lauf.stdout.strip() or None
    return None


# Nur diese Titel sind erlaubt – so landet kein Text aus der Oberfläche im Dialog-Aufruf.
_DIALOG_TITEL = {"VPN-Datei wählen", "Datei wählen", "Wortliste wählen"}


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
