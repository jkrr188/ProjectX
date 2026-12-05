"""Reihen untersuchen wie in Analysis Kapitel 2.7/2.8 – Grundlage für den Konvergenz-Trainer.

Jede Reihe bekommt für jedes Kriterium aus dem Skript eine Bewertung:
    passt   führt das Kriterium hier (bequem) zum Ziel?
    warum   kurze Begründung (auch, warum es NICHT geht – z. B. „q = 1 → keine Aussage“)
    frage   welche Kenngröße man ausrechnen muss (q, Grenzwert, Vergleichs-p …)
    wert    die richtige Kenngröße   bzw.   bereich [lo, hi, lo_offen, hi_offen] für Vergleichs-p
Dazu das Ergebnis: absolut | bedingt | divergent.

Die Familien unten erzeugen zufällige Reihen im Stil von Übungsblatt 7.
"""

from __future__ import annotations

import random
import sympy as sp

from lernlib.analysis import n

KRITERIEN = [
    ("nullfolge", "Notwendiges Kriterium: Glieder sind keine Nullfolge (Satz 2.8.2)"),
    ("geometrisch", "Geometrische Reihe (Bemerkung 12)"),
    ("teleskop", "Teleskopsumme / Partialsummen direkt"),
    ("majorante", "Majorantenkriterium (Satz 2.8.6)"),
    ("minorante", "Minorantenkriterium (Satz 2.8.7)"),
    ("grenzwert", "Grenzwert-Vergleich lim bₙ/aₙ (Satz 2.8.12/2.8.13)"),
    ("quotient", "Quotientenkriterium (Satz 2.8.18)"),
    ("wurzel", "Wurzelkriterium (Satz 2.8.19)"),
    ("leibniz", "Leibniz-Kriterium (Satz 2.8.16)"),
    ("verdichtung", "Verdichtungssatz (Satz 2.8.8)"),
]
NAMEN = dict(KRITERIEN)
ERGEBNIS_TEXT = {"absolut": "absolut konvergent", "bedingt": "konvergent, aber nicht absolut (bedingt konvergent)", "divergent": "divergent"}

FRAGEN = {
    "nullfolge": r"Berechne $\lim\limits_{n\to\infty} a_n$ (für „unendlich“ schreibe `oo`).",
    "nullfolge_betrag": r"Berechne $\lim\limits_{n\to\infty} |a_n|$.",
    "geometrisch_wert": "Berechne den Wert der Reihe.",
    "geometrisch_q": r"Wie groß ist der Quotient $q$?",
    "teleskop": "Berechne den Wert der Reihe (Grenzwert der Partialsummen).",
    "majorante": r"Gib ein passendes $p$ an: $|a_n| \le \frac{C}{n^p}$ mit **konvergenter** $\sum \frac{1}{n^p}$.",
    "minorante": r"Gib ein passendes $p$ an: $a_n \ge \frac{C}{n^p}$ mit **divergenter** $\sum \frac{1}{n^p}$.",
    "quotient": r"Berechne $q = \lim\limits_{n\to\infty} \left|\frac{a_{n+1}}{a_n}\right|$ (für „unendlich“ `oo`).",
    "wurzel": r"Berechne $\lim\limits_{n\to\infty} \sqrt[n]{|a_n|}$.",
    "leibniz": r"Leibniz braucht $|a_n|$ monoton fallend mit $\lim |a_n| = \;?$",
    "verdichtung": r"Die verdichtete Reihe $\sum 2^k a_{2^k}$ ist geometrisch – mit welchem $q$?",
}


def _tex(v) -> str:
    return sp.latex(sp.sympify(v))


