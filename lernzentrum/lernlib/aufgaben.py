"""Register aller Aufgaben-Generatoren.

Ein Generator bekommt ein random.Random (aus einem Seed) und gibt ein dict zurück:
    frage     Markdown mit LaTeX ($...$, $$...$$)
    eingabe   wie die App die Antwort abfragt (typ: zahl, vektor, matrix, ausdruck, auswahl, felder, automat, regex …)
    check     Prüf-Angabe für lernlib.pruefen
    loesung   Lösung als Markdown/LaTeX
    schritte  Rechenweg: Liste von {"text", "tex"}
    tipps     gestufte Tipps

Gleicher Seed -> gleiche Aufgabe. Darum kann der Server Antworten prüfen, ohne Aufgaben zu speichern,
und die KI kann über aufgabe_erzeugen() garantiert korrekte Aufgaben bekommen.

Neue Generatoren: Funktion mit @generator(...) dekorieren – die App zeigt sie automatisch an.
"""

from __future__ import annotations

import random
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

import sympy as sp

from lernlib import analysis as an
from lernlib import automaten as au
from lernlib import c_lab
from lernlib import linalg as la
from lernlib import numerik as nu
from lernlib.form import tex_matrix, tex_vektor, tex_zahl

GENERATOREN: dict[str, dict] = {}


def generator(id: str, fach: str, thema: str, titel: str, stufe: int = 2):
    def deco(fn):
        GENERATOREN[id] = {"id": id, "fach": fach, "thema": thema, "titel": titel, "stufe": stufe, "fn": fn,
                           "beschreibung": (fn.__doc__ or "").strip()}
        return fn
    return deco


def liste(fach: str | None = None) -> list[dict]:
    return [{k: v for k, v in g.items() if k != "fn"} for g in GENERATOREN.values() if fach is None or g["fach"] == fach]


def erzeugen(id: str, seed: int | None = None) -> dict:
    if id not in GENERATOREN:
        raise KeyError(f"Unbekannter Generator: {id}")
    if seed is None:
        seed = random.randrange(1, 2**31)
    g = GENERATOREN[id]
    rng = random.Random(f"{id}:{seed}")
    aufgabe = g["fn"](rng)
    aufgabe.setdefault("tipps", [])
    aufgabe.setdefault("schritte", [])
    return {"id": id, "seed": seed, "fach": g["fach"], "thema": g["thema"], "titel": g["titel"], **aufgabe}


def _s(x) -> str:
    """Wert für die Prüf-Angabe (als sympy-lesbarer String)."""
    return str(sp.nsimplify(x)) if not isinstance(x, Fraction) else f"{x.numerator}/{x.denominator}"


def _invertierbar(rng, n, lo=-4, hi=4):
    while True:
        A = [[rng.randint(lo, hi) for _ in range(n)] for _ in range(n)]
        if la.det(la.M(A)) != 0:
            return la.M(A)


# ===========================================================================
# NRLA – Numerisches Rechnen und Lineare Algebra
# ===========================================================================

@generator("nrla.lgs", "nrla", "Lineare Gleichungssysteme", "LGS mit Gauß lösen")
def _lgs(rng):
    """3×3-System mit ganzzahliger Lösung; Rechenweg mit allen Zeilenumformungen."""
    while True:
        A = _invertierbar(rng, 3, -3, 3)
        xs = [Fraction(rng.randint(-3, 4)) for _ in range(3)]
        b = [sum(a * v for a, v in zip(row, xs)) for row in A]
        if max(abs(v) for v in b) <= 25:
            break
    var = "xyz"
    zeilen = []
    for row, bi in zip(A, b):
        terms = ""
        for j, a in enumerate(row):
            if a == 0:
                continue
            sign = "-" if a < 0 else ("+" if terms else "")
            coef = "" if abs(a) == 1 else str(abs(a))
            terms += f" {sign} {coef}{var[j]}" if terms else f"{'-' if a < 0 else ''}{coef}{var[j]}"
        zeilen.append(f"{terms} &= {tex_zahl(bi)}")
    _, _, schritte = la.lgs_loesen(A, b)
    return {
        "frage": "Löse das lineare Gleichungssystem mit dem Gauß-Verfahren:\n\n$$\\begin{aligned}" + r" \\ ".join(zeilen) + "\\end{aligned}$$",
        "eingabe": {"typ": "vektor", "labels": ["x", "y", "z"]},
        "check": {"typ": "vektor", "werte": [_s(v) for v in xs]},
        "loesung": f"$x = {tex_zahl(xs[0])},\\ y = {tex_zahl(xs[1])},\\ z = {tex_zahl(xs[2])}$",
        "schritte": schritte,
        "tipps": ["Schreibe die erweiterte Koeffizientenmatrix $(A\\,|\\,b)$ auf.",
                  "Erzeuge mit dem ersten Pivot Nullen unter der ersten Spalte, dann mit dem zweiten unter der zweiten.",
                  "Aus der Zeilenstufenform rückwärts einsetzen: zuerst z, dann y, dann x."],
    }


@generator("nrla.matmul", "nrla", "Matrizen", "Matrizen multiplizieren", 1)
def _matmul(rng):
    """(2×3)·(3×2) – Zeile mal Spalte."""
    A = la.M([[rng.randint(-3, 4) for _ in range(3)] for _ in range(2)])
    B = la.M([[rng.randint(-3, 4) for _ in range(2)] for _ in range(3)])
    C = la.mult(A, B)
    schritte = [{"text": f"Eintrag ({i + 1},{j + 1}): Zeile {i + 1} von A mal Spalte {j + 1} von B",
                 "tex": " + ".join(f"{tex_zahl(A[i][k])}\\cdot{tex_zahl(B[k][j]) if B[k][j] >= 0 else '(' + tex_zahl(B[k][j]) + ')'}" for k in range(3))
                 + f" = {tex_zahl(C[i][j])}"} for i in range(2) for j in range(2)]
    return {
        "frage": f"Berechne $A \\cdot B$ für\n\n$$A = {tex_matrix(A)},\\qquad B = {tex_matrix(B)}$$",
        "eingabe": {"typ": "matrix", "zeilen": 2, "spalten": 2},
        "check": {"typ": "matrix", "werte": [[_s(v) for v in r] for r in C]},
        "loesung": f"$A\\cdot B = {tex_matrix(C)}$",
        "schritte": schritte,
        "tipps": ["Das Ergebnis ist eine 2×2-Matrix.", "Eintrag $(i,j)$ = Skalarprodukt aus Zeile $i$ von $A$ und Spalte $j$ von $B$."],
    }


