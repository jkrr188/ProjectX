"""Karteikarten mit Wiederholung im Abstand (vereinfachtes SM-2) und Lernfortschritt.

Gespeichert in daten/fortschritt.json (persönlich, nicht im Repo).
Bewertung einer Karte: 0 = nochmal, 1 = schwer, 2 = gut, 3 = leicht.
"""

from __future__ import annotations

import datetime as dt
import json
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATEI = ROOT / "daten" / "fortschritt.json"
_lock = threading.Lock()


def heute() -> str:
    return dt.date.today().isoformat()


def _laden() -> dict:
    try:
        return json.loads(DATEI.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {"karten": {}, "versuche": [], "tage": [], "klausuren": []}


def _speichern(data: dict) -> None:
    DATEI.parent.mkdir(parents=True, exist_ok=True)
    tmp = DATEI.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(DATEI)


def _tag_merken(data: dict) -> None:
    if heute() not in data["tage"]:
        data["tage"].append(heute())
        data["tage"] = data["tage"][-400:]


def karte_bewerten(fach: str, karte: str, note: int) -> dict:
    """Nächsten Termin einer Karte berechnen (SM-2-artig)."""
    with _lock:
        data = _laden()
        key = f"{fach}:{karte}"
        k = data["karten"].get(key, {"ef": 2.5, "intervall": 0, "wdh": 0})
        note = max(0, min(3, int(note)))
        if note == 0:
            k["wdh"], k["intervall"] = 0, 0
        else:
            k["wdh"] += 1
            if k["wdh"] == 1:
                k["intervall"] = 1 if note < 3 else 3
            elif k["wdh"] == 2:
                k["intervall"] = 3 if note < 3 else 6
            else:
                faktor = {1: 1.2, 2: k["ef"], 3: k["ef"] * 1.3}[note]
                k["intervall"] = max(1, round(k["intervall"] * faktor))
        k["ef"] = max(1.3, k["ef"] + {0: -0.3, 1: -0.15, 2: 0.0, 3: 0.1}[note])
        k["faellig"] = (dt.date.today() + dt.timedelta(days=k["intervall"])).isoformat()
        k["zuletzt"] = heute()
        data["karten"][key] = k
        _tag_merken(data)
        _speichern(data)
        return k


def faellige(fach: str, karten_ids: list[str], neu_pro_tag: int = 15) -> dict:
    """Welche Karten sind heute dran? Neue Karten nur bis zum Tageslimit."""
    data = _laden()
    t = heute()
    faellig, neu = [], []
    neu_heute = sum(1 for key, k in data["karten"].items() if key.startswith(fach + ":") and k.get("wdh") == 1 and k.get("zuletzt") == t)
    for kid in karten_ids:
        k = data["karten"].get(f"{fach}:{kid}")
        if k is None:
            neu.append(kid)
        elif k.get("faellig", t) <= t:
            faellig.append(kid)
    return {"faellig": faellig, "neu": neu[: max(0, neu_pro_tag - neu_heute)], "neu_gesamt": len(neu)}


def _fehler_merken(data: dict, fach: str, aufgabe: str, seed, richtig: bool) -> None:
    """Fehler-Wiederholung: Falsches kommt nach 10 Minuten wieder, dann am nächsten Tag; zweimal richtig = erledigt."""
    fehler = data.setdefault("fehler", {})
    key = f"{fach}|{aufgabe}|{seed if seed is not None else ''}"
    jetzt = dt.datetime.now()
    if not richtig:
        fehler[key] = {"fach": fach, "aufgabe": aufgabe, "seed": seed, "stufe": 0,
                       "faellig": (jetzt + dt.timedelta(minutes=10)).isoformat(timespec="seconds")}
    elif key in fehler and fehler[key]["faellig"] <= jetzt.isoformat(timespec="seconds"):
        fehler[key]["stufe"] += 1
        if fehler[key]["stufe"] >= 2:
            del fehler[key]
        else:
            fehler[key]["faellig"] = (jetzt.date() + dt.timedelta(days=1)).isoformat() + "T00:00:00"
    if len(fehler) > 400:
        for k in sorted(fehler, key=lambda k: fehler[k]["faellig"])[:len(fehler) - 400]:
            del fehler[k]


def fehler_liste(fach: str | None = None, nur_faellige: bool = True) -> list[dict]:
    jetzt = dt.datetime.now().isoformat(timespec="seconds")
    alle = [f for f in _laden().get("fehler", {}).values() if fach is None or f["fach"] == fach]
    return sorted((f for f in alle if not nur_faellige or f["faellig"] <= jetzt), key=lambda f: f["faellig"])


def _knapp(wert, grenze: int = 600):
    """Antworten klein halten: kurze Werte unverändert, lange als gekürzten Text."""
    roh = wert if isinstance(wert, str) else json.dumps(wert, ensure_ascii=False)
    if len(roh) <= grenze:
        return wert
    return roh[: grenze - 1] + "…"


def versuch(fach: str, aufgabe: str, thema: str, richtig: bool, seed=None, wieder: bool = False, **details) -> None:
    """Einen Versuch merken. details (optional, für den Bericht an Claude): antwort, meldung, quelle,
    probeklausur, fehler = [{teil|schritt, antwort, gezeigt}] bei geführten Aufgaben."""
    with _lock:
        data = _laden()
        if wieder and aufgabe:
            _fehler_merken(data, fach, aufgabe, seed, bool(richtig))
        eintrag = {"zeit": dt.datetime.now().isoformat(timespec="seconds"), "fach": fach, "aufgabe": aufgabe,
                   "thema": thema, "richtig": bool(richtig)}
        if seed is not None:
            eintrag["seed"] = seed
        for k, v in details.items():
            if v is None or v is False or (isinstance(v, (str, list)) and not v):
                continue  # Antwort 0 (erste Option) bleibt erhalten
            if k == "antwort":
                v = _knapp(v)
            elif k == "meldung":
                v = str(v)[:300]
            elif k == "fehler":
                v = [{kk: (_knapp(vv, 300) if kk == "antwort" else vv) for kk, vv in f.items() if kk in ("teil", "schritt", "antwort", "gezeigt")}
                     for f in v[:20] if isinstance(f, dict)]
            eintrag[k] = v
        data["versuche"].append(eintrag)
        data["versuche"] = data["versuche"][-8000:]
        _tag_merken(data)
        _speichern(data)


def blatt_status(fach: str, aufgabe: str, status: str) -> None:
    """Status einer Sheet-Aufgabe von Hand setzen: '' (offen), geloest, unsicher, vorrechnen."""
    if status not in ("", "geloest", "unsicher", "vorrechnen"):
        raise ValueError("Unbekannter Status")
    with _lock:
        data = _laden()
        blatt = data.setdefault("blatt", {})
        if status:
            blatt[f"{fach}:{aufgabe}"] = status
        else:
            blatt.pop(f"{fach}:{aufgabe}", None)
        _speichern(data)


def klausur_speichern(fach: str, punkte: float, maximum: float, minuten: int, bloecke: list) -> dict:
    """Ergebnis einer Probeklausur merken."""
    with _lock:
        data = _laden()
        eintrag = {"zeit": dt.datetime.now().isoformat(timespec="seconds"), "fach": fach, "punkte": punkte, "max": maximum,
                   "minuten": minuten, "bloecke": [{k: b.get(k) for k in ("titel", "punkte", "max")} for b in bloecke if isinstance(b, dict)]}
        data.setdefault("klausuren", []).append(eintrag)
        data["klausuren"] = data["klausuren"][-100:]
        _tag_merken(data)
        _speichern(data)
        return eintrag


def serie(data: dict | None = None) -> int:
    """Wie viele Tage in Folge wurde gelernt?"""
    data = data or _laden()
    tage = set(data["tage"])
    n, d = 0, dt.date.today()
    if d.isoformat() not in tage:
        d -= dt.timedelta(days=1)
    while d.isoformat() in tage:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def statistik(fach: str | None = None) -> dict:
    data = _laden()
    vs = [v for v in data["versuche"] if fach is None or v["fach"] == fach]
    themen: dict[str, dict] = {}
    for v in vs:
        t = themen.setdefault(v["thema"] or "Sonstiges", {"versuche": 0, "richtig": 0, "letzte": []})
        t["versuche"] += 1
        t["richtig"] += v["richtig"]
        t["letzte"] = (t["letzte"] + [v["richtig"]])[-10:]
    for t in themen.values():
        t["quote"] = round(100 * sum(t["letzte"]) / len(t["letzte"])) if t["letzte"] else 0
    pro_aufgabe: dict[str, dict] = {}
    for v in vs:
        a = pro_aufgabe.setdefault(v["aufgabe"], {"versuche": 0, "richtig": 0})
        a["versuche"] += 1
        a["richtig"] += v["richtig"]
    karten = {k: v for k, v in data["karten"].items() if fach is None or k.startswith(fach + ":")}
    heute_ = heute()
    # Nur heute: damit der Tagesplan zählt, was seit heute früh geschafft ist
    pro_aufgabe_heute: dict[str, dict] = {}
    for v in vs:
        if v["zeit"].startswith(heute_):
            a = pro_aufgabe_heute.setdefault(v["aufgabe"], {"versuche": 0, "richtig": 0})
            a["versuche"] += 1
            a["richtig"] += v["richtig"]
    return {
        "versuche": len(vs), "richtig": sum(v["richtig"] for v in vs),
        "heute": sum(1 for v in vs if v["zeit"].startswith(heute_)),
        "themen": themen,
        "schwach": sorted((name for name, t in themen.items() if t["versuche"] >= 3), key=lambda n: themen[n]["quote"])[:3],
        "karten_gelernt": len(karten), "karten_faellig": sum(1 for k in karten.values() if k.get("faellig", heute_) <= heute_),
        "serie": serie(data),
        "aufgaben": pro_aufgabe,
        "aufgaben_heute": pro_aufgabe_heute,
        # [Aufgabe, Uhrzeit, richtig] – damit ein Tagesplan Ziele erst ab einer Uhrzeit zählen kann
        "versuche_heute": [[v["aufgabe"], v["zeit"][11:19], bool(v["richtig"])] for v in vs if v["zeit"].startswith(heute_)],
        "fehler": {"faellig": len(fehler_liste(fach)), "gesamt": len(fehler_liste(fach, False))},
        "blatt": {k.split(":", 1)[1]: v for k, v in data.get("blatt", {}).items() if fach is None or k.startswith(fach + ":")},
        "klausuren": [k for k in data.get("klausuren", []) if fach is None or k["fach"] == fach][-10:],
    }
