"""Kurzchecks (Analysis-Nachklausur, Kapitel 0–2): schwer, kurz, quer über alle Klausurthemen gemischt.

Jeder Check ist **eine** Frage – ein Klick oder eine Zahl –, aber mit den Fallen der Nachklausur:
Fixpunkt ohne Konvergenz, Teleskop-Attrappen, Startindex bei geometrischen Reihen, „< 1 für jedes n“ statt Grenzwert,
falsche Gegenbeispiele, Verneinung mit ≥ statt >, Supremum ohne Maximum …
`ana.kurzcheck` mischt alle Themen; die Schwachstellen (rekursive Folgen, Reihen, Richtig/Falsch) kommen öfter dran.
"""
from fractions import Fraction
from math import floor, gcd

from .aufgaben import GENERATOREN, generator
from .aufgaben_ana3 import _b, _wahl
from .aufgaben_ana7 import ABB, EIG, RF

F, R, L, A, I, Z = ("Folgen und Grenzwerte", "Reihen", "Logik und Mengen", "Abbildungen", "Vollständige Induktion", "Zahlbereiche")
ZAHL_HINWEIS = ""  # das Eingabefeld zeigt schon Beispiele (3/4, sqrt(2) …)


def _mc(rng, frage, richtig, falsch, erkl, tipp=""):
    """Einfachauswahl: prüft sofort beim Klick, Lösung = richtige Option + Begründung."""
    return _wahl(rng, frage, richtig, falsch, f"{richtig}\n\n{erkl}", tipps=[tipp] if tipp else [])


def _zahl(frage, wert, erkl, tipp=""):
    return {"frage": frage + ZAHL_HINWEIS, "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(wert)},
            "loesung": erkl, "tipps": [tipp] if tipp else []}


def _bt(q):
    """Fraction als TeX, ganze Zahlen ohne Bruch."""
    return _b(Fraction(q))


def _fs(q):
    """Fraction als Eingabe-String."""
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


# ---------------------------------------------------------------------------------------------------------------
# Rekursive Folgen (Schwachstelle)
# ---------------------------------------------------------------------------------------------------------------

WURZEL_FIX = {2: 2, 6: 3, 12: 4, 20: 5, 30: 6}  # k -> L mit L² = k + L


def _rek_wurzel(rng):
    k = rng.choice(list(WURZEL_FIX))
    Lw = WURZEL_FIX[k]
    a1 = rng.choice([0, 1, Lw - 1, Lw + 1, Lw + 4, 2 * Lw + 3])
    if a1 == Lw:
        a1 = 0
    frage = f"$a_1 = {a1}$, $\\ a_{{n+1}} = \\sqrt{{{k} + a_n}}$. Welche Aussage stimmt?"
    if a1 < Lw:
        richtig = f"monoton wachsend, nach oben durch ${Lw}$ beschränkt, $\\lim a_n = {Lw}$"
        falsch = [f"monoton fallend, nach unten durch ${Lw}$ beschränkt, $\\lim a_n = {Lw}$", "monoton wachsend und unbeschränkt",
                  f"monoton wachsend, beschränkt, $\\lim a_n = {1 - Lw}$"]
        mono = f"$a_2 = \\sqrt{{{k + a1}}} > {a1} = a_1$"
    else:
        richtig = f"monoton fallend, nach unten durch ${Lw}$ beschränkt, $\\lim a_n = {Lw}$"
        falsch = [f"monoton wachsend, nach oben durch ${Lw}$ beschränkt, $\\lim a_n = {Lw}$", "monoton fallend, $\\lim a_n = 0$",
                  f"monoton fallend, beschränkt, $\\lim a_n = {1 - Lw}$"]
        mono = f"$a_2 = \\sqrt{{{k + a1}}} < {a1} = a_1$"
    rel = "\\le" if a1 < Lw else "\\ge"
    erkl = (f"Fixpunkt: $L^2 = {k} + L \\Rightarrow L \\in \\{{{Lw},\\ {1 - Lw}\\}}$; ${1 - Lw}$ entfällt, weil alle $a_n \\ge 0$. "
            f"Schranke per Induktion: $a_n {rel} {Lw} \\Rightarrow a_{{n+1}} = \\sqrt{{{k} + a_n}} {rel} \\sqrt{{{k + Lw}}} = {Lw}$. "
            f"Monotonie: {mono}, und weil $x \\mapsto \\sqrt{{{k}+x}}$ wachsend ist, überträgt sich das per Induktion.")
    return _mc(rng, frage, richtig, falsch, erkl, "Erst den Fixpunkt ausrechnen, dann schauen, ob $a_1$ darunter oder darüber liegt.")


def _rek_schritt(rng):
    k = rng.choice(list(WURZEL_FIX))
    Lw = WURZEL_FIX[k]
    frage = (f"$a_1 = 0$, $\\ a_{{n+1}} = \\sqrt{{{k} + a_n}}$. Im Induktionsschritt für „$a_n \\le {Lw}$ für alle $n$“ – "
             "welche Zeile ist ein korrekter Schritt?")
    richtig = f"$a_{{n+1}} = \\sqrt{{{k} + a_n}} \\overset{{\\text{{IV}}}}{{\\le}} \\sqrt{{{k} + {Lw}}} = {Lw}$"
    falsch = [f"$a_{{n+1}} \\le a_n \\overset{{\\text{{IV}}}}{{\\le}} {Lw}$",
              f"$a_{{n+1}} = \\sqrt{{{k} + a_n}} \\le \\sqrt{{{k}}} + \\sqrt{{a_n}} \\le {Lw}$",
              f"$a_{{n+1}} = \\sqrt{{{k} + a_{{n+1}}}} \\le {Lw}$, weil ${Lw}$ der Fixpunkt ist"]
    erkl = (f"IV einsetzen und benutzen, dass die Wurzel monoton ist. $a_{{n+1}} \\le a_n$ ist falsch (die Folge **wächst**), "
            f"$\\sqrt{{{k}}} + \\sqrt{{{Lw}}} > {Lw}$ ist zu grob, und die letzte Zeile benutzt $a_{{n+1}}$ im eigenen Beweis.")
    return _mc(rng, frage, richtig, falsch, erkl)


def _rek_quadrat(rng):
    a1 = rng.choice([Fraction(2), Fraction(3), Fraction(1, 2), Fraction(-1, 2), Fraction(-1), Fraction(-2), Fraction(2, 3)])
    frage = (f"$a_1 = {_bt(a1)}$, $\\ a_{{n+1}} = a_n^2$. Aus $L = L^2$ folgt $L \\in \\{{0, 1\\}}$. Was gilt für $(a_n)$?")
    opt = {"0": "konvergiert gegen $0$", "1": "konvergiert gegen $1$", "oo": "divergiert (bestimmt gegen $\\infty$)",
           "b": "divergiert, ist aber beschränkt"}
    if abs(a1) < 1:
        k, erkl = "0", f"$a_n = a_1^{{2^{{n-1}}}}$ mit $|a_1| < 1$ ⇒ $a_n \\to 0$ (ab $n = 2$ positiv, fallend, nach unten durch 0 beschränkt)."
    elif abs(a1) == 1:
        k, erkl = "1", "Ab $n = 2$ ist $a_n = 1$ – konstant."
    else:
        k, erkl = "oo", (f"$a_n = a_1^{{2^{{n-1}}}}$ mit $|a_1| > 1$ ⇒ $a_n \\to \\infty$. **Die Fixpunktgleichung gilt nur, wenn die Folge konvergiert** – "
                         "hier ist sie wertlos.")
    return _mc(rng, frage, opt[k], [v for j, v in opt.items() if j != k], erkl,
               "Fixpunkte sind nur Kandidaten. Erst Konvergenz zeigen (oder widerlegen).")