@generator("nrla.det", "nrla", "Determinanten", "Determinante berechnen")
def _det(rng):
    """3×3 (Sarrus) oder 4×4 mit Nullen (Gauß bzw. Entwicklung)."""
    n = 3 if rng.random() < 0.7 else 4
    A = la.M([[rng.randint(-3, 3) if rng.random() > (0.35 if n == 4 else 0.1) else 0 for _ in range(n)] for _ in range(n)])
    d, schritte = la.det_schritte(A)
    return {
        "frage": f"Berechne die Determinante\n\n$$\\det A = {tex_matrix(A, klammer='vmatrix')}$$",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": _s(d)},
        "loesung": f"$\\det A = {tex_zahl(d)}$",
        "schritte": schritte,
        "tipps": ["3×3: Regel von Sarrus – drei Hauptdiagonalen plus, drei Nebendiagonalen minus."
                  if n == 3 else "Bringe die Matrix mit Gauß auf Dreiecksform; Zeilentausch ändert das Vorzeichen.",
                  "Bei Dreiecksmatrizen ist die Determinante das Produkt der Diagonale."],
    }


@generator("nrla.inverse", "nrla", "Matrizen", "Inverse mit Gauß-Jordan")
def _inverse(rng):
    """Inverse über (A | E) → (E | A⁻¹)."""
    n = 2 if rng.random() < 0.4 else 3
    while True:
        A = _invertierbar(rng, n, -2, 3)
        if abs(la.det(A)) in (1, 2):
            break
    inv, schritte = la.inverse(A)
    return {
        "frage": f"Bestimme die Inverse von\n\n$$A = {tex_matrix(A)}$$",
        "eingabe": {"typ": "matrix", "zeilen": n, "spalten": n},
        "check": {"typ": "matrix", "werte": [[_s(v) for v in r] for r in inv]},
        "loesung": f"$A^{{-1}} = {tex_matrix(inv)}$",
        "schritte": schritte,
        "tipps": ["Schreibe $(A\\,|\\,E)$ und forme so lange um, bis links $E$ steht.",
                  "2×2-Abkürzung: $\\begin{pmatrix}a&b\\\\c&d\\end{pmatrix}^{-1} = \\frac{1}{ad-bc}\\begin{pmatrix}d&-b\\\\-c&a\\end{pmatrix}$",
                  "Probe: $A \\cdot A^{-1} = E$."],
    }


@generator("nrla.lu", "nrla", "Matrixzerlegungen", "LU-Zerlegung")
def _lu(rng):
    """A = L·U mit normierter unterer Dreiecksmatrix L (ohne Pivotsuche)."""
    L = la.einheit(3)
    for i in range(1, 3):
        for j in range(i):
            L[i][j] = Fraction(rng.randint(-3, 3))
    U = [[Fraction(rng.randint(1, 4) * rng.choice([1, -1])) if i == j else (Fraction(rng.randint(-4, 4)) if j > i else Fraction(0))
          for j in range(3)] for i in range(3)]
    A = la.mult(L, U)
    _, _, schritte = la.lu(A)
    return {
        "frage": f"Bestimme die LU-Zerlegung $A = L\\cdot U$ (L normierte untere, U obere Dreiecksmatrix) von\n\n$$A = {tex_matrix(A)}$$",
        "eingabe": {"typ": "matrizen", "namen": ["L", "U"], "zeilen": 3, "spalten": 3},
        "check": {"typ": "matrizen", "matrizen": {"L": [[_s(v) for v in r] for r in L], "U": [[_s(v) for v in r] for r in U]}},
        "loesung": f"$L = {tex_matrix(L)},\\quad U = {tex_matrix(U)}$",
        "schritte": schritte,
        "tipps": ["Führe Gauß ohne Zeilentausch durch – das Ergebnis ist U.",
                  "Die Faktoren $l_{ij}$, mit denen du Zeile j von Zeile i abziehst, kommen an die Stelle $(i,j)$ von L.",
                  "Probe: $L \\cdot U = A$."],
    }


@generator("nrla.rang", "nrla", "Matrizen", "Rang bestimmen", 1)
def _rang(rng):
    """3×4-Matrix mit eingebautem Rang 1–3."""
    r = rng.choice([1, 2, 2, 3])
    basis = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(r)]
    while la.rang(la.M(basis)) < r:
        basis = [[rng.randint(-3, 3) for _ in range(4)] for _ in range(r)]
    zeilen = basis[:]
    while len(zeilen) < 3:
        c = [rng.randint(-2, 2) for _ in range(r)]
        zeilen.append([sum(ci * b[j] for ci, b in zip(c, basis)) for j in range(4)])
    rng.shuffle(zeilen)
    A = la.M(zeilen)
    R, schritte, piv, _ = la.zeilenstufenform(A)
    schritte.append({"text": f"{len(piv)} Zeilen ≠ 0 in der Zeilenstufenform", "tex": f"\\operatorname{{rang}} A = {len(piv)}"})
    return {
        "frage": f"Bestimme den Rang von\n\n$$A = {tex_matrix(A)}$$",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(len(piv))},
        "loesung": f"$\\operatorname{{rang}} A = {len(piv)}$",
        "schritte": schritte,
        "tipps": ["Bringe A auf Zeilenstufenform.", "Der Rang ist die Anzahl der Nicht-Null-Zeilen."],
    }


@generator("nrla.eigenwerte", "nrla", "Eigenwerte", "Eigenwerte einer 2×2-Matrix")
def _eigen(rng):
    """Charakteristisches Polynom aufstellen und lösen."""
    while True:
        P = la.M([[1, rng.randint(-2, 2)], [rng.randint(-2, 2), 1]])
        if la.det(P) in (1, -1):
            break
    l1, l2 = rng.sample(range(-4, 6), 2)
    D = la.M([[l1, 0], [0, l2]])
    A = la.mult(la.mult(P, D), la.inverse(P)[0])
    lam = sp.Symbol("lambda")
    a, b, c, d = (sp.Rational(v.numerator, v.denominator) for v in (A[0][0], A[0][1], A[1][0], A[1][1]))
    char = sp.expand((a - lam) * (d - lam) - b * c)
    return {
        "frage": f"Bestimme alle Eigenwerte von\n\n$$A = {tex_matrix(A)}$$\n\n(Gib sie durch Komma getrennt an.)",
        "eingabe": {"typ": "menge"},
        "check": {"typ": "menge", "werte": [str(l1), str(l2)]},
        "loesung": f"$\\lambda_1 = {l1},\\ \\lambda_2 = {l2}$",
        "schritte": [
            {"text": "Charakteristisches Polynom", "tex": f"\\det(A - \\lambda E) = ({sp.latex(a)} - \\lambda)({sp.latex(d)} - \\lambda) - ({sp.latex(b)})\\cdot({sp.latex(c)}) = {sp.latex(char)}"},
            {"text": "Nullstellen", "tex": f"{sp.latex(char)} = (\\lambda - ({l1}))(\\lambda - ({l2})) = 0"},
            {"text": "Probe: Spur = Summe, Determinante = Produkt der Eigenwerte", "tex": f"{sp.latex(a + d)} = {l1 + l2},\\quad {tex_zahl(la.det(A))} = {l1 * l2}"},
        ],
        "tipps": ["Löse $\\det(A - \\lambda E) = 0$.", "Für 2×2: $\\lambda^2 - \\operatorname{spur}(A)\\,\\lambda + \\det A = 0$."],
    }


