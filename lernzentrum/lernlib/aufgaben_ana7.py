"""Klausur-Stil (Analysis, 1. Klausur Kapitel 0–2): Aufgaben nach dem Muster der Altklausuren 2025/2026 – eine Stufe schwerer.

Aufbau der Altklausuren: 5 Aufgaben à 4 Punkte – (1) ε-N per Definition / Induktion / Mengen-Wahrheitstafel,
(2) rekursive Folge / Grenzwerte mit Rechenregeln / Abbildungen, (3) vier Reihen mit Kriterium, (4) Induktion,
(5) vier Aussagen „Richtig oder falsch?“ mit Begründung bzw. Gegenbeispiel.
Die Builder (reihen_aufgabe, rf_aufgabe, …) werden auch für die Altklausuren unter aufgaben/altklausur_*.json benutzt.
"""
from fractions import Fraction
from math import factorial

from .aufgaben import _gefuehrt, generator
from .aufgaben_ana3 import _b, _wahl
from .aufgaben_ana5 import _bloecke

F, R, L, A, I = "Folgen und Grenzwerte", "Reihen", "Logik und Mengen", "Abbildungen", "Vollständige Induktion"


def _t(rng, frage, richtig, falsch, erkl=""):
    t = _wahl(rng, frage, richtig, falsch, richtig)
    t["erklaerung"] = erkl
    return t


def _teile_loesung(teile):
    return "\n\n".join(f"**{t['frage'].split('**')[1] if t['frage'].startswith('**') else ''}** {t['loesung']} {t.get('erklaerung', '')}" for t in teile)


# ---------------------------------------------------------------------------------------------------------------
# Reihen: vier Teilaufgaben „konvergent/divergent + Kriterium“
# ---------------------------------------------------------------------------------------------------------------

KRIT = {
    "maj2": "konvergent – Majoranten- bzw. Grenzwertkriterium mit $\\sum \\frac{1}{n^2}$",
    "min1": "divergent – Minoranten- bzw. Grenzwertkriterium mit $\\sum \\frac1n$",
    "null": "divergent – die Glieder bilden keine Nullfolge",
    "geo": "konvergent – Vergleich mit / Summe von geometrischen Reihen, $|q|<1$",
    "qk": "konvergent – Quotientenkriterium, Grenzwert $< 1$",
    "qg": "divergent – Quotientenkriterium, Grenzwert $> 1$",
    "wk": "konvergent – Wurzelkriterium, Grenzwert $< 1$",
    "leib": "konvergent, aber nicht absolut – Leibnizkriterium",
    "absalt": "absolut konvergent – $|a_n| \\le \\frac{C}{n^2}$, Majorantenkriterium",
    # immer falsche Ablenker
    "x_q1": "konvergent – Quotientenkriterium, weil $\\left|\\frac{a_{n+1}}{a_n}\\right| < 1$ für alle $n$",
    "x_null": "konvergent – die Glieder bilden eine Nullfolge",
    "x_tele": "konvergent – Teleskopsumme, alle Glieder heben sich weg",
    "x_leib": "konvergent – Leibnizkriterium",
}
ABLENKER = {
    "maj2": ["min1", "x_q1", "x_tele"], "min1": ["x_null", "x_q1", "maj2"], "null": ["x_leib", "leib", "x_null"],
    "geo": ["qg", "null", "min1"], "qk": ["qg", "x_null", "min1"], "qg": ["qk", "x_null", "geo"], "wk": ["null", "qk", "x_null"],
    "leib": ["absalt", "null", "min1"], "absalt": ["leib", "null", "x_q1"],
}


def reihe_teil(rng, nr, tex, key, erkl, start=1):
    falsch = [KRIT[k] for k in ABLENKER[key]]
    return _t(rng, f"**{nr})** $\\displaystyle\\sum_{{n={start}}}^{{\\infty}} {tex}$", KRIT[key], falsch, erkl)


