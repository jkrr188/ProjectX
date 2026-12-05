"""Blatt-Aufgaben als PC-Variante (Analysis Kapitel 0–2): der entscheidende Schritt zum Anklicken statt Formeln tippen."""
from fractions import Fraction

from .aufgaben import generator
from .aufgaben_ana3 import _b, _poly, _wahl

_IND = [  # Summand a(k), F(n), a(n+1), F(n+1), a(n)
    ("k", "\\frac{n(n+1)}{2}", "(n+1)", "\\frac{(n+1)(n+2)}{2}", "n"),
    ("k^2", "\\frac{n(n+1)(2n+1)}{6}", "(n+1)^2", "\\frac{(n+1)(n+2)(2n+3)}{6}", "n^2"),
    ("(2k-1)", "n^2", "(2n+1)", "(n+1)^2", "(2n-1)"),
    ("2^k", "2^{n+1}-2", "2^{n+1}", "2^{n+2}-2", "2^n"),
    ("\\frac{1}{k(k+1)}", "\\frac{n}{n+1}", "\\frac{1}{(n+1)(n+2)}", "\\frac{n+1}{n+2}", "\\frac{1}{n(n+1)}"),
    ("k^3", "\\frac{n^2(n+1)^2}{4}", "(n+1)^3", "\\frac{(n+1)^2(n+2)^2}{4}", "n^3"),
    ("k\\cdot k!", "(n+1)!-1", "(n+1)\\cdot(n+1)!", "(n+2)!-1", "n\\cdot n!"),
]


@generator("ana.klick_induktion", "analysis", "Vollständige Induktion", "Induktionsschritt aufstellen (Klick)", stufe=2)
def _klick_induktion(rng):
    """Der Kern jeder Induktion: Welche Gleichung bleibt nach Einsetzen der IV zu zeigen?"""
    a, F, a1, F1, an = rng.choice(_IND)
    richtig = f"${F} + {a1} = {F1}$"
    falsch = [f"${F} + {an} = {F1}$", f"${F} \\cdot {a1} = {F1}$", f"${F1} + {a1} = {F}$"]
    return _wahl(rng, f"Behauptung: $\\sum_{{k=1}}^{{n}} {a} = {F}$ für alle $n \\ge 1$.\n\nIm Induktionsschritt $n \\to n+1$ spaltest du den letzten Summanden ab und setzt die IV ein. Welche Gleichung bleibt zu zeigen?",
                 richtig, falsch, f"$\\sum_{{k=1}}^{{n+1}} {a} = \\underbrace{{\\sum_{{k=1}}^{{n}} {a}}}_{{= {F}\\ \\text{{(IV)}}}} + {a1}$, und herauskommen soll die Formel mit $n+1$ statt $n$:\n\n{richtig}",
                 ["Der abgespaltene Summand ist der mit $k = n+1$.", "Rechts steht die Behauptung mit $n+1$ eingesetzt."])


@generator("ana.klick_eps", "analysis", "Folgen und Grenzwerte", "ε-N: Abstand zum Grenzwert (Klick)", stufe=2)
def _klick_eps(rng):
    """Der Rechenschritt im ε-N-Beweis: |aₙ − a| auf einen Bruch bringen."""
    while True:
        a, b, c, d = rng.randint(1, 5), rng.randint(-4, 6), rng.randint(2, 5), rng.randint(1, 6)
        D = b * c - a * d
        if D and b:
            break
    L = Fraction(a, c)
    nen = f"{c}({c}n+{d})"
    richtig = f"$\\dfrac{{{abs(D)}}}{{{nen}}}$"
    falsch = [f"$\\dfrac{{{abs(D)}}}{{{c}n+{d}}}$", f"$\\dfrac{{{abs(b * c + a * d)}}}{{{nen}}}$", f"$\\dfrac{{{abs(b - d) or 1}}}{{{c}n+{d}}}$"]
    return _wahl(rng, f"$a_n = \\dfrac{{{_poly([a, b])}}}{{{c}n+{d}}}$ hat den Grenzwert $a = {_b(L)}$. Wie groß ist $|a_n - a|$?", richtig, falsch,
                 f"Auf den Hauptnenner bringen: $a_n - {_b(L)} = \\dfrac{{{c}({_poly([a, b])}) - {a}({c}n+{d})}}{{{nen}}} = \\dfrac{{{D}}}{{{nen}}}$, also {richtig}.\n\n"
                 f"Weiter im Beweis: $\\dfrac{{{abs(D)}}}{{{nen}}} < \\dfrac{{{abs(D)}}}{{{c * c}\\,n}} < \\varepsilon$ für $n > N(\\varepsilon) = \\dfrac{{{abs(D)}}}{{{c * c}\\,\\varepsilon}}$.",
                 ["Hauptnenner ist $" + nen + "$.", "Im Zähler heben sich die $n$-Terme weg – übrig bleibt eine Zahl."])


