"""Spiele, Ziele, Notizen und Scans: eine JSON-Datei im Benutzerordner, nie im Repo."""

from __future__ import annotations

import copy
import json
import os
import secrets
import threading
import time
from pathlib import Path

from . import vorlagen

SCANS_JE_ZIEL = 5
VERBINDUNGEN = ("ssh", "nc", "web", "frei", "keine")
# Feld -> größte Länge
_TEXT_ZIEL = {"name": 120, "host": 255, "benutzer": 64, "passwort": 4096, "notizen": 200_000}
_TEXT_SPIEL = {"name": 80, "beschreibung": 400}


class Fehler(Exception):
    """Eine Eingabe passt nicht; der Text geht an die Oberfläche."""


def daten_ordner() -> Path:
    eigener = os.environ.get("CTF_WERKBANK_DATEN")
    if eigener:
        return Path(eigener)
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "ctf-werkbank"


def privat_schreiben(datei: Path, text: str) -> None:
    """Datei nur für den Besitzer lesbar schreiben, in einem Zug (erst daneben, dann umbenennen)."""
    datei.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    neben = datei.with_name(datei.name + ".neu")
    fd = os.open(neben, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(neben, datei)


def _kennung() -> str:
    return secrets.token_hex(4)


def _port(wert) -> int | None:
    if wert in (None, ""):
        return None
    try:
        port = int(wert)
    except (TypeError, ValueError):
        raise Fehler("Der Port muss eine Zahl sein.") from None
    if not 1 <= port <= 65535:
        raise Fehler("Der Port muss zwischen 1 und 65535 liegen.")
    return port


def _text(wert, laenge: int) -> str:
    if not isinstance(wert, str):
        raise Fehler("Hier wird Text erwartet.")
    return wert[:laenge]


def _flags(wert) -> list[dict]:
    if not isinstance(wert, list) or len(wert) > 30:
        raise Fehler("Die Flags haben ein unerwartetes Format.")
    flags = []
    for flag in wert:
        if not isinstance(flag, dict):
            raise Fehler("Die Flags haben ein unerwartetes Format.")
        flags.append({"name": _text(flag.get("name", ""), 80), "wert": _text(flag.get("wert", ""), 4096).strip()})
    return flags


class Speicher:
    def __init__(self, ordner: Path | None = None):
        self.ordner = Path(ordner) if ordner else daten_ordner()
        self.datei = self.ordner / "daten.json"
        self._sperre = threading.RLock()
        self.daten = self._laden()

    # -- Datei ---------------------------------------------------------------

    def _laden(self) -> dict:
        leer = {"version": 1, "spiele": [], "einstellungen": {}}
        try:
            daten = json.loads(self.datei.read_text(encoding="utf-8"))
            if not isinstance(daten, dict) or not isinstance(daten.get("spiele"), list):
                raise ValueError("unerwarteter Aufbau")
        except FileNotFoundError:
            return leer
        except (OSError, ValueError):
            # Nichts überschreiben, was sich vielleicht noch retten lässt
            try:
                self.datei.replace(self.datei.with_name(f"daten.kaputt-{int(time.time())}.json"))
            except OSError:
                pass
            return leer
        daten.setdefault("einstellungen", {})
        return daten

    def _sichern(self) -> None:
        privat_schreiben(self.datei, json.dumps(self.daten, ensure_ascii=False, indent=1))

    # -- Lesen ---------------------------------------------------------------

    def alles(self) -> dict:
        with self._sperre:
            return copy.deepcopy(self.daten)

    def _spiel(self, spiel_id: str) -> dict:
        for spiel in self.daten["spiele"]:
            if spiel["id"] == spiel_id:
                return spiel
        raise Fehler("Dieses Spiel gibt es nicht mehr.")

    def _ziel(self, ziel_id: str) -> tuple[dict, dict]:
        for spiel in self.daten["spiele"]:
            for ziel in spiel["ziele"]:
                if ziel["id"] == ziel_id:
                    return spiel, ziel
        raise Fehler("Dieses Ziel gibt es nicht mehr.")

    def spiel(self, spiel_id: str) -> dict:
        with self._sperre:
            return copy.deepcopy(self._spiel(spiel_id))

    def ziel(self, ziel_id: str) -> tuple[dict, dict]:
        with self._sperre:
            spiel, ziel = self._ziel(ziel_id)
            return copy.deepcopy(spiel), copy.deepcopy(ziel)

    # -- Spiele --------------------------------------------------------------

    def spiel_anlegen(self, vorlage: str, name: str | None = None) -> dict:
        spiel = vorlagen.bauen(vorlage)
        if spiel is None:
            raise Fehler("Diese Vorlage gibt es nicht.")
        with self._sperre:
            if spiel["kette"] and any(s.get("vorlage") == vorlage for s in self.daten["spiele"]):
                raise Fehler(f"{spiel['name']} ist schon in deiner Liste.")
            if name:
                spiel["name"] = _text(name, _TEXT_SPIEL["name"]).strip() or spiel["name"]
            spiel["id"] = _kennung()
            for ziel in spiel["ziele"]:
                ziel["id"] = _kennung()
                ziel["scans"] = []
            self.daten["spiele"].append(spiel)
            self._sichern()
            return copy.deepcopy(spiel)

    def spiel_aendern(self, spiel_id: str, felder: dict) -> dict:
        with self._sperre:
            spiel = self._spiel(spiel_id)
            for feld, laenge in _TEXT_SPIEL.items():
                if feld in felder:
                    spiel[feld] = _text(felder[feld], laenge).strip() or spiel[feld]
            self._sichern()
            return copy.deepcopy(spiel)

    def spiel_loeschen(self, spiel_id: str) -> None:
        with self._sperre:
            self.daten["spiele"].remove(self._spiel(spiel_id))
            self._sichern()

    # -- Ziele ---------------------------------------------------------------

    def ziel_anlegen(self, spiel_id: str, name: str | None = None) -> tuple[dict, dict]:
        with self._sperre:
            spiel = self._spiel(spiel_id)
            ziel = vorlagen.neues_ziel(spiel, _text(name, 120).strip() if name else None)
            ziel["id"] = _kennung()
            ziel["scans"] = []
            spiel["ziele"].append(ziel)
            self._sichern()
            return copy.deepcopy(spiel), copy.deepcopy(ziel)

    def ziel_aendern(self, ziel_id: str, felder: dict) -> dict:
        """Ändert Felder eines Ziels und gibt das ganze Spiel zurück.

        In einer Kette (OverTheWire) ist das gefundene Passwort das Login des nächsten Levels und wird
        dort eingetragen. Ein Ziel gilt als gelöst, sobald alle seine Flags ausgefüllt sind.
        """
        with self._sperre:
            spiel, ziel = self._ziel(ziel_id)
            for feld, laenge in _TEXT_ZIEL.items():
                if feld in felder:
                    wert = _text(felder[feld], laenge)
                    ziel[feld] = wert if feld in ("notizen", "passwort") else wert.strip()
            if "port" in felder:
                ziel["port"] = _port(felder["port"])
            if "verbindung" in felder:
                if felder["verbindung"] not in VERBINDUNGEN:
                    raise Fehler("Diese Verbindungsart gibt es nicht.")
                ziel["verbindung"] = felder["verbindung"]
            if "geloest" in felder:
                ziel["geloest"] = bool(felder["geloest"])
            if "flags" in felder:
                vorher = [f["wert"] for f in ziel["flags"]]
                ziel["flags"] = _flags(felder["flags"])
                jetzt = [f["wert"] for f in ziel["flags"]]
                if jetzt != vorher:
                    if jetzt and all(jetzt):
                        ziel["geloest"] = True
                    if spiel.get("kette") and jetzt and jetzt[0]:
                        stelle = spiel["ziele"].index(ziel)
                        if stelle + 1 < len(spiel["ziele"]):
                            spiel["ziele"][stelle + 1]["passwort"] = jetzt[0]
            self._sichern()
            return copy.deepcopy(spiel)

    def ziel_loeschen(self, ziel_id: str) -> dict:
        with self._sperre:
            spiel, ziel = self._ziel(ziel_id)
            spiel["ziele"].remove(ziel)
            self._sichern()
            return copy.deepcopy(spiel)

    # -- Scans ---------------------------------------------------------------

    def scan_ablegen(self, ziel_id: str, scan: dict) -> dict:
        """Hängt ein Scan-Ergebnis ans Ziel (neueste zuerst, die ältesten fallen heraus)."""
        with self._sperre:
            spiel, ziel = self._ziel(ziel_id)
            ziel["scans"] = [scan, *ziel.get("scans", [])][:SCANS_JE_ZIEL]
            self._sichern()
            return copy.deepcopy(spiel)

    def scan_loeschen(self, ziel_id: str, scan_id: str) -> dict:
        with self._sperre:
            spiel, ziel = self._ziel(ziel_id)
            ziel["scans"] = [s for s in ziel.get("scans", []) if s.get("id") != scan_id]
            self._sichern()
            return copy.deepcopy(spiel)

    def freien_scan_ablegen(self, scan: dict) -> list[dict]:
        """Scans aus dem Reiter „Werkzeuge“, die zu keinem Ziel gehören (neueste zuerst)."""
        with self._sperre:
            self.daten["freie_scans"] = [scan, *self.daten.get("freie_scans", [])][:SCANS_JE_ZIEL]
            self._sichern()
            return copy.deepcopy(self.daten["freie_scans"])

    def freien_scan_loeschen(self, scan_id: str) -> list[dict]:
        with self._sperre:
            self.daten["freie_scans"] = [s for s in self.daten.get("freie_scans", []) if s.get("id") != scan_id]
            self._sichern()
            return copy.deepcopy(self.daten["freie_scans"])

    # -- Eigene Skripte ------------------------------------------------------

    def _skript(self, skript_id: str) -> dict:
        for skript in self.daten.get("skripte", []):
            if skript["id"] == skript_id:
                return skript
        raise Fehler("Dieses Werkzeug gibt es nicht mehr.")

    def skripte(self) -> list[dict]:
        with self._sperre:
            return copy.deepcopy(self.daten.get("skripte", []))

    def skript(self, skript_id: str) -> dict:
        with self._sperre:
            return copy.deepcopy(self._skript(skript_id))

    def skript_anlegen(self, felder: dict) -> list[dict]:
        with self._sperre:
            liste = self.daten.setdefault("skripte", [])
            if len(liste) >= 100:
                raise Fehler("Mehr als hundert eigene Werkzeuge gehen nicht.")
            skript = {"id": _kennung(), "name": "", "interpreter": "bash", "code": "", "beschreibung": ""}
            self._skript_felder(skript, felder, neu=True)
            liste.append(skript)
            self._sichern()
            return copy.deepcopy(liste)

    def skript_aendern(self, skript_id: str, felder: dict) -> list[dict]:
        with self._sperre:
            self._skript_felder(self._skript(skript_id), felder)
            self._sichern()
            return copy.deepcopy(self.daten["skripte"])

    def skript_loeschen(self, skript_id: str) -> list[dict]:
        with self._sperre:
            self.daten["skripte"] = [s for s in self.daten.get("skripte", []) if s["id"] != skript_id]
            self._sichern()
            return copy.deepcopy(self.daten["skripte"])

    @staticmethod
    def _skript_felder(skript: dict, felder: dict, neu: bool = False) -> None:
        from .verbinden import INTERPRETER  # lokal, um einen Import-Ring zu vermeiden
        if "name" in felder:
            skript["name"] = _text(felder["name"], 80).strip()
        if "beschreibung" in felder:
            skript["beschreibung"] = _text(felder["beschreibung"], 200).strip()
        if "code" in felder:
            skript["code"] = _text(felder["code"], 200_000)
        if "interpreter" in felder:
            if felder["interpreter"] not in INTERPRETER:
                raise Fehler("Diese Sprache steht nicht zur Auswahl.")
            skript["interpreter"] = felder["interpreter"]
        if neu and not skript["name"]:
            skript["name"] = "Neues Werkzeug"

    # -- Einstellungen -------------------------------------------------------

    def einstellungen_aendern(self, felder: dict) -> dict:
        with self._sperre:
            if "vpn_datei" in felder:
                self.daten["einstellungen"]["vpn_datei"] = _text(felder["vpn_datei"], 1024).strip()
            self._sichern()
            return copy.deepcopy(self.daten["einstellungen"])