@generator("nrla.ieee", "nrla", "Gleitkommazahlen", "Zahl im IEEE-754-Format (single)")
def _ieee(rng):
    """Vorzeichen, gespeicherter Exponent und Mantisse einer exakt darstellbaren Zahl."""
    ganz = rng.randint(0, 40)
    nach = Fraction(rng.choice([0, 1, 1, 3, 5, 7]), rng.choice([2, 4, 8, 16]))
    wert = (ganz + nach) * rng.choice([1, -1])
    if wert == 0:
        wert = Fraction(13, 4)
    info = nu.ieee_zerlegen(float(wert))
    mant, e = nu.normalisiert(wert)
    binstr, _ = nu.als_binaer(abs(wert))
    return {
        "frage": f"Stelle $x = {float(wert):g}$ im IEEE-754-Format **single precision** dar (1 Vorzeichenbit, 8 Exponentenbits mit Bias 127, 23 Mantissenbits).",
        "eingabe": {"typ": "felder", "felder": [
            {"name": "s", "label": "Vorzeichenbit"}, {"name": "e", "label": "gespeicherter Exponent (dezimal)"},
            {"name": "m", "label": "die ersten 8 Mantissenbits"}]},
        "check": {"typ": "felder", "felder": {"s": str(info["vorzeichen"]), "e": str(info["exponent_gespeichert"]), "m": info["mantisse_bits"][:8]}},
        "loesung": f"Bits: `{info['bits'][0]} {info['exponent_bits']} {info['mantisse_bits']}` (hex {info['hex']})",
        "schritte": [
            {"text": "In Binär umwandeln", "tex": f"|x| = {float(abs(wert)):g} = {binstr}_2"},
            {"text": "Normalisieren", "tex": f"{binstr}_2 = {mant}_2 \\cdot 2^{{{e}}}"},
            {"text": "Exponent mit Bias 127 speichern", "tex": f"{e} + 127 = {e + 127} = {info['exponent_bits']}_2"},
            {"text": "Mantisse = Nachkommastellen nach der führenden 1 (mit Nullen aufgefüllt)", "tex": f"\\texttt{{{info['mantisse_bits']}}}"},
        ],
        "tipps": ["Wandle Vor- und Nachkommateil getrennt in Binär um (Nachkomma: immer ·2).",
                  "Verschiebe das Komma, bis vorne genau eine 1 steht: $1.xxx \\cdot 2^e$.",
                  "Gespeichert wird $e + 127$; die führende 1 wird nicht gespeichert."],
    }


@generator("nrla.newton", "nrla", "Nullstellenverfahren", "Newton-Verfahren: zwei Schritte")
def _newton(rng):
    """x₂ des Newton-Verfahrens für ein Polynom."""
    x = an.x
    a = rng.choice([2, 3, 5, 6, 7, 10])
    f = rng.choice([x**2 - a, x**3 - a, x**2 + rng.randint(1, 3) * x - a])
    x0 = rng.choice([1, 2, 3])
    xs, weg = nu.newton(f, x0, 2)
    return {
        "frage": f"Führe zwei Schritte des Newton-Verfahrens für $f(x) = {sp.latex(f)}$ mit Startwert $x_0 = {x0}$ aus. Gib $x_2$ an (exakt oder auf 4 Nachkommastellen).",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(xs[2]), "toleranz": 5e-5},
        "loesung": f"$x_2 = {sp.latex(xs[2])} \\approx {float(xs[2]):.6f}$",
        "schritte": [{"text": "Ableitung", "tex": f"f'(x) = {sp.latex(sp.diff(f, x))}"}] + weg,
        "tipps": ["Iterationsvorschrift: $x_{k+1} = x_k - \\dfrac{f(x_k)}{f'(x_k)}$.", f"Zuerst $f'(x) = {sp.latex(sp.diff(f, x))}$."],
    }


@generator("nrla.bisektion", "nrla", "Nullstellenverfahren", "Bisektion", 1)
def _bisektion(rng):
    """Intervall nach drei Halbierungen."""
    x = an.x
    a = rng.choice([2, 3, 5, 7])
    f = rng.choice([x**2 - a, x**3 - a - 1])
    lo, hi = 0, 4 if a > 3 else 3
    (A, B), weg = nu.bisektion(f, lo, hi, 3)
    return {
        "frage": f"Wende auf $f(x) = {sp.latex(f)}$ im Intervall $[{lo}, {hi}]$ drei Schritte des Bisektionsverfahrens an. Gib das Intervall nach dem dritten Schritt als „a, b“ an.",
        "eingabe": {"typ": "vektor", "labels": ["a", "b"]},
        "check": {"typ": "vektor", "werte": [_s(A), _s(B)]},
        "loesung": f"$[{float(A):g},\\ {float(B):g}]$",
        "schritte": weg,
        "tipps": ["Mittelpunkt $m = (a+b)/2$ berechnen und das Vorzeichen von $f(m)$ prüfen.",
                  "Behalte die Hälfte, an deren Rändern f verschiedene Vorzeichen hat."],
    }


@generator("nrla.kondition", "nrla", "Kondition", "Kondition bezüglich ∞-Norm")
def _kondition(rng):
    """cond_∞(A) = ‖A‖∞ · ‖A⁻¹‖∞ für eine 2×2-Matrix."""
    A = _invertierbar(rng, 2, -4, 5)
    inv, _ = la.inverse(A)
    k = la.kondition_inf(A)
    return {
        "frage": f"Berechne die Konditionszahl $\\operatorname{{cond}}_\\infty(A) = \\|A\\|_\\infty\\,\\|A^{{-1}}\\|_\\infty$ von\n\n$$A = {tex_matrix(A)}$$",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": _s(k)},
        "loesung": f"$\\operatorname{{cond}}_\\infty(A) = {tex_zahl(la.norm_inf(A))} \\cdot {tex_zahl(la.norm_inf(inv))} = {tex_zahl(k)}$",
        "schritte": [
            {"text": "Zeilensummennorm von A (größte Betragssumme einer Zeile)", "tex": f"\\|A\\|_\\infty = {tex_zahl(la.norm_inf(A))}"},
            {"text": "Inverse", "tex": f"A^{{-1}} = {tex_matrix(inv)}"},
            {"text": "Zeilensummennorm der Inversen", "tex": f"\\|A^{{-1}}\\|_\\infty = {tex_zahl(la.norm_inf(inv))}"},
            {"text": "Produkt", "tex": f"\\operatorname{{cond}}_\\infty(A) = {tex_zahl(k)}"},
        ],
        "tipps": ["$\\|A\\|_\\infty$ = maximale Zeilensumme der Beträge.", "Inverse einer 2×2-Matrix über die Formel mit $\\frac{1}{ad-bc}$."],
    }


