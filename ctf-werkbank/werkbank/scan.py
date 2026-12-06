"""Portscan eines einzelnen Ziels: nmap im Hintergrund, Ergebnis als Tabelle.

Ohne nmap gibt es einen eingebauten Schnellscan (TCP-Verbindungsversuche auf die üblichen Ports),
damit die Werkbank auch frisch installiert etwas zeigt.
"""

from __future__ import annotations

import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .speicher import Fehler
from .verbinden import host_pruefen

PROFILE = {
    "schnell": {"name": "Schnell", "info": "100 häufige Ports", "args": ["-F"]},
    "standard": {"name": "Standard", "info": "1000 Ports, Versionen", "args": ["-sV"]},
    "gruendlich": {"name": "Gründlich", "info": "dazu Standard-Skripte", "args": ["-sC", "-sV"]},
    "alle": {"name": "Alle Ports", "info": "1 bis 65535", "args": ["-p-"]},
}

# Für den eingebauten Schnellscan
UEBLICHE_PORTS = (21, 22, 23, 25, 53, 79, 80, 81, 88, 110, 111, 113, 119, 135, 139, 143, 389, 443, 445, 465, 512, 513,
                  514, 587, 631, 636, 873, 993, 995, 1080, 1099, 1337, 1433, 1521, 1883, 2049, 2121, 2222, 2375, 3000,
                  3128, 3306, 3389, 4444, 5000, 5432, 5601, 5900, 5985, 6379, 6667, 7001, 8000, 8008, 8080, 8081, 8443,
                  8888, 9000, 9001, 9090, 9200, 9999, 10000, 11211, 27017, 31337)

FREI = "frei"  # Kennung für Scans ohne gespeichertes Ziel (Reiter „Werkzeuge“)

_FORTSCHRITT = re.compile(r"About ([0-9.]+)% done")


def befehl(host: str, profil: str, ohne_ping: bool, ausgabe: str) -> list[str]:
    if profil not in PROFILE:
        raise Fehler("Dieses Scan-Profil gibt es nicht.")
    return ["nmap", "-T4", *PROFILE[profil]["args"], *(["-Pn"] if ohne_ping else []), "--stats-every", "2s",
            "-oX", ausgabe, "--", host_pruefen(host)]


def xml_lesen(text: str) -> dict:
    """Liest die XML-Ausgabe von nmap: erreichbar?, Ports mit Zustand, Dienst, Version und Skript-Ausgaben."""
    wurzel = ET.fromstring(text)
    ergebnis = {"erreichbar": False, "adresse": "", "ports": []}
    host = wurzel.find("host")
    if host is None:
        return ergebnis
    status = host.find("status")
    ergebnis["erreichbar"] = status is not None and status.get("state") == "up"
    adresse = host.find("address")
    ergebnis["adresse"] = adresse.get("addr", "") if adresse is not None else ""
    for port in host.iterfind("ports/port"):
        zustand = port.find("state")
        dienst = port.find("service")
        version = ""
        if dienst is not None:
            version = " ".join(t for t in (dienst.get("product"), dienst.get("version"), dienst.get("extrainfo")) if t)
        name = dienst.get("name", "") if dienst is not None else ""
        if dienst is not None and dienst.get("tunnel") == "ssl":
            name = "https" if name == "http" else f"ssl/{name}"
        ergebnis["ports"].append({
            "port": int(port.get("portid", "0")),
            "protokoll": port.get("protocol", "tcp"),
            "zustand": zustand.get("state", "") if zustand is not None else "",
            "dienst": name,
            "version": version,
            "skripte": [{"name": s.get("id", ""), "ausgabe": (s.get("output") or "").strip()[:4000]}
                        for s in port.iterfind("script")],
        })
    return ergebnis


def _versuch(host: str, port: int, frist: float) -> bool:
    try:
        with socket.create_connection((host, port), timeout=frist):
            return True
    except OSError:
        return False


def schnellscan(host: str, ports=None, frist: float = 1.0, fortschritt=None, abbruch=None) -> dict:
    """Eingebauter Ersatz ohne nmap: welche der üblichen TCP-Ports nehmen eine Verbindung an?"""
    host = host_pruefen(host)
    ports = UEBLICHE_PORTS if ports is None else ports
    try:
        socket.getaddrinfo(host, None)
    except OSError:
        raise Fehler(f"Der Name {host} lässt sich nicht auflösen.") from None
    offen = []
    fertig = 0
    with ThreadPoolExecutor(max_workers=32) as becken:
        for port, ist_offen in zip(ports, becken.map(lambda p: (abbruch is None or not abbruch()) and _versuch(host, p, frist), ports)):
            fertig += 1
            if fortschritt:
                fortschritt(100 * fertig / len(ports))
            if ist_offen:
                try:
                    dienst = socket.getservbyport(port, "tcp")
                except OSError:
                    dienst = ""
                offen.append({"port": port, "protokoll": "tcp", "zustand": "open", "dienst": dienst, "version": "", "skripte": []})
    return {"erreichbar": bool(offen), "adresse": host, "ports": offen}


class Lauf:
    """Ein laufender Scan."""

    def __init__(self, ziel_id: str, host: str, profil: str, ohne_ping: bool):
        self.id = secrets.token_hex(4)
        self.ziel_id = ziel_id
        self.host = host_pruefen(host)
        self.profil = profil
        self.ohne_ping = ohne_ping
        self.prozent = 0.0
        self.abgebrochen = False
        self.proc: subprocess.Popen | None = None
        self.beginn = time.time()

    def kurz(self) -> dict:
        return {"id": self.id, "ziel_id": self.ziel_id, "host": self.host, "profil": self.profil,
                "prozent": round(self.prozent, 1), "seit": int(self.beginn)}