def bewerten(a_tex: str, ergebnis: str, start: int = 1, *, term=None, betrag=None, alternierend: bool = False,
             nullgrenze=None, p=None, c=None, geo=None, teleskop=None, quotient=None, wurzel=None,
             verdichtung=None, extra: dict | None = None, erklaerung: str = "") -> dict:
    """Baut die Prüf-Angabe für den Konvergenz-Trainer.

    term/betrag: aₙ bzw. |aₙ| als sympy-Ausdruck (für Tests); nullgrenze: lim |aₙ| (falls ≠ 0)
    p, c: aₙ verhält sich wie c/n^p (Vergleichskriterien); geo: Wert (oder q bei Divergenz) der geometrischen Reihe
    teleskop: Wert der Teleskopsumme; quotient/wurzel: Grenzwert der Kenngröße (None = nicht sinnvoll)
    extra: einzelne Kriterien überschreiben {id: {...}}
    """
    konvergent = ergebnis != "divergent"
    k: dict[str, dict] = {}

    def setze(kid, passt, warum, frage="", **mehr):
        k[kid] = {"passt": passt, "warum": warum, "frage": frage, **mehr}

    # notwendiges Kriterium
    if nullgrenze is not None and nullgrenze != 0:
        setze("nullfolge", True, f"Die Glieder gehen nicht gegen 0 – also divergiert die Reihe.",
              FRAGEN["nullfolge_betrag" if alternierend else "nullfolge"], wert=str(nullgrenze),
              nach_wert=f"Grenzwert ${_tex(nullgrenze)} \\ne 0$ ⇒ keine Nullfolge ⇒ **divergent** (Satz 2.8.2).")
    else:
        setze("nullfolge", False, "Die Glieder gehen gegen 0 – das notwendige Kriterium liefert dann **keine** Aussage (Achtung: Umkehrung von Satz 2.8.2 ist falsch!).")

    # geometrisch
    if geo is not None:
        if konvergent:
            setze("geometrisch", True, "Richtig erkannt: (Summe von) geometrischen Reihen.", FRAGEN["geometrisch_wert"], wert=str(geo),
                  nach_wert=r"Geometrische Reihen mit $|q| < 1$ konvergieren absolut; Wert $\sum_{n=0}^\infty q^n = \frac{1}{1-q}$.")
        else:
            setze("geometrisch", True, "Geometrische Reihe – entscheidend ist |q|.", FRAGEN["geometrisch_q"], wert=str(geo),
                  nach_wert=r"$|q| \ge 1$ ⇒ divergent (Bemerkung 12).")
    else:
        setze("geometrisch", False, "Das ist keine geometrische Reihe $\\sum c\\,q^n$.")

    # Teleskop
    if teleskop is not None:
        setze("teleskop", True, "Teleskopsumme: In der Partialsumme heben sich fast alle Terme weg.", FRAGEN["teleskop"], wert=str(teleskop),
              nach_wert="Die Partialsummen konvergieren ⇒ die Reihe konvergiert (Definition 2.7.3).")
    else:
        setze("teleskop", False, "Hier heben sich keine Terme weg – eine geschlossene Formel für $s_N$ ist nicht in Sicht.")

    # Vergleichskriterien über c/n^p
    if p is not None:
        p = sp.nsimplify(p)
        if konvergent and p > 1:
            setze("majorante", True, f"Gute Idee: $|a_n|$ verhält sich wie $\\frac{{1}}{{n^{{{_tex(p)}}}}}$.", FRAGEN["majorante"],
                  bereich=["1", str(p), True, False], nach_wert="Konvergente Majorante ⇒ $\\sum |a_n|$ konvergiert ⇒ **absolut konvergent**.")
        elif konvergent:
            setze("majorante", False, "Für $|a_n|$ gibt es keine konvergente Majorante – die Reihe ist nicht absolut konvergent.")
        else:
            setze("majorante", False, "Eine konvergente Majorante kann es nicht geben – die Reihe divergiert.")
        if not konvergent and p <= 1:
            setze("minorante", True, f"Gute Idee: $a_n$ verhält sich wie $\\frac{{1}}{{n^{{{_tex(p)}}}}}$ – und $\\sum \\frac{{1}}{{n^p}}$ divergiert für $p \\le 1$.",
                  FRAGEN["minorante"], bereich=[str(p), "1", False, False], nach_wert="Divergente Minorante ⇒ **divergent**.")
        elif konvergent:
            setze("minorante", False, "Eine divergente Minorante zeigt Divergenz – diese Reihe konvergiert aber.")
        else:
            setze("minorante", False, "Hier unpraktisch – ein anderes Kriterium ist direkter.")
        if c is not None and (not alternierend or not konvergent):
            richtung = "konvergiert (p > 1)" if p > 1 else "divergiert (p ≤ 1)"
            setze("grenzwert", True, f"Vergleich mit $\\sum \\frac{{1}}{{n^{{{_tex(p)}}}}}$: Die Vergleichsreihe {richtung}.",
                  rf"Vergleiche mit $\sum \frac{{1}}{{n^{{{_tex(p)}}}}}$: Berechne $L = \lim\limits_{{n\to\infty}} a_n \cdot n^{{{_tex(p)}}}$.", wert=str(c), p=str(p),
                  nach_wert=r"$0 < L < \infty$ ⇒ beide Reihen haben dasselbe Konvergenzverhalten (Bemerkung 22).")
        elif alternierend:
            setze("grenzwert", False, "Vergleichskriterien gelten für Reihen mit Gliedern ≥ 0 – hier wechselt das Vorzeichen.")
        else:
            setze("grenzwert", False, "Hier unpraktisch.")
    else:
        setze("majorante", False, "Keine bequeme Majorante – ein anderes Kriterium ist direkter." if konvergent else "Eine konvergente Majorante gibt es nicht – die Reihe divergiert.")
        setze("minorante", False, "Eine divergente Minorante zeigt Divergenz – diese Reihe konvergiert aber." if konvergent else "Hier unpraktisch – ein anderes Kriterium ist direkter.")
        setze("grenzwert", False, "Ein Vergleich mit $\\sum 1/n^p$ hilft hier nicht.")

    # Quotient und Wurzel
    for kid, wert in (("quotient", quotient), ("wurzel", wurzel)):
        name = "Quotientenkriterium" if kid == "quotient" else "Wurzelkriterium"
        if wert is None:
            setze(kid, False, f"Das {name} ist hier unhandlich bzw. nicht sinnvoll.")
        elif sp.sympify(wert) == 1:
            setze(kid, False, f"Das {name} liefert hier den Grenzwert 1 – **keine Aussage** möglich.")
        else:
            v = sp.sympify(wert)
            kleiner = v < 1
            setze(kid, True, f"Das {name} passt.", FRAGEN[kid], wert=str(wert),
                  nach_wert=f"${_tex(v)} {'< 1' if kleiner else '> 1'}$ ⇒ " + ("**konvergent** (sogar absolut, Bemerkung 28)." if kleiner else "**divergent**."))

    # Leibniz
    if alternierend:
        if nullgrenze not in (None, 0):
            setze("leibniz", False, f"Leibniz braucht $|a_n| \\to 0$ – hier gilt aber $|a_n| \\to {_tex(nullgrenze)}$.")
        else:
            setze("leibniz", True, "Alternierende Reihe – Leibniz passt.", FRAGEN["leibniz"], wert="0",
                  nach_wert="Monoton fallende Nullfolge mit wechselndem Vorzeichen ⇒ **konvergent** (Satz 2.8.16). Für *absolute* Konvergenz $\\sum |a_n|$ getrennt prüfen!")
    else:
        setze("leibniz", False, "Leibniz braucht wechselnde Vorzeichen $(-1)^n$ – die Glieder hier sind alle ≥ 0.")

    # Verdichtung
    if verdichtung is not None:
        setze("verdichtung", True, "Verdichtungssatz: $a_n$ ist monoton fallend und positiv.", FRAGEN["verdichtung"], wert=str(verdichtung),
              nach_wert="Die verdichtete Reihe ist geometrisch – konvergent genau für $q < 1$.")
    else:
        setze("verdichtung", False, "Der Verdichtungssatz lohnt sich nur bei Reihen wie $\\sum 1/n^p$ – hier nicht nötig.")

    for kid, ueber in (extra or {}).items():
        k[kid] = {**k.get(kid, {}), **ueber}
    for v in k.values():  # Anzeige der richtigen Kenngröße („Zeigen“)
        if "wert" in v:
            v["wert_tex"] = _tex(v["wert"])
        if "bereich" in v:
            lo, hi, lo_offen, hi_offen = (list(v["bereich"]) + [False, False])[:4]
            links = "(" if lo_offen else "["
            rechts = ")" if hi_offen or hi == "oo" else "]"
            v["bereich_tex"] = ("p = " + _tex(lo)) if str(lo) == str(hi) else ("p \\in " + links + _tex(lo) + ", " + _tex(hi) + rechts)
    check = {"typ": "konvergenz", "kriterien": k, "ergebnis": ergebnis, "erklaerung": erklaerung, "start": start}
    if term is not None:
        check["term"] = str(term)
    if betrag is not None:
        check["betrag"] = str(betrag)
    return {"tex": a_tex, "start": start, "check": check}


