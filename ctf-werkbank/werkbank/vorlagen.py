"""Vorlagen für Spiele: OverTheWire mit Host, Port und Benutzern, dazu freie Plattformen.

Hosts und Ports stehen auf den Seiten der Spiele (https://overthewire.org/wargames/). Ändert sich
dort etwas, lässt sich jedes Level in der App von Hand anpassen; neue Levels kommen über
„Level hinzufügen“ dazu.
"""

from __future__ import annotations

OTW = "https://overthewire.org/wargames/"

# kennung, Name, SSH-Port, Anzahl Levels, Beschreibung, Level 0 hat Benutzername als Passwort
_OTW_SSH = (
    ("bandit", "Bandit", 2220, 34, "Linux und die Kommandozeile von Grund auf. Der beste Einstieg.", True),
    ("leviathan", "Leviathan", 2223, 8, "Setuid-Programme untersuchen, ganz ohne Programmierkenntnisse.", True),
    ("krypton", "Krypton", 2231, 7, "Klassische Kryptografie: Caesar, Vigenère, Häufigkeitsanalyse.", False),
    ("narnia", "Narnia", 2226, 10, "Einstieg in Binary Exploitation, der Quelltext liegt bei.", True),
    ("behemoth", "Behemoth", 2221, 9, "Pufferüberläufe, Race Conditions und Rechteausweitung ohne Quelltext.", True),
    ("utumno", "Utumno", 2227, 9, "Schwierigere Binary Exploitation.", True),
    ("maze", "Maze", 2225, 10, "Exploitation und Reverse Engineering mit dem Debugger.", True),
    ("vortex", "Vortex", 2228, 27, "Lange gemischte Strecke von Netzwerk bis Exploitation.", False),
    ("manpage", "Manpage", 2224, 7, "Stolperfallen der C-Standardbibliothek.", True),
)

# Was ein neues Ziel auf einer freien Plattform mitbringt
_FREI = {
    "tryhackme": {
        "name": "TryHackMe",
        "beschreibung": "Räume mit eigener Maschine. Die Ziel-IP wechselt bei jedem Start des Raums.",
        "link": "https://tryhackme.com/",
        "einheit": "Raum",
        "neu": "Neuer Raum",
        "info": "Räume mit Ziel-IP, Scan und Flags",
        "flags": ["user.txt", "root.txt"],
    },
    "hackthebox": {
        "name": "HackTheBox",
        "beschreibung": "Maschinen und Challenges. Erreichbar über das VPN der Plattform.",
        "link": "https://app.hackthebox.com/",
        "einheit": "Maschine",
        "neu": "Neue Maschine",
        "info": "Maschinen mit Ziel-IP, Scan und Flags",
        "flags": ["user.txt", "root.txt"],
    },
    "picoctf": {
        "name": "picoCTF",
        "beschreibung": "Einzelne Aufgaben, oft mit einem Dienst, den man per Netcat erreicht.",
        "link": "https://play.picoctf.org/",
        "einheit": "Aufgabe",
        "neu": "Neue Aufgabe",
        "info": "Aufgaben mit Host, Port und Flag",
        "flags": ["Flag"],
    },
    "eigenes": {
        "name": "Eigene Ziele",
        "beschreibung": "Für alles andere: eigene Maschinen, Uni-CTFs, einzelne Wettbewerbe.",
        "link": "",
        "einheit": "Ziel",
        "neu": "Neues Ziel",
        "info": "Freie Ziele mit Scan und Flags",
        "flags": ["Flag"],
    },
}


def _level(name: str, **felder) -> dict:
    ziel = {"name": name, "host": "", "port": None, "benutzer": "", "passwort": "", "verbindung": "frei",
            "flags": [], "notizen": "", "geloest": False}
    ziel.update(felder)
    return ziel


