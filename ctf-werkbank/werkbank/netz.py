"""Kleine Netzwerk-Werkzeuge ohne fremde Programme: einen Namen auflösen, eine Webseite abrufen.

Wie überall gilt: genau ein Rechner, geprüfte Einzelteile, keine Shell.
"""

from __future__ import annotations

import base64
import http.client
import ipaddress
import re
import socket
import ssl
import time
from urllib.parse import quote, urlsplit

from .speicher import Fehler
from .verbinden import host_pruefen, port_pruefen

METHODEN = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
ANTWORT_GRENZE = 2_000_000
KOERPER_GRENZE = 200_000
FRIST = 15
_KOPF_NAME = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_`|~-]{1,64}$")
_ZEICHENSATZ = re.compile(r"charset=\"?([A-Za-z0-9._-]+)", re.I)
_NICHT_SETZBAR = {"content-length", "connection", "transfer-encoding"}


def aufloesen(host: str) -> dict:
    """Name zu Adressen, bei einer IP-Adresse umgekehrt zum Namen."""
    host = host_pruefen(host)
    ergebnis = {"host": host, "adressen": [], "namen": []}
    try:
        ipaddress.ip_address(host)
        ist_adresse = True
    except ValueError:
        ist_adresse = False
    if ist_adresse:
        try:
            name, weitere, _ = socket.gethostbyaddr(host)
            ergebnis["namen"] = list(dict.fromkeys([name, *weitere]))
        except OSError:
            pass
        ergebnis["adressen"] = [host]
        return ergebnis
    try:
        funde = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        raise Fehler(f"Der Name {host} lässt sich nicht auflösen.") from None
    ergebnis["adressen"] = list(dict.fromkeys(fund[4][0] for fund in funde))
    return ergebnis


def _kopfzeilen(wert) -> list[tuple[str, str]]:
    if wert in (None, ""):
        return []
    if not isinstance(wert, list) or len(wert) > 40:
        raise Fehler("Die Kopfzeilen haben ein unerwartetes Format.")
    zeilen = []
    for zeile in wert:
        if not isinstance(zeile, dict):
            raise Fehler("Die Kopfzeilen haben ein unerwartetes Format.")
        name, inhalt = str(zeile.get("name", "")).strip(), str(zeile.get("wert", "")).strip()
        if not name and not inhalt:
            continue
        if not _KOPF_NAME.match(name):
            raise Fehler(f"„{name}“ ist kein gültiger Name für eine Kopfzeile.")
        if name.lower() in _NICHT_SETZBAR:
            raise Fehler(f"{name} setzt die Werkbank selbst.")
        if len(inhalt) > 8000 or re.search(r"[\x00-\x08\x0a-\x1f\x7f]", inhalt):
            raise Fehler(f"Der Wert von {name} enthält Zeichen, die in einer Kopfzeile nicht erlaubt sind.")
        zeilen.append((name, inhalt))
    return zeilen


def anfrage_pruefen(anfrage: dict, eigener_port: int | None = None) -> dict:
    """Macht aus den Feldern der Oberfläche eine geprüfte Anfrage an genau einen Rechner."""
    adresse = str(anfrage.get("adresse") or "").strip()
    if not adresse:
        raise Fehler("Trag eine Adresse ein, zum Beispiel http://10.10.34.7/")
    if "://" not in adresse:
        adresse = "http://" + adresse
    if re.search(r"[\x00-\x20\x7f]", adresse):
        raise Fehler("Die Adresse enthält Leerzeichen oder Steuerzeichen.")
    try:
        teile = urlsplit(adresse)
        port = teile.port
    except ValueError:
        raise Fehler("Diese Adresse lässt sich nicht lesen.") from None
    if teile.scheme not in ("http", "https"):
        raise Fehler("Abrufen geht nur mit http und https.")
    if teile.username is not None or teile.password is not None:
        raise Fehler("Zugangsdaten gehören in die Felder Benutzer und Passwort, nicht in die Adresse.")
    https = teile.scheme == "https"
    host = host_pruefen(teile.hostname or "")
    port = port_pruefen(port or (443 if https else 80))
    if eigener_port and port == eigener_port and (host == "localhost" or _ist_eigene(host)):
        raise Fehler("Das ist die Werkbank selbst.")
    methode = str(anfrage.get("methode") or "GET").upper()
    if methode not in METHODEN:
        raise Fehler("Diese Methode kennt die Werkbank nicht.")
    pfad = quote(teile.path or "/", safe="/%:@!$&'()*+,;=-._~")
    if teile.query:
        pfad += "?" + quote(teile.query, safe="/%:@!$&'()*+,;=-._~?[]")
    kopf = _kopfzeilen(anfrage.get("kopf"))
    namen = {name.lower() for name, _ in kopf}
    koerper = anfrage.get("koerper") or ""
    if not isinstance(koerper, str) or len(koerper) > KOERPER_GRENZE:
        raise Fehler("Der Inhalt der Anfrage ist zu groß.")
    benutzer, passwort = str(anfrage.get("benutzer") or ""), str(anfrage.get("passwort") or "")
    if (benutzer or passwort) and "authorization" not in namen:
        if ":" in benutzer or re.search(r"[\x00-\x1f\x7f]", benutzer + passwort):
            raise Fehler("Benutzer oder Passwort enthalten Zeichen, die bei der Anmeldung nicht erlaubt sind.")
        kopf.append(("Authorization", "Basic " + base64.b64encode(f"{benutzer}:{passwort}".encode()).decode()))
    if "user-agent" not in namen:
        kopf.append(("User-Agent", "CTF-Werkbank"))
    if "accept-encoding" not in namen:
        kopf.append(("Accept-Encoding", "identity"))
    daten = koerper.encode("utf-8") if methode not in ("GET", "HEAD") or koerper else None
    if daten and "content-type" not in namen:
        kopf.append(("Content-Type", "application/x-www-form-urlencoded"))
    anzeige_host = f"[{host}]" if ":" in host else host
    standard = 443 if https else 80
    return {"https": https, "host": host, "port": port, "methode": methode, "pfad": pfad, "kopf": kopf, "koerper": daten,
            "pruefen": bool(anfrage.get("zertifikat_pruefen")),
            "adresse": f"{teile.scheme}://{anzeige_host}" + ("" if port == standard else f":{port}") + pfad}


def _ist_eigene(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def abrufen(anfrage: dict, eigener_port: int | None = None) -> dict:
    """Eine einzelne HTTP-Anfrage. Weiterleitungen werden gezeigt, nicht verfolgt."""
    plan = anfrage_pruefen(anfrage, eigener_port)
    beginn = time.monotonic()
    if plan["https"]:
        kontext = ssl.create_default_context()
        if not plan["pruefen"]:  # Übungsmaschinen haben fast nie ein gültiges Zertifikat
            kontext.check_hostname = False
            kontext.verify_mode = ssl.CERT_NONE
        verbindung = http.client.HTTPSConnection(plan["host"], plan["port"], timeout=FRIST, context=kontext)
    else:
        verbindung = http.client.HTTPConnection(plan["host"], plan["port"], timeout=FRIST)
    try:
        verbindung.putrequest(plan["methode"], plan["pfad"], skip_accept_encoding=True,
                              skip_host=any(name.lower() == "host" for name, _ in plan["kopf"]))
        for name, wert in plan["kopf"]:
            verbindung.putheader(name, wert.encode("utf-8"))
        if plan["koerper"] is not None:
            verbindung.putheader("Content-Length", str(len(plan["koerper"])))
        verbindung.endheaders(plan["koerper"])
        antwort = verbindung.getresponse()
        inhalt = antwort.read(ANTWORT_GRENZE + 1)
    except ssl.SSLCertVerificationError:
        raise Fehler("Das Zertifikat des Servers ist nicht gültig. Ohne „Zertifikat prüfen“ klappt der Abruf trotzdem.") from None
    except socket.gaierror:
        raise Fehler(f"Der Name {plan['host']} lässt sich nicht auflösen.") from None
    except (socket.timeout, TimeoutError):
        raise Fehler(f"{plan['host']} antwortet nicht innerhalb von {FRIST} Sekunden. Steht das VPN?") from None
    except ConnectionRefusedError:
        raise Fehler(f"{plan['host']} nimmt auf Port {plan['port']} keine Verbindung an.") from None
    except (OSError, http.client.HTTPException) as fehler:
        raise Fehler(f"Der Abruf ist gescheitert: {fehler}") from None
    finally:
        verbindung.close()
    abgeschnitten = len(inhalt) > ANTWORT_GRENZE
    inhalt = inhalt[:ANTWORT_GRENZE]
    typ = antwort.getheader("Content-Type", "")
    binaer = b"\x00" in inhalt[:4000]
    zeichensatz = _ZEICHENSATZ.search(typ)
    try:
        text = "" if binaer else inhalt.decode(zeichensatz.group(1) if zeichensatz else "utf-8", errors="replace")
    except LookupError:
        text = inhalt.decode("utf-8", errors="replace")
    return {"adresse": plan["adresse"], "methode": plan["methode"], "status": antwort.status, "grund": antwort.reason,
            "kopf": [{"name": name, "wert": wert} for name, wert in antwort.getheaders()],
            "typ": typ, "groesse": len(inhalt), "abgeschnitten": abgeschnitten, "binaer": binaer, "text": text,
            "anfang_hex": inhalt[:256].hex() if binaer else "", "dauer": round((time.monotonic() - beginn) * 1000)}