# ---------------------------------------------------------------------------
# Familien
# ---------------------------------------------------------------------------

def _poly(rng, grad, lead):
    koeff = [lead] + [rng.randint(-3, 5) for _ in range(grad)]
    return sum(c * n ** (grad - i) for i, c in enumerate(koeff))


def _rational(rng):
    while True:
        kz = rng.randint(0, 2)
        d = rng.choice([0, 1, 1, 2, 2, 3])
        az, an_ = rng.randint(1, 5), rng.randint(1, 5)
        zaehler, nenner = _poly(rng, kz, az), _poly(rng, kz + d, an_)
        if sp.degree(nenner, n) == 0:
            continue
        werte = [(zaehler / nenner).subs(n, k) for k in range(1, 30)]
        if all(nenner.subs(n, k) > 0 and zaehler.subs(n, k) > 0 for k in range(1, 30)) and len(set(werte)) > 3:
            break
    a = zaehler / nenner
    c = sp.Rational(az, an_)
    if d == 0:
        return bewerten(sp.latex(a), "divergent", term=a, betrag=a, nullgrenze=c, p=0, c=c, quotient=1, wurzel=1,
                        extra={"minorante": {"passt": True, "warum": "Geht (aₙ ≥ C für große n), aber das notwendige Kriterium ist viel schneller.",
                                             "frage": FRAGEN["minorante"], "bereich": ["0", "1", False, False]}},
                        erklaerung=f"Zähler und Nenner haben denselben Grad: $a_n \\to {sp.latex(c)} \\ne 0$ ⇒ divergent.")
    erg = "absolut" if d >= 2 else "divergent"
    return bewerten(sp.latex(a), erg, term=a, betrag=a, p=d, c=c, quotient=1, wurzel=1,
                    erklaerung=(f"Gradunterschied {d}: $a_n \\approx \\frac{{{sp.latex(c)}}}{{n^{{{d}}}}}$. "
                                + ("Vergleich mit der konvergenten Reihe $\\sum 1/n^{" + str(d) + "}$ ⇒ (absolut) konvergent." if d >= 2
                                   else "Vergleich mit der harmonischen Reihe $\\sum 1/n$ ⇒ divergent.")
                                + " Quotienten- und Wurzelkriterium liefern hier 1 – keine Aussage!"))


