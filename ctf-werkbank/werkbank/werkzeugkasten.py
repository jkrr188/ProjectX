"""Werkzeugkasten: installierte CTF-Tools über Formulare statt über die Kommandozeile.

Jedes Tool ist nur ein Datensatz – Felder und ein Bauplan. `bauen()` prüft die eingegebenen Werte streng
und setzt daraus eine Argumentliste zusammen. Nie eine Shell-Zeile, nie ein Argument ungeprüft. Ausgeführt
wird das Ganze in einem Terminal (Terminal-Art „werkzeug"), erst auf Knopfdruck und sichtbar.

Alle Tools hier arbeiten auf lokalen Dateien des Nutzers – für CTF-Übungsaufgaben, nicht gegen fremde
Systeme. Das `prog` jedes Tools muss in `system.PROGRAMME` stehen (daraus kommen „installiert?" und der
Installationsbefehl).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .speicher import Fehler

# Häufige Orte für Wortlisten unter Kali/Ubuntu. Nur die, die es wirklich gibt, werden angeboten.
_WORTLISTEN = [
    ("/usr/share/wordlists/rockyou.txt", "rockyou.txt (Standard)"),
    ("/usr/share/seclists/Passwords/Leaked-Databases/rockyou.txt", "rockyou.txt (SecLists)"),
    ("/usr/share/wordlists/fasttrack.txt", "fasttrack.txt (klein, schnell)"),
    ("/usr/share/wordlists/dirb/common.txt", "dirb/common.txt (Web)"),
    ("/usr/share/wordlists/dirb/big.txt", "dirb/big.txt (Web, groß)"),
    ("/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt", "dirbuster medium (Web)"),
    ("/usr/share/seclists/Discovery/Web-Content/common.txt", "SecLists Web common.txt"),
]

_TEXT_MUSTER = re.compile(r"^[^\x00\r\n]*$")  # kein NUL, kein Zeilenumbruch – sonst beliebige Zeichen


def wortlisten() -> list[dict]:
    """Die auf diesem Rechner vorhandenen Wortlisten, für die Auswahl im Formular."""
    return [{"pfad": pfad, "name": name} for pfad, name in _WORTLISTEN if Path(pfad).is_file()]


# -- Der Katalog --------------------------------------------------------------
# Feldarten: auswahl, schalter, zahl, datei, wortliste, text.
# Bauplan: "literal" | {"wahl": key} | {"wert": key, "praefix": "", "noetig": bool}

def _f(schluessel, art, label, **rest):
    return {"schluessel": schluessel, "art": art, "label": label, **rest}


_HASH_DATEI = _f("hashdatei", "datei", "Datei mit den Hashes", pflicht=True,
                 hinweis="Eine Textdatei, eine Zeile je Hash (so, wie die Aufgabe sie liefert).")

WERKZEUGE = [
    {
        "id": "john", "name": "John the Ripper", "prog": "john", "gruppe": "Krypto & Hashes",
        "wozu": "Hashes aus einer Datei gegen eine Wortliste prüfen.",
        "felder": [
            _HASH_DATEI,
            _f("format", "auswahl", "Hash-Format", standard="", optionen=[
                {"wert": "", "text": "automatisch erkennen", "args": []},
                {"wert": "raw-md5", "text": "raw-MD5", "args": ["--format=raw-md5"]},
                {"wert": "raw-sha1", "text": "raw-SHA1", "args": ["--format=raw-sha1"]},
                {"wert": "raw-sha256", "text": "raw-SHA256", "args": ["--format=raw-sha256"]},
                {"wert": "md5crypt", "text": "md5crypt ($1$)", "args": ["--format=md5crypt"]},
                {"wert": "sha512crypt", "text": "sha512crypt ($6$)", "args": ["--format=sha512crypt"]},
                {"wert": "bcrypt", "text": "bcrypt ($2$)", "args": ["--format=bcrypt"]},
                {"wert": "nt", "text": "NTLM", "args": ["--format=nt"]},
            ]),
            _f("wortliste", "wortliste", "Wortliste", pflicht=True),
        ],
        "bauplan": ["john", {"wahl": "format"}, {"wert": "wortliste", "praefix": "--wordlist="}, {"wert": "hashdatei"}],
    },
    {
        "id": "hashcat", "name": "hashcat", "prog": "hashcat", "gruppe": "Krypto & Hashes",
        "wozu": "Dasselbe mit der Grafikkarte – schneller bei großen Wortlisten.",
        "felder": [
            _HASH_DATEI,
            _f("modus", "auswahl", "Hash-Typ", standard="0", optionen=[
                {"wert": "0", "text": "MD5", "args": ["-m", "0"]},
                {"wert": "100", "text": "SHA1", "args": ["-m", "100"]},
                {"wert": "1400", "text": "SHA256", "args": ["-m", "1400"]},
                {"wert": "500", "text": "md5crypt ($1$)", "args": ["-m", "500"]},
                {"wert": "1800", "text": "sha512crypt ($6$)", "args": ["-m", "1800"]},
                {"wert": "3200", "text": "bcrypt ($2$)", "args": ["-m", "3200"]},
                {"wert": "1000", "text": "NTLM", "args": ["-m", "1000"]},
            ]),
            _f("wortliste", "wortliste", "Wortliste", pflicht=True),
            _f("optimiert", "schalter", "Optimierter Kernel (-O)", an=False, args=["-O"],
               hinweis="Schneller, aber begrenzt die Passwortlänge."),
        ],
        "bauplan": ["hashcat", {"wahl": "modus"}, "-a", "0", {"wahl": "optimiert"},
                    {"wert": "hashdatei"}, {"wert": "wortliste"}],
    },
    {
        "id": "file", "name": "Dateityp (file)", "prog": "file", "gruppe": "Dateien & Forensik",
        "wozu": "Erkennt am Inhalt, was eine Datei wirklich ist – egal, wie sie heißt.",
        "felder": [_f("datei", "datei", "Datei", pflicht=True)],
        "bauplan": ["file", {"wert": "datei"}],
    },
    {
        "id": "strings", "name": "Lesbare Zeichenketten (strings)", "prog": "strings", "gruppe": "Dateien & Forensik",
        "wozu": "Sucht lesbaren Text in einer Datei – oft steht die Flag einfach drin.",
        "felder": [
            _f("datei", "datei", "Datei", pflicht=True),
            _f("minlaenge", "zahl", "Mindestlänge", standard=4, min=1, max=50, flagge="-n",
               hinweis="Nur Zeichenketten ab dieser Länge."),
        ],
        "bauplan": ["strings", {"wert": "minlaenge"}, {"wert": "datei"}],
    },
    {
        "id": "binwalk", "name": "Eingebettete Dateien (binwalk)", "prog": "binwalk", "gruppe": "Dateien & Forensik",
        "wozu": "Findet versteckte Dateien in einer Datei und packt sie auf Wunsch aus.",
        "felder": [
            _f("datei", "datei", "Datei", pflicht=True),
            _f("auspacken", "schalter", "Gefundenes auspacken (-e)", an=False, args=["-e"]),
        ],
        "bauplan": ["binwalk", {"wahl": "auspacken"}, {"wert": "datei"}],
    },
    {
        "id": "exiftool", "name": "Metadaten (exiftool)", "prog": "exiftool", "gruppe": "Dateien & Forensik",
        "wozu": "Zeigt Metadaten von Bildern und Dokumenten – Kommentare, Autor, GPS.",
        "felder": [_f("datei", "datei", "Datei", pflicht=True)],
        "bauplan": ["exiftool", {"wert": "datei"}],
    },
    {
        "id": "7z-liste", "name": "Archiv ansehen (7z)", "prog": "7z", "gruppe": "Dateien & Forensik",
        "wozu": "Zeigt den Inhalt eines Archivs, ohne es auszupacken.",
        "felder": [_f("datei", "datei", "Archiv", pflicht=True)],
        "bauplan": ["7z", "l", {"wert": "datei"}],
    },
    {
        "id": "steghide", "name": "Stego auslesen (steghide)", "prog": "steghide", "gruppe": "Steganografie",
        "wozu": "Holt in JPEG oder WAV versteckte Daten heraus.",
        "felder": [
            _f("datei", "datei", "Trägerdatei (.jpg, .wav)", pflicht=True),
            _f("passwort", "text", "Passwort (falls nötig)", pflicht=False, max=128,
               hinweis="Leer lassen, wenn keins gesetzt ist – steghide fragt dann im Terminal."),
        ],
        "bauplan": ["steghide", "extract", "-sf", {"wert": "datei"}, {"wert": "passwort", "praefix": "-p", "trenne": True}],
    },
    {
        "id": "pngcheck", "name": "PNG prüfen (pngcheck)", "prog": "pngcheck", "gruppe": "Steganografie",
        "wozu": "Zeigt den Aufbau einer PNG-Datei – oft stecken Daten in Extra-Blöcken.",
        "felder": [_f("datei", "datei", "PNG-Datei", pflicht=True)],
        "bauplan": ["pngcheck", "-v", {"wert": "datei"}],
    },
    {
        "id": "checksec", "name": "Schutzmechanismen (checksec)", "prog": "checksec", "gruppe": "Binär & Reversing",
        "wozu": "Zeigt, welche Schutzmechanismen ein Programm hat (NX, PIE, Canary …).",
        "felder": [_f("datei", "datei", "Programmdatei", pflicht=True)],
        "bauplan": ["checksec", {"wert": "datei", "praefix": "--file="}],
    },
]

_NACH_ID = {w["id"]: w for w in WERKZEUGE}


def katalog() -> list[dict]:
    """Der Katalog für die Oberfläche: ohne Bauplan, dafür mit den Wortlisten, die es gibt."""
    aus = []
    for w in WERKZEUGE:
        aus.append({"id": w["id"], "name": w["name"], "prog": w["prog"], "gruppe": w["gruppe"],
                    "wozu": w["wozu"], "felder": w["felder"], "bauplan": w["bauplan"]})
    return aus


# -- Prüfen und bauen ---------------------------------------------------------

def _feld_wert(feld: dict, roh, daten_ordner: Path):
    """Prüft den eingegebenen Wert eines Feldes und gibt die Argument-Token zurück (eine Liste)."""
    art = feld["art"]
    schluessel = feld["schluessel"]
    label = feld["label"]

    if art in ("auswahl", "schalter"):
        if art == "schalter":
            return list(feld["args"]) if _wahr(roh) else []
        for option in feld["optionen"]:
            if option["wert"] == (roh if roh is not None else ""):
                return list(option["args"])
        raise Fehler(f"Für „{label}“ ist diese Auswahl nicht vorgesehen.")

    if art == "zahl":
        if roh in (None, ""):
            return []
        try:
            zahl = int(roh)
        except (TypeError, ValueError):
            raise Fehler(f"„{label}“ muss eine Zahl sein.") from None
        if not feld.get("min", 0) <= zahl <= feld.get("max", 10 ** 9):
            raise Fehler(f"„{label}“ muss zwischen {feld.get('min', 0)} und {feld.get('max')} liegen.")
        flagge = feld.get("flagge")
        return [flagge, str(zahl)] if flagge else [str(zahl)]

    if art in ("datei", "wortliste"):
        text = str(roh or "").strip()
        if not text:
            if feld.get("pflicht"):
                raise Fehler(f"Bei „{label}“ fehlt die Datei.")
            return []
        if art == "wortliste" and text in {pfad for pfad, _ in _WORTLISTEN}:
            pass  # bekannte Wortliste – trotzdem unten auf Vorhandensein prüfen
        pfad = Path(text).expanduser()
        if "\x00" in text or "\n" in text or "\r" in text:
            raise Fehler(f"Der Pfad bei „{label}“ enthält ungültige Zeichen.")
        if not pfad.is_file():
            raise Fehler(f"Die Datei bei „{label}“ gibt es nicht: {text}")
        return [str(pfad)]

    if art == "text":
        text = str(roh or "")
        if not text:
            if feld.get("pflicht"):
                raise Fehler(f"Bei „{label}“ fehlt eine Eingabe.")
            return []
        if len(text) > feld.get("max", 200) or not _TEXT_MUSTER.match(text):
            raise Fehler(f"„{label}“ enthält Zeichen, die hier nicht erlaubt sind.")
        return [text]

    raise Fehler("Unbekannte Feldart.")


def _wahr(roh) -> bool:
    return roh is True or str(roh).lower() in ("1", "true", "an", "ja")


def bauen(werkzeug_id: str, werte: dict, daten_ordner: Path) -> dict:
    """Baut aus geprüften Werten den Aufruf eines Tools. Gibt {argv, titel} für das Terminal zurück."""
    eintrag = _NACH_ID.get(str(werkzeug_id))
    if not eintrag:
        raise Fehler("Dieses Werkzeug gibt es nicht.")
    programm = shutil.which(eintrag["prog"])
    if not programm:
        raise Fehler(f"{eintrag['name']} ist nicht installiert. Hol es dir im Bereich Einrichtung.")
    if not isinstance(werte, dict):
        raise Fehler("Zu diesem Werkzeug kamen keine Eingaben an.")

    felder = {feld["schluessel"]: feld for feld in eintrag["felder"]}
    teile: dict[str, list[str]] = {}
    for schluessel, feld in felder.items():
        teile[schluessel] = _feld_wert(feld, werte.get(schluessel), daten_ordner)

    argv: list[str] = []
    for n, baustein in enumerate(eintrag["bauplan"]):
        if isinstance(baustein, str):
            if n == 0:
                argv.append(programm)  # das Programm selbst: der aufgelöste Pfad
            else:
                argv.append(baustein)
        elif "wahl" in baustein:
            argv.extend(teile.get(baustein["wahl"], []))
        elif "wert" in baustein:
            token = teile.get(baustein["wert"], [])
            if not token:
                continue
            praefix = baustein.get("praefix", "")
            if praefix and baustein.get("trenne"):
                argv.append(praefix)  # eigenes Token, z. B. "-p" vor dem Wert
                argv.extend(token)
            elif praefix:
                argv.append(praefix + token[0])  # in ein Token gezogen, z. B. "--wordlist=/pfad"
                argv.extend(token[1:])
            else:
                argv.extend(token)
    return {"argv": argv, "titel": eintrag["name"][:40]}