class Scanner:
    def __init__(self, ablegen, melden):
        """`ablegen(ziel_id, scan)` speichert das Ergebnis, `melden(ereignis, daten)` informiert die Oberfläche."""
        self._ablegen = ablegen
        self._melden = melden
        self._laeufe: dict[str, Lauf] = {}
        self._sperre = threading.Lock()

    def laufende(self) -> list[dict]:
        return [lauf.kurz() for lauf in self._laeufe.values()]

    def starten(self, ziel_id: str, host: str, profil: str = "standard", ohne_ping: bool = False) -> dict:
        if profil not in PROFILE:
            raise Fehler("Dieses Scan-Profil gibt es nicht.")
        with self._sperre:
            if any(lauf.ziel_id == ziel_id for lauf in self._laeufe.values()):
                raise Fehler("Für dieses Ziel läuft schon ein Scan.")
            if len(self._laeufe) >= 3:
                raise Fehler("Es laufen schon drei Scans. Warte, bis einer fertig ist.")
            lauf = Lauf(ziel_id, host, profil, ohne_ping)
            self._laeufe[lauf.id] = lauf
        threading.Thread(target=self._ausfuehren, args=(lauf,), daemon=True, name=f"scan-{lauf.id}").start()
        return lauf.kurz()

    def abbrechen(self, lauf_id: str) -> bool:
        lauf = self._laeufe.get(lauf_id)
        if lauf is None:
            return False
        lauf.abgebrochen = True
        if lauf.proc and lauf.proc.poll() is None:
            lauf.proc.terminate()
        return True

    def alle_abbrechen(self) -> None:
        for lauf_id in list(self._laeufe):
            self.abbrechen(lauf_id)

    def _ausfuehren(self, lauf: Lauf) -> None:
        scan = {"id": lauf.id, "zeit": int(lauf.beginn), "host": lauf.host, "profil": lauf.profil,
                "ohne_ping": lauf.ohne_ping, "werkzeug": "nmap", "befehl": "", "ports": [], "erreichbar": False,
                "fehler": "", "dauer": 0}
        try:
            if shutil.which("nmap"):
                self._mit_nmap(lauf, scan)
            else:
                scan["werkzeug"] = "eingebaut"
                scan["befehl"] = f"eingebauter Schnellscan, {len(UEBLICHE_PORTS)} übliche Ports"
                scan.update(schnellscan(lauf.host, fortschritt=lambda p: self._fortschritt(lauf, p),
                                        abbruch=lambda: lauf.abgebrochen))
        except Fehler as fehler:
            scan["fehler"] = str(fehler)
        except Exception as fehler:  # ein Scan darf den Server nie mitreißen
            scan["fehler"] = f"Der Scan ist gescheitert: {fehler}"
        if lauf.abgebrochen:
            scan["fehler"] = "Abgebrochen."
        scan["dauer"] = round(time.time() - lauf.beginn, 1)
        with self._sperre:
            self._laeufe.pop(lauf.id, None)
        spiel = None
        try:
            spiel = self._ablegen(lauf.ziel_id, scan)
        except Fehler:
            pass  # das Ziel wurde inzwischen gelöscht
        self._melden("scan", {"lauf": lauf.kurz(), "fertig": True, "scan": scan, "spiel": spiel})

    def _fortschritt(self, lauf: Lauf, prozent: float) -> None:
        if prozent - lauf.prozent >= 1 or prozent >= 100:
            lauf.prozent = prozent
            self._melden("scan", {"lauf": lauf.kurz(), "fertig": False})

    def _mit_nmap(self, lauf: Lauf, scan: dict) -> None:
        with tempfile.TemporaryDirectory(prefix="werkbank-scan-") as ordner:
            ausgabe = str(Path(ordner) / "scan.xml")
            argv = befehl(lauf.host, lauf.profil, lauf.ohne_ping, ausgabe)
            scan["befehl"] = " ".join(a for a in argv if a not in ("--stats-every", "2s", "-oX", ausgabe, "--"))
            lauf.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                         text=True, errors="replace")
            letzte = []
            for zeile in lauf.proc.stdout:
                treffer = _FORTSCHRITT.search(zeile)
                if treffer:
                    self._fortschritt(lauf, float(treffer.group(1)))
                elif zeile.strip():
                    letzte = (letzte + [zeile.strip()])[-4:]
            code = lauf.proc.wait()
            if lauf.abgebrochen:
                return
            try:
                scan.update(xml_lesen(Path(ausgabe).read_text(encoding="utf-8", errors="replace")))
            except (OSError, ET.ParseError):
                raise Fehler("nmap hat kein lesbares Ergebnis geliefert: " + " ".join(letzte)[:400]) from None
            if code != 0:
                raise Fehler("nmap meldet einen Fehler: " + " ".join(letzte)[:400])
            if not scan["erreichbar"] and not lauf.ohne_ping:
                scan["fehler"] = ("Das Ziel antwortet nicht auf Ping. Viele CTF-Maschinen blocken das: "
                                  "Schalte „Ping überspringen“ ein und scanne noch einmal.")