def _p_reihe(rng):
    p = rng.choice([sp.Rational(1, 2), sp.Integer(1), sp.Rational(3, 2), sp.Integer(2), sp.Integer(3), sp.Integer(4), sp.Rational(1, 3)])
    a = 1 / n**p
    tex = {sp.Rational(1, 2): r"\frac{1}{\sqrt{n}}", sp.Rational(3, 2): r"\frac{1}{n\sqrt{n}}", sp.Rational(1, 3): r"\frac{1}{\sqrt[3]{n}}"}.get(p, sp.latex(a))
    erg = "absolut" if p > 1 else "divergent"
    return bewerten(tex, erg, term=a, betrag=a, p=p, c=1, quotient=1, wurzel=1, verdichtung=2 ** (1 - p),
                    erklaerung=f"$\\sum 1/n^p$ konvergiert genau für $p > 1$ (Bemerkung 15, Verdichtungssatz Beispiel 25/26). Hier ist $p = {sp.latex(p)}$.")


def _geometrisch(rng):
    art = rng.choice(["einfach", "summe", "einfach", "divergent"])
    if art == "summe":
        cq = rng.choice([4, 5, 6])
        u, v = rng.sample(range(2, cq), 2)
        a = (sp.Integer(u) ** n + sp.Integer(v) ** n) / sp.Integer(cq) ** n
        wert = sp.Rational(u, cq - u) + sp.Rational(v, cq - v)
        q = sp.Rational(max(u, v), cq)
        return bewerten(rf"\frac{{{u}^n + {v}^n}}{{{cq}^n}}", "absolut", term=a, betrag=a, geo=wert, quotient=q, wurzel=q,
                        erklaerung=rf"Aufteilen: $\sum (\tfrac{{{u}}}{{{cq}}})^n + \sum (\tfrac{{{v}}}{{{cq}}})^n$, beides geometrisch mit $|q|<1$. Ab $n=1$: $\sum_{{n\ge1}} q^n = \frac{{q}}{{1-q}}$ ⇒ Wert ${sp.latex(wert)}$.")
    if art == "divergent":
        q = sp.Rational(rng.choice([3, 4, 5]), rng.choice([2, 3])) if rng.random() < 0.7 else sp.Integer(1)
        if q <= 1:
            q = sp.Rational(5, 4)
        c = rng.randint(1, 4)
        a = c * q**n
        return bewerten(_geo_tex(c, q), "divergent", term=a, betrag=a, nullgrenze=sp.oo, geo=q, quotient=q, wurzel=q,
                        erklaerung=f"Geometrisch mit $q = {sp.latex(q)}$, $|q| \\ge 1$ ⇒ divergent (die Glieder gehen sogar gegen ∞).")
    zaehler, nenner = rng.choice([(1, 2), (1, 3), (2, 3), (3, 4), (2, 5), (1, 4)])
    q = sp.Rational(zaehler, nenner) * rng.choice([1, 1, -1])
    c = rng.choice([1, 2, 3, 5])
    start = rng.choice([0, 1, 1])
    a = c * q**n
    wert = c * q**start / (1 - q)
    return bewerten(_geo_tex(c, q), "absolut", start, term=a, betrag=abs(c) * abs(q) ** n, geo=wert, quotient=abs(q), wurzel=abs(q),
                    alternierend=q < 0,
                    extra={"leibniz": {"passt": True, "warum": "Geht auch (alternierend), aber geometrisch ist direkter und zeigt sogar absolute Konvergenz.",
                                       "frage": FRAGEN["leibniz"], "wert": "0"}} if q < 0 else None,
                    erklaerung=rf"Geometrische Reihe mit $q = {sp.latex(q)}$, $|q| < 1$ ⇒ absolut konvergent. Wert: $\sum_{{n={start}}}^\infty {_geo_tex(c, q)} = \frac{{{c}\,q^{{{start}}}}}{{1-q}} = {sp.latex(wert)}$.")