@generator("nrla.lagrange", "nrla", "Interpolation", "Interpolationspolynom")
def _lagrange(rng):
    """Polynom vom Grad ≤ 2 durch drei Punkte."""
    xs = sorted(rng.sample(range(-2, 4), 3))
    c = [rng.randint(-3, 3) for _ in range(3)]
    x = an.x
    p_true = c[0] + c[1] * x + c[2] * x**2
    pts = [(xi, int(p_true.subs(x, xi))) for xi in xs]
    p, terme = nu.lagrange(pts)
    koeff, tab = nu.newton_dividierte_differenzen(pts)
    return {
        "frage": "Bestimme das Interpolationspolynom $p$ vom Grad $\\le 2$ durch die Punkte " +
                 ", ".join(f"$({a}, {b})$" for a, b in pts) + ". Gib $p(x)$ an.",
        "eingabe": {"typ": "ausdruck", "variable": "x"},
        "check": {"typ": "ausdruck", "wert": str(p)},
        "loesung": f"$p(x) = {sp.latex(p)}$",
        "schritte": [
            {"text": "Schema der dividierten Differenzen (oberste Diagonale = Koeffizienten)",
             "tex": r"\begin{array}{c|ccc} x_i & f[\cdot] & f[\cdot,\cdot] & f[\cdot,\cdot,\cdot] \\ \hline " +
                    r" \\ ".join(f"{xs[i]} & " + " & ".join(sp.latex(tab[k][i]) for k in range(len(tab) - i)) for i in range(len(xs))) +
                    r"\end{array}"},
            {"text": "Newton-Form", "tex": f"p(x) = {sp.latex(koeff[0])} + {sp.latex(koeff[1])}(x - {xs[0]}) + {sp.latex(koeff[2])}(x - {xs[0]})(x - {xs[1]})"},
            {"text": "Ausmultipliziert", "tex": f"p(x) = {sp.latex(p)}"},
        ],
        "tipps": ["Newton: dividierte Differenzen $f[x_i, x_{i+1}] = \\frac{f[x_{i+1}] - f[x_i]}{x_{i+1} - x_i}$.",
                  "Oder Ansatz $p(x) = a + bx + cx^2$ und drei Gleichungen lösen."],
    }


@generator("nrla.quadratur", "nrla", "Numerische Integration", "Trapez- und Simpsonregel")
def _quadratur(rng):
    """Näherungswert eines bestimmten Integrals."""
    x = an.x
    f = rng.choice([x**2, x**3, 1 / (1 + x), x**2 + 1, 4 * x**3 - x])
    a, b = 0, rng.choice([1, 2])
    regel = rng.choice(["trapez", "simpson"])
    n = rng.choice([2, 4]) if regel == "simpson" else rng.choice([2, 4])
    wert = nu.trapez(f, a, b, n) if regel == "trapez" else nu.simpson(f, a, b, n)
    exakt = sp.integrate(f, (x, a, b))
    name = "summierte Trapezregel" if regel == "trapez" else "summierte Simpsonregel"
    formel = (r"T = \frac{h}{2}\left(f(x_0) + 2\sum f(x_i) + f(x_n)\right)" if regel == "trapez"
              else r"S = \frac{h}{3}\left(f(x_0) + 4f(x_1) + 2f(x_2) + \dots + 4f(x_{n-1}) + f(x_n)\right)")
    return {
        "frage": f"Berechne mit der **{name}** und $n = {n}$ Teilintervallen eine Näherung für $\\displaystyle\\int_{{{a}}}^{{{b}}} {sp.latex(f)}\\,dx$.",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(wert), "toleranz": 5e-5},
        "loesung": f"${sp.latex(wert)} \\approx {float(wert):.6f}$ (exakt: ${sp.latex(exakt)} \\approx {float(exakt):.6f}$)",
        "schritte": [{"text": "Schrittweite", "tex": f"h = \\frac{{{b} - {a}}}{{{n}}} = {sp.latex(sp.Rational(b - a, n))}"},
                     {"text": "Formel", "tex": formel},
                     {"text": "Ergebnis", "tex": f"{sp.latex(wert)} \\approx {float(wert):.6f}"}],
        "tipps": ["$h = (b-a)/n$, Stützstellen $x_i = a + i\\,h$.", f"Formel: ${formel}$"],
    }


# ===========================================================================
# Analysis
# ===========================================================================

@generator("ana.ableitung1", "analysis", "Differentialrechnung", "Ableiten: Grundlagen", 1)
def _abl1(rng):
    """Summen und Grundfunktionen."""
    return _ableitung(rng, 1)


@generator("ana.ableitung2", "analysis", "Differentialrechnung", "Ableiten: Kettenregel")
def _abl2(rng):
    """Verkettete Funktionen."""
    return _ableitung(rng, 2)


@generator("ana.ableitung3", "analysis", "Differentialrechnung", "Ableiten: Produkt, Quotient, Kette", 3)
def _abl3(rng):
    """Kombinationen der Regeln."""
    return _ableitung(rng, 3)


def _ableitung(rng, stufe):
    f = an.zufallsfunktion(rng, stufe)
    if stufe == 1:
        f = f + rng.randint(1, 5) * an.zufallsfunktion(rng, 1)
    df = sp.simplify(an.ableitung(f))
    regeln = an.ableitung_regeln(f)
    return {
        "frage": f"Bestimme die Ableitung von\n\n$$f(x) = {sp.latex(f)}$$",
        "eingabe": {"typ": "ausdruck", "variable": "x", "hinweis": "z. B. 2x*cos(x^2) oder exp(3x)/x"},
        "check": {"typ": "ausdruck", "wert": str(df)},
        "loesung": f"$f'(x) = {sp.latex(df)}$",
        "schritte": [{"text": r, "tex": ""} for r in regeln] + [{"text": "Ergebnis (vereinfacht)", "tex": f"f'(x) = {sp.latex(df)}"}],
        "tipps": regeln,
    }


