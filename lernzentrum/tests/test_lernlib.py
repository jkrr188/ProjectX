"""Tests für die lernlib und alle Inhalte.

    python tests/test_lernlib.py        (ohne pytest)
    python -m pytest tests              (mit pytest)

Prüft u. a.: Jeder Generator akzeptiert seine eigene Lösung und lehnt Unsinn ab;
jede Sheet-Aufgabe mit Auto-Check akzeptiert ihre Musterlösung; C-Vorlagen scheitern,
C-Musterlösungen bestehen alle Tests ohne Speicherfehler.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import sympy as sp  # noqa: E402

from lernlib import aufgaben, automaten, linalg, pruefen  # noqa: E402
from lernlib.form import SYMBOLS  # noqa: E402

SEEDS = 12


def _richtige_antwort(a: dict):
    c = a["check"]
    t = c["typ"]
    if "beispiel" in c:
        return c["beispiel"]
    if t == "schritte":
        return {"alle": [_richtige_antwort({"check": tc, "loesung": ""}) for tc in c["teile"]]}
    if t == "konvergenz":
        kid, k = next((kid, k) for kid, k in c["kriterien"].items() if k["passt"])
        wert = k.get("wert") or ("5" if k["bereich"][1] == "oo" else k["bereich"][1])
        return {"kriterium": kid, "wert": wert, "ergebnis": c["ergebnis"]}
    if t == "terme":
        return c["felder"]
    if t == "zahl":
        return c["wert"]
    if t in ("vektor", "menge"):
        return "; ".join(c["werte"])
    if t == "matrix":
        return c["werte"]
    if t == "matrizen":
        return c["matrizen"]
    if t == "ausdruck":
        return c["wert"]
    if t == "stammfunktion":
        x = SYMBOLS["x"]
        return str(sp.integrate(sp.sympify(c["f"], locals={"x": x}), x))
    if t == "auswahl":
        return c["richtig"]
    if t == "felder":
        return c["felder"]
    if t == "automat":
        return a.get("loesung_automat", c["referenz"])
    if t == "regex":
        return re.search(r"`([^`]+)`", a["loesung"]).group(1)
    if t == "c":
        return a["loesung_code"]
    raise AssertionError(f"kein Testfall für {t}")


def _falsche_antwort(a: dict):
    c = a["check"]
    t = c["typ"]
    return {
        "zahl": "123457", "vektor": ", ".join(["99"] * len(c.get("werte", []))), "menge": ", ".join(["99"] * len(c.get("werte", []))),
        "ausdruck": "x^7 + 13", "stammfunktion": "x^7 + 13", "regex": "a", "intervall": "(-oo, 1234) ∪ {99999}",
        "logik": "A ∧ ¬A", "schranke": "0.0001", "n_von_eps": "1",
    }.get(t) or {
        "terme": lambda: {k: "x^7 + 13" for k in c["felder"]},
        "schritte": lambda: {"alle": [_falsche_antwort({"check": tc, "eingabe": {"optionen": ["?"] * 6}}) for tc in c["teile"]]},
        "konvergenz": lambda: {"kriterium": next(k for k, v in c["kriterien"].items() if not v["passt"]), "wert": "123",
                               "ergebnis": "divergent" if c["ergebnis"] != "divergent" else "absolut"},
        "matrix": lambda: [["99"] * len(r) for r in c["werte"]],
        "matrizen": lambda: {k: [["99"] * len(r) for r in v] for k, v in c["matrizen"].items()},
        "auswahl": lambda: [i for i in range(len(a.get("eingabe", {}).get("optionen", []) or range(6))) if i not in c["richtig"]][:1] or [99],
        "felder": lambda: {k: "zzz" for k in c["felder"]},
        "automat": lambda: {"start": "q", "akzeptierend": [], "uebergaenge": [], "alphabet": c["referenz"]["alphabet"]},
        "c": lambda: a.get("vorlage", "int main(void){return 1;}"),
        "bloecke": lambda: list(reversed(a["check"]["richtig"])),
    }[t]()


def test_generatoren():
    for gid in aufgaben.GENERATOREN:
        for seed in range(1, (4 if gid.startswith("isp.") else SEEDS) + 1):
            a = aufgaben.erzeugen(gid, seed)
            assert a["frage"] and a["check"], gid
            assert pruefen.pruefen(a["check"], _richtige_antwort(a))["richtig"], f"{gid} seed {seed}: Lösung wird abgelehnt"
            assert not pruefen.pruefen(a["check"], _falsche_antwort(a))["richtig"], f"{gid} seed {seed}: Unsinn wird akzeptiert"
            assert aufgaben.erzeugen(gid, seed)["frage"] == a["frage"], f"{gid}: gleicher Seed, andere Aufgabe"


def test_inhalte():
    for fach in sorted((ROOT / "faecher").iterdir()):
        info = json.loads((fach / "fach.json").read_text(encoding="utf-8"))
        assert info["id"] == fach.name
        for datei, felder in (("karten.json", ("id", "vorne", "hinten")), ("quiz.json", ("id", "frage", "optionen", "richtig"))):
            eintraege = json.loads((fach / datei).read_text(encoding="utf-8")) if (fach / datei).exists() else []
            ids = [e["id"] for e in eintraege]
            assert len(ids) == len(set(ids)), f"{fach.name}/{datei}: doppelte IDs"
            for e in eintraege:
                assert all(e.get(f) not in (None, "") for f in felder), f"{fach.name}/{datei}: {e.get('id')} unvollständig"
        ids = []
        for f in sorted((fach / "aufgaben").glob("*.json")):
            for a in json.loads(f.read_text(encoding="utf-8"))["aufgaben"]:
                ids.append(a["id"])
                if a["check"]["typ"] == "selbst" or a.get("quelle") == "ki":
                    continue
                if a["check"]["typ"] == "schritte":
                    assert len(a["teile"]) == len(a["check"]["teile"]), a["id"]
                if a["check"]["typ"] == "c":
                    assert not pruefen.pruefen(a["check"], a["vorlage"])["richtig"], f"{a['id']}: Vorlage besteht schon"
                if a["check"]["typ"] in ("automat",):
                    assert pruefen.pruefen(a["check"], a["check"]["referenz"])["richtig"], a["id"]
                    continue
                assert pruefen.pruefen(a["check"], _richtige_antwort(a))["richtig"], f"{fach.name}/{a['id']}: Musterlösung wird abgelehnt"
        assert len(ids) == len(set(ids)), f"{fach.name}: doppelte Aufgaben-IDs"


def test_lernplan():
    """Lernplan und Tagesplan: jede Übung, auf die ein Punkt zeigt, gibt es wirklich."""
    gens = {g["id"] for f in (ROOT / "faecher").iterdir() for g in aufgaben.liste(f.name)}
    for fach in sorted((ROOT / "faecher").iterdir()):
        info = json.loads((fach / "fach.json").read_text(encoding="utf-8"))
        if "lernplan" not in info:
            continue
        sheet_ids = {a["id"] for f in (fach / "aufgaben").glob("*.json") for a in json.loads(f.read_text(encoding="utf-8"))["aufgaben"]}
        for tag in info["lernplan"]["tage"]:
            assert ("aufgaben" in tag) != ("bloecke" in tag), f"{tag['datum']}: entweder aufgaben oder bloecke"
            for b in tag.get("bloecke", []):
                assert b.get("titel") and b.get("zeit") and b.get("aufgaben"), f"{tag['datum']}: Block unvollständig"
                assert re.fullmatch(r"\d\d:\d\d", b.get("ab", "00:00")), f"{tag['datum']}: ab als HH:MM angeben"
            punkte = tag.get("aufgaben") or [p for b in tag["bloecke"] for p in b["aufgaben"]]
            for punkt in punkte:
                assert punkt.get("text"), tag["datum"]
                generatoren = punkt.get("generator", [])
                for g in [generatoren] if isinstance(generatoren, str) else generatoren:
                    assert g in gens, f"{tag['datum']}: Generator {g} fehlt"
                if "aufgabe" in punkt:
                    assert punkt["aufgabe"] in sheet_ids, f"{tag['datum']}: Aufgabe {punkt['aufgabe']} fehlt"
                link = punkt.get("link", "")
                if "/ueben/" in link and not link.endswith("/fehler"):
                    for g in link.split("/ueben/")[1].split(","):
                        assert g in gens, f"{tag['datum']}: Link auf unbekannten Generator {g}"


def test_reihen():
    """Konvergenz-Trainer: Kenngrößen stimmen numerisch (Quotient, Wurzel, Grenzwerte, Reihenwerte)."""
    import math
    import random

    import mpmath

    from lernlib import reihen
    from lernlib.analysis import n

    def f(expr):
        e = sp.sympify(expr, locals={"n": n})
        g = sp.lambdify(n, e, modules=["mpmath"])
        return lambda k: sp.N(e.subs(n, k), 30) if e.has(sp.factorial) else g(mpmath.mpf(k))

    for seed in range(120):
        c = reihen.zufallsreihe(random.Random(seed))["check"]
        b = f(c["betrag"])
        assert any(k["passt"] for k in c["kriterien"].values()), c
        for kid, k in c["kriterien"].items():
            if not k["passt"] or "wert" not in k:
                continue
            w = sp.sympify(k["wert"])
            if kid == "quotient":
                num = b(601) / b(600)
            elif kid == "wurzel":
                num = b(800) ** (mpmath.mpf(1) / 800)
            elif kid == "nullfolge":
                num = b(20000)
            elif kid in ("teleskop", "geometrisch") and c["ergebnis"] != "divergent":
                t = f(c["term"])
                num = sum(t(j) for j in range(c["start"], 3000))
            else:
                continue
            num = float(num)
            ok = (w == sp.oo and num > 50) or (w != sp.oo and math.isclose(num, float(w), rel_tol=0.06, abs_tol=0.06))
            assert ok, (seed, kid, k["wert"], num)


def test_logik():
    from lernlib import logik
    g = [ch == "W" for ch in "WWFFWFWF"]
    assert logik.text(logik.minimal(g, ["A", "B", "C"])) == "(A ∧ B) ∨ (¬A ∧ C)"
    assert logik.aequivalent(logik.parse("A -> B"), logik.parse("!B -> !A"))[0]
    assert not logik.aequivalent(logik.parse("(A → B) → C"), logik.parse("(A ∧ B) → C"))[0]
    assert logik.aequivalent(logik.mengen_parse("(A ∩ B) \\ C"), logik.mengen_parse("(A \\ C) ∩ (B \\ C)"))[0]


def test_automaten():
    gerade_a = automaten.regex_zu_nfa("(b*ab*a)*b*")
    assert gerade_a.akzeptiert("") and gerade_a.akzeptiert("abba") and not gerade_a.akzeptiert("ab")
    gleich, wort, _ = automaten.aequivalent(automaten.regex_zu_nfa("(a+b)*"), automaten.regex_zu_nfa("(a*b*)*"))
    assert gleich
    gleich, wort, _ = automaten.aequivalent(automaten.regex_zu_nfa("(aa)*"), automaten.regex_zu_nfa("a*"))
    assert not gleich and wort == "a"
    m, _ = automaten.minimieren(automaten.regex_zu_nfa("(a|b)*abb"))
    assert len(m.zustaende) == 4


def test_linalg():
    A = linalg.M([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]])
    art, x, _ = linalg.lgs_loesen(A, [8, -11, -3])
    assert art == "eindeutig" and x == [2, 3, -1]
    assert linalg.det(A) == -1
    inv, _ = linalg.inverse(A)
    assert linalg.mult(A, inv) == linalg.einheit(3)
    L, U, _ = linalg.lu(linalg.M([[2, 1], [4, 5]]))
    assert linalg.mult(L, U) == linalg.M([[2, 1], [4, 5]])


def test_bericht():
    """Auswertung für Claude: gespeicherte Antworten landen lesbar im Text, auch mit alten Einträgen ohne Details."""
    import datetime as dt
    import tempfile

    from lernlib import bericht, srs
    alt = srs.DATEI
    srs.DATEI = Path(tempfile.mkdtemp()) / "fortschritt.json"
    try:
        info = json.loads((ROOT / "faecher" / "analysis" / "fach.json").read_text(encoding="utf-8"))
        quiz = json.loads((ROOT / "faecher" / "analysis" / "quiz.json").read_text(encoding="utf-8"))
        q = quiz[0]
        srs.versuch("analysis", "ana.kl_reihen", "Reihen", False)  # alter Eintrag ohne Antwort
        srs.versuch("analysis", q["id"], q["thema"], False, wieder=True, antwort=0, quelle="quiz")
        srs.versuch("analysis", "ana.kl_grenzwerte", "Folgen und Grenzwerte", False, seed=3, wieder=True, quelle="generator",
                    fehler=[{"teil": 1, "antwort": "17"}, {"teil": 2, "gezeigt": True}])
        srs.versuch("analysis", "ana.konvergenz", "Reihen", False, seed=5, wieder=True, quelle="generator",
                    fehler=[{"schritt": "kriterium", "antwort": "quotient"}])
        jetzt = dt.datetime.fromisoformat(info["klausur"]["datum"] + "T09:00")
        t = bericht.bericht(info, [], quiz, jetzt=jetzt)
        assert "## Ergebnisse je Klausuraufgabe" in t and "(heute)" in t
        assert f"„{q['optionen'][0]}“" in t, "Quiz-Antwort als Optionstext"
        assert "Teil 2:" in t and "meine Antwort: 17" in t and "Schritt anzeigen lassen" in t
        assert "Falsches Kriterium gewählt" in t
        assert "vier Reihen mit Kriterium" in t, "alter Eintrag zählt bei den Aufgabentypen mit"
        assert t.rstrip().endswith("verbleibenden Zeit konzentrieren soll.")
        assert len(t) < 20000
    finally:
        srs.DATEI = alt


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"✓ {name}")
    print("Alle Tests bestanden.")