def _reihe_zufall(rng, art):
    """Eine Reihe aus den Familien der Altklausuren (mit zufälligen Zahlen). → (tex, key, erklärung)"""
    a, b, c = rng.randint(2, 6), rng.randint(1, 7), rng.randint(2, 8)
    if art == "rat1":
        if rng.random() < 0.5:
            return (f"\\frac{{{a}n + {b}}}{{n^2 + {c}n + {b + 2}}}", "min1",
                    f"Gradunterschied 1: $n \\cdot a_n \\to {a} > 0$, Grenzwertkriterium mit der divergenten harmonischen Reihe.")
        return (f"\\frac{{{a}n^2 + {b}n}}{{{c}n^3 - n}}", "min1",
                f"$n \\cdot a_n \\to {_b(Fraction(a, c))} > 0$: Grenzwertkriterium mit $\\sum \\frac1n$ ⇒ divergent. (Quotientenkriterium liefert 1 – keine Aussage.)")
    if art == "rat2":
        return (f"\\frac{{{a}n + {b}}}{{{c}n^3 + {b}n}}", "maj2", f"$n^2 a_n \\to {_b(Fraction(a, c))}$: Grenzwertkriterium mit der konvergenten Reihe $\\sum \\frac{{1}}{{n^2}}$.")
    if art == "alt0":
        return (f"(-1)^n \\frac{{{a}n^2}}{{{c}n^2 + 1}}", "null", f"$|a_n| \\to {_b(Fraction(a, c))} \\ne 0$ – notwendiges Kriterium verletzt. Leibniz ist hier **nicht** anwendbar.")
    if art == "alt1":
        return (f"(-1)^n \\frac{{n}}{{{a}n^2 + {b}}}", "leib",
                f"$\\frac{{n}}{{{a}n^2+{b}}}$ ist eine monoton fallende Nullfolge ⇒ Leibniz. Betragsreihe $\\approx \\frac{{1}}{{{a}n}}$ divergiert ⇒ nicht absolut.")
    if art == "alt2":
        return (f"\\frac{{(-1)^n\\, n}}{{n^3 + {b}}}", "absalt", "$|a_n| \\le \\frac{n}{n^3} = \\frac{1}{n^2}$ ⇒ absolut konvergent (dann auch konvergent).")
    if art == "geo":
        p, q = sorted(rng.sample([2, 3, 4, 5], 2))
        r = rng.choice([x for x in [3, 4, 5, 6, 7] if x > q])
        return (f"\\frac{{{p}^n + {q}^n}}{{{r}^n}}", "geo",
                f"$= \\left(\\frac{{{p}}}{{{r}}}\\right)^n + \\left(\\frac{{{q}}}{{{r}}}\\right)^n$ – Summe zweier konvergenter geometrischer Reihen.")
    if art == "geo2":
        p, q = rng.choice([(3, 4), (2, 3), (3, 5), (4, 5)])
        return (f"\\frac{{{p}^n}}{{2^n + {q}^n}}", "geo", f"$0 < a_n \\le \\frac{{{p}^n}}{{{q}^n}} = \\left(\\frac{{{p}}}{{{q}}}\\right)^n$ – Majorante ist eine konvergente geometrische Reihe.")
    if art == "geodiv":
        q, r = rng.choice([(5, 4), (4, 3), (3, 2)])
        return (f"\\frac{{2^n + {q}^n}}{{{r}^n}}", "null", f"$\\left(\\frac{{{q}}}{{{r}}}\\right)^n \\to \\infty$ – keine Nullfolge.")
    if art == "fak":
        return rng.choice([
            ("\\frac{n!}{n^n}", "qk", "$\\frac{a_{n+1}}{a_n} = \\left(\\frac{n}{n+1}\\right)^n \\to \\frac1e < 1$."),
            (f"\\frac{{{c}^n}}{{(2n)!}}", "qk", f"$\\frac{{a_{{n+1}}}}{{a_n}} = \\frac{{{c}}}{{(2n+1)(2n+2)}} \\to 0$."),
            (f"\\frac{{n!}}{{{c}^n}}", "qg", f"$\\frac{{a_{{n+1}}}}{{a_n}} = \\frac{{n+1}}{{{c}}} \\to \\infty$ (die Glieder sind sogar keine Nullfolge)."),
            ("\\frac{(n!)^2}{(2n)!}", "qk", "$\\frac{a_{n+1}}{a_n} = \\frac{(n+1)^2}{(2n+1)(2n+2)} \\to \\frac14$."),
            (f"\\frac{{n^{a}}}{{{c}^n}}", "qk", f"$\\frac{{a_{{n+1}}}}{{a_n}} = \\left(\\frac{{n+1}}{{n}}\\right)^{a} \\frac{{1}}{{{c}}} \\to \\frac{{1}}{{{c}}}$."),
        ])
    if art == "tele":
        return (f"\\left(\\frac{{1}}{{{a}n - 1}} - \\frac{{1}}{{{a}n + 1}}\\right)", "maj2",
                f"**Falle:** keine Teleskopsumme ($\\frac{{1}}{{{a}(n+1)-1}} \\ne \\frac{{1}}{{{a}n+1}}$). Hauptnenner: $\\frac{{2}}{{{a * a}n^2 - 1}} \\le \\frac{{2}}{{{a * a - 1}n^2}}$ ⇒ Majorante $\\sum \\frac{{1}}{{n^2}}$.")
    if art == "epot":
        return rng.choice([
            (f"\\left(1 - \\frac{{1}}{{n}}\\right)^{{{a}n}}", "null", f"$a_n \\to e^{{-{a}}} \\ne 0$ – keine Nullfolge."),
            (f"\\left(\\frac{{n}}{{n+1}}\\right)^{{n^2}}", "wk", "$\\sqrt[n]{a_n} = \\left(\\frac{n}{n+1}\\right)^{n} \\to \\frac1e < 1$."),
            (f"\\left(\\frac{{{b}n + 1}}{{{b + a}n}}\\right)^n", "wk", f"$\\sqrt[n]{{a_n}} \\to \\frac{{{b}}}{{{b + a}}} < 1$."),
        ])
    raise ValueError(art)


ARTEN = ["rat1", "rat2", "alt0", "alt1", "alt2", "geo", "geo2", "geodiv", "fak", "fak", "tele", "epot"]


def reihen_aufgabe(rng, reihen, frage="Untersuchen Sie die folgenden Reihen auf Konvergenz. Geben Sie jeweils an, welches Konvergenzkriterium Sie verwendet haben."):
    """reihen: Liste von (tex, key, erklärung) – je eine Teilaufgabe a) b) c) d)."""
    teile = [reihe_teil(rng, "abcd"[i], *r) for i, r in enumerate(reihen)]
    return _gefuehrt(frage, teile, loesung=_teile_loesung(teile),
                     tipps=["Zuerst immer: Ist $(a_n)$ überhaupt eine Nullfolge?", "Rational in $n$ → Gradunterschied; Fakultät/Potenz → Quotient; $(-1)^n$ → Leibniz und Betragsreihe getrennt.",
                            "Quotientenkriterium mit Grenzwert $1$ heißt **keine Aussage**."])


@generator("ana.kl_reihen", "analysis", R, "Klausur-Stil: vier Reihen mit Kriterium", stufe=3)
def _kl_reihen(rng):
    """Wie Aufgabe 3 jeder Altklausur: vier Reihen, Ergebnis und Kriterium anklicken."""
    arten = rng.sample(ARTEN, 4)
    return reihen_aufgabe(rng, [_reihe_zufall(rng, a) for a in arten])


# ---------------------------------------------------------------------------------------------------------------
# Richtig oder falsch – mit Begründung (Aufgabe 5)
# ---------------------------------------------------------------------------------------------------------------

def _r(grund):
    return "Richtig – " + grund


def _f(grund):
    return "Falsch – " + grund