@generator("ana.folgen", "analysis", "Folgen und Grenzwerte", "Grenzwert einer Folge")
def _folge(rng):
    """Rationale Folgen, (1+a/n)^n, Wurzel-Differenzen."""
    n = an.n
    art = rng.choice(["rational", "rational", "e", "wurzel", "geom"])
    if art == "rational":
        p = rng.randint(1, 3)
        q = rng.choice([p, p, p + 1, p - 1]) if p > 1 else rng.choice([p, p + 1])
        a = sum(rng.randint(1, 5) * n**k for k in range(p + 1))
        b = sum(rng.randint(1, 5) * n**k for k in range(q + 1))
        expr = a / b
        tipp = "Zähler und Nenner durch die höchste Potenz von n im Nenner teilen."
    elif art == "e":
        k = rng.choice([1, 2, 3, -1, -2])
        expr = (1 + sp.Integer(k) / n) ** n
        tipp = r"Bekannt: $(1 + a/n)^n \to e^a$."
    elif art == "wurzel":
        a = rng.randint(1, 6)
        expr = sp.sqrt(n**2 + a * n) - n
        tipp = r"Mit $\sqrt{n^2+an} + n$ erweitern (3. binomische Formel)."
    else:
        q = sp.Rational(rng.randint(1, 4), rng.randint(5, 7))
        c = rng.randint(1, 5)
        expr = (c + q**n) / (1 + 1 / n)
        tipp = r"$q^n \to 0$ für $|q| < 1$, $1/n \to 0$."
    g = sp.limit(expr, n, sp.oo)
    return {
        "frage": f"Bestimme den Grenzwert\n\n$$\\lim_{{n\\to\\infty}} {sp.latex(expr)}$$\n\n(Für „unendlich“ schreibe `oo`.)",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(g)},
        "loesung": f"$\\displaystyle\\lim_{{n\\to\\infty}} a_n = {sp.latex(g)}$",
        "schritte": [{"text": tipp, "tex": ""}, {"text": "Grenzwert", "tex": f"\\lim a_n = {sp.latex(g)}"}],
        "tipps": [tipp],
    }


@generator("ana.grenzwert", "analysis", "Folgen und Grenzwerte", "Grenzwert einer Funktion (L'Hospital)")
def _grenzwert_fkt(rng):
    """Typische 0/0-Fälle."""
    x = an.x
    k = rng.randint(2, 5)
    a = rng.randint(1, 4)
    expr, punkt = rng.choice([
        (sp.sin(k * x) / x, 0), ((sp.exp(k * x) - 1) / x, 0), ((x**2 - a**2) / (x - a), a),
        ((1 - sp.cos(x)) / x**2, 0), (sp.log(1 + k * x) / x, 0), ((x**3 - a**3) / (x - a), a), (sp.tan(k * x) / sp.sin(x), 0),
    ])
    g = sp.limit(expr, x, punkt)
    num, den = sp.fraction(sp.together(expr))
    return {
        "frage": f"Bestimme\n\n$$\\lim_{{x\\to {punkt}}} {sp.latex(expr)}$$",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(g)},
        "loesung": f"${sp.latex(g)}$",
        "schritte": [{"text": "Einsetzen ergibt 0/0 → L'Hospital: Zähler und Nenner getrennt ableiten", "tex": ""},
                     {"text": "Ableitungen", "tex": f"\\frac{{({sp.latex(num)})'}}{{({sp.latex(den)})'}} = \\frac{{{sp.latex(sp.diff(num, x))}}}{{{sp.latex(sp.diff(den, x))}}}"},
                     {"text": "Grenzwert", "tex": f"= {sp.latex(g)}"}],
        "tipps": ["Was passiert, wenn du direkt einsetzt?", "Bei „0/0“: L'Hospital – Zähler und Nenner einzeln ableiten (ggf. zweimal)."],
    }


@generator("ana.reihen", "analysis", "Reihen", "Konvergiert die Reihe?", 1)
def _reihe(rng):
    """Konvergenzkriterien erkennen."""
    bau, konv, warum = rng.choice(an.REIHEN)
    a = bau(rng)
    return {
        "frage": f"Konvergiert die Reihe\n\n$$\\sum_{{n=1}}^{{\\infty}} {sp.latex(a)}\\ ?$$",
        "eingabe": {"typ": "auswahl", "optionen": ["konvergent", "divergent"]},
        "check": {"typ": "auswahl", "richtig": [0 if konv else 1]},
        "loesung": f"**{'konvergent' if konv else 'divergent'}** – {warum}",
        "schritte": [{"text": warum, "tex": ""}],
        "tipps": ["Gehen die Glieder überhaupt gegen 0? Wenn nicht: divergent.",
                  "Vergleich mit $\\sum 1/n^p$ (konvergent genau für $p>1$) oder Quotientenkriterium bei Fakultäten/Potenzen."],
    }


@generator("ana.taylor", "analysis", "Taylor", "Taylorpolynom")
def _taylor(rng):
    """Taylorpolynom um 0 vom Grad 2 oder 3."""
    x = an.x
    k = rng.choice([1, 2, 3])
    f = rng.choice([sp.exp(k * x), sp.sin(k * x), sp.cos(k * x), sp.log(1 + x), 1 / (1 - x), sp.sqrt(1 + x), sp.exp(x) * sp.sin(x)])
    grad = rng.choice([2, 3])
    T = an.taylor(f, 0, grad)
    abl = [sp.diff(f, x, i) for i in range(grad + 1)]
    return {
        "frage": f"Bestimme das Taylorpolynom vom Grad {grad} von $f(x) = {sp.latex(f)}$ um den Entwicklungspunkt $x_0 = 0$.",
        "eingabe": {"typ": "ausdruck", "variable": "x"},
        "check": {"typ": "ausdruck", "wert": str(T)},
        "loesung": f"$T_{grad}(x) = {sp.latex(T)}$",
        "schritte": [{"text": f"{i}. Ableitung bei 0", "tex": f"f^{{({i})}}(0) = {sp.latex(abl[i].subs(x, 0))}"} for i in range(grad + 1)]
                    + [{"text": "Einsetzen", "tex": f"T_{grad}(x) = \\sum_{{k=0}}^{{{grad}}} \\frac{{f^{{(k)}}(0)}}{{k!}}x^k = {sp.latex(T)}"}],
        "tipps": [r"$T_n(x) = \sum_{k=0}^{n} \frac{f^{(k)}(0)}{k!} x^k$", "Leite mehrmals ab und setze 0 ein."],
    }


