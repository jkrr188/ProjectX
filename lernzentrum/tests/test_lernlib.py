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
    if t == "zahl":
        return c["wert"]
    if t in ("vektor", "menge"):
        return ", ".join(c["werte"])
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
        "ausdruck": "x^7 + 13", "stammfunktion": "x^7 + 13", "regex": "a",
    }.get(t) or {
        "matrix": lambda: [["99"] * len(r) for r in c["werte"]],
        "matrizen": lambda: {k: [["99"] * len(r) for r in v] for k, v in c["matrizen"].items()},
        "auswahl": lambda: [i for i in range(len(a["eingabe"]["optionen"])) if i not in c["richtig"]][:1] or [99],
        "felder": lambda: {k: "zzz" for k in c["felder"]},
        "automat": lambda: {"start": "q", "akzeptierend": [], "uebergaenge": [], "alphabet": c["referenz"]["alphabet"]},
        "c": lambda: a.get("vorlage", "int main(void){return 1;}"),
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
                if a["check"]["typ"] == "c":
                    assert not pruefen.pruefen(a["check"], a["vorlage"])["richtig"], f"{a['id']}: Vorlage besteht schon"
                if a["check"]["typ"] in ("automat",):
                    assert pruefen.pruefen(a["check"], a["check"]["referenz"])["richtig"], a["id"]
                    continue
                assert pruefen.pruefen(a["check"], _richtige_antwort(a))["richtig"], f"{fach.name}/{a['id']}: Musterlösung wird abgelehnt"
        assert len(ids) == len(set(ids)), f"{fach.name}: doppelte Aufgaben-IDs"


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"✓ {name}")
    print("Alle Tests bestanden.")