RF = [  # (Aussage, richtige Option, drei falsche Optionen)
    ("Jede konvergente Folge ist monoton.", _f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n} \\to 0$"), [_r("konvergente Folgen sind beschränkt und damit monoton"), _f("Gegenbeispiel $a_n = n$"), _f("Gegenbeispiel $a_n = (-1)^n$")]),
    ("Jede monotone Folge ist konvergent.", _f("Gegenbeispiel $a_n = n$"), [_r("Monotoniekriterium"), _f("Gegenbeispiel $a_n = (-1)^n$"), _f("Gegenbeispiel $a_n = \\frac1n$")]),
    ("Jede beschränkte Folge in $\\mathbb{R}$ ist konvergent.", _f("Gegenbeispiel $a_n = (-1)^n$"), [_r("Satz von Bolzano-Weierstraß"), _f("Gegenbeispiel $a_n = n$"), _r("Vollständigkeit von $\\mathbb{R}$")]),
    ("Sind $\\sum a_n$ und $\\sum b_n$ konvergent, so ist $\\sum (a_n + b_n)$ konvergent.", _r("die Partialsummen sind $s_n + t_n$, Grenzwertsatz für Summen"),
     [_f("Gegenbeispiel $a_n = \\frac1n,\\ b_n = -\\frac1n$"), _r("weil $a_n + b_n \\to 0$"), _f("nur bei absoluter Konvergenz")]),
    ("Ist $\\sum a_n$ konvergent, so ist $\\sum |a_n|$ konvergent.", _f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$ (Leibniz), $\\sum \\frac1n$ divergiert"),
     [_r("Dreiecksungleichung"), _f("Gegenbeispiel $a_n = \\frac{1}{n^2}$"), _r("Majorantenkriterium")]),
    ("Ist $(a_n)$ konvergent, so ist $\\left(\\frac{1}{a_n}\\right)$ konvergent.", _f("Gegenbeispiel $a_n = \\frac1n \\to 0$, aber $\\frac{1}{a_n} = n$"),
     [_r("Grenzwertsatz für Quotienten"), _f("Gegenbeispiel $a_n = n$"), _r("weil $\\frac{1}{a_n} \\to \\frac{1}{a}$")]),
    ("Ist $(a_n b_n)$ konvergent, so sind $(a_n)$ und $(b_n)$ konvergent.", _f("Gegenbeispiel $a_n = b_n = (-1)^n$, $a_n b_n = 1$"),
     [_r("Grenzwertsatz für Produkte"), _f("Gegenbeispiel $a_n = \\frac1n,\\ b_n = 2$"), _r("beide Faktoren müssen beschränkt sein")]),
    ("Mit dem Quotientenkriterium lässt sich für jede Reihe eine eindeutige Aussage treffen.", _f("$\\sum \\frac1n$ und $\\sum \\frac{1}{n^2}$ haben beide Quotientengrenzwert 1"),
     [_r("entweder $q<1$ oder $q>1$"), _f("es gilt nur für positive Glieder"), _r("sonst nimmt man das Wurzelkriterium")]),
    ("Bilden die Glieder $a_n$ eine monoton fallende Nullfolge, so konvergiert $\\sum a_n$.", _f("Gegenbeispiel $a_n = \\frac1n$ (harmonische Reihe)"),
     [_r("Leibnizkriterium"), _r("notwendiges Kriterium ist erfüllt"), _f("Gegenbeispiel $a_n = \\frac{1}{n^2}$")]),
    ("Divergiert $\\sum a_n$, so ist $(a_n)$ keine Nullfolge.", _f("Gegenbeispiel $a_n = \\frac1n$: Nullfolge, aber divergente Reihe"),
     [_r("Kontraposition des Nullfolgenkriteriums"), _f("Gegenbeispiel $a_n = 1$"), _r("Cauchy-Kriterium")]),
    ("Ist $(a_n)$ eine monotone Folge nicht-negativer Zahlen, so ist $\\sum (-1)^n a_n$ konvergent.", _f("Gegenbeispiel $a_n = 1$ (monoton, aber keine Nullfolge)"),
     [_r("Leibnizkriterium"), _f("Gegenbeispiel $a_n = \\frac1n$"), _r("die Partialsummen sind beschränkt")]),
    ("Sind $f, g: \\mathbb{R} \\to \\mathbb{R}$ surjektiv, so ist auch $f + g$ surjektiv.", _f("Gegenbeispiel $f(x) = x,\\ g(x) = -x$, $f+g = 0$"),
     [_r("Summe surjektiver Funktionen ist surjektiv"), _f("Gegenbeispiel $f(x) = g(x) = x$"), _r("Zwischenwertsatz")]),
    # schwerer (Nachklausur)
    ("Ist $(a_n)$ konvergent und $(b_n)$ divergent, so ist $(a_n + b_n)$ divergent.", _r("sonst wäre $b_n = (a_n + b_n) - a_n$ als Differenz konvergenter Folgen konvergent"),
     [_f("Gegenbeispiel $a_n = \\frac1n,\\ b_n = n$"), _f("Gegenbeispiel $a_n = 1,\\ b_n = -n$"), _r("weil $a_n + b_n$ unbeschränkt ist")]),
    ("Ist $\\sum a_n$ absolut konvergent, so ist $\\sum a_n^2$ konvergent.", _r("$a_n \\to 0$, also $|a_n| \\le 1$ ab einem $N$ und dann $a_n^2 \\le |a_n|$ – Majorante"),
     [_f("Gegenbeispiel $a_n = \\frac{1}{\\sqrt n}$"), _f("Gegenbeispiel $a_n = \\frac{(-1)^n}{n}$"), _r("Quotientenkriterium")]),
    ("Ist $\\sum a_n$ konvergent, so ist $\\sum a_n^2$ konvergent.", _f("Gegenbeispiel $a_n = \\frac{(-1)^n}{\\sqrt n}$: konvergent (Leibniz), aber $\\sum \\frac1n$ divergiert"),
     [_r("$a_n^2 \\le |a_n|$ für große $n$"), _f("Gegenbeispiel $a_n = \\frac{1}{n}$"), _r("Produkt konvergenter Reihen")]),
    ("Gilt $a_n \\to a$, so gilt $|a_n| \\to |a|$.", _r("$\\big||a_n| - |a|\\big| \\le |a_n - a|$ (umgekehrte Dreiecksungleichung)"),
     [_f("Gegenbeispiel $a_n = (-1)^n$"), _f("Gegenbeispiel $a_n = -\\frac1n$"), _r("weil $|x|$ monoton ist")]),
    ("Gilt $|a_n| \\to |a|$, so gilt $a_n \\to a$.", _f("Gegenbeispiel $a_n = (-1)^n$, $|a_n| \\to 1$, aber divergent"),
     [_r("umgekehrte Dreiecksungleichung"), _f("Gegenbeispiel $a_n = \\frac1n$"), _r("für $a = 0$ und damit allgemein")]),
    ("Ist $f \\circ g$ injektiv, so ist $g$ injektiv.", _r("aus $g(x) = g(y)$ folgt $f(g(x)) = f(g(y))$, also $x = y$"),
     [_f("Gegenbeispiel $g(x) = x^2$, $f(x) = \\sqrt{x}$"), _f("$f$ muss injektiv sein, nicht $g$"), _r("weil dann auch $f$ injektiv ist")]),
    ("Ist $f \\circ g$ surjektiv, so ist $g$ surjektiv.", _f("Gegenbeispiel $g: \\{1\\} \\to \\{1,2\\}$, $f: \\{1,2\\} \\to \\{1\\}$ – nur $f$ muss surjektiv sein"),
     [_r("jedes $z$ hat ein Urbild unter $g$"), _f("Gegenbeispiel $f = g = \\mathrm{id}$"), _r("Komposition erhält Surjektivität")]),
    ("Ist $(a_n)$ beschränkt und $b_n \\to 0$, so gilt $a_n b_n \\to 0$.", _r("$|a_n b_n| \\le C\\,|b_n| \\to 0$"),
     [_f("$(a_n)$ müsste konvergieren"), _f("Gegenbeispiel $a_n = (-1)^n,\\ b_n = \\frac1n$"), _r("Grenzwertsatz für Produkte")]),
    ("Jede Cauchy-Folge in $\\mathbb{Q}$ hat einen Grenzwert in $\\mathbb{Q}$.", _f("Dezimal-Näherungen $1;\\ 1{,}4;\\ 1{,}41;\\dots$ von $\\sqrt2$"),
     [_r("Cauchy-Folgen konvergieren immer"), _f("Gegenbeispiel $a_n = (-1)^n$"), _r("$\\mathbb{Q}$ ist dicht in $\\mathbb{R}$")]),
    ("Hat $(a_n)$ genau einen Häufungswert, so ist $(a_n)$ konvergent.", _f("Gegenbeispiel $a_{2k} = k,\\ a_{2k+1} = 0$: einziger Häufungswert 0, aber unbeschränkt"),
     [_r("Bolzano-Weierstraß"), _f("Gegenbeispiel $a_n = (-1)^n$"), _r("der Häufungswert ist der Grenzwert")]),
]