@generator("ana.integral", "analysis", "Integralrechnung", "Stammfunktion finden")
def _integral(rng):
    """Polynome, e, sin/cos, Substitution, partielle Integration."""
    x = an.x
    k = rng.randint(2, 4)
    f = rng.choice([
        rng.randint(1, 6) * x**rng.randint(2, 4) - rng.randint(1, 5) * x + rng.randint(1, 9),
        sp.exp(k * x), sp.cos(k * x), x * sp.exp(x), x * sp.cos(x), 2 * x * sp.exp(x**2), sp.Integer(1) / (x + k),
        x * sp.sin(x), sp.sin(x) * sp.cos(x), 1 / x**2,
    ])
    F = sp.integrate(f, x)
    methode = ("partielle Integration: $\\int u'v = uv - \\int uv'$" if f.is_Mul and sum(1 for a in f.args if a.has(x)) > 1 and not f.has(x**2)
               else "Substitution der inneren Funktion" if any(isinstance(a, (sp.exp, sp.sin, sp.cos)) and a.args[0] != x for a in sp.preorder_traversal(f))
               else "Grundintegrale / Potenzregel $\\int x^n = \\frac{x^{n+1}}{n+1}$")
    return {
        "frage": f"Bestimme eine Stammfunktion von\n\n$$f(x) = {sp.latex(f)}$$\n\n(Die Konstante $+C$ kannst du weglassen.)",
        "eingabe": {"typ": "ausdruck", "variable": "x"},
        "check": {"typ": "stammfunktion", "f": str(f)},
        "loesung": f"$F(x) = {sp.latex(F)} + C$",
        "schritte": [{"text": "Methode: " + methode, "tex": ""}, {"text": "Probe durch Ableiten", "tex": f"F'(x) = {sp.latex(sp.simplify(sp.diff(F, x)))} = f(x)"}],
        "tipps": [methode, "Probe: Leite dein Ergebnis ab – es muss f(x) herauskommen."],
    }


@generator("ana.bestimmt", "analysis", "Integralrechnung", "Bestimmtes Integral", 1)
def _bestimmt(rng):
    """Hauptsatz: F(b) - F(a)."""
    x = an.x
    f = rng.choice([x**2, 3 * x**2 - 2 * x, sp.sin(x), sp.exp(x), 1 / x, x**3 - x, sp.cos(x)])
    a, b = rng.choice([(0, 1), (0, 2), (1, 2), (1, 3), (0, sp.pi), (0, sp.pi / 2), (1, sp.E)])
    if f == 1 / x and a == 0:
        a = 1
    wert = sp.integrate(f, (x, a, b))
    F = sp.integrate(f, x)
    return {
        "frage": f"Berechne $\\displaystyle\\int_{{{sp.latex(a)}}}^{{{sp.latex(b)}}} {sp.latex(f)}\\,dx$ (exakt).",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(wert)},
        "loesung": f"${sp.latex(wert)}$",
        "schritte": [{"text": "Stammfunktion", "tex": f"F(x) = {sp.latex(F)}"},
                     {"text": "Hauptsatz", "tex": f"F({sp.latex(b)}) - F({sp.latex(a)}) = {sp.latex(wert)}"}],
        "tipps": ["Stammfunktion bestimmen, dann $F(b) - F(a)$."],
    }


# ===========================================================================
# ISP – C, Zeiger, Speicher
# ===========================================================================

_AUSGABE_VORLAGEN = [
    ("int a = {a}, b = {b};\nprintf(\"%d %d\\n\", a / b, a % b);", "Ganzzahldivision schneidet ab, % ist der Rest."),
    ("int a[] = {{{a}, {b}, {c}, {d}}};\nint *p = a + 1;\nprintf(\"%d %d\\n\", *p, *(p + 2));", "p zeigt auf a[1]; *(p+2) ist a[3]."),
    ("int i = {a};\nint j = i++ + ++i;\nprintf(\"%d\\n\", i);", "i wird zweimal erhöht (das j ist hier egal)."),
    ("int x = {a};\nint *p = &x;\n*p += {b};\nprintf(\"%d\\n\", x);", "Über *p änderst du x selbst."),
    ("char s[] = \"Hallo\";\nprintf(\"%zu %zu\\n\", sizeof s, strlen(s));", "sizeof zählt das '\\0' mit, strlen nicht."),
    ("int sum = 0;\nfor (int i = {a}; i < {a} + {b}; i += 2) sum += i;\nprintf(\"%d\\n\", sum);", "Schleife genau mitzählen."),
    ("unsigned x = {a};\nprintf(\"%u %u\\n\", x << 2, x >> 1);", "Linksshift ·2 pro Stelle, Rechtsshift /2 (abgerundet)."),
    ("char c = 'a' + {b};\nprintf(\"%c %d\\n\", c, c - 'a');", "Zeichen sind Zahlen (ASCII)."),
    ("int a[3] = {{{a}, {b}, {c}}};\nint *p = a;\np++;\n(*p)++;\nprintf(\"%d %d %d\\n\", a[0], a[1], a[2]);", "(*p)++ erhöht den Wert, p++ den Zeiger."),
    ("double d = {a} / {b};\nprintf(\"%.2f\\n\", d);", "Erst Ganzzahldivision, dann Umwandlung in double!"),
    ("int a = {a};\nint *p = &a, **pp = &p;\n**pp = {b};\nprintf(\"%d\\n\", a);", "**pp ist a."),
    ("int a[] = {{{a}, {b}, {c}}};\nprintf(\"%zu\\n\", sizeof a / sizeof a[0]);", "Anzahl der Elemente eines Arrays."),
    ("int x = {a};\nif (x = 0) printf(\"null\\n\"); else printf(\"%d\\n\", x);", "= ist eine Zuweisung, kein Vergleich!"),
]


def _c_ausfuehren_einfach(body: str) -> str:
    code = "#include <stdio.h>\n#include <string.h>\nint main(void) {\n" + body + "\nreturn 0;\n}\n"
    cc = c_lab.compiler()
    if not cc:
        raise RuntimeError("Kein C-Compiler")
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = Path(tmp) / "a.c", Path(tmp) / "a"
        src.write_text(code)
        subprocess.run([cc, "-w", "-o", str(exe), str(src)], check=True, capture_output=True, timeout=20)
        return subprocess.run([str(exe)], capture_output=True, text=True, timeout=5).stdout


@generator("isp.ausgabe", "isp", "C-Grundlagen", "Was gibt das Programm aus?")
def _c_ausgabe(rng):
    """Kurze C-Schnipsel; die richtige Ausgabe wird mit gcc ermittelt."""
    vorlage, tipp = rng.choice(_AUSGABE_VORLAGEN)
    body = vorlage.format(a=rng.randint(3, 20), b=rng.randint(2, 6), c=rng.randint(1, 9), d=rng.randint(1, 9))
    out = _c_ausfuehren_einfach(body).strip()
    return {
        "frage": "Was gibt dieses Programm aus?\n\n```c\n#include <stdio.h>\n#include <string.h>\n\nint main(void) {\n    " +
                 body.replace("\n", "\n    ") + "\n    return 0;\n}\n```",
        "eingabe": {"typ": "felder", "felder": [{"name": "out", "label": "Ausgabe (genau so, wie sie erscheint)"}]},
        "check": {"typ": "felder", "felder": {"out": out}},
        "loesung": f"Ausgabe: `{out}`",
        "schritte": [{"text": tipp, "tex": ""}, {"text": f"Ausgabe: {out}", "tex": ""}],
        "tipps": [tipp],
    }