def _rek_affin(rng):
    q = rng.choice([Fraction(1, 2), Fraction(-1, 2), Fraction(1, 3), Fraction(-1, 3), Fraction(2, 3), Fraction(3, 4), Fraction(-3, 4)])
    r = rng.randint(1, 6) * rng.choice([1, -1])
    a1 = rng.randint(-3, 9)
    Lw = Fraction(r) / (1 - q)
    qtex = _bt(q) if q > 0 else f"\\left({_bt(q)}\\right)"
    frage = f"$a_1 = {a1}$, $\\ a_{{n+1}} = {qtex}\\, a_n {'+' if r > 0 else '-'} {abs(r)}$. Bestimme $\\lim a_n$."
    erkl = (f"Fixpunkt: $L = {_bt(q)} L {'+' if r > 0 else '-'} {abs(r)} \\Rightarrow L = {_bt(Lw)}$. Konvergenz: "
            f"$|a_{{n+1}} - L| = {_bt(abs(q))}\\,|a_n - L|$, also $|a_n - L| = ({_bt(abs(q))})^{{n-1}} |a_1 - L| \\to 0$."
            + (" Wegen $q < 0$ springt die Folge um $L$ – sie ist **nicht** monoton, konvergiert aber trotzdem." if q < 0 else ""))
    return _zahl(frage, _fs(Lw), erkl)


def _rek_heron(rng):
    c = rng.choice([2, 3, 5, 7, 4, 9, 10])
    a1 = rng.choice([1, c, c + 1])
    frage = f"$a_1 = {a1}$, $\\ a_{{n+1}} = \\frac12\\left(a_n + \\frac{{{c}}}{{a_n}}\\right)$. Gegen welchen Wert konvergiert $(a_n)$?"
    wert = {4: "2", 9: "3"}.get(c, f"sqrt({c})")
    erkl = (f"Fixpunkt: $L = \\frac12(L + \\frac{{{c}}}{{L}}) \\iff L^2 = {c}$, positive Lösung weil alle $a_n > 0$: $L = \\sqrt{{{c}}}$. "
            f"Ab $n = 2$ gilt $a_n \\ge \\sqrt{{{c}}}$ (AM-GM) und $a_{{n+1}} - a_n = \\frac{{{c} - a_n^2}}{{2a_n}} \\le 0$ – fallend und beschränkt.")
    return _zahl(frage, wert, erkl, "Fixpunktgleichung mit $L$ multiplizieren.")


def _rek_kehrwert(rng):
    frage = "$a_1 = 1$, $\\ a_{n+1} = \\dfrac{1}{1 + a_n}$. Welche Aussage stimmt?"
    richtig = "nicht monoton, konvergiert aber gegen $\\frac{\\sqrt5 - 1}{2}$"
    falsch = ["monoton fallend, $\\lim a_n = \\frac{\\sqrt5 - 1}{2}$", "monoton wachsend, $\\lim a_n = \\frac{\\sqrt5 - 1}{2}$",
              "konvergiert gegen $\\frac{-1 - \\sqrt5}{2}$"]
    erkl = ("$a_1 = 1,\\ a_2 = \\frac12,\\ a_3 = \\frac23,\\ a_4 = \\frac35$ – die Folge springt, weil $x \\mapsto \\frac{1}{1+x}$ **fallend** ist. "
            "Die Teilfolgen mit geraden/ungeraden Indizes sind monoton. Fixpunkt $L^2 + L - 1 = 0$, positive Lösung $\\frac{\\sqrt5-1}{2}$.")
    return _mc(rng, frage, richtig, falsch, erkl, "Rechne $a_2, a_3, a_4$ aus.")


def _rek_logistisch(rng):
    if rng.random() < 0.5:
        a1 = rng.choice([Fraction(1, 2), Fraction(1, 3), Fraction(1, 4), Fraction(2, 3), Fraction(3), Fraction(5)])
        frage = f"$a_1 = {_bt(a1)}$, $\\ a_{{n+1}} = \\dfrac{{2a_n}}{{1 + a_n}}$. Was ist $\\lim a_n$?"
        unten = a1 < 1
        erkl = ("Fixpunkte $0$ und $1$. $a_{n+1} - a_n = \\frac{a_n(1 - a_n)}{1 + a_n}$"
                + (" $> 0$ für $a_n \\in (0,1)$, und $a_n < 1 \\Rightarrow a_{n+1} < 1$ (⇔ $2a_n < 1 + a_n$): wachsend, beschränkt. "
                   "$0$ scheidet aus, weil die Folge wächst und $a_1 > 0$." if unten else
                   " $< 0$ für $a_n > 1$, und $a_n > 1 \\Rightarrow a_{n+1} > 1$: fallend, nach unten durch 1 beschränkt."))
        return _mc(rng, frage, "$1$", ["$0$", "$2$", "existiert nicht"], erkl)
    a1 = rng.choice([Fraction(1, 2), Fraction(1, 3), Fraction(2, 3)])
    frage = f"$a_1 = {_bt(a1)}$, $\\ a_{{n+1}} = a_n - a_n^2$. Was ist $\\lim a_n$?"
    erkl = ("$a_{n+1} - a_n = -a_n^2 \\le 0$: fallend. $a_n \\in (0,1) \\Rightarrow a_{n+1} = a_n(1 - a_n) \\in (0, 1)$: nach unten beschränkt. "
            "Fixpunkt: $L = L - L^2 \\Rightarrow L = 0$.")
    return _mc(rng, frage, "$0$", ["$1$", f"${_bt(a1)}$", "existiert nicht"], erkl)


REKURSIV = [_rek_wurzel, _rek_wurzel, _rek_schritt, _rek_quadrat, _rek_quadrat, _rek_affin, _rek_heron, _rek_kehrwert, _rek_logistisch]


@generator("ana.check_rekursiv", "analysis", F, "Kurzcheck: rekursive Folgen (schwer)", stufe=3)
def _check_rekursiv(rng):
    """Eine Frage zu einer rekursiven Folge: Monotonie, Schranke, Fixpunkt – und Fixpunkte, die gar kein Grenzwert sind."""
    return rng.choice(REKURSIV)(rng)


# ---------------------------------------------------------------------------------------------------------------
# Reihen (Schwachstelle)
# ---------------------------------------------------------------------------------------------------------------

def _reihe_fak(rng):
    if rng.random() < 0.5:
        c = rng.choice([1, 2, 3])
        tex = f"\\frac{{{'' if c == 1 else f'{c}^n '}n!}}{{n^n}}"
        g = f"\\frac{{{c}}}{{e}}"
        quot = f"$\\frac{{a_{{n+1}}}}{{a_n}} = {c} \\left(\\frac{{n}}{{n+1}}\\right)^n \\to {g}$"
        konv = c < 3
    else:
        c = rng.choice([2, 3])
        tex = f"\\frac{{n^n}}{{n!\\, {c}^n}}"
        g = f"\\frac{{e}}{{{c}}}"
        quot = f"$\\frac{{a_{{n+1}}}}{{a_n}} = \\frac{{1}}{{{c}}} \\left(1 + \\frac1n\\right)^n \\to {g}$"
        konv = c == 3
    richtig = f"{'konvergent' if konv else 'divergent'} – Quotientenkriterium, Grenzwert ${g} {'<' if konv else '>'} 1$"
    falsch = [f"{'divergent' if konv else 'konvergent'} – Quotientenkriterium, Grenzwert ${g} {'>' if konv else '<'} 1$",
              "keine Aussage möglich – der Quotient geht gegen $1$",
              "konvergent – $n^n$ wächst schneller als jede Exponentialfunktion" if not konv else "divergent – die Glieder bilden keine Nullfolge"]
    return tex, 1, richtig, falsch, f"{quot}. Merke: $e \\approx 2{{,}}718$, also $2 < e < 3$."