def rf_aufgabe(rng, eintraege, frage="Richtig oder falsch? Geben Sie eine Begründung oder ein Gegenbeispiel."):
    teile = [_t(rng, f"**{'abcd'[i]})** {a}", r, f, "") for i, (a, r, f) in enumerate(eintraege)]
    return _gefuehrt(frage, teile, loesung=_teile_loesung(teile),
                     tipps=["Standard-Gegenbeispiele: $(-1)^n$, $\\frac1n$, $n$, $\\frac{(-1)^n}{n}$.", "„Richtig“ braucht einen Satz aus dem Skript oder eine kurze Rechnung."])


@generator("ana.kl_rf", "analysis", F, "Klausur-Stil: Richtig oder falsch (4 Aussagen)", stufe=3)
def _kl_rf(rng):
    """Wie Aufgabe 5 jeder Altklausur: vier Aussagen, jeweils mit der richtigen Begründung."""
    return rf_aufgabe(rng, rng.sample(RF, 4))


# ---------------------------------------------------------------------------------------------------------------
# Abbildungen: vier Funktionen auf injektiv/surjektiv/bijektiv
# ---------------------------------------------------------------------------------------------------------------

EIG = ["bijektiv", "injektiv, aber nicht surjektiv", "surjektiv, aber nicht injektiv", "weder injektiv noch surjektiv"]
ABB = [  # (tex, index in EIG, Begründung)
    ("f: \\mathbb{Z} \\to \\mathbb{N},\\ f(n) = |n|", 2, "$f(1) = f(-1)$; jedes $m \\in \\mathbb{N}$ ist $f(m)$."),
    ("f: \\mathbb{N} \\to \\mathbb{N},\\ f(n) = n + 4", 1, "streng monoton; $0, 1, 2, 3$ werden nicht getroffen."),
    ("f: [-1,1] \\to [-1,1],\\ f(x) = x^2", 3, "$f(-1) = f(1)$; negative Werte werden nicht getroffen."),
    ("f: [0,1] \\to [4,7],\\ f(x) = x^3 + 2x + 4", 0, "streng monoton wachsend, stetig, $f(0) = 4$, $f(1) = 7$ (Zwischenwertsatz)."),
    ("f: [-1,1] \\to [0,10],\\ f(x) = x^2 + 4", 3, "$f(-1) = f(1)$; Bild ist nur $[4,5]$."),
    ("f: [-1,1] \\to [0,10],\\ f(x) = 10|x|", 2, "$f(-1) = f(1)$; Bild $= [0,10]$."),
    ("f: [-1,1] \\to [0,10],\\ f(x) = 5(x+1)", 0, "streng monoton, $f(-1) = 0$, $f(1) = 10$."),
    ("f: \\mathbb{Z} \\to \\mathbb{Z},\\ f(n) = 2n", 1, "$2n = 2m \\Rightarrow n = m$; ungerade Zahlen werden nicht getroffen."),
    ("f: \\mathbb{Z} \\to \\mathbb{Z},\\ f(n) = n + 3", 0, "Umkehrabbildung $m \\mapsto m - 3$."),
    ("f: \\mathbb{R} \\to [-1,1],\\ f(x) = \\sin x", 2, "periodisch; jeder Wert in $[-1,1]$ wird angenommen."),
    ("f: \\mathbb{R} \\to (0,\\infty),\\ f(x) = e^x", 0, "streng monoton, Umkehrfunktion $\\ln$."),
    ("f: \\mathbb{R} \\to \\mathbb{R},\\ f(x) = x^3 - x", 2, "$f(0) = f(1) = 0$; stetig, $\\to \\pm\\infty$, also surjektiv."),
    ("f: [1,\\infty) \\to [0,\\infty),\\ f(x) = x^2 - 1", 0, "streng monoton auf $[1,\\infty)$, $f(1) = 0$, unbeschränkt."),
    ("f: \\mathbb{N} \\to \\mathbb{Z},\\ f(n) = (-1)^n \\left\\lceil \\tfrac n2 \\right\\rceil", 0, "$0, -1, 1, -2, 2, \\dots$ – jede ganze Zahl genau einmal."),
    ("f: \\mathbb{R}^2 \\to \\mathbb{R},\\ f(x,y) = x + y", 2, "$f(1,0) = f(0,1)$; $f(t, 0) = t$."),
    ("f: (0,1) \\to (0,\\infty),\\ f(x) = \\frac1x", 1, "streng monoton fallend; Bild ist $(1,\\infty)$."),
]


def _abb_linear(rng):
    a, b = rng.randint(1, 5), rng.randint(0, 6)
    M = rng.choice([2 * a, 10, 2 * a + b])
    lo, hi = b - a, b + a
    if lo == 0 and hi == M:
        return (f"f: [-1,1] \\to [0,{M}],\\ f(x) = {a}(x+1)" if b == a else f"f: [-1,1] \\to [0,{M}],\\ f(x) = {a}x + {b}", 0, f"streng monoton, Bild $= [{lo},{hi}]$ – genau die Zielmenge.")
    if lo >= 0 and hi <= M:
        return (f"f: [-1,1] \\to [0,{M}],\\ f(x) = {a}x + {b}", 1, f"streng monoton ⇒ injektiv; Bild $[{lo},{hi}] \\ne [0,{M}]$.")
    return None