@generator("isp.sizeof", "isp", "Speicher und Datentypen", "sizeof auf 64-Bit-Linux", 1)
def _sizeof(rng):
    """Größen von Typen, Zeigern, Arrays und Structs (mit Padding)."""
    ausdruecke = ["char", "int", "long", "double", "char *", "int *", "int[10]", "struct { char c; int i; }", "struct { char a; char b; double d; }",
                  "struct { int i; char c; }", "char[7]", "long long", "float", "short", "struct { char *s; int n; }"]
    wahl = rng.sample(ausdruecke, 3)
    body = "\n".join(f"printf(\"%zu\\n\", sizeof({t}));" for t in wahl)
    werte = _c_ausfuehren_einfach(body).split()
    return {
        "frage": "Wie groß sind diese Typen auf einem üblichen 64-Bit-Linux (x86-64, gcc)? Angaben in Byte.\n\n" +
                 "\n".join(f"{i + 1}. `sizeof({t})`" for i, t in enumerate(wahl)),
        "eingabe": {"typ": "vektor", "labels": [f"{i + 1}" for i in range(3)]},
        "check": {"typ": "vektor", "werte": werte},
        "loesung": ", ".join(f"`sizeof({t})` = {w}" for t, w in zip(wahl, werte)),
        "schritte": [{"text": "Zeiger sind auf 64 Bit immer 8 Byte groß; Structs werden auf die Ausrichtung ihres größten Elements aufgefüllt (Padding).", "tex": ""}],
        "tipps": ["char 1, short 2, int 4, long/Zeiger/double 8.", "Struct-Mitglieder liegen auf Vielfachen ihrer eigenen Größe – dazwischen Lücken."],
    }


# ===========================================================================
# Automatentheorie
# ===========================================================================

SPRACHEN = [
    # (Beschreibung, Alphabet, Regex oder None, Referenz-DFA-Fabrik oder None)
    ("Wörter mit einer geraden Anzahl von a", "ab", "(b*ab*a)*b*", None),
    ("Wörter, die auf ab enden", "ab", "(a|b)*ab", None),
    ("Wörter, die das Teilwort aba enthalten", "ab", "(a|b)*aba(a|b)*", None),
    ("Wörter mit genau zwei a", "ab", "b*ab*ab*", None),
    ("Wörter mit mindestens zwei b", "ab", "(a|b)*b(a|b)*b(a|b)*", None),
    ("Wörter, deren Länge durch 3 teilbar ist", "ab", "((a|b)(a|b)(a|b))*", None),
    ("Wörter ohne das Teilwort aa", "ab", "(b|ab)*(a|ε)", None),
    ("Wörter, die mit dem gleichen Zeichen beginnen und enden (nicht leer)", "ab", "a(a|b)*a|b(a|b)*b|a|b", None),
    ("Wörter, deren drittletztes Zeichen ein a ist", "ab", "(a|b)*a(a|b)(a|b)", None),
    ("Binärwörter mit einer ungeraden Anzahl von 1", "01", "0*1(0*10*1)*0*", None),
    ("Binärwörter, die mit 1 beginnen und mit 0 enden", "01", "1(0|1)*0", None),
    ("Binärzahlen (ohne führende Nullen, außer „0“ selbst), die durch 3 teilbar sind", "01", None,
     lambda: au.Automat(["s", "0", "r0", "r1", "r2", "x"], "01", "s", ["0", "r0"],
                        [("s", "0", "0"), ("s", "1", "r1"), ("0", "0", "x"), ("0", "1", "x"), ("x", "0", "x"), ("x", "1", "x")]
                        + [(f"r{r}", d, f"r{(2 * r + int(d)) % 3}") for r in range(3) for d in "01"])),
    ("Wörter, in denen auf jedes a direkt ein b folgt", "ab", "(b|ab)*", None),
]


def _referenz(eintrag) -> au.Automat:
    beschr, alph, regex, fabrik = eintrag
    return fabrik() if fabrik else au.regex_zu_nfa(regex, list(alph))


def _zufalls_dfa(rng, n=4, alphabet="ab"):
    zust = [f"q{i}" for i in range(n)]
    while True:
        ue = [(q, c, rng.choice(zust)) for q in zust for c in alphabet]
        acc = [q for q in zust if rng.random() < 0.4] or [zust[-1]]
        d = au.Automat(zust, alphabet, "q0", acc, ue)
        if len(au.erreichbar(d)) == n:
            return d


@generator("auto.akzeptiert", "automaten", "Endliche Automaten", "Akzeptiert der DFA das Wort?", 1)
def _akzeptiert(rng):
    """Wort Zeichen für Zeichen durch den DFA laufen lassen."""
    d = _zufalls_dfa(rng, rng.choice([3, 4]))
    wort = "".join(rng.choice(d.alphabet) for _ in range(rng.randint(4, 7)))
    ok, spur = d.akzeptiert(wort, spur=True)
    pfad = " → ".join(s[0] for s in spur)
    return {
        "frage": f"Akzeptiert der folgende DFA das Wort **{wort}**?",
        "automat": d.als_json(),
        "eingabe": {"typ": "auswahl", "optionen": ["ja, akzeptiert", "nein, abgelehnt"]},
        "check": {"typ": "auswahl", "richtig": [0 if ok else 1]},
        "loesung": f"**{'Ja' if ok else 'Nein'}** – Zustandsfolge: {pfad}",
        "schritte": [{"text": f"Lies '{c}': {spur[i][0]} → {spur[i + 1][0]}", "tex": ""} for i, c in enumerate(wort)]
                    + [{"text": f"Endzustand {spur[-1][0]} ist {'' if ok else 'nicht '}akzeptierend.", "tex": ""}],
        "tipps": ["Starte im Startzustand und folge für jedes Zeichen dem passenden Pfeil.", "Akzeptiert, wenn du am Ende in einem Endzustand (doppelter Kreis) bist."],
    }