def _geo_tex(c, q) -> str:
    basis = sp.latex(q) if q.is_Integer and q > 0 else rf"\left({sp.latex(q)}\right)"
    return (f"{c} \\cdot " if c != 1 else "") + basis + "^n"


def _potenz_mal_geo(rng):
    k = rng.randint(1, 3)
    cq = rng.randint(2, 5)
    if rng.random() < 0.75:
        a = n**k / sp.Integer(cq) ** n
        return bewerten(rf"\frac{{{sp.latex(n**k)}}}{{{cq}^n}}", "absolut", term=a, betrag=a, quotient=sp.Rational(1, cq), wurzel=sp.Rational(1, cq),
                        erklaerung=rf"$\frac{{a_{{n+1}}}}{{a_n}} = \left(\frac{{n+1}}{{n}}\right)^{k} \cdot \frac{{1}}{{{cq}}} \to \frac{{1}}{{{cq}}} < 1$ ⇒ konvergent. (Wurzel: $\sqrt[n]{{n^{k}}} \to 1$, Beispiel 37.)")
    a = sp.Integer(cq) ** n / n**k
    return bewerten(sp.latex(a), "divergent", term=a, betrag=a, nullgrenze=sp.oo, quotient=cq, wurzel=cq,
                    erklaerung=rf"Exponentielles Wachstum schlägt jede Potenz: $a_n \to \infty$ ⇒ divergent. (Quotient: $\to {cq} > 1$.)")