def abbildungen_aufgabe(rng, eintraege, frage="Untersuchen Sie die folgenden Abbildungen auf Injektivität, Surjektivität und Bijektivität."):
    teile = [_t(rng, f"**{'abcd'[i]})** ${tex}$", EIG[k], [e for j, e in enumerate(EIG) if j != k], g) for i, (tex, k, g) in enumerate(eintraege)]
    for t in teile:  # feste Reihenfolge der vier Eigenschaften
        richtig = t["eingabe"]["optionen"][t["check"]["richtig"][0]]
        t["eingabe"]["optionen"] = list(EIG)
        t["check"]["richtig"] = [EIG.index(richtig)]
    return _gefuehrt(frage, teile, loesung=_teile_loesung(teile),
                     tipps=["Injektiv widerlegen: zwei Stellen mit gleichem Wert. Surjektiv widerlegen: ein Wert der **Zielmenge**, der nie getroffen wird.",
                            "Auf Intervallen: streng monoton ⇒ injektiv; stetig + Randwerte = Zielmenge-Ränder ⇒ surjektiv (Zwischenwertsatz)."])


@generator("ana.kl_abbildungen", "analysis", A, "Klausur-Stil: vier Abbildungen (inj./surj./bij.)", stufe=2)
def _kl_abbildungen(rng):
    """Wie in der Klausur 2026 und im Ersatztermin 2025: vier Funktionen einordnen."""
    pool = list(ABB)
    lin = _abb_linear(rng)
    if lin:
        pool.append(lin)
    return abbildungen_aufgabe(rng, rng.sample(pool, 4))


# ---------------------------------------------------------------------------------------------------------------
# Grenzwerte mit Rechenregeln (Klausur 2026, Aufgabe 2)
# ---------------------------------------------------------------------------------------------------------------

def _gw_zufall(rng, art):
    a, b = rng.randint(2, 7), rng.randint(2, 7)
    if art == "rat":
        w = Fraction(a * 2, b)
        return (f"\\frac{{{2 * a}n^3 - 2n + 4}}{{{b}n^3 + 9n^2 - 3}}", w, [Fraction(0), Fraction(2 * a, 9), Fraction(4, 3), None],
                "Durch $n^3$ kürzen: Quotient der Leitkoeffizienten.")
    if art == "pot":
        c = rng.choice([3, 4, 5])
        d = c - 1
        return (f"\\frac{{{c}^{{n+2}} - {d}^{{n+1}}}}{{{c}^n + n}}", Fraction(c * c), [Fraction(c), Fraction(1), Fraction(c * c, d), None],
                f"Durch ${c}^n$ teilen: $\\frac{{{c * c} - {d}\\left(\\frac{{{d}}}{{{c}}}\\right)^n}}{{1 + \\frac{{n}}{{{c}^n}}}} \\to {c * c}$.")
    if art == "alt":
        return (f"\\frac{{(-1)^n n + {a}}}{{n^2 + {b}}}", Fraction(0), [Fraction(1), Fraction(-1), Fraction(a, b), "div"],
                "$\\left|\\frac{(-1)^n n + " + str(a) + "}{n^2+" + str(b) + "}\\right| \\le \\frac{n + " + str(a) + "}{n^2} \\to 0$ – Einschließung.")
    if art == "diff":
        p, q, r = rng.randint(2, 6), rng.randint(3, 8), rng.randint(1, 5)
        w = Fraction(p * q - r, q * q)
        return (f"\\frac{{n^2 + {p}n}}{{{q}n + {r}}} - \\frac{{n}}{{{q}}}", w, [Fraction(0), Fraction(p, q), Fraction(1, q), None],
                f"Hauptnenner: $\\frac{{{q}(n^2+{p}n) - n({q}n+{r})}}{{{q}({q}n+{r})}} = \\frac{{{p * q - r}n}}{{{q}({q}n+{r})}} \\to \\frac{{{p * q - r}}}{{{q * q}}}$.")
    if art == "wurzel":
        return (f"\\sqrt{{n^2 + {2 * a}n}} - n", Fraction(a), [Fraction(0), Fraction(2 * a), Fraction(1), None],
                f"Erweitern: $\\frac{{{2 * a}n}}{{\\sqrt{{n^2 + {2 * a}n}} + n}} \\to \\frac{{{2 * a}}}{{2}}$.")
    if art == "nwurzel":
        p, q = sorted(rng.sample([2, 3, 4, 5], 2))
        return (f"\\sqrt[n]{{{p}^n + {q}^n}}", Fraction(q), [Fraction(p + q), Fraction(1), Fraction(p * q), None],
                f"${q} \\le a_n \\le {q}\\sqrt[n]{{2}} \\to {q}$ – Einschließung.")
    raise ValueError(art)


def _gw_opt(w):
    if w == "div":
        return "divergent (kein Grenzwert)"
    if w is None:
        return "$+\\infty$ (bestimmt divergent)"
    return f"${_b(w)}$"


def grenzwerte_aufgabe(rng, eintraege, frage="Verwenden Sie die Rechenregeln für Grenzwerte, um die Grenzwerte der folgenden Folgen zu bestimmen."):
    teile = []
    for i, (tex, w, falsch, erkl) in enumerate(eintraege):
        fo = [o for o in dict.fromkeys(_gw_opt(x) for x in falsch) if o != _gw_opt(w)]
        teile.append(_t(rng, f"**{'abcd'[i]})** $a_n = {tex}$", _gw_opt(w), fo[:3], erkl))
    return _gefuehrt(frage, teile, loesung=_teile_loesung(teile),
                     tipps=["Rational: durch die höchste Potenz kürzen. Potenzen $c^n$: durch die größte Basis teilen.", "Differenzen: Hauptnenner oder (bei Wurzeln) 3. binomische Formel."])


@generator("ana.kl_grenzwerte", "analysis", F, "Klausur-Stil: vier Grenzwerte mit Rechenregeln", stufe=2)
def _kl_grenzwerte(rng):
    """Wie Aufgabe 2 der Klausur 2026: vier Folgen, Grenzwert anklicken."""
    return grenzwerte_aufgabe(rng, [_gw_zufall(rng, a) for a in rng.sample(["rat", "pot", "alt", "diff", "wurzel", "nwurzel"], 4)])


# ---------------------------------------------------------------------------------------------------------------
# Rekursive Folge (Altklausur 2025 A/B, Aufgabe 2) – geführt per Klick
# ---------------------------------------------------------------------------------------------------------------