def _otw_ssh(kennung: str, name: str, port: int, anzahl: int, beschreibung: str, erstes_passwort: bool) -> dict:
    host = f"{kennung}.labs.overthewire.org"
    ziele = []
    for n in range(anzahl):
        ziele.append(_level(f"Level {n}", host=host, port=port, benutzer=f"{kennung}{n}", verbindung="ssh",
                            passwort=f"{kennung}0" if n == 0 and erstes_passwort else "",
                            flags=[{"name": f"Passwort für Level {n + 1}", "wert": ""}]))
    if kennung == "krypton":
        ziele[0].update(verbindung="keine", benutzer="", port=None, host="",
                        notizen="Level 0 hat keinen Login. Auf der Krypton-Seite steht eine Base64-Zeichenkette; "
                                "dekodiert (Reiter „Kodierung“) ist sie das Passwort für krypton1.")
    if kennung == "vortex":
        ziele[0].update(verbindung="nc", benutzer="", port=5842,
                        notizen="Level 0 ist eine Netzwerk-Aufgabe auf Port 5842, kein SSH-Login. "
                                "Die Aufgabe steht auf der Vortex-Seite.")
    return {"vorlage": kennung, "name": name, "plattform": "overthewire", "beschreibung": beschreibung,
            "link": f"{OTW}{kennung}/", "kette": True, "scan": False, "einheit": "Level", "ziele": ziele}


def _natas() -> dict:
    ziele = [_level(f"Level {n}", host=f"natas{n}.natas.labs.overthewire.org", port=80, benutzer=f"natas{n}",
                    passwort="natas0" if n == 0 else "", verbindung="web",
                    flags=[{"name": f"Passwort für Level {n + 1}", "wert": ""}]) for n in range(35)]
    return {"vorlage": "natas", "name": "Natas", "plattform": "overthewire",
            "beschreibung": "Websicherheit auf der Serverseite. Jedes Level ist eine eigene Webseite mit Login.",
            "link": f"{OTW}natas/", "kette": True, "scan": False, "einheit": "Level", "ziele": ziele}


def _frei(kennung: str) -> dict:
    v = _FREI[kennung]
    return {"vorlage": kennung, "name": v["name"], "plattform": kennung, "beschreibung": v["beschreibung"],
            "link": v["link"], "kette": False, "scan": True, "einheit": v["einheit"], "ziele": []}


def bauen(kennung: str) -> dict | None:
    """Ein frisches Spiel aus der Vorlage (ohne IDs), oder None, wenn es die Vorlage nicht gibt."""
    if kennung == "natas":
        return _natas()
    if kennung in _FREI:
        return _frei(kennung)
    for zeile in _OTW_SSH:
        if zeile[0] == kennung:
            return _otw_ssh(*zeile)
    return None


def neues_ziel(spiel: dict, name: str | None = None) -> dict:
    """Ein leeres Ziel, passend zum Spiel (nächstes Level einer Kette oder ein neuer Raum)."""
    ziele = spiel.get("ziele", [])
    if spiel.get("kette"):
        n = len(ziele)
        vorlage = ziele[-1] if ziele else {}
        kennung = spiel.get("vorlage") or ""
        benutzer = f"{kennung}{n}" if vorlage.get("benutzer") else ""
        host = vorlage.get("host", "")
        if kennung == "natas":
            host = f"natas{n}.natas.labs.overthewire.org"
        return _level(name or f"Level {n}", host=host, port=vorlage.get("port"), benutzer=benutzer,
                      verbindung=vorlage.get("verbindung", "ssh"),
                      passwort=(vorlage.get("flags") or [{}])[0].get("wert", ""),
                      flags=[{"name": f"Passwort für Level {n + 1}", "wert": ""}])
    frei = _FREI.get(spiel.get("plattform"), _FREI["eigenes"])
    return _level(name or frei["neu"], flags=[{"name": flag, "wert": ""} for flag in frei["flags"]])


def liste() -> list[dict]:
    """Übersicht für den Dialog „Spiel hinzufügen“."""
    eintraege = [{"kennung": k, "name": n, "plattform": "overthewire", "beschreibung": b,
                  "info": f"{anzahl} Levels, SSH-Port {port}"} for k, n, port, anzahl, b, _ in _OTW_SSH]
    eintraege.insert(1, {"kennung": "natas", "name": "Natas", "plattform": "overthewire",
                         "beschreibung": _natas()["beschreibung"], "info": "35 Levels, im Browser"})
    for kennung, v in _FREI.items():
        eintraege.append({"kennung": kennung, "name": v["name"], "plattform": kennung,
                          "beschreibung": v["beschreibung"], "info": v["info"]})
    return eintraege