def _fakultaet(rng):
    art = rng.choice(["c^n/n!", "n!/c^n", "n!/n^n", "n^n/(n!c^n)", "(n!)^2/(2n)!", "1/(2n)!", "2^n(n!)^2/(2n)!"])
    c = rng.choice([2, 3, 5, 10])
    kein_wurzel = {"wurzel": {"passt": False, "warum": "Wurzeln aus Fakultäten sind unhandlich – bei Fakultäten nimmt man das Quotientenkriterium."}}
    if art == "c^n/n!":
        a = sp.Integer(c) ** n / sp.factorial(n)
        return bewerten(rf"\frac{{{c}^n}}{{n!}}", "absolut", term=a, betrag=a, quotient=0, extra=kein_wurzel,
                        erklaerung=rf"$\frac{{a_{{n+1}}}}{{a_n}} = \frac{{{c}}}{{n+1}} \to 0 < 1$ ⇒ konvergent (Quotientenkriterium).")
    if art == "n!/c^n":
        a = sp.factorial(n) / sp.Integer(c) ** n
        return bewerten(rf"\frac{{n!}}{{{c}^n}}", "divergent", term=a, betrag=a, nullgrenze=sp.oo, quotient=sp.oo, extra=kein_wurzel,
                        erklaerung=rf"$\frac{{a_{{n+1}}}}{{a_n}} = \frac{{n+1}}{{{c}}} \to \infty$ ⇒ divergent; die Glieder gehen sogar gegen ∞.")
    if art == "n!/n^n":
        a = sp.factorial(n) / n**n
        return bewerten(r"\frac{n!}{n^n}", "absolut", term=a, betrag=a, quotient=sp.exp(-1), extra=kein_wurzel,
                        erklaerung=r"$\frac{a_{n+1}}{a_n} = \frac{(n+1)!\,n^n}{(n+1)^{n+1}\,n!} = \left(\frac{n}{n+1}\right)^n = \frac{1}{(1+\frac1n)^n} \to \frac{1}{e} < 1$ ⇒ konvergent.")
    if art == "n^n/(n!c^n)":
        c = rng.choice([2, 3])
        a = n**n / (sp.factorial(n) * sp.Integer(c) ** n)
        erg = "absolut" if c == 3 else "divergent"
        return bewerten(rf"\frac{{n^n}}{{n!\cdot {c}^n}}", erg, term=a, betrag=a, quotient=sp.E / c, nullgrenze=sp.oo if c == 2 else None, extra=kein_wurzel,
                        erklaerung=rf"$\frac{{a_{{n+1}}}}{{a_n}} = \frac{{(1+\frac1n)^n}}{{{c}}} \to \frac{{e}}{{{c}}}$ " + ("$< 1$ ⇒ konvergent." if c == 3 else "$> 1$ ⇒ divergent."))
    if art == "(n!)^2/(2n)!":
        a = sp.factorial(n) ** 2 / sp.factorial(2 * n)
        return bewerten(r"\frac{(n!)^2}{(2n)!}", "absolut", term=a, betrag=a, quotient=sp.Rational(1, 4), extra=kein_wurzel,
                        erklaerung=r"$\frac{a_{n+1}}{a_n} = \frac{(n+1)^2}{(2n+1)(2n+2)} \to \frac14 < 1$ ⇒ konvergent.")
    if art == "2^n(n!)^2/(2n)!":
        a = sp.Integer(2) ** n * sp.factorial(n) ** 2 / sp.factorial(2 * n)
        return bewerten(r"\frac{n!}{1\cdot 3\cdot 5 \cdots (2n-1)}", "absolut", term=a, betrag=a, quotient=sp.Rational(1, 2), extra=kein_wurzel,
                        erklaerung=r"$\frac{a_{n+1}}{a_n} = \frac{n+1}{2n+1} \to \frac12 < 1$ ⇒ konvergent.")
    a = 1 / sp.factorial(2 * n)
    return bewerten(r"\frac{1}{(2n)!}", "absolut", term=a, betrag=a, quotient=0, extra={
        **kein_wurzel, "majorante": {"passt": True, "warum": "Auch gut: $\\frac{1}{(2n)!} \\le \\frac{1}{n!}$ bzw. $\\le \\frac{1}{n^2}$.", "frage": FRAGEN["majorante"],
                                     "bereich": ["1", "oo", True, False]}},
        erklaerung=r"$\frac{a_{n+1}}{a_n} = \frac{1}{(2n+1)(2n+2)} \to 0 < 1$ ⇒ konvergent. (Oder Majorante $\frac1{n!}$.)")


def _wurzel_typ(rng):
    art = rng.choice(["((an+b)/(cn+d))^n", "(n/(n+1))^(n^2)", "(1-1/n)^(n^2)", "(1+1/n)^n", "(1+1/n)^(n^2)/c^n"])
    kein_quotient = {"quotient": {"passt": False, "warum": "Bei Ausdrücken der Form $(\\ldots)^n$ ist das Quotientenkriterium unhandlich – nimm die Wurzel."}}
    if art == "((an+b)/(cn+d))^n":
        a_, c_ = rng.choice([(1, 2), (2, 3), (1, 3), (3, 4), (3, 2), (4, 3)])
        b, d = rng.randint(1, 5), rng.randint(1, 6)
        a = ((a_ * n + b) / (c_ * n + d)) ** n
        w = sp.Rational(a_, c_)
        if w < 1:
            return bewerten(sp.latex(a), "absolut", term=a, betrag=a, wurzel=w, extra=kein_quotient,
                            erklaerung=rf"$\sqrt[n]{{a_n}} = \frac{{{a_}n+{b}}}{{{c_}n+{d}}} \to {sp.latex(w)} < 1$ ⇒ konvergent (Wurzelkriterium, vgl. Beispiel 34).")
        return bewerten(sp.latex(a), "divergent", term=a, betrag=a, wurzel=w, nullgrenze=sp.oo, extra=kein_quotient,
                        erklaerung=rf"$\sqrt[n]{{a_n}} \to {sp.latex(w)} > 1$ ⇒ divergent (die Glieder gehen sogar gegen ∞).")
    if art == "(n/(n+1))^(n^2)":
        a = (n / (n + 1)) ** (n**2)
        return bewerten(r"\left(\frac{n}{n+1}\right)^{n^2}", "absolut", term=a, betrag=a, wurzel=sp.exp(-1), extra=kein_quotient,
                        erklaerung=r"$\sqrt[n]{a_n} = \left(\frac{n}{n+1}\right)^{n} = \frac{1}{(1+\frac1n)^n} \to \frac1e < 1$ ⇒ konvergent.")
    if art == "(1-1/n)^(n^2)":
        a = (1 - 1 / n) ** (n**2)
        return bewerten(r"\left(1-\frac{1}{n}\right)^{n^2}", "absolut", term=a, betrag=a, wurzel=sp.exp(-1), extra=kein_quotient,
                        erklaerung=r"$\sqrt[n]{a_n} = \left(1-\frac1n\right)^{n} \to \frac1e < 1$ ⇒ konvergent (Übungsblatt 6, Aufgabe 2).")
    if art == "(1+1/n)^n":
        a = (1 + 1 / n) ** n
        return bewerten(r"\left(1+\frac{1}{n}\right)^{n}", "divergent", term=a, betrag=a, nullgrenze=sp.E, wurzel=1,
                        extra={"quotient": {"passt": False, "warum": "Quotientenkriterium liefert hier 1 – keine Aussage."}},
                        erklaerung=r"$a_n \to e \ne 0$ ⇒ keine Nullfolge ⇒ divergent.")
    c = rng.choice([2, 3])
    a = (1 + 1 / n) ** (n**2) / sp.Integer(c) ** n
    erg = "absolut" if c == 3 else "divergent"
    return bewerten(rf"\frac{{\left(1+\frac{{1}}{{n}}\right)^{{n^2}}}}{{{c}^n}}", erg, term=a, betrag=a, wurzel=sp.E / c,
                    nullgrenze=sp.oo if c == 2 else None, extra=kein_quotient,
                    erklaerung=rf"$\sqrt[n]{{a_n}} = \frac{{(1+\frac1n)^n}}{{{c}}} \to \frac{{e}}{{{c}}}$ " + ("$< 1$ ⇒ konvergent." if c == 3 else "$> 1$ ⇒ divergent."))