REIHEN_FEST = [
    ("\\left(\\frac{n}{n+1}\\right)^{n^2}", 1, "konvergent – Wurzelkriterium, $\\sqrt[n]{a_n} = \\left(1 - \\frac{1}{n+1}\\right)^n \\to \\frac1e < 1$",
     ["divergent – die Glieder gehen gegen $\\frac1e \\ne 0$", "keine Aussage – das Wurzelkriterium liefert $1$", "divergent – Minorante $\\sum \\frac1n$"],
     "Achtung, der Exponent ist $n^2$: die $n$-te Wurzel lässt $(\\dots)^n$ übrig, das geht gegen $\\frac1e$."),
    ("\\left(1 - \\frac1n\\right)^n", 1, "divergent – die Glieder gehen gegen $\\frac1e \\ne 0$",
     ["konvergent – Wurzelkriterium, $\\sqrt[n]{a_n} = 1 - \\frac1n < 1$", "konvergent – Majorante geometrische Reihe", "konvergent – Quotientenkriterium"],
     "Falle: $1 - \\frac1n < 1$ für jedes $n$ reicht **nicht** – das Wurzelkriterium braucht den Grenzwert, und der ist $1$."),
    ("\\left(\\sqrt{n+1} - \\sqrt{n}\\right)", 1, "divergent – Partialsummen $s_N = \\sqrt{N+1} - 1 \\to \\infty$",
     ["konvergent – Teleskopsumme, alles hebt sich weg", "konvergent – die Glieder bilden eine Nullfolge", "konvergent – Leibnizkriterium"],
     "Teleskop heißt nur: die Partialsummen sind einfach. Ob sie konvergieren, muss man noch nachsehen. (Auch: $a_n = \\frac{1}{\\sqrt{n+1}+\\sqrt n} \\ge \\frac{1}{2\\sqrt{n+1}}$.)"),
    ("\\frac{(n+1)^n}{n^{n+1}}", 1, "divergent – $n \\cdot a_n = \\left(1 + \\frac1n\\right)^n \\to e > 0$, Grenzwertkriterium mit $\\sum \\frac1n$",
     ["konvergent – die Glieder bilden eine Nullfolge", "konvergent – Wurzelkriterium, Grenzwert $\\frac1e$", "konvergent – Majorante $\\sum \\frac{1}{n^2}$"],
     "$a_n = \\frac1n \\left(1 + \\frac1n\\right)^n \\ge \\frac{2}{n}$ – Minorante harmonische Reihe."),
    ("\\frac{(n!)^2}{(2n)!}", 1, "konvergent – Quotientenkriterium, Grenzwert $\\frac14$",
     ["divergent – Quotientenkriterium, Grenzwert $4$", "keine Aussage – der Quotient geht gegen $1$", "divergent – die Glieder bilden keine Nullfolge"],
     "$\\frac{a_{n+1}}{a_n} = \\frac{(n+1)^2}{(2n+1)(2n+2)} \\to \\frac14$."),
    ("\\frac{(-1)^n}{\\sqrt n}", 1, "konvergent, aber nicht absolut – Leibniz; $\\sum \\frac{1}{\\sqrt n} \\ge \\sum \\frac1n$ divergiert",
     ["absolut konvergent – $\\frac{1}{\\sqrt n}$ ist eine Nullfolge", "divergent – die Betragsreihe divergiert", "absolut konvergent – Leibnizkriterium"],
     "Leibniz liefert nur Konvergenz. Divergente Betragsreihe heißt „nicht absolut“, **nicht** „divergent“."),
    ("\\frac{1}{\\sqrt{n(n+1)}}", 1, "divergent – $a_n \\ge \\frac{1}{n+1}$, Minorante harmonische Reihe",
     ["konvergent – $a_n \\le \\frac1n$, Majorantenkriterium", "konvergent – Teleskopsumme", "konvergent – Quotientenkriterium"],
     "Falle: $\\frac1n$ ist eine **divergente** Majorante – die beweist gar nichts."),
    ("(-1)^n \\left(1 + \\frac1n\\right)", 1, "divergent – $|a_n| \\to 1$, keine Nullfolge",
     ["konvergent – Leibniz, $1 + \\frac1n$ ist monoton fallend", "konvergent, aber nicht absolut", "absolut konvergent"],
     "Leibniz braucht eine **Nullfolge** – monoton fallend allein reicht nicht."),
    ("\\frac{(-1)^n\\, n}{n^2 + 1}", 1, "konvergent, aber nicht absolut – Leibniz; $|a_n| \\approx \\frac1n$",
     ["absolut konvergent – Majorante $\\frac{1}{n^2}$", "divergent – die Betragsreihe divergiert", "divergent – keine Nullfolge"],
     "$\\frac{n}{n^2+1}$ ist ab $n = 1$ fallend und Nullfolge; $\\frac{n}{n^2+1} \\ge \\frac{1}{2n}$, also nicht absolut."),
]


def _reihe_geo_summe(rng):
    d = rng.choice([4, 5, 6])
    b = rng.randint(1, d - 2)
    c = rng.choice([d - 1, d + 1])
    tex = f"\\frac{{{b}^n + {c}^n}}{{{d}^n}}"
    if c < d:
        return (tex, 0, f"konvergent – Summe zweier geometrischer Reihen ($q = \\frac{{{b}}}{{{d}}}$ und $q = \\frac{{{c}}}{{{d}}}$)",
                ["divergent – die Glieder bilden keine Nullfolge", f"divergent – Quotientenkriterium, Grenzwert $\\frac{{{c}}}{{{b}}}$",
                 "keine Aussage – Quotient geht gegen 1"], "Beide Quotienten sind $< 1$.")
    return (tex, 0, f"divergent – $a_n \\ge \\left(\\frac{{{c}}}{{{d}}}\\right)^n \\to \\infty$, keine Nullfolge",
            ["konvergent – Summe zweier geometrischer Reihen", f"konvergent – Quotientenkriterium, Grenzwert $\\frac{{{b}}}{{{d}}}$",
             "konvergent, aber nicht absolut"], f"$\\frac{{{c}}}{{{d}}} > 1$ – dieser Teil wächst über alle Grenzen.")


def _reihe_urteil(rng):
    w = rng.random()
    if w < 0.3:
        tex, start, r, f, e = _reihe_fak(rng)
    elif w < 0.4:
        tex, start, r, f, e = _reihe_geo_summe(rng)
    else:
        tex, start, r, f, e = rng.choice(REIHEN_FEST)
    return _mc(rng, f"Konvergiert $\\displaystyle\\sum_{{n={start}}}^{{\\infty}} {tex}$? Ergebnis **und** Begründung.", r, f, e,
               "Erst: Nullfolge? Dann: $n!$ oder $c^n$ ⇒ Quotient; alles hoch $n$ ⇒ Wurzel; Brüche ⇒ Vergleich mit $\\sum \\frac{1}{n^p}$.")


def _reihe_wert_geo(rng):
    p, r = rng.choice([(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5)])
    q = Fraction(p, r) * rng.choice([1, 1, -1])
    k = rng.choice([0, 1, 2, 2, 3])
    wert = q ** k / (1 - q)
    qtex = f"\\left({_bt(q)}\\right)"
    frage = f"Berechne $\\displaystyle\\sum_{{n={k}}}^{{\\infty}} {qtex}^n$."
    erkl = (f"$\\sum_{{n=k}}^\\infty q^n = \\frac{{q^k}}{{1 - q}}$ (erstes Glied durch $1 - q$). Hier: $\\frac{{{_bt(q ** k)}}}{{{_bt(1 - q)}}} = {_bt(wert)}$."
            + (" Falle: Startindex nicht $0$." if k else ""))
    return _zahl(frage, _fs(wert), erkl, "Erstes Glied durch $(1 - q)$ – auf den Startindex achten.")


def _reihe_wert_tele(rng):
    m = rng.choice([1, 2, 3])
    if rng.random() < 0.3:
        frage = "Berechne $\\displaystyle\\sum_{n=1}^{\\infty} \\frac{1}{4n^2 - 1}$."
        return _zahl(frage, "1/2", "$\\frac{1}{4n^2-1} = \\frac12\\left(\\frac{1}{2n-1} - \\frac{1}{2n+1}\\right)$ – Teleskop, übrig bleibt $\\frac12 \\cdot 1$.",
                     "Partialbruchzerlegung.")
    wert = Fraction(1, m) * sum(Fraction(1, j) for j in range(1, m + 1))
    nen = "n(n+1)" if m == 1 else f"n(n+{m})"
    glieder = "1" + "".join(" + \\frac{1}{%d}" % j for j in range(2, m + 1))
    frage = f"Berechne $\\displaystyle\\sum_{{n=1}}^{{\\infty}} \\frac{{1}}{{{nen}}}$."
    erkl = (f"$\\frac{{1}}{{{nen}}} = \\frac{{1}}{{{m}}}\\left(\\frac1n - \\frac{{1}}{{n+{m}}}\\right)$. Teleskop über {m} Schritte: "
            f"übrig bleiben die ersten {m} Glieder ${glieder}$, mal $\\frac{{1}}{{{m}}}$: ${_bt(wert)}$.")
    return _zahl(frage, _fs(wert), erkl, "Partialbruchzerlegung, dann die Partialsumme $s_N$ hinschreiben.")


