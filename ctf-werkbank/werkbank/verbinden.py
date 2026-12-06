"""Aus einem Ziel den Befehl bauen: ssh, Netcat, Browser-Adresse, lokale Shell, VPN.

Befehle entstehen immer als Argumentliste aus geprüften Einzelteilen, nie als Textzeile für eine Shell.
"""

from __future__ import annotations

import ipaddress
import os
import re
import shutil
from pathlib import Path

from .speicher import Fehler

_HOSTNAME = re.compile(r"^(?=.{1,253}$)([A-Za-z0-9_]([A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?)(\.[A-Za-z0-9_]([A-Za-z0-9_-]{0,61}[A-Za-z0-9_])?)*$")
_BENUTZER = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}$")


def host_pruefen(host: str) -> str:
    """Genau ein Rechner: Hostname oder IP-Adresse. Keine Bereiche, keine Optionen, keine Leerzeichen."""
    host = (host or "").strip()
    if not host:
        raise Fehler("Bei diesem Ziel fehlt der Host.")
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    # Ein Name, dessen letzter Teil keine Buchstaben hat (10.0.0.1-50), wäre für nmap ein Adressbereich
    if not _HOSTNAME.match(host) or not re.search(r"[A-Za-z]", host.rsplit(".", 1)[-1]):
        raise Fehler("Der Host muss ein einzelner Rechnername oder eine IP-Adresse sein, zum Beispiel 10.10.34.7.")
    return host


def port_pruefen(port) -> int:
    try:
        port = int(port)
    except (TypeError, ValueError):
        raise Fehler("Bei diesem Ziel fehlt der Port.") from None
    if not 1 <= port <= 65535:
        raise Fehler("Der Port muss zwischen 1 und 65535 liegen.")
    return port


def benutzer_pruefen(benutzer: str) -> str:
    benutzer = (benutzer or "").strip()
    if not benutzer:
        raise Fehler("Bei diesem Ziel fehlt der Benutzername.")
    if not _BENUTZER.match(benutzer):
        raise Fehler("Der Benutzername enthält Zeichen, die ssh nicht annimmt.")
    return benutzer


def netcat() -> str | None:
    return next((pfad for pfad in map(shutil.which, ("nc", "ncat", "netcat")) if pfad), None)


def ssh(ziel: dict, daten_ordner: Path, wechselnd: bool = False) -> dict:
    """ssh-Aufruf für ein Ziel.

    Die Werkbank führt eine eigene Liste bekannter Hosts, damit `~/.ssh/known_hosts` sauber bleibt.
    `wechselnd` ist für Plattformen, deren Maschinen sich eine IP teilen (TryHackMe, HackTheBox):
    dort würde ein gemerkter Schlüssel beim nächsten Raum nur eine Warnung auslösen.
    """
    if not shutil.which("ssh"):
        raise Fehler("ssh ist nicht installiert. Hol es mit: sudo apt install openssh-client")
    host = host_pruefen(ziel.get("host", ""))
    benutzer = benutzer_pruefen(ziel.get("benutzer", ""))
    port = port_pruefen(ziel.get("port") or 22)
    if wechselnd:
        merken = ["-o", "UserKnownHostsFile=/dev/null", "-o", "StrictHostKeyChecking=no", "-o", "LogLevel=ERROR"]
    else:
        daten_ordner.mkdir(parents=True, exist_ok=True)
        merken = ["-o", f"UserKnownHostsFile={daten_ordner / 'known_hosts'}", "-o", "StrictHostKeyChecking=accept-new"]
    argv = ["ssh", "-p", str(port), *merken, "-o", "PubkeyAuthentication=no" if ziel.get("passwort") else "PubkeyAuthentication=yes",
            f"{benutzer}@{host}"]
    return {"argv": argv, "titel": benutzer, "anzeige": anzeige_ssh(ziel),
            "passwort": ziel.get("passwort") or None, "prompt": f"{benutzer}@{host}'s password: "}


def anzeige_ssh(ziel: dict) -> str:
    """Der Befehl, wie man ihn selbst tippen würde (für die Oberfläche)."""
    port = ziel.get("port") or 22
    return f"ssh {ziel.get('benutzer') or 'benutzer'}@{ziel.get('host') or 'host'}" + (f" -p {port}" if port != 22 else "")


def nc(ziel: dict, port=None) -> dict:
    programm = netcat()
    if not programm:
        raise Fehler("Netcat ist nicht installiert. Hol es mit: sudo apt install netcat-openbsd")
    host = host_pruefen(ziel.get("host", ""))
    port = port_pruefen(port if port not in (None, "") else ziel.get("port"))
    return {"argv": [programm, "-v", host, str(port)], "titel": f"nc {host}:{port}"}