def _alternierend(rng):
    art = rng.choice(["1/(n+k)", "1/n^p", "n/(n+k)", "n/(n^2+k)", "1/sqrt(n)"])
    k = rng.randint(1, 5)
    if art == "1/(n+k)":
        b = 1 / (n + k)
        return bewerten(rf"\frac{{(-1)^n}}{{n+{k}}}", "bedingt", term=(-1) ** n * b, betrag=b, alternierend=True, p=1, c=1, quotient=1, wurzel=1,
                        extra={"majorante": {"passt": False, "warum": "$\\sum |a_n| = \\sum \\frac{1}{n+" + str(k) + "}$ divergiert (wie die harmonische Reihe) – keine konvergente Majorante."}},
                        erklaerung=rf"Leibniz: $\frac{{1}}{{n+{k}}}$ ist eine monoton fallende Nullfolge ⇒ konvergent. Aber $\sum \frac{{1}}{{n+{k}}}$ divergiert (Minorante/Vergleich mit $\sum\frac1n$) ⇒ **nicht absolut**, also bedingt konvergent.")
    if art == "1/n^p":
        p = rng.choice([2, 3, sp.Rational(3, 2)])
        b = 1 / n**p
        tex = r"\frac{(-1)^n}{n\sqrt{n}}" if p == sp.Rational(3, 2) else rf"\frac{{(-1)^n}}{{n^{{{p}}}}}"
        return bewerten(tex, "absolut", term=(-1) ** n * b, betrag=b, alternierend=True, p=p, c=1, quotient=1, wurzel=1,
                        erklaerung=rf"$|a_n| = \frac{{1}}{{n^{{{sp.latex(p)}}}}}$ und $\sum \frac{{1}}{{n^{{{sp.latex(p)}}}}}$ konvergiert ⇒ absolut konvergent (Majorante). Leibniz zeigt nur Konvergenz, nicht die absolute.")
    if art == "n/(n+k)":
        b = n / (n + k)
        return bewerten(rf"\frac{{(-1)^n\, n}}{{n+{k}}}", "divergent", term=(-1) ** n * b, betrag=b, alternierend=True, nullgrenze=1, quotient=1,
                        erklaerung=rf"$|a_n| = \frac{{n}}{{n+{k}}} \to 1 \ne 0$ ⇒ keine Nullfolge ⇒ divergent. (Leibniz greift nicht!)")
    if art == "n/(n^2+k)":
        b = n / (n**2 + k)
        return bewerten(rf"\frac{{(-1)^n\, n}}{{n^2+{k}}}", "bedingt", term=(-1) ** n * b, betrag=b, alternierend=True, p=1, c=1, quotient=1, wurzel=1,
                        extra={"majorante": {"passt": False, "warum": "$|a_n| \\approx \\frac1n$ – keine konvergente Majorante, $\\sum|a_n|$ divergiert."}},
                        erklaerung=rf"Leibniz: $\frac{{n}}{{n^2+{k}}}$ ist (ab einem Index) monoton fallend mit Grenzwert 0 ⇒ konvergent. $|a_n| \approx \frac1n$ ⇒ $\sum|a_n|$ divergiert ⇒ bedingt konvergent.")
    b = 1 / sp.sqrt(n)
    return bewerten(r"\frac{(-1)^n}{\sqrt{n}}", "bedingt", term=(-1) ** n * b, betrag=b, alternierend=True, p=sp.Rational(1, 2), c=1, quotient=1, wurzel=1,
                    extra={"majorante": {"passt": False, "warum": "$\\sum \\frac{1}{\\sqrt n}$ divergiert – keine konvergente Majorante."}},
                    erklaerung=r"Leibniz (Beispiel 30): $\frac{1}{\sqrt n}$ monoton fallende Nullfolge ⇒ konvergent; $\sum \frac{1}{\sqrt n}$ divergiert ⇒ bedingt konvergent.")