def _reihe_wert_zwei(rng):
    c = rng.choice([3, 4, 5, 6])
    a, b = sorted(rng.sample(range(1, c), 2)) if c > 2 else (1, 1)
    wert = Fraction(c, c - a) + Fraction(c, c - b)
    frage = f"Berechne $\\displaystyle\\sum_{{n=0}}^{{\\infty}} \\frac{{{a}^n + {b}^n}}{{{c}^n}}$."
    erkl = f"Aufteilen: $\\frac{{1}}{{1 - \\frac{{{a}}}{{{c}}}}} + \\frac{{1}}{{1 - \\frac{{{b}}}{{{c}}}}} = {_bt(Fraction(c, c - a))} + {_bt(Fraction(c, c - b))} = {_bt(wert)}$."
    return _zahl(frage, _fs(wert), erkl)


@generator("ana.check_reihen", "analysis", R, "Kurzcheck: Reihen (schwer)", stufe=3)
def _check_reihen(rng):
    """Eine Reihe: konvergent oder nicht, mit welchem Kriterium – oder den Wert ausrechnen (Startindex!)."""
    w = rng.random()
    if w < 0.65:
        return _reihe_urteil(rng)
    return rng.choice([_reihe_wert_geo, _reihe_wert_geo, _reihe_wert_tele, _reihe_wert_zwei])(rng)


# ---------------------------------------------------------------------------------------------------------------
# Richtig oder falsch – eine Aussage (Schwachstelle)
# ---------------------------------------------------------------------------------------------------------------

def _r(g):
    return "Richtig – " + g


def _f(g):
    return "Falsch – " + g


