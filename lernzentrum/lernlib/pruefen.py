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

Analysis Kapitel 0–2:
    {"typ": "terme", "felder": {"q": "x**2+1", "r": "3"}}          mehrere Terme (je mathematisch gleich)
    {"typ": "intervall", "wert": "Union(Interval(-oo, -2), …)"}    Lösungsmenge in Intervall-Schreibweise
    {"typ": "logik", "tafel": "WWFFWFWF", "variablen": ["A","B","C"]}   jede Formel mit dieser Wahrheitstafel
    {"typ": "schranke", "term": "1/(n+1)", "form": "C/n"}           Konstante C mit |term| ≤ C/n für alle n ≥ 1
    {"typ": "n_von_eps", "folge": "(3n-1)/(2n+5)", "grenzwert": "3/2"}   N(ε) mit |a_n - a| < ε für n > N(ε)
    {"typ": "schritte", "teile": [check, check, …]}               geführte Aufgabe (z. B. Induktionsbeweis)
    {"typ": "konvergenz", "kriterien": {…}, "ergebnis": "absolut"|"bedingt"|"divergent"}   Konvergenz-Trainer
"""

from __future__ import annotations

import math

import sympy as sp

from lernlib import analysis, automaten, c_lab, logik
from lernlib.form import EPS, SYMBOLS, EingabeFehler, ausdruck, intervalle, zahl, zahlenliste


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
        if typ == "bloecke":
            soll = [str(x) for x in check["richtig"]]
            got = [str(x) for x in antwort] if isinstance(antwort, list) else []
            if not got:
                return _ergebnis(False, "Klicke oder ziehe die Bausteine in „Dein Beweis“.")
            fremd = [g for g in got if g not in soll]
            if fremd:
                return _ergebnis(False, f"{len(fremd)} Baustein(e) in deinem Beweis gehören nicht hinein – prüfe, wer hier wen wählt.")
            if len(got) < len(soll):
                return _ergebnis(False, f"Es fehlen noch {len(soll) - len(got)} Baustein(e).")
            n = sum(1 for g, s in zip(got, soll) if g == s)
            return _ergebnis(n == len(soll), "" if n == len(soll) else f"{n} von {len(soll)} Bausteinen stehen an der richtigen Stelle.")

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
            if check.get("eine"):  # eine der richtigen Optionen genügt
                ok = len(got) == 1 and got[0] in check["richtig"]
                return _ergebnis(ok, "" if ok else "Das passt hier nicht.")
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

        if typ == "terme":
            falsch = []
            for name, soll in check["felder"].items():
                ist = str((antwort or {}).get(name, "")).strip()
                if not ist:
                    falsch.append(name)
                    continue
                if not analysis.gleich(ausdruck(ist), sp.sympify(soll, locals=_LOCALS)):
                    falsch.append(name)
            return _ergebnis(not falsch, "" if not falsch else "Nicht richtig: " + ", ".join(falsch), falsch=falsch)

        if typ == "intervall":
            ist = intervalle(antwort)
            soll = sp.sympify(check["wert"], locals=_LOCALS)
            if ist == soll or (sp.Complement(ist, soll) == sp.S.EmptySet and sp.Complement(soll, ist) == sp.S.EmptySet):
                return _ergebnis(True)
            zu_viel, fehlt = sp.Complement(ist, soll), sp.Complement(soll, ist)
            teile = []
            if zu_viel != sp.S.EmptySet:
                teile.append(f"$ {sp.latex(zu_viel)} $ gehört nicht zur Lösung")
            if fehlt != sp.S.EmptySet:
                teile.append(f"$ {sp.latex(fehlt)} $ fehlt")
            return _ergebnis(False, (" und ".join(teile) + ".") if teile else "Nicht ganz.")

        if typ == "logik":
            vars_ = check["variablen"]
            f = logik.parse(str(antwort))
            fremd = set(logik.variablen(f)) - set(vars_)
            if fremd:
                return _ergebnis(False, f"Unbekannte Variable(n): {', '.join(sorted(fremd))}.", eingabefehler=True)
            ist = logik.tafel(f, vars_)
            soll = [c == "W" for c in check["tafel"]]
            if ist == soll:
                return _ergebnis(True, "Wahrheitstafel stimmt." + (" Geht es noch kürzer?" if logik.groesse(f) > logik.groesse(logik.minimal(soll, vars_)) + 2 else ""))
            for b, i_, s_ in zip(logik.belegungen(vars_), ist, soll):
                if i_ != s_:
                    zeile = ", ".join(f"{v} = {'W' if b[v] else 'F'}" for v in vars_)
                    return _ergebnis(False, f"Bei {zeile} liefert deine Formel {'W' if i_ else 'F'}, gewünscht ist {'W' if s_ else 'F'}.")

        if typ == "schranke":
            return _schranke(check, antwort)

        if typ == "n_von_eps":
            return _n_von_eps(check, antwort)

        if typ == "schritte":
            teile = check["teile"]
            if isinstance(antwort, dict) and "alle" in antwort:  # Klausur: alle Teile auf einmal
                ergebnisse = [pruefen(t, a) for t, a in zip(teile, antwort["alle"])]
                ergebnisse += [_ergebnis(False, "Nicht beantwortet.")] * (len(teile) - len(ergebnisse))
                richtig = sum(e["richtig"] for e in ergebnisse)
                return _ergebnis(richtig == len(teile), f"{richtig} von {len(teile)} Teilen richtig.", teile=ergebnisse, anteil=richtig / len(teile))
            i = int((antwort or {}).get("teil", 0))
            if not 0 <= i < len(teile):
                raise ValueError("Teil gibt es nicht")
            r = pruefen(teile[i], (antwort or {}).get("antwort"))
            return {**r, "teil": i, "letzter": i == len(teile) - 1}

        if typ == "konvergenz":
            return _konvergenz(check, antwort or {})

    except (EingabeFehler, logik.LogikFehler) as exc:
        return _ergebnis(False, str(exc), eingabefehler=True)
    except automaten.RegexFehler as exc:
        return _ergebnis(False, f"Regulärer Ausdruck ungültig: {exc}", eingabefehler=True)
    except (ValueError, TypeError, KeyError) as exc:
        return _ergebnis(False, f"Antwort konnte nicht gelesen werden ({exc}).", eingabefehler=True)
    return _ergebnis(False, f"Unbekannter Prüftyp: {typ}")


_LOCALS = {**SYMBOLS, "E": sp.E, "epsilon": EPS}

ERGEBNISSE = {"absolut": "absolut konvergent", "bedingt": "konvergent, aber nicht absolut (bedingt konvergent)", "divergent": "divergent"}


def _zahlfunktion(term):
    """Term in n als schnelle float-Funktion (für numerische Kontrollen)."""
    f = sp.lambdify(analysis.n, term, modules=["math", {"factorial": math.factorial}])

    def g(k):
        try:
            return float(f(k))
        except (OverflowError, ZeroDivisionError, ValueError):
            return float(sp.N(term.subs(analysis.n, k)))
    return g


def _schranke(check: dict, antwort) -> dict:
    """Ist |term(n)| ≤ C/n (bzw. C/n^k, C) für alle n ≥ ab? (Abschätzung beim ε-N-Beweis)"""
    C = zahl(antwort)
    if not C.is_real or C <= 0:
        return _ergebnis(False, "C muss eine positive Zahl sein.")
    term = sp.sympify(check["term"], locals=_LOCALS)
    k = int(check.get("potenz", 1))
    ab = int(check.get("ab", 1))
    f = _zahlfunktion(term)
    c = float(C)
    for m in list(range(ab, ab + 3000)) + [10**4, 10**5, 10**6]:
        if abs(f(m)) * m**k > c * (1 + 1e-12):
            faktor = f" · n^{k}" if k != 1 else " · n"
            return _ergebnis(False, f"Für n = {m} gilt das nicht: |…|{faktor if k else ''} ≈ {abs(f(m)) * m**k:.4g} > {c:.4g}. Nimm ein größeres C.")
    try:  # bei oszillierenden Folgen gibt es keinen Grenzwert – dann reicht die Kontrolle oben
        grenz = sp.limit(sp.Abs(term) * analysis.n**k, analysis.n, sp.oo)
    except Exception:
        grenz = None
    if grenz is not None and grenz.is_real and grenz > C:
        return _ergebnis(False, f"Für große n strebt |…| · n^{k} gegen {sp.latex(grenz)} > C.")
    return _ergebnis(True, check.get("ok_text", "Passt – damit kannst du N(ε) wählen."))


def _n_von_eps(check: dict, antwort) -> dict:
    """Prüft N(ε) aus einem ε-N-Beweis: Für mehrere ε muss |a_n - a| < ε für alle n > N(ε) gelten."""
    N_term = ausdruck(antwort)
    fremd = N_term.free_symbols - {EPS}
    if fremd:
        return _ergebnis(False, f"N darf nur von ε abhängen (schreib eps), nicht von {', '.join(map(str, fremd))}.", eingabefehler=True)
    folge = sp.sympify(check["folge"], locals=_LOCALS)
    a = sp.sympify(check["grenzwert"], locals=_LOCALS)
    f = _zahlfunktion(folge - a)
    for eps in (1, 0.5, 0.1, 0.03, 0.01, 0.001, 1e-4):
        try:
            N = float(N_term.subs(EPS, eps))
        except TypeError:
            return _ergebnis(False, "N(ε) muss für jedes ε > 0 eine Zahl ergeben.")
        if not math.isfinite(N):
            return _ergebnis(False, f"Für ε = {eps} ist N(ε) nicht endlich.")
        start = max(1, math.floor(N) + 1)
        for m in list(range(start, start + 400)) + [start * 3, start * 10 + 7]:
            if abs(f(m)) >= eps:
                return _ergebnis(False, f"Für ε = {eps} liefert dein N(ε) ≈ {N:.4g}, aber für n = {m} ist |a_n − a| ≈ {abs(f(m)):.4g} ≥ ε.")
    return _ergebnis(True, "Stimmt: Für alle n > N(ε) ist |a_n − a| < ε.")


def _konvergenz(check: dict, antwort: dict) -> dict:
    """Konvergenz-Trainer: Kriterium wählen → Kenngröße berechnen → Ergebnis."""
    kriterien = check["kriterien"]

    def kriterium(kid):
        k = kriterien.get(kid)
        if not k:
            return _ergebnis(False, "Unbekanntes Kriterium.")
        return _ergebnis(bool(k.get("passt")), k.get("warum", ""), frage=k.get("frage", "") if k.get("passt") else "")

    def wert(kid, eingabe):
        k = kriterien.get(kid) or {}
        if not k.get("passt"):
            return _ergebnis(False, "Mit diesem Kriterium geht es hier nicht.")
        v = zahl(eingabe)
        if "bereich" in k:
            lo, hi = (sp.sympify(b) for b in k["bereich"][:2])
            lo_offen, hi_offen = k["bereich"][2:4] if len(k["bereich"]) > 2 else (False, False)
            ok = (v > lo if lo_offen else v >= lo) and (v < hi if hi_offen else v <= hi)
        else:
            ok = _gleich_zahl(v, k["wert"])
        return _ergebnis(ok, k.get("nach_wert", "") if ok else "Nicht ganz – rechne nochmal nach.")

    def ergebnis(e):
        ok = e == check["ergebnis"]
        return _ergebnis(ok, check.get("erklaerung", "") if ok else f"Nein – die Reihe ist {ERGEBNISSE[check['ergebnis']]}." if e in ERGEBNISSE else "Ungültig")

    schritt = antwort.get("schritt")
    if schritt == "kriterium":
        return kriterium(antwort.get("kriterium"))
    if schritt == "wert":
        return wert(antwort.get("kriterium"), antwort.get("wert"))
    if schritt == "ergebnis":
        return ergebnis(antwort.get("ergebnis"))
    # Klausur: alles auf einmal
    teile = [kriterium(antwort.get("kriterium"))]
    try:
        teile.append(wert(antwort.get("kriterium"), antwort.get("wert")) if teile[0]["richtig"] else _ergebnis(False, "Kriterium passt nicht."))
    except EingabeFehler as exc:
        teile.append(_ergebnis(False, str(exc)))
    teile.append(ergebnis(antwort.get("ergebnis")))
    richtig = sum(t["richtig"] for t in teile)
    return _ergebnis(richtig == 3, f"{richtig} von 3 Teilen richtig.", teile=teile, anteil=richtig / 3)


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