def rekursiv_aufgabe(rng, a1, p, q):
    """a₁ gegeben, aₙ₊₁ = aₙ/p + q (p ≥ 2). Grenzwert L = qp/(p−1)."""
    a1, q = Fraction(a1), Fraction(q)
    Lw = q * p / (p - 1)
    L = _b(Lw)
    fallend = a1 > Lw
    rek = f"a_{{n+1}} = \\frac{{a_n}}{{{p}}} + {_b(q)}"
    rel, rel2 = ("\\ge", "\\le") if fallend else ("\\le", "\\ge")
    mono, schranke = ("monoton fallend", "nach unten") if fallend else ("monoton wachsend", "nach oben")
    a2 = a1 / p + q
    teile = [
        _t(rng, "**Schritt 1 – Kandidat.** Wenn die Folge gegen $a$ konvergiert, muss $a$ die Fixpunktgleichung erfüllen. Welcher Wert kommt heraus?",
           f"$a = {L}$", [f"$a = {_b(q)}$", f"$a = {_b(q * (p + 1) / p)}$", f"$a = {_b(a1)}$" if a1 != Lw else "$a = 0$"],
           f"$a = \\frac{{a}}{{{p}}} + {_b(q)} \\iff a\\left(1 - \\frac{{1}}{{{p}}}\\right) = {_b(q)} \\iff a = {L}$."),
        _t(rng, f"**Schritt 2 – Vermutung.** $a_1 = {_b(a1)}$, $a_2 = {_b(a2)}$. Was vermutest du?",
           f"$(a_n)$ ist {mono} und $a_n {rel} {L}$ für alle $n$", [f"$(a_n)$ ist {'monoton wachsend' if fallend else 'monoton fallend'} und $a_n {rel} {L}$ für alle $n$",
                                                               f"$(a_n)$ ist {mono} und $a_n {rel2} {L}$ für alle $n$", "$(a_n)$ ist nicht monoton, aber beschränkt"],
           f"Der Startwert liegt {'über' if fallend else 'unter'} dem Fixpunkt ${L}$ – die Folge läuft von dort auf ihn zu."),
        _t(rng, f"**Schritt 3 – Schranke per Induktion.** Wie lautet der Induktionsschritt für $a_n {rel} {L}$?",
           f"$a_{{n+1}} = \\frac{{a_n}}{{{p}}} + {_b(q)} {rel} \\frac{{{L}}}{{{p}}} + {_b(q)} = {L}$",
           [f"$a_{{n+1}} = \\frac{{a_n}}{{{p}}} + {_b(q)} {rel2} \\frac{{{L}}}{{{p}}} + {_b(q)} = {L}$", f"$a_{{n+1}} {rel} a_n {rel} {L}$, weil die Folge monoton ist",
            f"$a_{{n+1}} - {L} = a_n - {L}$"],
           "Die IV $a_n " + rel + " " + L + "$ wird eingesetzt; die Abbildung $x \\mapsto \\frac{x}{" + str(p) + "} + " + _b(q) + "$ ist monoton wachsend."),
        _t(rng, "**Schritt 4 – Monotonie.** Welche Rechnung zeigt sie (mit Schritt 3)?",
           f"$a_{{n+1}} - a_n = {_b(q)} - \\frac{{{p - 1}}}{{{p}}}\\,a_n = \\frac{{{p - 1}}}{{{p}}}\\left({L} - a_n\\right) {rel2} 0$",
           [f"$a_{{n+1}} - a_n = \\frac{{{p - 1}}}{{{p}}}\\left({L} - a_n\\right) {rel} 0$", f"$\\frac{{a_{{n+1}}}}{{a_n}} = \\frac{{1}}{{{p}}} < 1$",
            f"$a_{{n+1}} - a_n = {_b(q)} > 0$"],
           f"Wegen $a_n {rel} {L}$ ist die Klammer ${'\\le' if fallend else '\\ge'} 0$."),
        _t(rng, "**Schritt 5 – Schluss.** Was folgt?",
           f"{mono.capitalize()} und {schranke} beschränkt ⇒ konvergent (Monotoniekriterium); der Grenzwert erfüllt die Fixpunktgleichung, also $\\lim a_n = {L}$",
           [f"Beschränkt ⇒ konvergent (Bolzano-Weierstraß), also $\\lim a_n = {L}$", f"Monoton ⇒ konvergent, also $\\lim a_n = {L}$",
            f"Aus der Fixpunktgleichung allein folgt $\\lim a_n = {L}$"],
           "Die Fixpunktgleichung liefert nur den **Kandidaten** – die Konvergenz muss vorher gezeigt sein."),
    ]
    return _gefuehrt(f"Zeigen Sie, dass die rekursiv definierte Folge $a_1 = {_b(a1)}$, ${rek}$ für $n \\ge 1$ konvergent ist, und berechnen Sie den Grenzwert.",
                     teile, loesung=_teile_loesung(teile), tipps=["Erst Kandidat (Fixpunkt), dann Schranke per Induktion, dann Monotonie, dann Monotoniekriterium."],
                     visual={"werkzeug": "spinnweb", "f": f"x/{p} + {q}", "a1": str(a1)})


@generator("ana.kl_rekursiv", "analysis", F, "Klausur-Stil: rekursive Folge (geführt, Klick)", stufe=2)
def _kl_rekursiv(rng):
    """Wie Aufgabe 2 der Altklausur 2025: Monotonie + Schranke per Induktion + Fixpunkt."""
    p = rng.choice([2, 2, 3, 4])
    q = Fraction(rng.choice([1, 1, 2, 3]), rng.choice([1, 2, 4]))
    Lw = q * p / (p - 1)
    a1 = rng.choice([x for x in [0, 1, 2, 3, 4, 5, Fraction(1, 2)] if x != Lw])
    return rekursiv_aufgabe(rng, a1, p, q)


# ---------------------------------------------------------------------------------------------------------------
# ε-N per Definition mit quadratischem Nenner (Altklausur 2025 A/B, Aufgabe 1) – geführt per Klick
# ---------------------------------------------------------------------------------------------------------------