RF_SCHWER = [
    ("Konvergiert $\\sum a_n$, so konvergiert $\\sum a_{2n}$.", _f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$: $\\sum a_{2n} = \\sum \\frac{1}{2n}$ divergiert"),
     [_r("Teilreihen konvergenter Reihen konvergieren"), _f("Gegenbeispiel $a_n = \\frac1n$"), _r("Cauchy-Kriterium")]),
    ("Konvergiert $\\sum a_n$ mit $a_n \\ge 0$, so konvergiert $\\sum a_{2n}$.", _r("die Partialsummen von $\\sum a_{2n}$ sind monoton und durch $\\sum a_n$ beschränkt"),
     [_f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$"), _f("Gegenbeispiel $a_n = \\frac1n$"), _r("Quotientenkriterium")]),
    ("Ist $(a_n^2)$ konvergent, so ist $(a_n)$ konvergent.", _f("Gegenbeispiel $a_n = (-1)^n$, $a_n^2 = 1$"),
     [_r("die Wurzel ist stetig"), _f("Gegenbeispiel $a_n = n$"), _r("Grenzwertsatz für Produkte")]),
    ("Gilt $a_n > 0$ für alle $n$ und $a_n \\to a$, so ist $a > 0$.", _f("Gegenbeispiel $a_n = \\frac1n \\to 0$"),
     [_r("Grenzwerte erhalten Ungleichungen"), _f("Gegenbeispiel $a_n = -\\frac1n$"), _r("Monotonie des Grenzwerts")]),
    ("Gilt $a_n < b_n$ für alle $n$ und konvergieren beide Folgen, so ist $\\lim a_n < \\lim b_n$.", _f("Gegenbeispiel $a_n = 0 < \\frac1n = b_n$, beide Grenzwerte $0$"),
     [_r("Grenzwerte erhalten strikte Ungleichungen"), _f("Gegenbeispiel $a_n = -n,\\ b_n = n$"), _r("Sandwich-Lemma")]),
    ("Sind $(a_n)$ und $(a_n b_n)$ konvergent, so ist $(b_n)$ konvergent.", _f("Gegenbeispiel $a_n = \\frac1n,\\ b_n = (-1)^n$"),
     [_r("$b_n = \\frac{a_n b_n}{a_n}$, Grenzwertsatz für Quotienten"), _f("Gegenbeispiel $a_n = 1,\\ b_n = n$"), _r("das Produkt ist beschränkt")]),
    ("Eine Folge ohne konvergente Teilfolge ist unbeschränkt.", _r("Kontraposition von Bolzano-Weierstraß"),
     [_f("Gegenbeispiel $a_n = (-1)^n$"), _f("Gegenbeispiel $a_n = n$"), _r("Monotoniekriterium")]),
    ("Hat $(a_n)$ zwei verschiedene Häufungswerte, so ist $(a_n)$ divergent.", _r("bei Konvergenz konvergiert jede Teilfolge gegen denselben Grenzwert"),
     [_f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$"), _r("die Folge ist dann unbeschränkt"), _f("Gegenbeispiel $a_n = (-1)^n$")]),
    ("Jede streng monoton wachsende Funktion $f: \\mathbb{R} \\to \\mathbb{R}$ ist bijektiv.", _f("$f(x) = e^x$ ist nicht surjektiv"),
     [_r("streng monoton ⇒ injektiv und surjektiv"), _f("Gegenbeispiel $f(x) = x^2$"), _r("Zwischenwertsatz")]),
    ("Ist $g \\circ f$ bijektiv, so ist $f$ bijektiv.", _f("$f: \\{1\\} \\to \\{1,2\\}$, $g: \\{1,2\\} \\to \\{1\\}$ – $f$ ist nur injektiv"),
     [_r("Faktoren einer Bijektion sind bijektiv"), _f("Gegenbeispiel $f = g = \\mathrm{id}$"), _r("$f^{-1} = (g \\circ f)^{-1} \\circ g$")]),
    ("Ist $g \\circ f$ surjektiv, so ist $g$ surjektiv.", _r("jedes $z$ ist $g(f(x))$, hat also das Urbild $f(x)$ unter $g$"),
     [_f("$f$ muss surjektiv sein, nicht $g$"), _f("Gegenbeispiel $f(x) = x,\\ g(x) = x^2$ auf $\\mathbb{R}$"), _r("weil dann auch $f$ surjektiv ist")]),
    ("Für alle $n \\in \\mathbb{N}$ mit $n \\ge 1$ gilt $2^n \\ge n^2$.", _f("$n = 3$: $8 < 9$"),
     [_r("Induktion mit Anfang $n = 1$"), _f("$n = 2$: $4 < 4$"), _r("$2^n$ wächst schneller als $n^2$")]),
    ("Für alle Mengen gilt $A \\setminus (B \\cap C) = (A \\setminus B) \\cap (A \\setminus C)$.", _f("$A = B = \\{1\\},\\ C = \\emptyset$: links $\\{1\\}$, rechts $\\emptyset$ (richtig wäre $\\cup$)"),
     [_r("De Morgan"), _f("$A = B = C = \\emptyset$"), _r("Distributivgesetz")]),
    ("Konvergiert $\\sum a_n$, so konvergiert $\\sum (a_n + a_{n+1})$.", _r("Partialsummen $s_N + (s_{N+1} - a_1) \\to 2s - a_1$"),
     [_f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$"), _r("$|a_n + a_{n+1}| \\le 2|a_n|$, Majorante"), _f("nur bei absoluter Konvergenz")]),
    ("Konvergiert $\\sum (a_n + a_{n+1})$, so konvergiert $\\sum a_n$.", _f("Gegenbeispiel $a_n = (-1)^n$: alle $a_n + a_{n+1} = 0$"),
     [_r("Partialsummen zurückrechnen"), _f("Gegenbeispiel $a_n = \\frac1n$"), _r("Grenzwertsatz für Summen")]),
    ("$\\sup\\{1 - \\frac1n : n \\ge 1\\}$ ist ein Maximum.", _f("das Supremum $1$ wird nie angenommen"),
     [_r("beschränkte Mengen haben ein Maximum"), _f("das Supremum ist $0$"), _r("Vollständigkeitsaxiom")]),
    ("Ist $(a_n)$ beschränkt, so konvergiert $\\left(\\frac{a_n}{n}\\right)$.", _r("$\\left|\\frac{a_n}{n}\\right| \\le \\frac{C}{n} \\to 0$"),
     [_f("Gegenbeispiel $a_n = (-1)^n$"), _r("Bolzano-Weierstraß"), _f("Gegenbeispiel $a_n = n$")]),
    ("Ist $\\sum a_n$ konvergent und $(b_n)$ beschränkt, so ist $\\sum a_n b_n$ konvergent.", _f("$a_n = \\frac{(-1)^n}{n},\\ b_n = (-1)^n$ ergibt $\\sum \\frac1n$"),
     [_r("$|a_n b_n| \\le C|a_n|$, Majorante"), _f("Gegenbeispiel $b_n = n$"), _r("Grenzwertsatz für Produkte")]),
    ("Ist $\\sum a_n$ absolut konvergent und $(b_n)$ beschränkt, so ist $\\sum a_n b_n$ konvergent.", _r("$|a_n b_n| \\le C|a_n|$ – Majorantenkriterium"),
     [_f("$a_n = \\frac{(-1)^n}{n},\\ b_n = (-1)^n$"), _f("Gegenbeispiel $b_n = n$"), _r("Leibnizkriterium")]),
    ("Für jede Abbildung $f$ gilt $f(M \\cap N) = f(M) \\cap f(N)$.", _f("$f(x) = x^2$, $M = \\{-1\\},\\ N = \\{1\\}$: links $\\emptyset$, rechts $\\{1\\}$"),
     [_r("Bilder vertauschen mit Schnitten"), _f("es gilt nur $\\supseteq$"), _r("für Urbilder gilt es ja auch")]),
    ("Für jede Abbildung $f$ gilt $f^{-1}(M \\cap N) = f^{-1}(M) \\cap f^{-1}(N)$.", _r("$f(x) \\in M \\cap N \\iff f(x) \\in M$ und $f(x) \\in N$"),
     [_f("$f(x) = x^2$, $M = \\{-1\\},\\ N = \\{1\\}$"), _f("nur für injektive $f$"), _r("nur für bijektive $f$")]),
    ("Die Verneinung von $\\forall \\varepsilon > 0\\ \\exists N\\ \\forall n \\ge N: |a_n - a| < \\varepsilon$ ist $\\exists \\varepsilon > 0\\ \\forall N\\ \\exists n \\ge N: |a_n - a| \\ge \\varepsilon$.",
     _r("Quantoren tauschen, die Ungleichung verneinen"),
     [_f("es müsste $|a_n - a| > \\varepsilon$ heißen"), _f("$\\varepsilon$ bleibt allquantifiziert"), _r("man verneint nur die Ungleichung")]),
    ("Jede Cauchy-Folge in $\\mathbb{R}$ ist beschränkt.", _r("mit $\\varepsilon = 1$: ab $N$ liegen alle Glieder in $(a_N - 1, a_N + 1)$"),
     [_f("Gegenbeispiel $a_n = (-1)^n$"), _f("Näherungen von $\\sqrt 2$"), _r("Cauchy-Folgen sind monoton")]),
]


@generator("ana.check_rf", "analysis", F, "Kurzcheck: Richtig oder falsch (schwer)", stufe=3)
def _check_rf(rng):
    """Eine Aussage, vier Begründungen – nur eine stimmt. Auch falsche Gegenbeispiele (die gar keine sind) als Falle."""
    aussage, richtig, falsch = rng.choice(RF_SCHWER + RF_SCHWER + RF)
    erkl = ("Ein Gegenbeispiel muss die **Voraussetzung erfüllen** und die Behauptung verletzen – die anderen Optionen tun eins davon nicht "
            "oder begründen mit einem Satz, der hier nicht greift.")
    return _mc(rng, f"Richtig oder falsch?\n\n{aussage}", richtig, falsch, erkl,
               "Standard-Gegenbeispiele: $(-1)^n$, $\\frac1n$, $\\frac{(-1)^n}{n}$, $n$. Prüfe bei jedem, ob die Voraussetzung gilt.")


# ---------------------------------------------------------------------------------------------------------------
# Grenzwerte und ε-N
# ---------------------------------------------------------------------------------------------------------------

def _gw_epsn(rng):
    a, c = rng.randint(1, 5), rng.randint(1, 4)
    b = rng.choice([x for x in range(-6, 12) if x not in (0, a * c)])
    D = abs(b - a * c)
    eps = rng.choice([Fraction(1, 10), Fraction(1, 100), Fraction(1, 50), Fraction(1, 20)])
    N = max(1, floor(D / eps - c) + 1)
    frage = (f"$a_n = \\dfrac{{{a}n {'+' if b >= 0 else '-'} {abs(b)}}}{{n + {c}}} \\to {a}$. Was ist das **kleinste** $N$ mit "
             f"$|a_n - {a}| < {_bt(eps)}$ für alle $n \\ge N$?")
    erkl = (f"$|a_n - {a}| = \\frac{{|{b} - {a * c}|}}{{n + {c}}} = \\frac{{{D}}}{{n + {c}}}$ (fällt in $n$). "
            f"$\\frac{{{D}}}{{n + {c}}} < {_bt(eps)} \\iff n > {_bt(D / eps)} - {c} = {_bt(D / eps - c)}$, also $N = {N}$.")
    return _zahl(frage, N, erkl, "Abstand exakt ausrechnen, dann nach $n$ auflösen. Strikt kleiner beachten.")


def _gw_wurzel(rng):
    a = rng.randint(1, 9)
    b = rng.randint(-a, 9)
    if rng.random() < 0.5:
        frage = f"Berechne $\\displaystyle\\lim_{{n\\to\\infty}} \\left(\\sqrt{{n^2 + {a}n {'+' if b >= 0 else '-'} {abs(b)}}} - n\\right)$."
        erkl = (f"Mit $\\sqrt{{\\dots}} + n$ erweitern: $\\frac{{{a}n {'+' if b >= 0 else '-'} {abs(b)}}}{{\\sqrt{{n^2 + {a}n {'+' if b >= 0 else '-'} {abs(b)}}} + n}}$, "
                f"durch $n$ teilen ⇒ $\\frac{{{a}}}{{1 + 1}} = {_bt(Fraction(a, 2))}$. Die Konstante ${b}$ spielt keine Rolle.")
    else:
        frage = f"Berechne $\\displaystyle\\lim_{{n\\to\\infty}} \\left(\\sqrt{{n + {a}\\sqrt n}} - \\sqrt n\\right)$."
        erkl = (f"Erweitern: $\\frac{{{a}\\sqrt n}}{{\\sqrt{{n + {a}\\sqrt n}} + \\sqrt n}}$, durch $\\sqrt n$ teilen ⇒ $\\frac{{{a}}}{{2}}$.")
    return _zahl(frage, _fs(Fraction(a, 2)), erkl, "Dritte binomische Formel: mit der Summe erweitern.")


def _gw_max(rng):
    a, b = sorted(rng.sample([2, 3, 4, 5, 7], 2))
    c = rng.randint(1, 9)
    frage = f"Berechne $\\displaystyle\\lim_{{n\\to\\infty}} \\sqrt[n]{{{a}^n + {b}^n + {c}}}$."
    erkl = (f"Sandwich (für große $n$): ${b}^n \\le {a}^n + {b}^n + {c} \\le 3 \\cdot {b}^n$, also ${b} \\le \\sqrt[n]{{\\dots}} \\le \\sqrt[n]{{3}} \\cdot {b} \\to {b}$. "
            "Die größte Basis gewinnt.")
    return _zahl(frage, b, erkl, "Größten Summanden ausklammern, $\\sqrt[n]{C} \\to 1$.")


EXP_GW = [  # (Folge, Grenzwert, Begründung)
    ("\\left(1 + \\frac{1}{n^2}\\right)^n", "1", "$\\left(1 + \\frac{1}{n^2}\\right)^n = \\left[\\left(1 + \\frac{1}{n^2}\\right)^{n^2}\\right]^{1/n}$; die Klammer geht gegen $e$, hoch $\\frac1n$ gegen $1$. (Bernoulli: $1 \\le \\dots \\le e^{1/n}$.)"),
    ("\\left(1 + \\frac1n\\right)^{n^2}", "\\infty", "$\\ge 1 + n^2 \\cdot \\frac1n = 1 + n$ (Bernoulli) – unbeschränkt."),
    ("\\left(\\frac{n}{n+1}\\right)^n", "\\frac1e", "$= \\frac{1}{(1 + \\frac1n)^n} \\to \\frac1e$."),
    ("\\left(1 + \\frac1n\\right)^{2n}", "e^2", "$= \\left[\\left(1 + \\frac1n\\right)^n\\right]^2 \\to e^2$."),
    ("\\left(1 - \\frac1n\\right)^n", "\\frac1e", "$\\left(1 - \\frac1n\\right)^n = \\left(\\frac{n-1}{n}\\right)^n = \\frac{1}{(1 + \\frac{1}{n-1})^{n-1}} \\cdot \\frac{n-1}{n} \\to \\frac1e$."),
    ("\\left(1 + \\frac{1}{2n}\\right)^n", "\\sqrt e", "$= \\left[\\left(1 + \\frac{1}{2n}\\right)^{2n}\\right]^{1/2} \\to \\sqrt e$."),
    ("\\frac{n!}{n^n}", "0", "$\\frac{n!}{n^n} = \\frac{1}{n} \\cdot \\frac{2}{n} \\cdots \\frac{n}{n} \\le \\frac1n$."),
    ("\\sqrt[n]{n^3}", "1", "$\\sqrt[n]{n^3} = \\left(\\sqrt[n]{n}\\right)^3 \\to 1$."),
    ("\\frac{n^{10}}{2^n}", "0", "Exponential schlägt Polynom: Quotient $\\frac{a_{n+1}}{a_n} \\to \\frac12$."),
]
EXP_WERTE = ["0", "1", "\\frac1e", "\\sqrt e", "e", "e^2", "\\infty"]


def _gw_exp(rng):
    folge, wert, erkl = rng.choice(EXP_GW)
    falsch = rng.sample([w for w in EXP_WERTE if w != wert], 3)
    return _mc(rng, f"$\\displaystyle\\lim_{{n\\to\\infty}} {folge} = \\ ?$", f"${wert}$", [f"${w}$" for w in falsch], erkl,
               "Auf die Form $\\left(1 + \\frac1m\\right)^m$ bringen – und genau auf den Exponenten schauen.")


@generator("ana.check_grenzwerte", "analysis", F, "Kurzcheck: Grenzwerte und ε-N (schwer)", stufe=3)
def _check_grenzwerte(rng):
    """Ein Grenzwert: kleinstes N zu ε, Wurzeldifferenzen, n-te Wurzeln, (1 + 1/n)^n-Varianten."""
    return rng.choice([_gw_epsn, _gw_epsn, _gw_wurzel, _gw_max, _gw_exp, _gw_exp])(rng)


# ---------------------------------------------------------------------------------------------------------------
# Induktion
# ---------------------------------------------------------------------------------------------------------------

def _fak(n):
    p = 1
    for k in range(2, n + 1):
        p *= k
    return p


UNGL = [  # (TeX, Prüffunktion)
    ("2^n > n^2", lambda n: 2 ** n > n ** 2),
    ("2^n > n^3", lambda n: 2 ** n > n ** 3),
    ("n! > 2^n", lambda n: _fak(n) > 2 ** n),
    ("n! > 3^n", lambda n: _fak(n) > 3 ** n),
    ("n! > n^3", lambda n: _fak(n) > n ** 3),
    ("2^n > 5n", lambda n: 2 ** n > 5 * n),
    ("3^n > n^3 + 1", lambda n: 3 ** n > n ** 3 + 1),
    ("2^n > n^2 + n", lambda n: 2 ** n > n ** 2 + n),
]


def _ind_start(rng):
    tex, ok = rng.choice(UNGL)
    n0 = max(n for n in range(0, 60) if not ok(n)) + 1
    werte = ", ".join(f"$n = {n}$: {'✓' if ok(n) else '✗'}" for n in range(max(0, n0 - 3), n0 + 1))
    frage = f"Ab welchem $n_0 \\in \\mathbb{{N}}$ gilt ${tex}$ für **alle** $n \\ge n_0$? Gib das kleinste solche $n_0$ an."
    erkl = (f"Durchprobieren: {werte}. Ab ${n0}$ trägt der Induktionsschritt (die linke Seite wächst um einen Faktor $\\ge 2$, "
            "die rechte um weniger). Kleine $n$, für die es zufällig auch gilt, zählen nicht – gefragt ist „für alle $n \\ge n_0$“.")
    return _zahl(frage, n0, erkl, "Werte bis etwa 10 ausrechnen – Vorsicht bei Gleichheit, gefragt ist strikt $>$.")


SUMMEN = [  # (Summe, richtige Formel, falsche Formeln, Probe)
    ("\\sum_{k=1}^{n} (2k - 1)", "n^2", ["(n+1)^2", "n(n+1)", "n^2 - 1"], "$n = 2$: $1 + 3 = 4$."),
    ("\\sum_{k=1}^{n} k \\cdot k!", "(n+1)! - 1", ["(n+1)!", "n \\cdot n!", "n! - 1"], "$n = 2$: $1 + 4 = 5 = 3! - 1$."),
    ("\\sum_{k=1}^{n} \\frac{1}{k(k+1)}", "\\frac{n}{n+1}", ["\\frac{1}{n+1}", "\\frac{n+1}{n+2}", "\\frac{n}{n+2}"], "$n = 1$: $\\frac12$; $n = 2$: $\\frac12 + \\frac16 = \\frac23$."),
    ("\\sum_{k=0}^{n} 2^k", "2^{n+1} - 1", ["2^n - 1", "2^{n+1}", "2^{n+1} + 1"], "$n = 1$: $1 + 2 = 3$."),
    ("\\sum_{k=1}^{n} k(k+1)", "\\frac{n(n+1)(n+2)}{3}", ["\\frac{n(n+1)(2n+1)}{6}", "\\frac{n(n+1)(n+2)}{6}", "\\frac{n^2(n+1)}{2}"], "$n = 2$: $2 + 6 = 8 = \\frac{2 \\cdot 3 \\cdot 4}{3}$."),
    ("\\prod_{k=2}^{n} \\left(1 - \\frac{1}{k^2}\\right)", "\\frac{n+1}{2n}", ["\\frac{n-1}{n}", "\\frac1n", "\\frac{n+1}{n}"], "$n = 2$: $\\frac34$; $n = 3$: $\\frac34 \\cdot \\frac89 = \\frac23 = \\frac{4}{6}$."),
    ("\\prod_{k=2}^{n} \\left(1 - \\frac1k\\right)", "\\frac1n", ["\\frac{n-1}{n}", "\\frac{1}{n-1}", "\\frac{n+1}{2n}"], "$n = 3$: $\\frac12 \\cdot \\frac23 = \\frac13$ – Teleskopprodukt."),
    ("\\sum_{k=1}^{n} \\frac{k}{2^k}", "2 - \\frac{n+2}{2^n}", ["2 - \\frac{n+1}{2^n}", "2 - \\frac{1}{2^n}", "\\frac{n}{2^{n-1}}"], "$n = 1$: $\\frac12 = 2 - \\frac32$; $n = 2$: $1 = 2 - 1$."),
]


def _ind_formel(rng):
    summe, richtig, falsch, probe = rng.choice(SUMMEN)
    return _mc(rng, f"Welche Formel gilt für alle $n$ (und ließe sich per Induktion beweisen)? $\\quad\\displaystyle {summe} = \\ ?$",
               f"${richtig}$", [f"${f}$" for f in falsch], f"Probe: {probe} Die anderen Formeln scheitern schon an einem kleinen $n$.",
               "Nicht beweisen – erst $n = 1, 2, 3$ einsetzen. Das schließt meist drei Optionen aus.")


TEILER = [("n^3 - n", lambda n: n ** 3 - n), ("5^n - 1", lambda n: 5 ** n - 1), ("7^n - 4^n", lambda n: 7 ** n - 4 ** n),
          ("n^5 - n", lambda n: n ** 5 - n), ("3^{2n} - 1", lambda n: 9 ** n - 1), ("n(n+1)(2n+1)", lambda n: n * (n + 1) * (2 * n + 1)),
          ("4^n + 6n - 1", lambda n: 4 ** n + 6 * n - 1)]


def _ind_teiler(rng):
    tex, f = rng.choice(TEILER)
    d = 0
    for n in range(1, 30):
        d = gcd(d, f(n))
    frage = f"Was ist die **größte** natürliche Zahl $d$, die ${tex}$ für **alle** $n \\ge 1$ teilt?"
    erkl = (f"Werte: " + ", ".join(f"$n={n}$: ${f(n)}$" for n in range(1, 4)) + f". Der ggT ist ${d}$ – und per Induktion "
            "zeigt man, dass $d$ wirklich immer teilt.")
    return _zahl(frage, d, erkl, "Die ersten drei Werte ausrechnen und den ggT nehmen.")


def _ind_pferde(rng):
    frage = ("„Alle Pferde haben dieselbe Farbe.“ Induktion über die Anzahl $n$: IA $n = 1$ ✓. Schritt: Von $n+1$ Pferden haben die ersten $n$ "
             "dieselbe Farbe (IV) und die letzten $n$ auch (IV); die Mengen überlappen, also alle dieselbe Farbe. **Wo ist der Fehler?**")
    richtig = "Beim Schritt $n = 1 \\to 2$ überlappen die beiden Mengen nicht"
    falsch = ["Der Induktionsanfang $n = 1$ ist falsch", "Die IV darf nicht zweimal benutzt werden", "Induktion funktioniert nur für Formeln, nicht für Aussagen über Mengen"]
    return _mc(rng, frage, richtig, falsch, "Bei $n + 1 = 2$ sind „die ersten $n$“ $= \\{1\\}$ und „die letzten $n$“ $= \\{2\\}$ – kein gemeinsames Pferd. "
               "Der Schritt muss für **jedes** $n \\ge n_0$ funktionieren.")


@generator("ana.check_induktion", "analysis", I, "Kurzcheck: Induktion (schwer)", stufe=3)
def _check_induktion(rng):
    """Startwert einer Ungleichung, richtige Summenformel, größter Teiler, Fehler im Induktionsbeweis."""
    return rng.choice([_ind_start, _ind_start, _ind_formel, _ind_formel, _ind_teiler, _ind_pferde])(rng)


# ---------------------------------------------------------------------------------------------------------------
# Abbildungen
# ---------------------------------------------------------------------------------------------------------------

ABB_SCHWER = [
    ("f: \\mathbb{R} \\setminus \\{1\\} \\to \\mathbb{R} \\setminus \\{1\\},\\ f(x) = \\frac{x+1}{x-1}", 0, "$f(f(x)) = x$ – $f$ ist ihre eigene Umkehrfunktion, und $f(x) = 1$ ist unmöglich."),
    ("f: \\mathbb{N} \\times \\mathbb{N} \\to \\mathbb{N},\\ f(m,n) = 2^m 3^n", 1, "Eindeutige Primfaktorzerlegung ⇒ injektiv; $5$ wird nie getroffen."),
    ("f: \\mathbb{N} \\to \\mathbb{N},\\ f(n) = \\left\\lfloor \\tfrac n2 \\right\\rfloor", 2, "$f(0) = f(1) = 0$; $m = f(2m)$."),
    ("f: \\mathbb{Z} \\to \\mathbb{Z},\\ f(n) = n^2 - n", 3, "$f(0) = f(1)$; $n(n-1)$ ist immer gerade, $1$ wird nie getroffen."),
    ("f: \\mathbb{R} \\to \\mathbb{R},\\ f(x) = x|x|", 0, "streng monoton wachsend, stetig, $\\to \\pm\\infty$; Umkehrung $y \\mapsto \\operatorname{sgn}(y)\\sqrt{|y|}$."),
    ("f: \\mathbb{R} \\to \\mathbb{R},\\ f(x) = \\frac{x}{1 + |x|}", 1, "streng monoton; Bild ist nur $(-1, 1)$."),
    ("f: (-1,1) \\to \\mathbb{R},\\ f(x) = \\frac{x}{1 - |x|}", 0, "streng monoton, stetig, $\\to \\pm\\infty$ an den Rändern."),
    ("f: \\mathbb{N} \\to \\mathbb{N},\\ f(n) = n + (-1)^n", 0, "vertauscht $0 \\leftrightarrow 1$, $2 \\leftrightarrow 3$, … – $f \\circ f = \\mathrm{id}$."),
    ("f: \\mathbb{Q} \\to \\mathbb{Q},\\ f(x) = x^3", 1, "streng monoton ⇒ injektiv; $2$ hat kein rationales Urbild ($\\sqrt[3]{2} \\notin \\mathbb{Q}$)."),
    ("f: \\mathbb{R} \\to \\mathbb{R},\\ f(x) = x^2 + x", 3, "$f(0) = f(-1) = 0$; Minimum $-\\frac14$, kleinere Werte nie."),
    ("f: \\mathbb{Z} \\to \\mathbb{N},\\ f(n) = \\begin{cases} 2n & n \\ge 0 \\\\ -2n - 1 & n < 0 \\end{cases}", 0, "gerade Zahlen aus $n \\ge 0$, ungerade aus $n < 0$ – jede genau einmal."),
    ("f: \\mathbb{Z} \\to \\mathbb{Z},\\ f(n) = 3n + 1", 1, "$3n + 1 = 3m + 1 \\Rightarrow n = m$; $0$ wird nicht getroffen."),
]


@generator("ana.check_abbildungen", "analysis", A, "Kurzcheck: Abbildungen (schwer)", stufe=3)
def _check_abbildungen(rng):
    """Eine Abbildung einordnen: bijektiv, nur injektiv, nur surjektiv oder keins – auf ℕ, ℤ, ℚ und Intervallen."""
    tex, k, grund = rng.choice(ABB_SCHWER + ABB_SCHWER + ABB)
    a = _wahl(rng, f"${tex}$ ist …", EIG[k], [e for j, e in enumerate(EIG) if j != k], f"{EIG[k]}: {grund}",
              tipps=["Injektiv widerlegen: zwei Stellen mit gleichem Wert. Surjektiv widerlegen: ein Wert der **Zielmenge**, der nie vorkommt."],
              mischen=False)
    a["eingabe"]["optionen"] = list(EIG)
    a["check"]["richtig"] = [k]
    return a


# ---------------------------------------------------------------------------------------------------------------
# Logik, Mengen, Supremum
# ---------------------------------------------------------------------------------------------------------------

SUP = [  # (Frage, Wert, Begründung)
    ("\\sup\\left\\{(-1)^n + \\frac1n : n \\ge 1\\right\\}", "3/2", "Gerade $n$: $1 + \\frac1n \\le \\frac32$ (bei $n = 2$), ungerade: $-1 + \\frac1n \\le 0$. Maximum $\\frac32$."),
    ("\\inf\\left\\{(-1)^n + \\frac1n : n \\ge 1\\right\\}", "-1", "Ungerade $n$: $-1 + \\frac1n > -1$, kommt beliebig nahe – Infimum $-1$, kein Minimum."),
    ("\\sup\\left\\{\\frac{n^2}{2^n} : n \\ge 1\\right\\}", "9/8", "$\\frac12, 1, \\frac98, 1, \\frac{25}{32}, \\dots$ – ab $n = 3$ fallend. Maximum bei $n = 3$."),
    ("\\inf\\left\\{x + \\frac1x : x > 0\\right\\}", "2", "$x + \\frac1x \\ge 2 \\iff (x - 1)^2 \\ge 0$, Gleichheit bei $x = 1$."),
    ("\\inf\\left\\{\\frac1n - \\frac1m : n, m \\ge 1\\right\\}", "-1", "$m = 1$, $n \\to \\infty$: $\\frac1n - 1 \\to -1$; nie kleiner, nie gleich."),
    ("\\sup\\{x \\in \\mathbb{Q} : x^2 < 2\\}", "sqrt(2)", "In $\\mathbb{R}$ ist das Supremum $\\sqrt 2$ – in $\\mathbb{Q}$ gäbe es keins."),
    ("\\sup\\left\\{\\frac{n-1}{n+1} : n \\ge 1\\right\\}", "1", "$\\frac{n-1}{n+1} = 1 - \\frac{2}{n+1} < 1$, kommt beliebig nahe."),
]

VERNEINUNG = [  # (Aussage, Verneinung, falsche Verneinungen)
    ("$(a_n)$ ist beschränkt: $\\exists C > 0\\ \\forall n: |a_n| \\le C$", "$\\forall C > 0\\ \\exists n: |a_n| > C$",
     ["$\\forall C > 0\\ \\exists n: |a_n| \\ge C$", "$\\exists C > 0\\ \\forall n: |a_n| > C$", "$\\forall C > 0\\ \\forall n: |a_n| > C$"]),
    ("$f$ ist injektiv: $\\forall x, y: f(x) = f(y) \\Rightarrow x = y$", "$\\exists x, y: f(x) = f(y) \\wedge x \\ne y$",
     ["$\\exists x, y: f(x) \\ne f(y) \\wedge x = y$", "$\\forall x, y: f(x) = f(y) \\Rightarrow x \\ne y$", "$\\exists x, y: f(x) = f(y) \\Rightarrow x \\ne y$"]),
    ("$f: A \\to B$ ist surjektiv: $\\forall y \\in B\\ \\exists x \\in A: f(x) = y$", "$\\exists y \\in B\\ \\forall x \\in A: f(x) \\ne y$",
     ["$\\forall y \\in B\\ \\exists x \\in A: f(x) \\ne y$", "$\\exists x \\in A\\ \\forall y \\in B: f(x) \\ne y$", "$\\exists y \\in B\\ \\exists x \\in A: f(x) \\ne y$"]),
    ("$a_n \\to a$: $\\forall \\varepsilon > 0\\ \\exists N\\ \\forall n \\ge N: |a_n - a| < \\varepsilon$", "$\\exists \\varepsilon > 0\\ \\forall N\\ \\exists n \\ge N: |a_n - a| \\ge \\varepsilon$",
     ["$\\exists \\varepsilon > 0\\ \\forall N\\ \\exists n \\ge N: |a_n - a| > \\varepsilon$", "$\\forall \\varepsilon > 0\\ \\forall N\\ \\exists n \\ge N: |a_n - a| \\ge \\varepsilon$",
      "$\\exists \\varepsilon > 0\\ \\exists N\\ \\forall n \\ge N: |a_n - a| \\ge \\varepsilon$"]),
    ("$(a_n)$ ist Cauchy: $\\forall \\varepsilon > 0\\ \\exists N\\ \\forall m, n \\ge N: |a_m - a_n| < \\varepsilon$",
     "$\\exists \\varepsilon > 0\\ \\forall N\\ \\exists m, n \\ge N: |a_m - a_n| \\ge \\varepsilon$",
     ["$\\exists \\varepsilon > 0\\ \\forall N\\ \\forall m, n \\ge N: |a_m - a_n| \\ge \\varepsilon$", "$\\forall \\varepsilon > 0\\ \\exists N\\ \\exists m, n \\ge N: |a_m - a_n| \\ge \\varepsilon$",
      "$\\exists \\varepsilon > 0\\ \\exists N\\ \\exists m, n \\ge N: |a_m - a_n| > \\varepsilon$"]),
]

MENGEN = [  # (links, richtig, falsch)
    ("A \\setminus (B \\cup C)", "(A \\setminus B) \\cap (A \\setminus C)", ["(A \\setminus B) \\cup (A \\setminus C)", "(A \\setminus B) \\cup C", "A \\cap (B \\setminus C)"]),
    ("A \\setminus (B \\cap C)", "(A \\setminus B) \\cup (A \\setminus C)", ["(A \\setminus B) \\cap (A \\setminus C)", "(A \\setminus B) \\cap C", "(A \\cap B) \\setminus C"]),
    ("(A \\cup B) \\setminus C", "(A \\setminus C) \\cup (B \\setminus C)", ["A \\cup (B \\setminus C)", "(A \\setminus C) \\cap (B \\setminus C)", "(A \\cup B) \\cap C"]),
    ("A \\cap (B \\setminus C)", "(A \\cap B) \\setminus C", ["(A \\cap B) \\setminus (A \\cap C^c)", "(A \\setminus C) \\cup B", "(A \\cap B) \\cup (A \\setminus C)"]),
    ("A \\setminus (A \\setminus B)", "A \\cap B", ["B", "\\emptyset", "A \\setminus B"]),
]


def _m_sup(rng):
    tex, wert, erkl = rng.choice(SUP)
    a = _zahl(f"Berechne $\\displaystyle {tex}$.", wert, erkl, "Ein paar Elemente hinschreiben – wird der Wert angenommen oder nur angenähert?")
    a["thema"] = Z
    return a


def _m_verneinung(rng):
    aussage, richtig, falsch = rng.choice(VERNEINUNG)
    return _mc(rng, f"Was ist die Verneinung? {aussage}", richtig, falsch,
               "Jeder Quantor kippt ($\\forall \\leftrightarrow \\exists$), die Reihenfolge bleibt; aus $<$ wird $\\ge$, aus $\\le$ wird $>$; "
               "aus $P \\Rightarrow Q$ wird $P \\wedge \\neg Q$.")


def _m_mengen(rng):
    links, richtig, falsch = rng.choice(MENGEN)
    return _mc(rng, f"Für alle Mengen $A, B, C$ gilt $\\ {links} = \\ ?$", f"${richtig}$", [f"${f}$" for f in falsch],
               "Elementweise: $x \\in$ links ⇔ … – oder mit einer Wahrheitstafel über $x \\in A$, $x \\in B$, $x \\in C$.")


@generator("ana.check_mengen", "analysis", L, "Kurzcheck: Logik, Mengen, Supremum (schwer)", stufe=3)
def _check_mengen(rng):
    """Verneinen mit Quantoren, Mengenidentitäten, Supremum/Infimum ausrechnen."""
    return rng.choice([_m_sup, _m_sup, _m_verneinung, _m_verneinung, _m_mengen])(rng)


# ---------------------------------------------------------------------------------------------------------------
# Alles gemischt
# ---------------------------------------------------------------------------------------------------------------

MISCHUNG = [  # Schwachstellen öfter
    ("ana.check_rekursiv", 3), ("ana.check_reihen", 3), ("ana.check_rf", 3),
    ("ana.check_grenzwerte", 2), ("ana.check_induktion", 1.5), ("ana.check_abbildungen", 1.5), ("ana.check_mengen", 1.5),
]


@generator("ana.kurzcheck", "analysis", F, "Kurzcheck: alles gemischt, schwer", stufe=3)
def _kurzcheck(rng):
    """Eine kurze, schwere Frage aus irgendeinem Klausurthema. Rekursive Folgen, Reihen und Richtig/Falsch kommen öfter."""
    gid = rng.choices([g for g, _ in MISCHUNG], weights=[w for _, w in MISCHUNG])[0]
    g = GENERATOREN[gid]
    a = g["fn"](rng)
    a.setdefault("thema", g["thema"])
    a["titel"] = g["titel"].replace(" (schwer)", "")
    return a