@generator("ana.klick_polydiv", "analysis", "Ungleichungen und Terme", "Polynomdivision (Klick)", stufe=2)
def _klick_polydiv(rng):
    """Quotient und Rest einer Polynomdivision erkennen – mit Rest-Trick p(a)."""
    a = rng.choice([-3, -2, -1, 1, 2, 3])
    b, c, r = rng.randint(-4, 4), rng.randint(-5, 5), rng.randint(-6, 6)
    p = [1, b - a, c - a * b, r - a * c]
    div = f"x {'-' if a > 0 else '+'} {abs(a)}"

    def opt(bb, cc, rr):
        return f"$q(x) = {_poly([1, bb, cc], 'x')},\\quad r = {rr}$"

    richtig = opt(b, c, r)
    falsch = [opt(b, c, r + rng.choice([-2, -1, 1, 2])), opt(b, c + rng.choice([-1, 1]), r), opt(b - 2 * a, c, -r if r else 3)]
    return _wahl(rng, f"Teile $p(x) = {_poly(p, 'x')}$ durch $({div})$: $p(x) = ({div})\\cdot q(x) + r$. Was stimmt?", richtig, falsch,
                 f"**{richtig}**\n\nSchnelltest ohne Division: $r = p({a}) = {r}$ – damit fallen falsche Reste sofort weg. Den Quotienten liefert das Horner-Schema mit $x_0 = {a}$.",
                 [f"Der Rest ist $p({a})$ – einsetzen genügt.", "Kontrolliere beim Quotienten das konstante Glied: $-(" + str(a) + ")\\cdot q_0 + r$ muss das konstante Glied von $p$ ergeben."])


@generator("ana.klick_haeufung", "analysis", "Folgen und Grenzwerte", "Häufungswerte (Klick)", stufe=1)
def _klick_haeufung(rng):
    """Häufungswerte einer Folge mit (−1)ⁿ ablesen."""
    a, b = rng.randint(1, 5), rng.randint(-4, 4)
    bt = "" if b == 0 else (f" + {b}" if b > 0 else f" - {-b}")
    zwei, eins, sym, keine = f"$\\{{{b - a},\\ {b + a}\\}}$", f"$\\{{{b}\\}}$", f"$\\{{{-a},\\ {a}\\}}$", "keine Häufungswerte"
    art = rng.choice(["zwei", "zwei", "eins", "keine"])
    if art == "zwei":
        tex, richtig, grund = f"(-1)^n\\,\\frac{{{a if a > 1 else ''}n}}{{n+1}}{bt}", zwei, f"Gerade $n$: $\\to {a}{bt.replace(' ', '')} = {b + a}$, ungerade $n$: $\\to {b - a}$."
    elif art == "eins":
        tex, richtig, grund = f"\\frac{{(-1)^n\\cdot {a}}}{{n}}{bt}", eins, f"Der Bruch ist eine Nullfolge – die Folge konvergiert gegen ${b}$, der Grenzwert ist der einzige Häufungswert."
    else:
        tex, richtig, grund = f"(-1)^n\\cdot {a}n{bt}", keine, "Beide Teilfolgen sind unbeschränkt ($\\pm\\infty$) – es gibt keine konvergente Teilfolge."
    return _wahl(rng, f"Welche Häufungswerte hat $a_n = {tex}$?", richtig, [zwei, eins, sym, keine], f"**{richtig}** – {grund}",
                 ["Betrachte die Teilfolgen für gerades und ungerades $n$ getrennt."])


@generator("ana.klick_reihenwert", "analysis", "Reihen", "Wert der geometrischen Reihe (Klick)", stufe=1)
def _klick_reihenwert(rng):
    """Geometrische Reihe mit Startindex 0, 1 oder 2 – den Wert anklicken."""
    q = Fraction(rng.choice([-2, -1, 1, 1, 2, 3]), rng.choice([3, 4, 5]))
    if q.denominator == 1:
        q = Fraction(1, 2)
    c, s = rng.choice([1, 2, 3, 5]), rng.choice([0, 1, 1, 2])
    wert = c * q**s / (1 - q)
    kand = [c / (1 - q), c * q / (1 - q), c * q**2 / (1 - q), c / (1 + q), c * q**s / (1 + q), 1 / (1 - q)]
    falsch = [f"${_b(k)}$" for k in kand if k != wert]
    ct = "" if c == 1 else f"{c}\\cdot"
    return _wahl(rng, f"Welchen Wert hat $\\sum_{{n={s}}}^{{\\infty}} {ct}\\left({_b(q)}\\right)^n$?", f"${_b(wert)}$", falsch[:3],
                 f"$\\sum_{{n={s}}}^\\infty c\\,q^n = \\dfrac{{c\\,q^{{{s}}}}}{{1-q}}$ mit $c={c}$, $q={_b(q)}$: **${_b(wert)}$**.",
                 ["Für Start bei $n=0$: $\\frac{c}{1-q}$.", "Bei späterem Start den ersten Summanden $c\\,q^s$ ausklammern."])