def eps_quad_aufgabe(rng, a, b, c, d):
    """aₙ = (a n² + b n + c)/(n² + d n) → a, mit e = b − a d ≥ 1, c ≥ 1."""
    e = b - a * d
    C = e + c
    dn = "n" if d == 1 else f"{d}n"
    an = f"\\frac{{{a}n^2 + {b}n + {c}}}{{n^2 + {dn}}}"
    zaehler = f"{e if e > 1 else ''}n + {c}"
    teile = [
        _t(rng, f"**Schritt 1 – Abstand.** Was ist $|a_n - {a}|$?", f"$\\dfrac{{{zaehler}}}{{n^2 + {dn}}}$",
           [f"$\\dfrac{{{b}n + {c}}}{{n^2 + {dn}}}$", f"$\\dfrac{{{abs(b + a * d)}n + {c}}}{{n^2 + {dn}}}$", f"$\\dfrac{{{c}}}{{n^2 + {dn}}}$"],
           f"${a}(n^2 + {dn}) = {a}n^2 + {a * d}n$ abziehen: übrig bleibt ${zaehler}$ im Zähler (positiv, Betrag fällt weg)."),
        _t(rng, "**Schritt 2 – Abschätzen.** Wir wollen $\\frac{C}{n}$. Welche Abschätzung ist für alle $n \\ge 1$ richtig?",
           f"$\\dfrac{{{zaehler}}}{{n^2 + {dn}}} \\le \\dfrac{{{e}n + {c}n}}{{n^2}} = \\dfrac{{{C}}}{{n}}$",
           [f"$\\dfrac{{{zaehler}}}{{n^2 + {dn}}} \\le \\dfrac{{{e}n}}{{n^2}} = \\dfrac{{{e}}}{{n}}$", f"$\\dfrac{{{zaehler}}}{{n^2 + {dn}}} \\ge \\dfrac{{{C}}}{{n}}$",
            f"$\\dfrac{{{zaehler}}}{{n^2 + {dn}}} \\le \\dfrac{{{C}}}{{n^2}}$"],
           f"Zähler vergrößern (${c} \\le {c}n$), Nenner verkleinern ($n^2 + {dn} \\ge n^2$). Die Konstante ${c}$ einfach wegzulassen wäre falsch!"),
        _t(rng, "**Schritt 3 – $N(\\varepsilon)$ wählen.**", f"$N(\\varepsilon) = \\dfrac{{{C}}}{{\\varepsilon}}$, denn $\\dfrac{{{C}}}{{n}} < \\varepsilon \\iff n > \\dfrac{{{C}}}{{\\varepsilon}}$",
           [f"$N(\\varepsilon) = {C}\\varepsilon$", f"$N(\\varepsilon) = \\dfrac{{\\varepsilon}}{{{C}}}$", f"$N(\\varepsilon) = \\sqrt{{\\dfrac{{{C}}}{{\\varepsilon}}}}$"], "Kleines $\\varepsilon$ ⇒ großes $N$."),
        _t(rng, "**Schritt 4 – Aufschreiben.**", f"Sei $\\varepsilon > 0$. Für alle $n > N(\\varepsilon) = \\frac{{{C}}}{{\\varepsilon}}$ gilt $|a_n - {a}| \\le \\frac{{{C}}}{{n}} < \\varepsilon$. Also $\\lim a_n = {a}$.",
           [f"Für $n \\to \\infty$ gilt $\\frac{{{C}}}{{n}} \\to 0$, also $\\lim a_n = {a}$ (Grenzwertsätze).", f"Es gibt ein $\\varepsilon > 0$ mit $|a_n - {a}| < \\varepsilon$ für alle $n$.",
            f"Sei $n > {C}$. Dann ist $|a_n - {a}| < 1$, also $\\lim a_n = {a}$."],
           "Die Angabe verbietet die Rechenregeln – der Beweis muss mit „Sei $\\varepsilon>0$ … für alle $n > N(\\varepsilon)$“ geführt werden."),
    ]
    return _gefuehrt(f"Beweisen Sie unmittelbar anhand der Definition des Grenzwertes (ohne Rechenregeln), dass $\\displaystyle\\lim_{{n\\to\\infty}} {an} = {a}$.",
                     teile, loesung=_teile_loesung(teile), visual={"werkzeug": "epsband", "f": f"({a}n^2+{b}n+{c})/(n^2+{d}n)", "a": str(a), "C": str(C)}, tipps=["Abstand ausrechnen, dann nach oben durch $\\frac{C}{n}$ abschätzen, dann $N(\\varepsilon)$."])


@generator("ana.kl_eps", "analysis", F, "Klausur-Stil: Grenzwert per Definition (geführt, Klick)", stufe=3)
def _kl_eps(rng):
    """Wie Aufgabe 1 der Altklausur 2025: quadratischer Bruch, ε-N-Beweis ohne Rechenregeln."""
    a, d = rng.randint(2, 5), rng.choice([1, 1, 2])
    b = a * d + rng.randint(1, 4)
    return eps_quad_aufgabe(rng, a, b, rng.randint(2, 9), d)


# ---------------------------------------------------------------------------------------------------------------
# Induktion (Aufgabe 1/4): Summe Σ(ak − b) und die Ungleichung Σk² ≤ (n+1)³/3 – als Bausteine
# ---------------------------------------------------------------------------------------------------------------

def _linsum(a, b):
    """Σ_{k=1}^n (ak − b) = n(an + a − 2b)/2 → (TeX rechte Seite ohne /2, halb?)."""
    c, halb = a - 2 * b, True
    if a % 2 == 0 and c % 2 == 0:
        a, c, halb = a // 2, c // 2, False
    k = "" if a == 1 else str(a)
    rechts = f"n({k}n {'+' if c > 0 else '-'} {abs(c)})" if c else f"{k}n^2"
    return rechts, halb


def induktion_summe_bloecke(rng, a, b):
    rechts, halb = _linsum(a, b)
    sg = lambda v: f"+ {v}" if v >= 0 else f"- {-v}"  # noqa: E731
    R_ = (lambda s: f"\\frac{{{s}}}{{2}}") if halb else (lambda s: s)
    rn1 = R_(rechts.replace("n", "(n+1)"))
    s = f"\\sum_{{k=1}}^{{n}} ({a}k - {b})"
    schritte = [
        f"**IA** $n = 1$: links $({a} - {b}) = {a - b}$, rechts ebenfalls ${a - b}$ (einsetzen) ✓",
        f"**IV:** Für ein $n \\ge 1$ gelte ${s} = {R_(rechts)}$.",
        f"**IS:** $\\sum_{{k=1}}^{{n+1}} ({a}k - {b}) = {s} + ({a}(n+1) - {b})$",
        f"$= {R_(rechts)} + {a}n {sg(a - b)}$ (nach IV)",
        f"$= {rn1}$ (ausmultiplizieren und vergleichen) $\\blacksquare$",
    ]
    return _bloecke(rng, f"Zeigen Sie mit vollständiger Induktion: ${s} = {R_(rechts)}$ für alle $n \\ge 1$. **Ein Baustein gehört nicht dazu.**", schritte,
                    [f"$= {R_(rechts)} + {a}n {sg(-b)}$ (nach IV)"], tipps=["Abgespalten wird der Summand mit $k = n+1$: $" + f"{a}(n+1) - {b} = {a}n {sg(a - b)}" + "$."])


