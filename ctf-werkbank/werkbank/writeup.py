"""Aus Notizen, Flags und Scans eines Spiels ein Writeup in Markdown bauen."""

from __future__ import annotations

import time

from .verbinden import anzeige_ssh


def _zelle(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _verbindung(ziel: dict) -> str:
    art = ziel.get("verbindung")
    host, port = ziel.get("host"), ziel.get("port")
    if not host:
        return ""
    if art == "ssh":
        return anzeige_ssh(ziel)
    if art == "nc" and port:
        return f"nc {host} {port}"
    if art == "web":
        return f"http://{host}" + (f":{port}" if port not in (None, 80) else "")
    return host + (f":{port}" if port else "")


def bauen(spiel: dict, mit_geheimem: bool = False) -> str:
    """Markdown für ein Spiel. Passwörter und Flags stehen nur drin, wenn `mit_geheimem` gesetzt ist –
    die meisten Plattformen bitten darum, Lösungen nicht zu veröffentlichen."""
    ziele = spiel.get("ziele", [])
    geloest = sum(1 for z in ziele if z.get("geloest"))
    zeilen = [f"# {spiel['name']}", ""]
    if spiel.get("link"):
        zeilen += [f"<{spiel['link']}>", ""]
    zeilen += [f"{geloest} von {len(ziele)} gelöst, Stand {time.strftime('%d.%m.%Y')}.", ""]
    for ziel in ziele:
        notizen = (ziel.get("notizen") or "").strip()
        flags = [f for f in ziel.get("flags", []) if f.get("wert")]
        scans = [s for s in ziel.get("scans", []) if s.get("ports")]
        if not (notizen or flags or scans or ziel.get("geloest")):
            continue
        zeilen += [f"## {ziel['name']}" + (" (gelöst)" if ziel.get("geloest") else ""), ""]
        verbindung = _verbindung(ziel)
        if verbindung:
            zeilen += [f"Verbindung: `{verbindung}`", ""]
        if mit_geheimem:
            if ziel.get("passwort"):
                zeilen += [f"Passwort: `{ziel['passwort']}`", ""]
            for flag in flags:
                zeilen += [f"{flag.get('name') or 'Flag'}: `{flag['wert']}`", ""]
        if notizen:
            zeilen += [notizen, ""]
        if scans:
            scan = scans[0]
            zeilen += [f"Offene Ports ({scan.get('befehl') or 'Scan'}, {time.strftime('%d.%m.%Y', time.localtime(scan.get('zeit', 0)))}):",
                       "", "| Port | Zustand | Dienst | Version |", "|---|---|---|---|"]
            for port in scan["ports"]:
                zeilen.append(f"| {port['port']}/{port['protokoll']} | {_zelle(port['zustand'])} | {_zelle(port['dienst'])} | {_zelle(port['version'])} |")
            zeilen.append("")
    if len(zeilen) <= 6:
        zeilen += ["Noch keine Notizen.", ""]
    return "\n".join(zeilen)
