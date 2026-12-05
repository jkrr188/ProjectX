"""Skripte, Übungsblätter und Notizen pro Fach: speichern, Text extrahieren, durchsuchen.

Ablage (gehört ins Repo, damit Claude und die App alles in jeder Session haben):
    faecher/<fach>/material/skript/   Vorlesungsskripte
    faecher/<fach>/material/sheets/   Übungsblätter (und Lösungen)
    faecher/<fach>/material/notizen/  eigene Notizen, Zusammenfassungen

Der extrahierte Text wird in daten/cache/ zwischengespeichert (nicht im Repo).
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAECHER = ROOT / "faecher"
CACHE = ROOT / "daten" / "cache"
KATEGORIEN = ("skript", "sheets", "notizen")
ERLAUBT = {".pdf", ".txt", ".md", ".tex", ".c", ".h", ".py", ".png", ".jpg", ".jpeg"}
TEXT_ENDUNGEN = {".txt", ".md", ".tex", ".c", ".h", ".py"}


def _sicherer_name(name: str) -> str:
    name = Path(name).name
    name = re.sub(r"[^\w.\- äöüÄÖÜß()]+", "_", name).strip(" .")
    return name or "datei"


def fach_ordner(fach: str) -> Path:
    if not re.fullmatch(r"[a-z0-9_-]+", fach or "") or not (FAECHER / fach).is_dir():
        raise ValueError(f"Unbekanntes Fach: {fach}")
    return FAECHER / fach


def liste(fach: str) -> list[dict]:
    base = fach_ordner(fach) / "material"
    out = []
    for kat in KATEGORIEN:
        for f in sorted((base / kat).glob("*")) if (base / kat).is_dir() else []:
            if f.is_file() and f.suffix.lower() in ERLAUBT and not f.name.startswith("."):
                out.append({"kategorie": kat, "name": f.name, "pfad": f"{kat}/{f.name}", "groesse": f.stat().st_size,
                            "typ": f.suffix.lower().lstrip(".")})
    return out


def datei(fach: str, pfad: str) -> Path:
    base = (fach_ordner(fach) / "material").resolve()
    p = (base / pfad).resolve()
    if base not in p.parents or not p.is_file():
        raise FileNotFoundError(pfad)
    return p


def speichern(fach: str, kategorie: str, dateiname: str, daten: bytes) -> dict:
    if kategorie not in KATEGORIEN:
        raise ValueError("Kategorie muss skript, sheets oder notizen sein")
    name = _sicherer_name(dateiname)
    if Path(name).suffix.lower() not in ERLAUBT:
        raise ValueError(f"Dateityp nicht erlaubt ({', '.join(sorted(ERLAUBT))})")
    if len(daten) > 60 * 1024 * 1024:
        raise ValueError("Datei ist größer als 60 MB")
    ziel = fach_ordner(fach) / "material" / kategorie
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / name).write_bytes(daten)
    seiten(fach, f"{kategorie}/{name}")          # Text gleich extrahieren
    return {"kategorie": kategorie, "name": name, "pfad": f"{kategorie}/{name}"}


def seiten(fach: str, pfad: str) -> list[str]:
    """Text pro Seite (bei Textdateien: eine "Seite"). Mit Cache."""
    p = datei(fach, pfad)
    cache = CACHE / fach / (pfad.replace("/", "__") + ".json")
    stamp = p.stat().st_mtime
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if data.get("stamp") == stamp:
                return data["seiten"]
        except (json.JSONDecodeError, KeyError):
            pass
    if p.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(p))
            pages = [(pg.extract_text() or "") for pg in reader.pages]
        except Exception as exc:  # kaputte/verschlüsselte PDFs
            pages = [f"(Text konnte nicht gelesen werden: {exc})"]
    elif p.suffix.lower() in TEXT_ENDUNGEN:
        pages = [p.read_text(encoding="utf-8", errors="replace")]
    else:
        pages = []
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"stamp": stamp, "seiten": pages}, ensure_ascii=False), encoding="utf-8")
    return pages


# ---------------------------------------------------------------------------
# Suche (BM25 über Textabschnitte)
# ---------------------------------------------------------------------------

_STOP = set("der die das und oder ist sind ein eine einer eines zu von mit für auf im in den dem des nicht als auch es wir sie "
            "the a an of and or is are to in on for with be by this that it".split())


def _tokens(text: str) -> list[str]:
    text = text.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return [t for t in re.findall(r"[a-z0-9]{2,}", text) if t not in _STOP]


def _abschnitte(fach: str):
    for m in liste(fach):
        if m["typ"] not in ("pdf", "txt", "md", "tex", "c", "h", "py"):
            continue
        for nr, text in enumerate(seiten(fach, m["pfad"]), start=1):
            text = re.sub(r"[ \t]+", " ", text)
            for i in range(0, max(len(text), 1), 900):
                stueck = text[max(0, i - 150): i + 900]
                if stueck.strip():
                    yield {"datei": m["pfad"], "seite": nr, "text": stueck.strip()}


def suchen(fach: str, frage: str, k: int = 6) -> list[dict]:
    """Die k passendsten Textstellen zur Frage – mit Datei und Seite."""
    docs = list(_abschnitte(fach))
    if not docs:
        return []
    q = _tokens(frage)
    if not q:
        return []
    toks = [_tokens(d["text"]) for d in docs]
    df = Counter(t for ts in toks for t in set(ts))
    avg = sum(len(ts) for ts in toks) / len(toks)
    N = len(docs)
    # Deutsche Komposita: "pivotsuche" soll auch "spaltenpivotsuche" finden
    vokabular = set(df)
    passend = {t: {v for v in vokabular if v == t or (len(t) >= 4 and t in v)} for t in q}
    scores = []
    for d, ts in zip(docs, toks):
        tf = Counter(ts)
        s = 0.0
        for t in q:
            for v in passend[t]:
                if v in tf:
                    idf = math.log(1 + (N - df[v] + 0.5) / (df[v] + 0.5))
                    gewicht = 1.0 if v == t else 0.7
                    s += gewicht * idf * tf[v] * 2.2 / (tf[v] + 1.2 * (0.25 + 0.75 * len(ts) / avg))
        if s > 0:
            scores.append((s, d))
    scores.sort(key=lambda x: -x[0])
    return [{**d, "score": round(s, 2)} for s, d in scores[:k]]


def uebersicht(fach: str) -> str:
    """Kurzer Überblick über das Material (für die KI)."""
    teile = []
    for m in liste(fach):
        if m["typ"] == "pdf":
            n = len(seiten(fach, m["pfad"]))
            teile.append(f"- {m['pfad']} ({n} Seiten)")
        else:
            teile.append(f"- {m['pfad']}")
    return "\n".join(teile) or "(noch kein Material hochgeladen)"