@generator("ana.kl_induktion", "analysis", I, "Klausur-Stil: Induktionsbeweis aus Bausteinen", stufe=2)
def _kl_induktion(rng):
    """Wie Aufgabe 4 (2025) bzw. 1 (2026): Σ(ak − b) – oder schwerer: die Ungleichung Σk² ≤ (n+1)³/3."""
    if rng.random() < 0.35:
        schritte = [
            "**IA** $n=1$: $1 \\le \\frac{8}{3}$ ✓",
            "**IV:** Für ein $n \\ge 1$ gelte $\\sum_{k=1}^{n} k^2 \\le \\frac{(n+1)^3}{3}$.",
            "**IS:** $\\sum_{k=1}^{n+1} k^2 = \\sum_{k=1}^{n} k^2 + (n+1)^2 \\le \\frac{(n+1)^3}{3} + (n+1)^2$ (IV)",
            "Zu zeigen bleibt $\\frac{(n+1)^3}{3} + (n+1)^2 \\le \\frac{(n+2)^3}{3}$, d. h. $3(n+1)^2 \\le (n+2)^3 - (n+1)^3$.",
            "Es ist $(n+2)^3 - (n+1)^3 = 3(n+1)^2 + 3(n+1) + 1 \\ge 3(n+1)^2$ ✓ $\\blacksquare$",
        ]
        return _bloecke(rng, "Beweisen Sie mit vollständiger Induktion: $\\sum_{k=1}^{n} k^2 \\le \\frac{(n+1)^3}{3}$ für alle $n \\ge 1$. **Ein Baustein gehört nicht dazu.**",
                        schritte, ["$\\le \\frac{(n+1)^3}{3} + n^2$ (IV)"], tipps=["Bei Ungleichungen: IV einsetzen, dann die **Lücke** zur Behauptung für $n+1$ abschätzen.",
                                                                                  "$(x+1)^3 = x^3 + 3x^2 + 3x + 1$ mit $x = n+1$."])
    a = rng.randint(2, 7)
    return induktion_summe_bloecke(rng, a, rng.randint(1, a + 2))


# ---------------------------------------------------------------------------------------------------------------
# Mengen per Wahrheitstafel (Ersatztermin 2025, Aufgabe 1)
# ---------------------------------------------------------------------------------------------------------------

def _wf(f):
    return "\\ ".join("W" if f(x, y) else "F" for x, y in [(1, 1), (1, 0), (0, 1), (0, 0)])


MENGEN_ID = [  # (links, rechts, f_links, f_rechts, Zwischenspalte (tex, f))
    ("(A \\setminus B) \\cup B", "A \\cup B", lambda x, y: (x and not y) or y, lambda x, y: x or y, ("A \\setminus B", lambda x, y: x and not y)),
    ("A \\setminus (A \\cap B)", "A \\setminus B", lambda x, y: x and not (x and y), lambda x, y: x and not y, ("A \\cap B", lambda x, y: x and y)),
    ("(A \\cup B) \\setminus B", "A \\setminus B", lambda x, y: (x or y) and not y, lambda x, y: x and not y, ("A \\cup B", lambda x, y: x or y)),
    ("A \\cap (A \\cup B)", "A", lambda x, y: x and (x or y), lambda x, y: x, ("A \\cup B", lambda x, y: x or y)),
    ("(A \\setminus B) \\cup (B \\setminus A)", "(A \\cup B) \\setminus (A \\cap B)", lambda x, y: x != y, lambda x, y: x != y, ("A \\setminus B", lambda x, y: x and not y)),
]


def mengen_tafel_aufgabe(rng, i):
    l, r, fl, fr, (zt, zf) = MENGEN_ID[i]
    alle = ["W\\ W\\ W\\ F", "F\\ W\\ F\\ F", "W\\ F\\ F\\ F", "F\\ F\\ W\\ F", "W\\ W\\ F\\ F", "F\\ W\\ W\\ F", "W\\ F\\ W\\ W"]

    def opt(f):
        w = _wf(f)
        return f"${w}$", [f"${x}$" for x in alle if x != w][:3]

    zeilen = "Zeilen in der Reihenfolge $(x\\in A,\\ x\\in B) = (W,W),\\ (W,F),\\ (F,W),\\ (F,F)$."
    t1 = _t(rng, f"**Spalte 1:** $x \\in {zt}$", *opt(zf), zeilen)
    t2 = _t(rng, f"**Spalte 2:** $x \\in {l}$", *opt(fl), "")
    t3 = _t(rng, f"**Spalte 3:** $x \\in {r}$", *opt(fr), "")
    t4 = _t(rng, "**Schluss.**", f"Die Spalten für $x \\in {l}$ und $x \\in {r}$ stimmen in allen Zeilen überein, also ${l} = {r}$",
            [f"Die Spalten stimmen in einer Zeile überein, also ${l} = {r}$", f"Die Gleichheit folgt aus dem Venn-Diagramm", f"Die Spalten unterscheiden sich, die Aussage ist falsch"],
            "Gleichheit von Mengen heißt: $x \\in$ links $\\iff x \\in$ rechts – für jede Belegung.")
    teile = [t1, t2, t3, t4]
    return _gefuehrt(f"Beweisen Sie für alle Mengen $A, B$: ${l} = {r}$, indem Sie eine Wahrheitstafel für $x \\in {l}$ und für $x \\in {r}$ aufstellen. {zeilen}",
                     teile, loesung=_teile_loesung(teile), tipps=["$x \\in A \\setminus B$ heißt $x \\in A \\land x \\notin B$.", "Von innen nach außen auswerten."])


@generator("ana.kl_mengen", "analysis", L, "Klausur-Stil: Mengengleichheit per Wahrheitstafel", stufe=2)
def _kl_mengen(rng):
    """Wie Aufgabe 1 des Ersatztermins 2025: Spalten der Wahrheitstafel anklicken."""
    return mengen_tafel_aufgabe(rng, rng.randrange(len(MENGEN_ID)))


KLAUSUR_IDS = ["ana.kl_eps", "ana.kl_rekursiv", "ana.kl_grenzwerte", "ana.kl_reihen", "ana.kl_induktion", "ana.kl_abbildungen", "ana.kl_mengen", "ana.kl_rf"]
_ = factorial  # (für spätere Familien)