@generator("auto.dfa_bauen", "automaten", "Endliche Automaten", "DFA konstruieren")
def _dfa_bauen(rng):
    """Baue im Editor einen DFA – falsche Lösungen bekommen ein Gegenbeispiel-Wort."""
    eintrag = rng.choice(SPRACHEN)
    ref = _referenz(eintrag)
    minimal, _ = au.minimieren(ref)
    ja, nein = au.sprache_beispiele(minimal, 6, 5)
    return {
        "frage": f"Konstruiere einen **DFA** über dem Alphabet $\\{{{', '.join(eintrag[1])}\\}}$ für die Sprache:\n\n> {eintrag[0]}\n\n"
                 f"Beispiele in L: {', '.join(f'`{w or 'ε'}`' for w in ja)} · nicht in L: {', '.join(f'`{w or 'ε'}`' for w in nein)}",
        "eingabe": {"typ": "automat", "alphabet": list(eintrag[1]), "nur_dfa": True},
        "check": {"typ": "automat", "referenz": ref.als_json(), "nur_dfa": True},
        "loesung": f"Ein minimaler DFA hat {len(minimal.zustaende)} Zustände (siehe Grafik).",
        "loesung_automat": au.umbenennen(minimal).als_json(),
        "schritte": [{"text": "Überlege, was sich der Automat nach jedem gelesenen Zeichen merken muss – jeder „Merkzustand“ wird ein Zustand.", "tex": ""}],
        "tipps": ["Welche Information über das bisher gelesene Wort reicht aus, um später zu entscheiden?",
                  f"Es geht mit {len(minimal.zustaende)} Zuständen (inklusive Fallenzustand, falls nötig).",
                  "Fehlende Übergänge sind erlaubt – sie führen implizit in einen Fallenzustand."],
    }


@generator("auto.regex", "automaten", "Reguläre Ausdrücke", "Regulären Ausdruck finden")
def _regex(rng):
    """Schreibe einen regulären Ausdruck – Prüfung über Automaten-Äquivalenz."""
    eintrag = rng.choice([s for s in SPRACHEN if s[2]])
    ref = _referenz(eintrag)
    return {
        "frage": f"Gib einen **regulären Ausdruck** über $\\{{{', '.join(eintrag[1])}\\}}$ an für:\n\n> {eintrag[0]}\n\n"
                 "Syntax: `|` oder `+` für „oder“, `*`, `?`, Klammern, `ε` für das leere Wort.",
        "eingabe": {"typ": "regex", "alphabet": list(eintrag[1])},
        "check": {"typ": "regex", "referenz": ref.als_json()},
        "loesung": f"Zum Beispiel: `{eintrag[2]}`",
        "schritte": [{"text": "Zerlege die Sprache in Bausteine (was muss vorkommen, was ist beliebig) und setze sie mit Verkettung, | und * zusammen.", "tex": ""}],
        "tipps": ["$(a|b)^*$ steht für „beliebiges Wort“.", "Teste deinen Ausdruck mit ein paar Wörtern aus der Sprache und ein paar außerhalb."],
    }


@generator("auto.potenzmenge", "automaten", "NFA und DFA", "Potenzmengenkonstruktion")
def _potenzmenge(rng):
    """NFA → DFA: Zahl der erreichbaren Zustände bestimmen (mit Tabelle als Lösungsweg)."""
    zust = ["p", "q", "r"]
    while True:
        ue = []
        for z in zust:
            for c in "ab":
                for ziel in zust:
                    if rng.random() < 0.3:
                        ue.append((z, c, ziel))
        nfa = au.Automat(zust, "ab", "p", [rng.choice(zust[1:])], ue)
        dfa, tab = au.potenzmenge(nfa)
        if 3 <= len(dfa.zustaende) <= 6 and not nfa.ist_dfa()[0]:
            break
    return {
        "frage": "Wandle den folgenden NFA mit der Potenzmengenkonstruktion in einen DFA um. Wie viele **erreichbare** Zustände hat der DFA (∅ zählt mit, falls er vorkommt)?",
        "automat": nfa.als_json(),
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(len(dfa.zustaende))},
        "loesung": f"{len(dfa.zustaende)} Zustände: " + ", ".join(dfa.zustaende),
        "tabelle": [["Menge"] + dfa.alphabet] + [[("*" if z["akzeptierend"] else "") + z["menge"]] + [z["nach"][c] for c in dfa.alphabet] for z in tab],
        "loesung_automat": dfa.als_json(),
        "schritte": [{"text": f"{z['menge']}: " + ", ".join(f"{c} → {z['nach'][c]}" for c in dfa.alphabet), "tex": ""} for z in tab],
        "tipps": ["Starte mit {p} und berechne für jedes Zeichen die Menge aller Folgezustände.",
                  "Jede neu entstehende Menge wird ein neuer DFA-Zustand – so lange, bis keine neue mehr dazukommt."],
    }


@generator("auto.minimal", "automaten", "NFA und DFA", "DFA minimieren")
def _minimal(rng):
    """Anzahl der Zustände des minimalen DFA (Tabellenfüll-Verfahren als Lösungsweg)."""
    while True:
        d = _zufalls_dfa(rng, 5)
        m, schritte = au.minimieren(d)
        if 2 <= len(m.zustaende) < 5:
            break
    return {
        "frage": "Minimiere den folgenden DFA. Wie viele Zustände hat der minimale DFA?",
        "automat": d.als_json(),
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(len(m.zustaende))},
        "loesung": f"{len(m.zustaende)} Zustände: " + ", ".join(m.zustaende),
        "loesung_automat": m.als_json(),
        "schritte": [{"text": s["text"] + (": " + ", ".join(f"({p},{q})" for p, q in s["paare"]) if s["paare"] else ""), "tex": ""} for s in schritte],
        "tipps": ["Markiere zuerst alle Paare (akzeptierend, nicht akzeptierend).",
                  "Markiere dann (p,q), wenn ein Zeichen sie in ein bereits markiertes Paar führt. Wiederholen bis nichts mehr dazukommt.",
                  "Unmarkierte Paare sind äquivalent und werden verschmolzen."],
    }


@generator("auto.regex_woerter", "automaten", "Reguläre Ausdrücke", "Welche Wörter passen zum Ausdruck?", 1)
def _regex_woerter(rng):
    """Mehrfachauswahl: Wörter gegen einen regulären Ausdruck prüfen."""
    eintrag = rng.choice([s for s in SPRACHEN if s[2]])
    nfa = au.regex_zu_nfa(eintrag[2], list(eintrag[1]))
    ja, nein = au.sprache_beispiele(nfa, 6, 12)
    woerter = rng.sample(ja[1:] or ja, min(3, len(ja))) + rng.sample(nein[1:] or nein, min(3, len(nein)))
    rng.shuffle(woerter)
    richtig = [i for i, w in enumerate(woerter) if nfa.akzeptiert(w)]
    return {
        "frage": f"Welche Wörter gehören zur Sprache des regulären Ausdrucks `{eintrag[2]}`? (Mehrere Antworten möglich.)",
        "eingabe": {"typ": "auswahl", "mehrfach": True, "optionen": [w or "ε" for w in woerter]},
        "check": {"typ": "auswahl", "richtig": richtig},
        "loesung": "Richtig: " + ", ".join(f"`{woerter[i] or 'ε'}`" for i in richtig) + f" – die Sprache: {eintrag[0]}.",
        "schritte": [{"text": f"Sprache: {eintrag[0]}", "tex": ""}],
        "tipps": ["Übersetze den Ausdruck in Worte: Was muss vorkommen, was darf sich wiederholen?"],
    }
