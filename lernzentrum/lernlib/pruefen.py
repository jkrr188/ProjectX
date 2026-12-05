"""Antworten prüfen. Jede Aufgabe hat eine Prüf-Angabe ("check"), z. B.

    {"typ": "zahl", "wert": "3/4"}                       Zahl/Bruch (auch Dezimal mit Toleranz)
    {"typ": "vektor", "werte": ["2", "-1", "3"]}
    {"typ": "matrix", "werte": [["1", "0"], ["0", "1"]]}
    {"typ": "matrizen", "matrizen": {"L": [[...]], "U": [[...]]}}
    {"typ": "menge", "werte": ["2", "3"]}                Reihenfolge egal
    {"typ": "ausdruck", "wert": "2*x*cos(x**2)"}         Term – mathematisch gleich reicht
    {"typ": "stammfunktion", "f": "x*exp(x)"}            F' = f (Konstante egal)
    {"typ": "auswahl", "richtig": [1]}                   Index/Indizes der richtigen Optionen
    {"typ": "felder", "felder": {"s": "0", "e": "129"}}  mehrere Textfelder (exakt bzw. als Zahl)
    {"typ": "automat", "referenz": {...}, "nur_dfa": true}
    {"typ": "regex", "referenz": {...}}
    {"typ": "c", "tests": "int main(void) { ... }"}
    {"typ": "selbst"}                                    kein Auto-Check (Selbstkontrolle / KI-Feedback)
"""

from __future__ import annotations

import sympy as sp

from lernlib import analysis, automaten, c_lab
from lernlib.form import EingabeFehler, ausdruck, zahl, zahlenliste


def _gleich_zahl(a, b, tol=None) -> bool:
    a, b = sp.nsimplify(a) if not isinstance(a, sp.Basic) else a, sp.sympify(b)
    if any(v in (sp.oo, -sp.oo, sp.zoo, sp.nan) for v in (a, b)):
        return a == b
    if tol is not None:
        try:
            return abs(float(a) - float(b)) <= tol
        except TypeError:
            return False
    try:
        if sp.simplify(a - b) == 0:
            return True
    except Exception:
        pass
    try:
        fa, fb = complex(a.evalf()), complex(b.evalf())
        return abs(fa - fb) <= 1e-9 * max(1.0, abs(fb))
    except TypeError:
        return a == b


def _ergebnis(richtig: bool, meldung: str = "", **extra) -> dict:
    return {"richtig": bool(richtig), "meldung": meldung, **extra}