def adresse(ziel: dict, port=None, https: bool | None = None) -> str:
    """http(s)-Adresse eines Ziels für den Browser."""
    host = host_pruefen(ziel.get("host", ""))
    port = port_pruefen(port if port not in (None, "") else (ziel.get("port") or 80))
    if https is None:
        https = port in (443, 8443)
    if ":" in host:
        host = f"[{host}]"
    standard = 443 if https else 80
    return f"{'https' if https else 'http'}://{host}" + ("" if port == standard else f":{port}") + "/"


def shell() -> dict:
    programm = os.environ.get("SHELL") or ""
    if not (programm and Path(programm).exists()):
        programm = shutil.which("bash") or "/bin/sh"
    return {"argv": [programm, "-i"], "titel": "Shell"}


# Erlaubte Sprachen für eigene Skripte: Programm -> (Endung, angezeigter Name).
INTERPRETER = {
    "bash": (".sh", "Bash"), "sh": (".sh", "sh"), "python3": (".py", "Python"),
    "node": (".js", "Node.js"), "perl": (".pl", "Perl"), "ruby": (".rb", "Ruby"), "php": (".php", "PHP"),
}


def interpreter_da() -> dict:
    """Welche der erlaubten Sprachen auf diesem Rechner installiert sind."""
    return {name: {"name": anzeige, "da": bool(shutil.which(name))} for name, (_, anzeige) in INTERPRETER.items()}


def skript(skript: dict, daten_ordner: Path) -> dict:
    """Ein eigenes Skript in einem Terminal ausführen. Der Code landet in einer Datei, der Aufruf ist
    eine feste Argumentliste [Interpreter, Datei] – keine Shell-Zeile, keine Argumente von außen."""
    name = skript.get("interpreter")
    if name not in INTERPRETER:
        raise Fehler("Diese Sprache steht nicht zur Auswahl.")
    programm = shutil.which(name)
    if not programm:
        raise Fehler(f"{INTERPRETER[name][1]} ist nicht installiert. Hol es dir über die Paketverwaltung deines Systems.")
    endung = INTERPRETER[name][0]
    ordner = Path(daten_ordner) / "skripte"
    ordner.mkdir(parents=True, exist_ok=True, mode=0o700)
    datei = ordner / f"{skript['id']}{endung}"
    fd = os.open(datei, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o700)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(skript.get("code") or "")
    titel = skript.get("name") or "Skript"
    return {"argv": [programm, str(datei)], "titel": titel[:40]}


def vpn(datei: str) -> dict:
    """OpenVPN mit der Konfigurationsdatei der Plattform. Fragt im Terminal nach dem sudo-Passwort."""
    if not shutil.which("openvpn"):
        raise Fehler("OpenVPN ist nicht installiert. Hol es mit: sudo apt install openvpn")
    if not shutil.which("sudo"):
        raise Fehler("sudo fehlt, damit lässt sich OpenVPN hier nicht starten.")
    pfad = Path(datei or "").expanduser()
    if not datei or pfad.suffix.lower() not in (".ovpn", ".conf") or not pfad.is_file():
        raise Fehler("Wähle erst deine VPN-Datei aus (die .ovpn-Datei von der Plattform).")
    return {"argv": ["sudo", "openvpn", "--config", str(pfad.resolve())], "titel": "VPN"}


def frei(daten: dict) -> dict:
    """Ein Ziel aus frei eingetippten Angaben (Reiter „Werkzeuge“), geprüft wie ein gespeichertes."""
    ziel = {"host": host_pruefen(str(daten.get("host") or "")), "port": None, "benutzer": "", "passwort": ""}
    if daten.get("port") not in (None, ""):
        ziel["port"] = port_pruefen(daten["port"])
    if daten.get("benutzer"):
        ziel["benutzer"] = benutzer_pruefen(str(daten["benutzer"]))
    return ziel


def installieren(pakete, bekannt: set[str]) -> dict:
    """`sudo apt install …` für Pakete aus der festen Liste der Werkbank. Fragt im Terminal nach dem sudo-Passwort."""
    if not isinstance(pakete, list) or not pakete or len(pakete) > 40:
        raise Fehler("Wähle erst aus, was installiert werden soll.")
    if any(not isinstance(paket, str) or paket not in bekannt for paket in pakete):
        raise Fehler("Die Werkbank installiert nur Programme aus ihrer eigenen Liste.")
    if not (shutil.which("apt") and shutil.which("sudo")):
        raise Fehler("Hier gibt es kein apt. Installiere die Programme mit der Paketverwaltung deines Systems.")
    return {"argv": ["sudo", "apt", "install", *sorted(set(pakete))], "titel": "Installieren"}
