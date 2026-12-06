"""Der lokale Server der Werkbank: Oberfläche, API, Terminal-WebSocket. Nur Standardbibliothek.

Der Server kann Programme starten (ssh, nmap, eine Shell). Deshalb lauscht er nur auf 127.0.0.1 und
nimmt nichts ohne den Schlüssel an, den der Starter beim Öffnen des Fensters mitgibt:

- Der Schlüssel steht nur in `sitzung.json` (lesbar allein für den Besitzer) und in einem Cookie. Das Fenster
  bekommt ihn über einen Einmalcode in der Adresse (`/?einmal=…`), der nach dem ersten Aufruf verfällt –
  so verrät auch die Befehlszeile des Browsers nichts Dauerhaftes.
- Der Host-Kopf muss 127.0.0.1 oder localhost sein (Schutz vor DNS-Rebinding).
- Schreibende Anfragen und WebSockets müssen von der eigenen Seite stammen (Origin).
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import queue
import re
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from . import APP, stand as code_stand
from . import assistent, netz, paket, scan, system, verbinden, vorlagen, websocket, werkzeugkasten, writeup
from .speicher import Fehler, Speicher, daten_ordner, privat_schreiben
from .terminal import Verwaltung

STATIC = system.ORDNER / "static"
PORT = 8200
KOERPER_GRENZE = 2 * 1024 * 1024
TYPEN = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".mjs": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".png": "image/png",
         ".json": "application/json", ".ico": "image/x-icon"}

# Sekunden ohne offenes Fenster, bis sich der Server selbst beendet
LEERLAUF = 25             # nichts läuft mehr
LEERLAUF_MIT_ARBEIT = 600  # ein Terminal oder Scan läuft noch
LEERLAUF_START = 180      # nach dem Start hat sich noch nie ein Fenster gemeldet

GESPERRT = """<!doctype html><html lang="de"><meta charset="utf-8"><title>CTF-Werkbank</title>
<body style="font:16px/1.5 system-ui;background:#141c26;color:#e8edf2;max-width:34rem;margin:18vh auto;padding:0 1.5rem">
<h1 style="font-size:1.4rem">Die Werkbank ist abgeschlossen</h1>
<p>Diese Adresse funktioniert nur aus dem Fenster, das der Starter öffnet. Öffne die CTF-Werkbank
über ihr Symbol oder mit <code>python3 ctf-werkbank/starten.py</code>.</p></body></html>"""


class Ereignisse:
    """Verteilt Meldungen an alle offenen Fenster (Server-Sent Events)."""

    def __init__(self):
        self._kunden: set[queue.Queue] = set()
        self._sperre = threading.Lock()
        self.zuletzt = time.monotonic()
        self.je_gesehen = False

    def anmelden(self) -> queue.Queue:
        schlange: queue.Queue = queue.Queue(maxsize=500)
        with self._sperre:
            self._kunden.add(schlange)
            self.je_gesehen = True
        return schlange

    def abmelden(self, schlange: queue.Queue) -> None:
        with self._sperre:
            self._kunden.discard(schlange)
            self.zuletzt = time.monotonic()

    def anzahl(self) -> int:
        return len(self._kunden)

    def senden(self, name: str, daten) -> None:
        with self._sperre:
            for schlange in self._kunden:
                try:
                    schlange.put_nowait((name, daten))
                except queue.Full:
                    pass


class Zentrale:
    """Alles, was der Server zusammenhält."""

    def __init__(self, port: int, schluessel: str, ordner: Path | None = None):
        self.port = port
        self.schluessel = schluessel
        self.ordner = Path(ordner) if ordner else daten_ordner()
        self.speicher = Speicher(self.ordner)
        self.ereignisse = Ereignisse()
        self.terminals = Verwaltung(bei_aenderung=lambda: self.ereignisse.senden("terminals", self.terminals.liste()))
        self.scanner = scan.Scanner(self._scan_ablegen, self.ereignisse.senden)
        self.assistent = assistent.Assistent(self.ereignisse.senden, self.ordner / "assistent-arbeit")
        self.cookie = f"werkbank_{port}"
        self.erlaubte_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.erlaubte_herkunft = {f"http://{host}" for host in self.erlaubte_hosts}
        self.neu_starten = False
        self.server: ThreadingHTTPServer | None = None
        self.gestartet = time.monotonic()
        self._version = system.version()
        self.stand = code_stand()  # mit diesem Code läuft der Server
        self._einmal: dict[str, float] = {}
        self._einmal_sperre = threading.Lock()

    def einmalcode(self, gueltig: float = 60) -> str:
        """Ein Code, der genau einmal gegen das Cookie getauscht werden kann."""
        code = secrets.token_urlsafe(18)
        with self._einmal_sperre:
            jetzt = time.monotonic()
            self._einmal = {c: bis for c, bis in self._einmal.items() if bis > jetzt}
            self._einmal[code] = jetzt + gueltig
        return code

    def einloesen(self, code: str) -> bool:
        with self._einmal_sperre:
            bis = self._einmal.pop(code, None)
        return bis is not None and bis > time.monotonic()

    def _scan_ablegen(self, ziel_id: str, ergebnis: dict):
        """Scans aus dem Reiter „Werkzeuge“ gehören zu keinem Ziel und liegen in einer eigenen Liste."""
        if ziel_id == scan.FREI:
            self.speicher.freien_scan_ablegen(ergebnis)
            return None
        return self.speicher.scan_ablegen(ziel_id, ergebnis)

    def system(self) -> dict:
        return {"werkzeuge": system.werkzeuge(), "vpn": system.vpn(), "datei_waehlen": system.kann_datei_waehlen(),
                "assistent": assistent.zustand(), "interpreter": verbinden.interpreter_da(),
                # Liegt auf der Platte inzwischen anderer Code (git pull), braucht es einen Neustart.
                "veraltet": code_stand() != self.stand}

    def zustand(self) -> dict:
        daten = self.speicher.alles()
        return {"spiele": daten["spiele"], "einstellungen": daten["einstellungen"], "vorlagen": vorlagen.liste(),
                "profile": [{"kennung": k, "name": p["name"], "info": p["info"]} for k, p in scan.PROFILE.items()],
                "freie_scans": daten.get("freie_scans", []),
                "system": self.system(), "terminals": self.terminals.liste(), "scans": self.scanner.laufende(),
                "skripte": self.speicher.skripte(),
                "werkzeugkasten": werkzeugkasten.katalog(), "wortlisten": werkzeugkasten.wortlisten(),
                "version": self._version}

    def herunterfahren(self, neu: bool = False) -> None:
        self.neu_starten = neu
        if self.server:
            threading.Thread(target=self.server.shutdown, daemon=True).start()

    # -- Hintergrund ---------------------------------------------------------

    def waechter(self) -> None:
        """Meldet Änderungen am System (VPN an/aus, nmap installiert) und beendet den Server im Leerlauf."""
        bekannt = None
        while True:
            time.sleep(4)
            if self.ereignisse.anzahl():
                jetzt = self.system()
                if jetzt != bekannt:
                    bekannt = jetzt
                    self.ereignisse.senden("system", jetzt)
                continue
            arbeit = self.terminals.laufende() or self.scanner.laufende() or self.assistent.laeuft()
            if self.ereignisse.je_gesehen:
                still, grenze = time.monotonic() - self.ereignisse.zuletzt, LEERLAUF_MIT_ARBEIT if arbeit else LEERLAUF
            else:
                still, grenze = time.monotonic() - self.gestartet, LEERLAUF_START
            if still > grenze:
                self.herunterfahren()
                return


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def _zustand(z: Zentrale, m, daten):
    return z.zustand()


def _spiel_anlegen(z: Zentrale, m, daten):
    return {"spiel": z.speicher.spiel_anlegen(str(daten.get("vorlage", "")), daten.get("name"))}


def _spiel_aendern(z: Zentrale, m, daten):
    return {"spiel": z.speicher.spiel_aendern(m["spiel"], daten)}


def _spiel_loeschen(z: Zentrale, m, daten):
    z.speicher.spiel_loeschen(m["spiel"])
    return {"ok": True}


def _ziel_anlegen(z: Zentrale, m, daten):
    spiel, ziel = z.speicher.ziel_anlegen(m["spiel"], daten.get("name"))
    return {"spiel": spiel, "ziel_id": ziel["id"]}


def _ziel_aendern(z: Zentrale, m, daten):
    return {"spiel": z.speicher.ziel_aendern(m["ziel"], daten)}


def _ziel_loeschen(z: Zentrale, m, daten):
    return {"spiel": z.speicher.ziel_loeschen(m["ziel"])}


def _terminal_starten(z: Zentrale, m, daten):
    art = daten.get("art")
    mehr = {}
    if art == "shell":
        plan = verbinden.shell()
    elif art == "vpn":
        plan = verbinden.vpn(z.speicher.alles()["einstellungen"].get("vpn_datei", ""))
    elif art == "installieren":
        plan = verbinden.installieren(daten.get("pakete"), system.PAKETE)
    elif art == "skript":
        plan = verbinden.skript(z.speicher.skript(str(daten.get("skript_id", ""))), z.ordner)
    elif art == "claude-anmelden":
        plan = assistent.anmelden_plan()
    elif art == "werkzeug":
        plan = werkzeugkasten.bauen(daten.get("werkzeug_id"), daten.get("werte") or {}, z.ordner)
    elif art in ("ssh", "nc") and not daten.get("ziel_id"):
        # Reiter „Werkzeuge“: frei eingetippte Adresse, nichts wird gemerkt
        ziel = verbinden.frei(daten)
        if art == "ssh":
            plan = verbinden.ssh(ziel, z.ordner, wechselnd=True)
            plan["titel"] = f"{ziel['benutzer']}@{ziel['host']}"
        else:
            plan = verbinden.nc(ziel)
    elif art in ("ssh", "nc"):
        spiel, ziel = z.speicher.ziel(str(daten.get("ziel_id", "")))
        mehr["ziel_id"] = ziel["id"]
        if art == "ssh":
            if daten.get("port") not in (None, ""):
                ziel["port"] = verbinden.port_pruefen(daten["port"])
            plan = verbinden.ssh(ziel, z.ordner, wechselnd=not spiel.get("kette"))
            mehr.update(passwort=plan["passwort"], prompt=plan["prompt"])
        else:
            plan = verbinden.nc(ziel, daten.get("port"))
    else:
        raise Fehler("Diese Art von Terminal gibt es nicht.")
    try:
        sitzung = z.terminals.starten(plan["argv"], plan["titel"], art, **mehr)
    except RuntimeError as fehler:
        raise Fehler(str(fehler)) from None
    return {"terminal": sitzung.kurz()}


def _terminal_schliessen(z: Zentrale, m, daten):
    return {"ok": z.terminals.schliessen(m["terminal"])}


def _scan_starten(z: Zentrale, m, daten):
    profil, ohne_ping = str(daten.get("profil", "standard")), bool(daten.get("ohne_ping"))
    if not daten.get("ziel_id"):
        return {"lauf": z.scanner.starten(scan.FREI, str(daten.get("host") or ""), profil, ohne_ping)}
    spiel, ziel = z.speicher.ziel(str(daten.get("ziel_id", "")))
    if not spiel.get("scan", True):
        raise Fehler("Bei diesem Spiel sind Host und Port vorgegeben, ein Scan von außen ist nicht vorgesehen.")
    return {"lauf": z.scanner.starten(ziel["id"], ziel.get("host", ""), profil, ohne_ping)}


def _scan_abbrechen(z: Zentrale, m, daten):
    return {"ok": z.scanner.abbrechen(m["lauf"])}


def _scan_loeschen(z: Zentrale, m, daten):
    return {"spiel": z.speicher.scan_loeschen(m["ziel"], m["scan"])}


def _freien_scan_loeschen(z: Zentrale, m, daten):
    return {"freie_scans": z.speicher.freien_scan_loeschen(m["scan"])}


def _aufloesen(z: Zentrale, m, daten):
    return netz.aufloesen(str(daten.get("host") or ""))


def _abrufen(z: Zentrale, m, daten):
    return netz.abrufen(daten, z.port)


def _paket(z: Zentrale, m, daten):
    try:
        datei = paket.bauen()
    except OSError as fehler:
        raise Fehler(f"Das Paket ließ sich nicht schreiben: {fehler}") from None
    return {"datei": str(datei), "groesse": datei.stat().st_size}


def _oeffnen(z: Zentrale, m, daten):
    if daten.get("spiel_id"):
        adresse = z.speicher.spiel(str(daten["spiel_id"])).get("link", "")
    elif daten.get("adresse"):
        adresse = netz.anfrage_pruefen({"adresse": daten["adresse"]})["adresse"]
    elif not daten.get("ziel_id"):
        adresse = verbinden.adresse(verbinden.frei(daten), daten.get("port"), daten.get("https"))
    else:
        _, ziel = z.speicher.ziel(str(daten.get("ziel_id", "")))
        adresse = verbinden.adresse(ziel, daten.get("port"), daten.get("https"))
    if not system.im_browser_oeffnen(adresse):
        raise Fehler(f"Der Browser ließ sich nicht öffnen. Die Adresse ist {adresse}")
    return {"ok": True, "adresse": adresse}


def _skript_anlegen(z: Zentrale, m, daten):
    return {"skripte": z.speicher.skript_anlegen(daten)}


def _skript_aendern(z: Zentrale, m, daten):
    return {"skripte": z.speicher.skript_aendern(m["skript"], daten)}


def _skript_loeschen(z: Zentrale, m, daten):
    return {"skripte": z.speicher.skript_loeschen(m["skript"])}


def _assistent_fragen(z: Zentrale, m, daten):
    return {"lauf": z.assistent.fragen(str(daten.get("frage", "")))}


def _assistent_abbrechen(z: Zentrale, m, daten):
    return {"ok": z.assistent.abbrechen(m["lauf"])}


def _assistent_pruefen(z: Zentrale, m, daten):
    return {"assistent": assistent.anmeldung(z.ordner / "assistent-arbeit")}


def _einstellungen(z: Zentrale, m, daten):
    return {"einstellungen": z.speicher.einstellungen_aendern(daten)}


def _datei_waehlen(z: Zentrale, m, daten):
    pfad = system.datei_waehlen()
    if pfad:
        return {"einstellungen": z.speicher.einstellungen_aendern({"vpn_datei": pfad})}
    return {"einstellungen": z.speicher.alles()["einstellungen"]}


def _datei_oeffnen(z: Zentrale, m, daten):
    """Dateidialog, der den gewählten Pfad nur zurückgibt (für die Werkzeug-Formulare)."""
    wortliste = bool(daten.get("wortliste"))
    pfad = system.datei_waehlen("Wortliste wählen" if wortliste else "Datei wählen", "Alle Dateien | *", "*")
    return {"pfad": pfad}


def _hash_datei(z: Zentrale, m, daten):
    """Eingefügten Hash als Datei im Datenordner ablegen (für John/hashcat)."""
    return {"pfad": werkzeugkasten.hash_speichern(daten.get("text"), z.ordner)}


def _aktualisieren(z: Zentrale, m, daten):
    return system.aktualisieren()


def _neustart(z: Zentrale, m, daten):
    z.terminals.alle_schliessen()
    z.scanner.alle_abbrechen()
    z.assistent.alle_abbrechen()
    z.herunterfahren(neu=True)
    return {"ok": True}


def _einmalcode(z: Zentrale, m, daten):
    return {"code": z.einmalcode()}


def _beenden(z: Zentrale, m, daten):
    z.herunterfahren()
    return {"ok": True}


_ID = r"[0-9a-f]{8}"
ROUTEN = [(methode, re.compile(f"^{muster}$"), funktion) for methode, muster, funktion in (
    ("GET", r"/api/zustand", _zustand),
    ("POST", r"/api/spiele", _spiel_anlegen),
    ("PATCH", rf"/api/spiele/(?P<spiel>{_ID})", _spiel_aendern),
    ("DELETE", rf"/api/spiele/(?P<spiel>{_ID})", _spiel_loeschen),
    ("POST", rf"/api/spiele/(?P<spiel>{_ID})/ziele", _ziel_anlegen),
    ("PATCH", rf"/api/ziele/(?P<ziel>{_ID})", _ziel_aendern),
    ("DELETE", rf"/api/ziele/(?P<ziel>{_ID})", _ziel_loeschen),
    ("DELETE", rf"/api/ziele/(?P<ziel>{_ID})/scans/(?P<scan>{_ID})", _scan_loeschen),
    ("POST", r"/api/terminals", _terminal_starten),
    ("DELETE", rf"/api/terminals/(?P<terminal>{_ID})", _terminal_schliessen),
    ("POST", r"/api/scans", _scan_starten),
    ("POST", rf"/api/scans/(?P<lauf>{_ID})/abbrechen", _scan_abbrechen),
    ("DELETE", rf"/api/scans/frei/(?P<scan>{_ID})", _freien_scan_loeschen),
    ("POST", r"/api/aufloesen", _aufloesen),
    ("POST", r"/api/abrufen", _abrufen),
    ("POST", r"/api/paket", _paket),
    ("POST", r"/api/oeffnen", _oeffnen),
    ("POST", r"/api/einstellungen", _einstellungen),
    ("POST", r"/api/datei-waehlen", _datei_waehlen),
    ("POST", r"/api/datei-oeffnen", _datei_oeffnen),
    ("POST", r"/api/hash-datei", _hash_datei),
    ("POST", r"/api/aktualisieren", _aktualisieren),
    ("POST", r"/api/neustart", _neustart),
    ("POST", r"/api/beenden", _beenden),
    ("POST", r"/api/einmalcode", _einmalcode),
    ("POST", r"/api/skripte", _skript_anlegen),
    ("PATCH", rf"/api/skripte/(?P<skript>{_ID})", _skript_aendern),
    ("DELETE", rf"/api/skripte/(?P<skript>{_ID})", _skript_loeschen),
    ("POST", r"/api/assistent", _assistent_fragen),
    ("POST", r"/api/assistent/pruefen", _assistent_pruefen),
    ("POST", rf"/api/assistent/(?P<lauf>{_ID})/abbrechen", _assistent_abbrechen),
)]


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Werkbank"
    sys_version = ""

    @property
    def z(self) -> Zentrale:
        return self.server.zentrale  # type: ignore[attr-defined]

    def log_message(self, format, *args):  # noqa: A002 - Name von der Basisklasse vorgegeben
        pass

    # -- Antworten -----------------------------------------------------------

    def _antworten(self, status: int, koerper: bytes, typ: str, kopf: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(koerper)))
        self.send_header("Cache-Control", "no-store" if typ.startswith("application/json") else "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for name, wert in (kopf or {}).items():
            self.send_header(name, wert)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(koerper)

    def _json(self, status: int, daten) -> None:
        self._antworten(status, json.dumps(daten, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _fehler(self, status: int, text: str) -> None:
        if status in (403, 405):
            self.close_connection = True  # der Körper der Anfrage wurde nicht gelesen
        self._json(status, {"fehler": text})

    # -- Schutz --------------------------------------------------------------

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self.z.erlaubte_hosts

    def _herkunft_ok(self, noetig: bool) -> bool:
        herkunft = self.headers.get("Origin")
        if herkunft is None:
            return not noetig
        return herkunft in self.z.erlaubte_herkunft

    def _schluessel_ok(self) -> bool:
        kandidaten = [self.headers.get("X-Werkbank-Schluessel", "")]
        for teil in self.headers.get("Cookie", "").split(";"):
            name, _, wert = teil.strip().partition("=")
            if name == self.z.cookie:
                kandidaten.append(wert)
        return any(k and hmac.compare_digest(k.encode(), self.z.schluessel.encode()) for k in kandidaten)

    # -- Verteilen -----------------------------------------------------------

    def do_GET(self):
        self._bearbeiten()

    do_HEAD = do_POST = do_PATCH = do_DELETE = do_GET

    def _bearbeiten(self) -> None:
        try:
            self._verteilen()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _verteilen(self) -> None:
        teile = urlsplit(self.path)
        pfad = teile.path
        if not self._host_ok():
            self.close_connection = True
            return self._antworten(403, GESPERRT.encode(), "text/html; charset=utf-8")
        if pfad == "/api/kennung" and self.command == "GET":
            passt = self._schluessel_ok()  # ohne Schlüssel erfährt niemand mehr als den Namen der App
            return self._json(200, {"app": APP, "schluessel_passt": passt, **({"stand": self.z.stand} if passt else {})})
        if pfad == "/" and self.command == "GET" and "einmal" in parse_qs(teile.query):
            return self._anmelden(parse_qs(teile.query)["einmal"][0])
        if not self._schluessel_ok():
            if pfad.startswith(("/api/", "/ws/")):
                return self._fehler(403, "Die Werkbank ist abgeschlossen. Öffne sie über ihr Symbol.")
            return self._antworten(403, GESPERRT.encode(), "text/html; charset=utf-8")
        if not self._herkunft_ok(noetig=False):
            return self._fehler(403, "Diese Anfrage kommt nicht aus der Werkbank.")
        if pfad.startswith("/ws/terminal/") and self.command == "GET":
            return self._terminal(pfad.rsplit("/", 1)[1])
        if pfad == "/api/ereignisse" and self.command == "GET":
            return self._ereignisse()
        if self.command == "GET":
            treffer = re.match(rf"^/api/spiele/({_ID})/writeup$", pfad)
            if treffer:
                return self._writeup(treffer.group(1), parse_qs(teile.query).get("geheim") == ["1"])
        if pfad.startswith("/api/"):
            return self._api(pfad)
        if self.command in ("GET", "HEAD"):
            return self._datei(pfad)
        self._fehler(405, "Das geht hier nicht.")

    def _anmelden(self, code: str) -> None:
        if not self.z.einloesen(code):
            return self._antworten(403, GESPERRT.encode(), "text/html; charset=utf-8")
        self._antworten(303, b"", "text/plain", {
            "Location": "/",
            "Set-Cookie": f"{self.z.cookie}={self.z.schluessel}; Path=/; HttpOnly; SameSite=Strict",
        })

    def _koerper(self) -> dict:
        try:
            laenge = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            laenge = -1
        if laenge < 0 or laenge > KOERPER_GRENZE:
            self.close_connection = True
            raise Fehler("Die Anfrage ist zu groß.")
        if laenge == 0:
            return {}
        try:
            daten = json.loads(self.rfile.read(laenge).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise Fehler("Die Anfrage ist kein gültiges JSON.") from None
        if not isinstance(daten, dict):
            raise Fehler("Die Anfrage hat ein unerwartetes Format.")
        return daten

    def _api(self, pfad: str) -> None:
        try:
            daten = self._koerper() if self.command != "GET" else {}
            if self.command != "GET" and not self._herkunft_ok(noetig=not self.headers.get("X-Werkbank-Schluessel")):
                return self._fehler(403, "Diese Anfrage kommt nicht aus der Werkbank.")
            for methode, muster, funktion in ROUTEN:
                treffer = muster.match(pfad)
                if treffer and methode == self.command:
                    return self._json(200, funktion(self.z, treffer.groupdict(), daten))
            self._fehler(404, "Diese Adresse gibt es nicht.")
        except Fehler as fehler:
            self._fehler(400, str(fehler))

    def _datei(self, pfad: str) -> None:
        name = "index.html" if pfad == "/" else pfad.lstrip("/")
        datei = (STATIC / name).resolve()
        if STATIC.resolve() not in datei.parents or not datei.is_file():
            return self._antworten(404, b"Nicht gefunden", "text/plain; charset=utf-8")
        kopf = {}
        if datei.suffix == ".html":
            kopf["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                                               "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self._antworten(200, datei.read_bytes(), TYPEN.get(datei.suffix, "application/octet-stream"), kopf)

    def _writeup(self, spiel_id: str, geheim: bool) -> None:
        try:
            spiel = self.z.speicher.spiel(spiel_id)
        except Fehler as fehler:
            return self._fehler(404, str(fehler))
        name = re.sub(r"[^A-Za-z0-9_-]+", "-", spiel["name"]).strip("-").lower() or "writeup"
        self._antworten(200, writeup.bauen(spiel, geheim).encode("utf-8"), "text/markdown; charset=utf-8",
                        {"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}-writeup.md"})

    # -- Dauerverbindungen ---------------------------------------------------

    def _ereignisse(self) -> None:
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        schlange = self.z.ereignisse.anmelden()
        try:
            self.wfile.write(b": verbunden\n\n")
            while True:
                try:
                    name, daten = schlange.get(timeout=10)
                    self.wfile.write(f"event: {name}\ndata: {json.dumps(daten, ensure_ascii=False)}\n\n".encode("utf-8"))
                except queue.Empty:
                    self.wfile.write(b": wach\n\n")
        except OSError:
            pass
        finally:
            self.z.ereignisse.abmelden(schlange)

    def _terminal(self, sid: str) -> None:
        self.close_connection = True
        sitzung = self.z.terminals.holen(sid)
        schluessel = self.headers.get("Sec-WebSocket-Key")
        if sitzung is None:
            return self._fehler(404, "Dieses Terminal gibt es nicht mehr.")
        if not self._herkunft_ok(noetig=True) or not schluessel or self.headers.get("Upgrade", "").lower() != "websocket":
            return self._fehler(403, "Diese Verbindung kommt nicht aus der Werkbank.")
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", websocket.antwort_schluessel(schluessel))
        self.end_headers()
        ws = websocket.Verbindung(self.rfile, self.wfile)
        try:
            sitzung.zuschauen(ws)
            while True:
                art, daten = ws.empfangen()
                if art == websocket.BINAER:
                    sitzung.schreiben(daten)
                    continue
                try:
                    nachricht = json.loads(daten.decode("utf-8"))
                    if nachricht.get("typ") == "groesse":
                        sitzung.groesse(int(nachricht["spalten"]), int(nachricht["zeilen"]))
                    elif nachricht.get("typ") == "eingabe":
                        sitzung.schreiben(str(nachricht.get("text", "")).encode("utf-8"))
                except (ValueError, KeyError, TypeError, AttributeError):
                    pass
        except websocket.Zu:
            pass
        finally:
            sitzung.abmelden(ws)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def bauen(port: int, schluessel: str, ordner: Path | None = None) -> Server:
    """Server samt Zentrale, an 127.0.0.1 gebunden (Port 0 = irgendein freier, praktisch für Tests)."""
    server = Server(("127.0.0.1", port), Handler)
    zentrale = Zentrale(server.server_address[1], schluessel, ordner)
    zentrale.server = server
    server.zentrale = zentrale  # type: ignore[attr-defined]
    return server


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="werkbank", description="Server der CTF-Werkbank (normalerweise startet ihn starten.py).")
    p.add_argument("--port", type=int, default=int(os.environ.get("CTF_WERKBANK_PORT", PORT)))
    args = p.parse_args(argv)
    vom_starter = os.environ.pop("CTF_WERKBANK_SCHLUESSEL", None)  # nicht an nmap & Co. weitervererben
    schluessel = vom_starter or secrets.token_urlsafe(24)
    try:
        server = bauen(args.port, schluessel)
    except OSError as fehler:
        print(f"Port {args.port} ist nicht frei: {fehler}", file=sys.stderr)
        return 1
    z: Zentrale = server.zentrale  # type: ignore[attr-defined]
    sitzung = z.ordner / "sitzung.json"
    privat_schreiben(sitzung, json.dumps({"port": z.port, "pid": os.getpid(), "schluessel": schluessel}))
    if vom_starter:
        print(f"CTF-Werkbank läuft auf Port {z.port}.", flush=True)
    else:  # von Hand gestartet: eine Adresse zum Anklicken, zehn Minuten gültig
        print(f"CTF-Werkbank läuft: http://127.0.0.1:{z.port}/?einmal={z.einmalcode(600)}", flush=True)
    threading.Thread(target=z.waechter, daemon=True, name="waechter").start()
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        z.terminals.alle_schliessen()
        z.scanner.alle_abbrechen()
        z.assistent.alle_abbrechen()
        server.server_close()
        if not z.neu_starten:
            sitzung.unlink(missing_ok=True)
    if z.neu_starten:
        os.chdir(system.ORDNER)
        os.execve(sys.executable, [sys.executable, "-m", "werkbank", "--port", str(z.port)],
                  {**os.environ, "CTF_WERKBANK_SCHLUESSEL": schluessel})
    return 0