def pruefen(check: dict, antwort) -> dict:
    typ = check.get("typ")
    try:
        if typ == "zahl":
            v = zahl(antwort)
            ok = _gleich_zahl(v, check["wert"], check.get("toleranz"))
            return _ergebnis(ok, "" if ok else "Nicht ganz – rechne noch einmal nach.")

        if typ in ("vektor", "menge"):
            werte = [sp.sympify(w) for w in check["werte"]]
            got = zahlenliste(antwort) if isinstance(antwort, str) else [zahl(a) for a in antwort]
            if len(got) != len(werte):
                return _ergebnis(False, f"Erwartet werden {len(werte)} Werte, du hast {len(got)} angegeben.")
            tol = check.get("toleranz")
            if typ == "menge":
                rest = list(werte)
                for g in got:
                    treffer = next((w for w in rest if _gleich_zahl(g, w, tol)), None)
                    if treffer is None:
                        return _ergebnis(False, f"{sp.latex(g)} gehört nicht dazu.")
                    rest.remove(treffer)
                return _ergebnis(True)
            falsch = [i + 1 for i, (g, w) in enumerate(zip(got, werte)) if not _gleich_zahl(g, w, tol)]
            return _ergebnis(not falsch, "" if not falsch else f"Komponente {', '.join(map(str, falsch))} stimmt nicht.", falsch=falsch)

        if typ == "matrix":
            return _matrix(check["werte"], antwort)

        if typ == "matrizen":
            for name, werte in check["matrizen"].items():
                r = _matrix(werte, (antwort or {}).get(name, []))
                if not r["richtig"]:
                    return _ergebnis(False, f"{name}: {r['meldung']}")
            return _ergebnis(True)

        if typ == "ausdruck":
            v = ausdruck(antwort)
            ok = analysis.gleich(v, sp.sympify(check["wert"], locals=_LOCALS))
            return _ergebnis(ok, "" if ok else "Der Term ist mathematisch nicht gleich der Lösung.")

        if typ == "stammfunktion":
            F = ausdruck(antwort)
            ok = analysis.stammfunktion_ok(F, sp.sympify(check["f"], locals=_LOCALS))
            return _ergebnis(ok, "" if ok else f"Leite deine Antwort ab: Du bekommst {sp.latex(sp.diff(F, analysis.x))} – das ist nicht f(x).",
                             tex=True)

        if typ == "auswahl":
            got = sorted(int(a) for a in (antwort if isinstance(antwort, list) else [antwort]))
            ok = got == sorted(check["richtig"])
            return _ergebnis(ok, "" if ok else "Das ist nicht (ganz) richtig.")

        if typ == "felder":
            falsch = []
            for name, soll in check["felder"].items():
                ist = str((antwort or {}).get(name, "")).strip().replace(" ", "")
                soll_s = str(soll).replace(" ", "")
                if ist == soll_s:
                    continue
                try:
                    if _gleich_zahl(zahl(ist), zahl(soll_s)):
                        continue
                except EingabeFehler:
                    pass
                falsch.append(name)
            return _ergebnis(not falsch, "" if not falsch else "Nicht richtig: " + ", ".join(falsch), falsch=falsch)

        if typ in ("automat", "regex"):
            ref = automaten.Automat.aus_json(check["referenz"])
            if typ == "regex":
                user = automaten.regex_zu_nfa(str(antwort), ref.alphabet)
            else:
                user = automaten.Automat.aus_json(antwort)
                if check.get("nur_dfa"):
                    ok, warum = user.ist_dfa()
                    if not ok:
                        return _ergebnis(False, f"Das ist kein DFA: {warum}.")
            fremd = set(user.alphabet) - set(ref.alphabet)
            if fremd:
                return _ergebnis(False, f"Zeichen {', '.join(sorted(fremd))} gehören nicht zum Alphabet {{{', '.join(ref.alphabet)}}}.")
            gleich, wort, wer = automaten.aequivalent(user, ref)
            if gleich:
                return _ergebnis(True, "Sprache stimmt genau.")
            w = wort if wort else "ε (leeres Wort)"
            if wer == "erster":
                return _ergebnis(False, f"Gegenbeispiel: „{w}“ wird von deiner Lösung akzeptiert, gehört aber nicht zur Sprache.", gegenbeispiel=wort)
            return _ergebnis(False, f"Gegenbeispiel: „{w}“ gehört zur Sprache, wird von deiner Lösung aber nicht akzeptiert.", gegenbeispiel=wort)

        if typ == "c":
            res = c_lab.ausfuehren(str(antwort), tests=check["tests"])
            return _ergebnis(res["ok"], _c_meldung(res), c=res)

        if typ == "selbst":
            return _ergebnis(False, "Diese Aufgabe prüfst du selbst – vergleiche mit der Lösung oder frag die KI um Feedback.", selbst=True)

    except EingabeFehler as exc:
        return _ergebnis(False, str(exc), eingabefehler=True)
    except automaten.RegexFehler as exc:
        return _ergebnis(False, f"Regulärer Ausdruck ungültig: {exc}", eingabefehler=True)
    except (ValueError, TypeError, KeyError) as exc:
        return _ergebnis(False, f"Antwort konnte nicht gelesen werden ({exc}).", eingabefehler=True)
    return _ergebnis(False, f"Unbekannter Prüftyp: {typ}")


_LOCALS = {"x": analysis.x, "n": analysis.n, "E": sp.E}


def _matrix(werte, antwort) -> dict:
    soll = [[sp.sympify(v) for v in row] for row in werte]
    if isinstance(antwort, str):
        zeilen = [z for z in antwort.strip().split("\n") if z.strip()]
        got = [zahlenliste(z) for z in zeilen]
    else:
        got = [[zahl(v) for v in row] for row in antwort]
    if len(got) != len(soll) or any(len(g) != len(s) for g, s in zip(got, soll)):
        return _ergebnis(False, f"Die Matrix muss {len(soll)}×{len(soll[0])} sein.")
    falsch = [[i, j] for i, (gr, sr) in enumerate(zip(got, soll)) for j, (g, s) in enumerate(zip(gr, sr)) if not _gleich_zahl(g, s)]
    return _ergebnis(not falsch, "" if not falsch else f"{len(falsch)} Eintrag/Einträge stimmen nicht.", falsch=falsch)


def _c_meldung(res: dict) -> str:
    if res["phase"] == "compile":
        return "Kompilieren fehlgeschlagen – siehe Fehlermeldung."
    if res.get("timeout"):
        return "Zeitlimit überschritten – Endlosschleife?"
    t = res.get("tests") or {}
    teile = []
    if t:
        teile.append(f"{t['bestanden']} von {t['bestanden'] + t['fehlgeschlagen']} Tests bestanden.")
    if res["erklaerungen"]:
        teile.append("Speicherfehler: " + res["erklaerungen"][0])
    return " ".join(teile) or ("Alles gut!" if res["ok"] else "Programm mit Fehler beendet.")
