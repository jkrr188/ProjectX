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
import time
from pathlib import Path

from .speicher import Fehler
from .verbinden import host_pruefen, port_pruefen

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


_HASH_DATEI = _f("hashdatei", "datei", "Datei mit den Hashes", pflicht=True, hash_einfuegen=True,
                 hinweis="Eine Textdatei, eine Zeile je Hash (so, wie die Aufgabe sie liefert).")

# Gemeinsame Zielfelder für die Web-Tools: Schema, Host, Port. Der Host wird in `_url()` streng geprüft.
_ZIEL_SCHEMA = _f("schema", "auswahl", "Schema", standard="http", optionen=[
    {"wert": "http", "text": "http", "args": []},
    {"wert": "https", "text": "https", "args": []},
])
_ZIEL_HOST = _f("host", "host", "Ziel-Host oder IP", pflicht=True,
                hinweis="Nur eigene oder Übungsziele (OverTheWire, TryHackMe …). Ein einzelner Rechner.")
_ZIEL_PORT = _f("port", "zahl", "Port (optional)", standard="", min=1, max=65535,
                hinweis="Leer lassen für 80 (http) bzw. 443 (https).")

WERKZEUGE = [
    {
        "id": "john", "name": "John the Ripper", "prog": "john", "gruppe": "Krypto & Hashes",
        "wozu": "Hashes aus einer Datei gegen eine Wortliste prüfen.",
        "felder": [
            _HASH_DATEI,
            _f("format", "auswahl", "Hash-Format", standard="", optionen=[
                {"wert": "", "text": "automatisch erkennen", "args": []},
                {"wert": "raw-md5", "text": "raw-MD5", "args": ["--format=raw-md5"]},
                {"wert": "raw-md4", "text": "raw-MD4", "args": ["--format=raw-md4"]},
                {"wert": "raw-sha1", "text": "raw-SHA1", "args": ["--format=raw-sha1"]},
                {"wert": "raw-sha224", "text": "raw-SHA224", "args": ["--format=raw-sha224"]},
                {"wert": "raw-sha256", "text": "raw-SHA256", "args": ["--format=raw-sha256"]},
                {"wert": "raw-sha384", "text": "raw-SHA384", "args": ["--format=raw-sha384"]},
                {"wert": "raw-sha512", "text": "raw-SHA512", "args": ["--format=raw-sha512"]},
                {"wert": "md5crypt", "text": "md5crypt ($1$, $apr1$)", "args": ["--format=md5crypt"]},
                {"wert": "sha256crypt", "text": "sha256crypt ($5$)", "args": ["--format=sha256crypt"]},
                {"wert": "sha512crypt", "text": "sha512crypt ($6$)", "args": ["--format=sha512crypt"]},
                {"wert": "bcrypt", "text": "bcrypt ($2$)", "args": ["--format=bcrypt"]},
                {"wert": "nt", "text": "NTLM", "args": ["--format=nt"]},
                {"wert": "lm", "text": "LM", "args": ["--format=lm"]},
                {"wert": "mysql", "text": "MySQL (alt, 16 Zeichen)", "args": ["--format=mysql"]},
                {"wert": "mysql-sha1", "text": "MySQL 4.1+ (*…)", "args": ["--format=mysql-sha1"]},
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
                {"wert": "900", "text": "MD4", "args": ["-m", "900"]},
                {"wert": "100", "text": "SHA1", "args": ["-m", "100"]},
                {"wert": "1300", "text": "SHA224", "args": ["-m", "1300"]},
                {"wert": "1400", "text": "SHA256", "args": ["-m", "1400"]},
                {"wert": "10800", "text": "SHA384", "args": ["-m", "10800"]},
                {"wert": "1700", "text": "SHA512", "args": ["-m", "1700"]},
                {"wert": "500", "text": "md5crypt ($1$)", "args": ["-m", "500"]},
                {"wert": "1600", "text": "Apache md5 ($apr1$)", "args": ["-m", "1600"]},
                {"wert": "7400", "text": "sha256crypt ($5$)", "args": ["-m", "7400"]},
                {"wert": "1800", "text": "sha512crypt ($6$)", "args": ["-m", "1800"]},
                {"wert": "3200", "text": "bcrypt ($2$)", "args": ["-m", "3200"]},
                {"wert": "1000", "text": "NTLM", "args": ["-m", "1000"]},
                {"wert": "3000", "text": "LM", "args": ["-m", "3000"]},
                {"wert": "200", "text": "MySQL (alt, 16 Zeichen)", "args": ["-m", "200"]},
                {"wert": "300", "text": "MySQL 4.1+ (*…)", "args": ["-m", "300"]},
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
    {
        "id": "xxd", "name": "Hexdump (xxd)", "prog": "xxd", "gruppe": "Dateien & Forensik",
        "wozu": "Zeigt eine Datei Byte für Byte als Hex – gut, um Köpfe und Muster zu lesen.",
        "felder": [
            _f("datei", "datei", "Datei", pflicht=True),
            _f("laenge", "zahl", "Nur die ersten N Bytes", standard=256, min=1, max=100000, flagge="-l",
               hinweis="Leer lassen für die ganze Datei."),
        ],
        "bauplan": ["xxd", {"wert": "laenge"}, {"wert": "datei"}],
    },
    {
        "id": "openssl-dgst", "name": "Prüfsumme (openssl)", "prog": "openssl", "gruppe": "Krypto & Hashes",
        "wozu": "Berechnet den Hash einer Datei – zum Vergleichen oder als Aufgaben-Eingabe.",
        "felder": [
            _f("datei", "datei", "Datei", pflicht=True),
            _f("algo", "auswahl", "Verfahren", standard="-sha256", optionen=[
                {"wert": "-sha256", "text": "SHA-256", "args": ["-sha256"]},
                {"wert": "-sha1", "text": "SHA-1", "args": ["-sha1"]},
                {"wert": "-md5", "text": "MD5", "args": ["-md5"]},
                {"wert": "-sha512", "text": "SHA-512", "args": ["-sha512"]},
            ]),
        ],
        "bauplan": ["openssl", "dgst", {"wahl": "algo"}, {"wert": "datei"}],
    },
    {
        "id": "gobuster", "name": "Verzeichnisse finden (gobuster)", "prog": "gobuster", "gruppe": "Web (Übungsziele)",
        "wozu": "Probiert Pfade aus einer Wortliste gegen einen Webserver und zeigt, was es gibt.",
        "felder": [
            _ZIEL_SCHEMA, _ZIEL_HOST, _ZIEL_PORT,
            _f("wortliste", "wortliste", "Wortliste", pflicht=True),
            _f("endungen", "text", "Endungen (optional)", pflicht=False, max=60, muster=r"^[A-Za-z0-9,._-]*$",
               hinweis="Komma-getrennt, z. B. php,txt,html."),
            _f("unsicher", "schalter", "Zertifikat nicht prüfen (-k)", an=True, args=["-k"],
               hinweis="Für Übungsmaschinen mit selbstsigniertem Zertifikat."),
        ],
        "bauplan": ["gobuster", "dir", "-u", {"url": {"schema": "schema", "host": "host", "port": "port"}},
                    "-w", {"wert": "wortliste"}, {"wert": "endungen", "praefix": "-x", "trenne": True},
                    {"wahl": "unsicher"}],
    },
    {
        "id": "whatweb", "name": "Technik erkennen (whatweb)", "prog": "whatweb", "gruppe": "Web (Übungsziele)",
        "wozu": "Erkennt Server, Framework und CMS einer Webseite – ein guter erster Blick.",
        "felder": [_ZIEL_SCHEMA, _ZIEL_HOST, _ZIEL_PORT],
        "bauplan": ["whatweb", {"url": {"schema": "schema", "host": "host", "port": "port"}}],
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
        wahl = roh if roh not in (None, "") else feld.get("standard", "")
        for option in feld["optionen"]:
            if option["wert"] == wahl:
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

    if art == "host":
        text = str(roh or "").strip()
        if not text:
            if feld.get("pflicht"):
                raise Fehler(f"Bei „{label}“ fehlt das Ziel.")
            return []
        return [host_pruefen(text)]  # genau ein Rechner, keine Bereiche/Optionen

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
        muster = re.compile(feld["muster"]) if feld.get("muster") else _TEXT_MUSTER
        if len(text) > feld.get("max", 200) or not muster.match(text):
            raise Fehler(f"„{label}“ enthält Zeichen, die hier nicht erlaubt sind.")
        return [text]

    raise Fehler("Unbekannte Feldart.")


def _wahr(roh) -> bool:
    return roh is True or str(roh).lower() in ("1", "true", "an", "ja")


HASH_HOECHSTENS = 65536


def hash_speichern(text, daten_ordner: Path) -> str:
    """Legt einen eingefügten Hash als Datei im Datenordner ab (hashes/), damit John/hashcat ihn lesen können.

    Schreibt nur dorthin, unter einem selbst gewählten Namen. Der Inhalt wird nie ausgeführt.
    """
    text = str(text or "").strip()
    if not text:
        raise Fehler("Es ist kein Hash eingefügt.")
    if len(text) > HASH_HOECHSTENS:
        raise Fehler("Das ist zu lang für eine Hash-Datei.")
    if "\x00" in text:
        raise Fehler("Der Text enthält ungültige Zeichen.")
    ordner = Path(daten_ordner) / "hashes"
    ordner.mkdir(parents=True, exist_ok=True, mode=0o700)
    stempel = time.strftime("%Y%m%d-%H%M%S")
    pfad = ordner / f"hash-{stempel}.txt"
    n = 2
    while pfad.exists():
        pfad = ordner / f"hash-{stempel}-{n}.txt"
        n += 1
    pfad.write_text(text + "\n", encoding="utf-8")
    pfad.chmod(0o600)
    return str(pfad)


def _url(spec: dict, werte: dict) -> str:
    """Baut aus Schema, geprüftem Host und optionalem Port eine Adresse wie http://10.10.34.7:8080/."""
    schema = str(werte.get(spec["schema"]) or "http")
    if schema not in ("http", "https"):
        raise Fehler("Das Schema muss http oder https sein.")
    host = host_pruefen(str(werte.get(spec["host"]) or ""))  # wirft, wenn leer oder kein einzelner Rechner
    adresse = f"{schema}://{host}"
    port = werte.get(spec.get("port"))
    if port not in (None, "", 0, "0"):
        adresse += f":{port_pruefen(port)}"
    return adresse + spec.get("pfad", "/")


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
        elif "url" in baustein:
            argv.append(_url(baustein["url"], werte))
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