def _teleskop(rng):
    k = rng.randint(1, 3)
    H = sum(sp.Rational(1, j) for j in range(1, k + 1))
    if rng.random() < 0.5:
        a = 1 / n - 1 / (n + k)
        tex = rf"\left(\frac{{1}}{{n}} - \frac{{1}}{{n+{k}}}\right)"
        wert = H
    else:
        a = 1 / (n * (n + k))
        tex = rng.choice([rf"\frac{{1}}{{n(n+{k})}}", rf"\frac{{1}}{{n^2+{k}n}}"])
        wert = H / k
    return bewerten(tex, "absolut", term=a, betrag=a, teleskop=wert, p=2, c=k if a.is_Add else 1, quotient=1, wurzel=1,
                    erklaerung=rf"Teleskopsumme: $\frac{{1}}{{n}} - \frac{{1}}{{n+{k}}}$ – in $s_N$ bleiben nur die ersten {k} positiven Terme übrig, der Rest hebt sich weg (bzw. geht gegen 0). Wert: ${sp.latex(wert)}$.")


def _sonstige(rng):
    art = rng.choice(["sin^2/n^2", "cos/n^2", "1+1/n", "n^(1/n)"])
    if art == "sin^2/n^2":
        a = sp.sin(n) ** 2 / n**2
        return bewerten(r"\frac{\sin^2 n}{n^2}", "absolut", term=a, betrag=a, p=2, c=None,
                        extra={"grenzwert": {"passt": False, "warum": "$\\lim a_n n^2 = \\lim \\sin^2 n$ existiert nicht – nimm die direkte Abschätzung $\\sin^2 n \\le 1$."}},
                        erklaerung=r"$0 \le \frac{\sin^2 n}{n^2} \le \frac{1}{n^2}$ und $\sum\frac{1}{n^2}$ konvergiert ⇒ konvergent (Majorantenkriterium).")
    if art == "cos/n^2":
        a = sp.cos(n) / n**2
        return bewerten(r"\frac{\cos n}{n^2}", "absolut", term=a, betrag=sp.Abs(a), p=2, c=None,
                        extra={"grenzwert": {"passt": False, "warum": "$\\lim a_n n^2$ existiert nicht, und die Glieder sind nicht alle ≥ 0."}},
                        erklaerung=r"$\left|\frac{\cos n}{n^2}\right| \le \frac{1}{n^2}$ ⇒ absolut konvergent (Satz 2.8.17).")
    if art == "1+1/n":
        a = 1 + 1 / n
        return bewerten(r"\left(1 + \frac{1}{n}\right)", "divergent", term=a, betrag=a, nullgrenze=1, quotient=1, wurzel=1,
                        erklaerung=r"$a_n \to 1 \ne 0$ ⇒ divergent (Satz 2.8.2).")
    a = n ** (1 / n)
    return bewerten(r"\sqrt[n]{n}", "divergent", term=a, betrag=a, nullgrenze=1, quotient=1, wurzel=1,
                    erklaerung=r"$\sqrt[n]{n} \to 1 \ne 0$ (Beispiel 37) ⇒ divergent.")


FAMILIEN = [(_rational, 3), (_p_reihe, 1), (_geometrisch, 2), (_potenz_mal_geo, 2), (_fakultaet, 3), (_wurzel_typ, 2),
            (_alternierend, 3), (_teleskop, 1), (_sonstige, 1)]


def zufallsreihe(rng: random.Random) -> dict:
    fam = rng.choices([f for f, _ in FAMILIEN], weights=[w for _, w in FAMILIEN])[0]
    return fam(rng)
