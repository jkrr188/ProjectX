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


_MODUS: dict[str, str] = {}
# Rechenaufgaben mit kurzer Zahleneingabe, die trotzdem gut am PC gehen
PC_IDS = {"ana.konvergenz"}


def modus(id: str) -> str:
    """'pc' = per Klick/Tastatur ohne Blatt lösbar, 'blatt' = Rechnung auf Papier nötig."""
    if id not in _MODUS:
        try:
            a = GENERATOREN[id]["fn"](random.Random(f"{id}:1"))
            typ = (a.get("eingabe") or {}).get("typ") or (a.get("check") or {}).get("typ")
        except Exception:
            typ = None
        klick = typ == "schritte" and all((t.get("eingabe") or {}).get("typ") == "auswahl" for t in a.get("teile", []))
        _MODUS[id] = "pc" if typ in ("auswahl", "konvergenz", "bloecke") or klick or id in PC_IDS else "blatt"
    return _MODUS[id]


def liste(fach: str | None = None) -> list[dict]:
    return [{**{k: v for k, v in g.items() if k != "fn"}, "modus": modus(g["id"])} for g in GENERATOREN.values() if fach is None or g["fach"] == fach]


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


@generator("ana.grenzwert", "analysis", "Grenzwerte von Funktionen", "Grenzwert einer Funktion (L'Hospital)")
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


# ===========================================================================
# Analysis – Kapitel 0–2 (Logik, Mengen, Abbildungen, Induktion, Folgen, Reihen)
# Bezeichnungen und Satznummern wie im Skript „Analysis 1 für Informatikstudien“.
# ===========================================================================

from lernlib import logik as lg  # noqa: E402
from lernlib import reihen as rh  # noqa: E402
from lernlib.form import EPS, intervall_text  # noqa: E402

N = an.n
X = an.x


def _gefuehrt(frage: str, teile: list[dict], **rest) -> dict:
    """Aufgabe in Teilschritten (Beweis-Trainer). teile: {frage, eingabe, check, erklaerung, loesung}."""
    return {
        "frage": frage,
        "eingabe": {"typ": "schritte"},
        "teile": [{k: t.get(k, "") for k in ("frage", "eingabe", "erklaerung", "loesung")} for t in teile],
        "check": {"typ": "schritte", "teile": [t["check"] for t in teile]},
        **rest,
    }


def _lt(f) -> str:
    return sp.latex(f)


# ---------------------------------------------------------------------------
# Kapitel 0: Logik und Mengen
# ---------------------------------------------------------------------------

_AEQUIVALENZ = [
    ("(A → B) → C", "(A ∧ B) → C"), ("A → (B → C)", "(A ∧ B) → C"), ("¬(A ∧ B)", "¬A ∨ ¬B"), ("¬(A ∨ B)", "¬A ∨ ¬B"),
    ("A → B", "¬B → ¬A"), ("A → B", "¬A → ¬B"), ("A → B", "B → A"), ("¬(A → B)", "A ∧ ¬B"), ("¬(A → B)", "¬A → ¬B"),
    ("A ↔ B", "(A → B) ∧ (B → A)"), ("A ∨ (B ∧ C)", "(A ∨ B) ∧ (A ∨ C)"), ("A ∧ (B ∨ C)", "(A ∧ B) ∨ C"),
    ("(A → C) ∧ (B → C)", "(A ∨ B) → C"), ("(A → B) ∨ (A → C)", "A → (B ∧ C)"), ("(A → B) ∧ (A → C)", "A → (B ∧ C)"),
    ("A ↔ B", "¬A ↔ ¬B"), ("¬(A ↔ B)", "¬A ↔ B"), ("A → B", "¬A ∨ B"), ("A ∧ (A ∨ B)", "A"), ("A ∨ (¬A ∧ B)", "A ∨ B"),
]
_TAUTOLOGIEN = [
    ("(A ∧ (A → B)) → B", "Ableitungsregel (Skript 0.1.3)"), ("((A → B) ∧ (B → C)) → (A → C)", "Kettenschlussregel"),
    ("(¬B ∧ (A → B)) → ¬A", "Widerlegungsregel"), ("((A → B) ∧ B) → A", "kein gültiger Schluss (aus B folgt nicht A)"),
    ("(A → B) ∨ (B → A)", "überraschend, aber immer wahr"), ("((A ∨ B) ∧ ¬A) → B", "Fallunterscheidung/Ausschluss"),
    ("(A → B) → (¬A → ¬B)", "typischer Fehlschluss"), ("A ∨ ¬A", "Satz vom ausgeschlossenen Dritten"),
    ("((A ∨ B) ∧ (A → C) ∧ (B → C)) → C", "Beweis durch Fallunterscheidung"), ("(A → (B ∧ ¬B)) → ¬A", "Prinzip des Widerspruchsbeweises"),
    ("(A ∧ B) → (A ∨ ¬C)", "immer wahr, weil aus A ∧ B schon A folgt"), ("(A ∨ B) → (A ∧ B)", "nicht immer wahr"),
]


@generator("ana.aequivalenz", "analysis", "Logik und Mengen", "Äquivalent oder Tautologie?", 1)
def _aequivalenz(rng):
    """Aussageformen mit der Wahrheitstafel vergleichen (Blatt 1, Aufgabe 5)."""
    if rng.random() < 0.3:
        text, info = rng.choice(_TAUTOLOGIEN)
        f = lg.parse(text)
        vars_ = lg.variablen(f)
        werte = lg.tafel(f, vars_)
        ok = all(werte)
        zeile = None if ok else next(b for b, w in zip(lg.belegungen(vars_), werte) if not w)
        return {
            "frage": f"Ist die Aussageform\n\n$$ {lg.tex(f)} $$\n\neine **Tautologie** (immer wahr)?",
            "eingabe": {"typ": "auswahl", "optionen": ["Ja, Tautologie", "Nein"]},
            "check": {"typ": "auswahl", "richtig": [0 if ok else 1]},
            "loesung": ("**Ja** – " if ok else "**Nein** – ") + info + "."
            + ("" if ok else " Gegenbeispiel: " + ", ".join(f"{v} = {'W' if zeile[v] else 'F'}" for v in vars_) + " macht die Formel falsch."),
            "tabelle": lg.tafel_zeilen([("Formel", f)], vars_),
            "tipps": ["Stell die Wahrheitstafel auf – eine Tautologie hat in der letzten Spalte nur W.",
                      "Eine Implikation P → Q ist nur falsch, wenn P wahr und Q falsch ist. Suche gezielt so eine Zeile."],
        }
    if rng.random() < 0.6:
        a, b = rng.choice(_AEQUIVALENZ)
        if rng.random() < 0.5:
            a, b = b, a
        f, g = lg.parse(a), lg.parse(b)
    else:
        vars_ = ["A", "B", "C"]
        f = lg.zufallsformel(rng, vars_, 2)
        while len(lg.variablen(f)) < 2:
            f = lg.zufallsformel(rng, vars_, 2)
        ziel = lg.tafel(f, vars_)
        gleich = rng.random() < 0.5
        g = None
        for _ in range(400):
            h = lg.zufallsformel(rng, vars_, 2)
            t = lg.tafel(h, vars_)
            diff = sum(x != y for x, y in zip(t, ziel))
            if lg.text(h) != lg.text(f) and ((gleich and diff == 0) or (not gleich and 1 <= diff <= 2)):
                g = h
                break
        if g is None:
            g = lg.minimal(ziel, vars_)
    vars_ = sorted(set(lg.variablen(f)) | set(lg.variablen(g)))
    gleich, zeile = lg.aequivalent(f, g)
    return {
        "frage": f"Sind die Aussageformen\n\n$$ F = {lg.tex(f)} \\qquad\\text{{und}}\\qquad G = {lg.tex(g)} $$\n\nlogisch äquivalent?",
        "eingabe": {"typ": "auswahl", "optionen": ["Ja, äquivalent", "Nein"]},
        "check": {"typ": "auswahl", "richtig": [0 if gleich else 1]},
        "loesung": ("**Ja** – die Spalten von F und G stimmen in jeder Zeile überein." if gleich else
                    "**Nein** – bei " + ", ".join(f"{v} = {'W' if zeile[v] else 'F'}" for v in vars_)
                    + f" ist F {'W' if lg.wert(f, zeile) else 'F'}, aber G {'W' if lg.wert(g, zeile) else 'F'}."),
        "tabelle": lg.tafel_zeilen([("F", f), ("G", g)], vars_),
        "tipps": ["Wahrheitstafel mit allen Belegungen aufstellen (bei 3 Variablen 8 Zeilen).",
                  "Merke: A → B ⇔ ¬A ∨ B und ¬(A → B) ⇔ A ∧ ¬B (Skript S. 2–3)."],
    }


@generator("ana.normalform", "analysis", "Logik und Mengen", "Formel zur Wahrheitstafel (Normalform)")
def _normalform(rng):
    """Gewünschten Ausgang G mit ¬, ∧, ∨ realisieren (Blatt 1, Aufgabe 6 / Skript Beispiel 4)."""
    vars_ = ["A", "B", "C"]
    while True:
        werte = [rng.random() < 0.45 for _ in range(8)]
        if 2 <= sum(werte) <= 5:
            mini = lg.minimal(werte, vars_)
            if lg.groesse(mini) < lg.groesse(lg.dnf(werte, vars_)):
                break
    tab = [vars_ + ["G"]] + [["W" if b[v] else "F" for v in vars_] + ["W" if w else "F"] for b, w in zip(lg.belegungen(vars_), werte)]
    return {
        "frage": "Verknüpfe $A$, $B$ und $C$ mittels $\\neg$, $\\vee$ und $\\wedge$ so, dass der gewünschte Ausgang $G$ entsteht. "
                 "Vereinfache die Formel so weit wie möglich.",
        "tabelle_frage": tab,
        "eingabe": {"typ": "logik", "variablen": vars_},
        "check": {"typ": "logik", "tafel": lg.wf(werte), "variablen": vars_, "beispiel": lg.text(mini)},
        "loesung": f"Vereinfacht: $G \\Leftrightarrow {lg.tex(mini)}$\n\n"
                   f"Disjunktive Normalform (alle W-Zeilen ver-oder-t):\n\n$$ {lg.tex(lg.dnf(werte, vars_))} $$",
        "schritte": [{"text": "Zeilen mit G = W heraussuchen und jede als Konjunktion schreiben (z. B. W W F → $A \\wedge B \\wedge \\neg C$).", "tex": ""},
                     {"text": "Alle diese Konjunktionen mit ∨ verbinden (disjunktive Normalform).", "tex": lg.tex(lg.dnf(werte, vars_))},
                     {"text": "Zusammenfassen mit dem Distributivgesetz und $C \\vee \\neg C \\Leftrightarrow W$:", "tex": lg.tex(mini)}],
        "tipps": ["Schau nur auf die Zeilen, in denen G wahr ist.", "Zwei W-Zeilen, die sich nur in einer Variable unterscheiden, kann man zusammenfassen: "
                  "$(A \\wedge B \\wedge C) \\vee (A \\wedge B \\wedge \\neg C) \\Leftrightarrow A \\wedge B$."],
    }


_VERNEINUNGEN = [
    ("{a}_n \\text{{ konvergiert gegen }} a:\\quad \\forall \\varepsilon>0\\ \\exists N\\in\\mathbb N\\ \\forall n\\ge N:\\ |{a}_n-a|<\\varepsilon",
     "\\exists \\varepsilon>0\\ \\forall N\\in\\mathbb N\\ \\exists n\\ge N:\\ |{a}_n-a|\\ge\\varepsilon",
     ["\\exists \\varepsilon>0\\ \\forall N\\in\\mathbb N\\ \\exists n\\ge N:\\ |{a}_n-a|<\\varepsilon",
      "\\forall \\varepsilon>0\\ \\exists N\\in\\mathbb N\\ \\forall n\\ge N:\\ |{a}_n-a|\\ge\\varepsilon",
      "\\exists \\varepsilon\\le 0\\ \\forall N\\in\\mathbb N\\ \\exists n< N:\\ |{a}_n-a|\\ge\\varepsilon"]),
    ("({a}_n) \\text{{ beschränkt}}:\\quad \\exists M\\in\\mathbb R\\ \\forall n:\\ |{a}_n|\\le M",
     "\\forall M\\in\\mathbb R\\ \\exists n:\\ |{a}_n| > M",
     ["\\exists M\\in\\mathbb R\\ \\forall n:\\ |{a}_n| > M", "\\forall M\\in\\mathbb R\\ \\exists n:\\ |{a}_n| < M", "\\forall M\\in\\mathbb R\\ \\forall n:\\ |{a}_n| > M"]),
    ("({a}_n) \\text{{ Cauchy-Folge}}:\\quad \\forall\\varepsilon>0\\ \\exists N\\ \\forall n,m>N:\\ |{a}_m-{a}_n|<\\varepsilon",
     "\\exists\\varepsilon>0\\ \\forall N\\ \\exists n,m>N:\\ |{a}_m-{a}_n|\\ge\\varepsilon",
     ["\\exists\\varepsilon>0\\ \\forall N\\ \\forall n,m>N:\\ |{a}_m-{a}_n|\\ge\\varepsilon", "\\forall\\varepsilon>0\\ \\exists N\\ \\exists n,m>N:\\ |{a}_m-{a}_n|\\ge\\varepsilon",
      "\\exists\\varepsilon>0\\ \\forall N\\ \\exists n,m\\le N:\\ |{a}_m-{a}_n|<\\varepsilon"]),
    ("{f} \\text{{ stetig in }} x_0:\\quad \\forall\\varepsilon>0\\ \\exists\\delta>0\\ \\forall x:\\ \\big(|x-x_0|<\\delta \\to |{f}(x)-{f}(x_0)|<\\varepsilon\\big)",
     "\\exists\\varepsilon>0\\ \\forall\\delta>0\\ \\exists x:\\ |x-x_0|<\\delta \\,\\wedge\\, |{f}(x)-{f}(x_0)|\\ge\\varepsilon",
     ["\\exists\\varepsilon>0\\ \\forall\\delta>0\\ \\exists x:\\ \\big(|x-x_0|<\\delta \\to |{f}(x)-{f}(x_0)|\\ge\\varepsilon\\big)",
      "\\exists\\varepsilon>0\\ \\forall\\delta>0\\ \\exists x:\\ \\big(|x-x_0|\\ge\\delta \\to |{f}(x)-{f}(x_0)|\\ge\\varepsilon\\big)",
      "\\forall\\varepsilon>0\\ \\exists\\delta>0\\ \\forall x:\\ |x-x_0|<\\delta \\,\\wedge\\, |{f}(x)-{f}(x_0)|\\ge\\varepsilon"]),
    ("{f} \\text{{ injektiv}}:\\quad \\forall x_1,x_2\\in A:\\ \\big({f}(x_1)={f}(x_2) \\to x_1=x_2\\big)",
     "\\exists x_1,x_2\\in A:\\ {f}(x_1)={f}(x_2) \\,\\wedge\\, x_1\\ne x_2",
     ["\\forall x_1,x_2\\in A:\\ \\big({f}(x_1)={f}(x_2) \\to x_1\\ne x_2\\big)", "\\exists x_1,x_2\\in A:\\ {f}(x_1)\\ne {f}(x_2) \\,\\wedge\\, x_1=x_2",
      "\\exists x_1,x_2\\in A:\\ \\big({f}(x_1)\\ne {f}(x_2) \\to x_1\\ne x_2\\big)"]),
    ("{f} \\text{{ surjektiv}}:\\quad \\forall y\\in B\\ \\exists x\\in A:\\ {f}(x)=y",
     "\\exists y\\in B\\ \\forall x\\in A:\\ {f}(x)\\ne y",
     ["\\forall y\\in B\\ \\exists x\\in A:\\ {f}(x)\\ne y", "\\exists x\\in A\\ \\forall y\\in B:\\ {f}(x)\\ne y", "\\exists y\\in B\\ \\exists x\\in A:\\ {f}(x)\\ne y"]),
    ("({a}_n) \\text{{ monoton wachsend}}:\\quad \\forall n\\in\\mathbb N:\\ {a}_{{n+1}}\\ge {a}_n",
     "\\exists n\\in\\mathbb N:\\ {a}_{{n+1}} < {a}_n",
     ["\\forall n\\in\\mathbb N:\\ {a}_{{n+1}} < {a}_n", "\\exists n\\in\\mathbb N:\\ {a}_{{n+1}}\\le {a}_n", "\\forall n\\in\\mathbb N:\\ {a}_{{n+1}}\\le {a}_n"]),
    ("x \\text{{ Häufungswert von }} ({a}_n):\\quad \\forall\\varepsilon>0\\ \\forall N\\ \\exists n>N:\\ |{a}_n-x|<\\varepsilon",
     "\\exists\\varepsilon>0\\ \\exists N\\ \\forall n>N:\\ |{a}_n-x|\\ge\\varepsilon",
     ["\\exists\\varepsilon>0\\ \\forall N\\ \\exists n>N:\\ |{a}_n-x|\\ge\\varepsilon", "\\forall\\varepsilon>0\\ \\exists N\\ \\forall n>N:\\ |{a}_n-x|\\ge\\varepsilon",
      "\\exists\\varepsilon>0\\ \\exists N\\ \\exists n>N:\\ |{a}_n-x|\\ge\\varepsilon"]),
    ("\\forall x\\in\\mathbb R\\ \\exists y\\in\\mathbb R:\\ x<y", "\\exists x\\in\\mathbb R\\ \\forall y\\in\\mathbb R:\\ x\\ge y",
     ["\\exists y\\in\\mathbb R\\ \\forall x\\in\\mathbb R:\\ x<y", "\\forall x\\in\\mathbb R\\ \\exists y\\in\\mathbb R:\\ x\\ge y", "\\exists x\\in\\mathbb R\\ \\forall y\\in\\mathbb R:\\ x> y"]),
    ("A\\subseteq B:\\quad \\forall a\\in A:\\ a\\in B", "\\exists a\\in A:\\ a\\notin B",
     ["\\forall a\\in A:\\ a\\notin B", "\\exists a\\in B:\\ a\\notin A", "\\forall a\\notin A:\\ a\\notin B"]),
]
_WENN_DANN = [  # Aussage, Verneinung (A ∧ ¬B), ¬A → ¬B, Kontraposition ¬B → ¬A, ¬A ∧ B
    ("Wenn es regnet, wird die Straße nass.", "Es regnet und die Straße wird nicht nass.", "Wenn es nicht regnet, wird die Straße nicht nass.",
     "Wenn die Straße nicht nass wird, regnet es nicht.", "Es regnet nicht und die Straße wird nass."),
    ("Wenn $n$ durch 4 teilbar ist, ist $n$ gerade.", "$n$ ist durch 4 teilbar und $n$ ist nicht gerade.", "Wenn $n$ nicht durch 4 teilbar ist, ist $n$ nicht gerade.",
     "Wenn $n$ nicht gerade ist, ist $n$ nicht durch 4 teilbar.", "$n$ ist nicht durch 4 teilbar und $n$ ist gerade."),
    ("Wenn $(a_n)$ konvergiert, ist $(a_n)$ beschränkt.", "$(a_n)$ konvergiert und ist nicht beschränkt.", "Wenn $(a_n)$ nicht konvergiert, ist $(a_n)$ nicht beschränkt.",
     "Wenn $(a_n)$ nicht beschränkt ist, konvergiert $(a_n)$ nicht.", "$(a_n)$ konvergiert nicht und ist beschränkt."),
    ("Wenn $f$ streng monoton wachsend ist, ist $f$ injektiv.", "$f$ ist streng monoton wachsend und nicht injektiv.",
     "Wenn $f$ nicht streng monoton wachsend ist, ist $f$ nicht injektiv.", "Wenn $f$ nicht injektiv ist, ist $f$ nicht streng monoton wachsend.",
     "$f$ ist nicht streng monoton wachsend und injektiv."),
    ("Wenn ich lerne, bestehe ich die Klausur.", "Ich lerne und bestehe die Klausur nicht.", "Wenn ich nicht lerne, bestehe ich die Klausur nicht.",
     "Wenn ich die Klausur nicht bestehe, habe ich nicht gelernt.", "Ich lerne nicht und bestehe die Klausur."),
]


@generator("ana.verneinung", "analysis", "Logik und Mengen", "Aussagen mit Quantoren verneinen")
def _verneinung(rng):
    """∀ ↔ ∃ tauschen, Ungleichung umdrehen, ¬(A → B) ⇔ A ∧ ¬B (Blatt 1/8c, Blatt 2/3)."""
    if rng.random() < 0.2:
        aussage, *optionen = rng.choice(_WENN_DANN)
        reihenfolge = list(range(4))
        rng.shuffle(reihenfolge)
        return {
            "frage": f"Welche Aussage ist die **Verneinung** von\n\n> {aussage}",
            "eingabe": {"typ": "auswahl", "optionen": [optionen[i] for i in reihenfolge]},
            "check": {"typ": "auswahl", "richtig": [reihenfolge.index(0)]},
            "loesung": f"**{optionen[0]}**\n\nDie Aussage hat die Form $A \\to B \\Leftrightarrow \\neg A \\vee B$. Verneint (De Morgan): "
                       "$\\neg(\\neg A \\vee B) \\Leftrightarrow A \\wedge \\neg B$.\n\n"
                       "Achtung: „Wenn nicht B, dann nicht A“ ist die **Kontraposition** – sie ist *äquivalent* zur Aussage, nicht ihre Verneinung. "
                       "„Wenn nicht A, dann nicht B“ ist ein typischer Fehler (Blatt 1, Aufgabe 8c).",
            "tipps": ["Schreib die Aussage als $A \\to B$ und ersetze $A \\to B$ durch $\\neg A \\vee B$.",
                      "Dann De Morgan: $\\neg(P \\vee Q) \\Leftrightarrow \\neg P \\wedge \\neg Q$. Die Verneinung einer Wenn-dann-Aussage ist **keine** Wenn-dann-Aussage."],
        }
    aussage, neg, falsch = rng.choice(_VERNEINUNGEN)
    a, f = rng.choice(["a", "b", "x"]), rng.choice(["f", "g"])
    fuell = lambda s: s.format(a=a, f=f)  # noqa: E731
    optionen = [fuell(neg)] + [fuell(s) for s in falsch]
    reihenfolge = list(range(len(optionen)))
    rng.shuffle(reihenfolge)
    return {
        "frage": f"Bilde die **Verneinung** der Aussage\n\n$$ {fuell(aussage)} $$\n\nso, dass kein $\\neg$ mehr vorkommt.",
        "eingabe": {"typ": "auswahl", "optionen": [f"${optionen[i]}$" for i in reihenfolge]},
        "check": {"typ": "auswahl", "richtig": [reihenfolge.index(0)]},
        "loesung": f"$$ {fuell(neg)} $$\n\nRegeln: $\\neg\\forall x: P(x) \\Leftrightarrow \\exists x: \\neg P(x)$, $\\neg\\exists x: P(x) \\Leftrightarrow \\forall x: \\neg P(x)$ – "
                   "die Bereiche ($\\varepsilon>0$, $n \\ge N$ …) bleiben gleich, nur die innere Aussage wird verneint ($<$ wird $\\ge$, "
                   "$\\neg(P \\to Q) \\Leftrightarrow P \\wedge \\neg Q$).",
        "tipps": ["Schiebe das ¬ von links nach rechts durch: jedes ∀ wird ∃ und umgekehrt.",
                  "Die Einschränkungen hinter dem Quantor ($\\varepsilon > 0$, $n \\ge N$) werden **nicht** verneint.",
                  "Am Ende: $<$ wird $\\ge$, $=$ wird $\\ne$, und $\\neg(P \\to Q) \\Leftrightarrow P \\wedge \\neg Q$."],
    }


_MENGEN_IDENT = [
    ("(A ∩ B) \\ C", "(A \\ C) ∩ (B \\ C)"), ("A \\ (B ∪ C)", "(A \\ B) ∩ (A \\ C)"), ("A \\ (B ∩ C)", "(A \\ B) ∪ (A \\ C)"),
    ("A ∩ (B ∪ C)", "(A ∩ B) ∪ (A ∩ C)"), ("A ∪ (B ∩ C)", "(A ∪ B) ∩ (A ∪ C)"), ("(A ∪ B) \\ C", "(A \\ C) ∪ (B \\ C)"),
    ("A \\ B", "A \\ (A ∩ B)"), ("A ∩ (B \\ C)", "(A ∩ B) \\ C"), ("(A \\ B) \\ C", "A \\ (B ∪ C)"),
    ("A \\ (B ∪ C)", "(A \\ B) ∪ (A \\ C)"), ("(A ∪ B) \\ C", "A ∪ (B \\ C)"), ("A \\ (B \\ C)", "(A \\ B) \\ C"),
    ("A ∪ (B ∩ C)", "(A ∪ B) ∩ C"), ("(A \\ B) ∪ B", "A"), ("A \\ (B ∩ C)", "(A \\ B) ∩ (A \\ C)"), ("(A ∩ B) ∪ C", "A ∩ (B ∪ C)"),
    ("A \\ (B \\ C)", "(A \\ B) ∪ (A ∩ C)"), ("(A ∪ B) \\ (A ∩ B)", "(A \\ B) ∪ (B \\ A)"),
]


@generator("ana.mengen", "analysis", "Logik und Mengen", "Mengengleichung: gilt sie immer?")
def _mengen(rng):
    """Mengenidentitäten über die Aussage „x ∈ …“ prüfen (Blatt 1, Aufgabe 7)."""
    vars_ = ["A", "B", "C"]
    if rng.random() < 0.55:
        l, r = rng.choice(_MENGEN_IDENT)
        f, g = lg.mengen_parse(l), lg.mengen_parse(r)
    else:
        f = lg.zufallsmenge(rng, vars_, 2)
        while len(lg.variablen(f)) < 2 or lg.groesse(f) < 5:
            f = lg.zufallsmenge(rng, vars_, 2)
        ziel = lg.tafel(f, vars_)
        gleich = rng.random() < 0.5
        g = None
        for _ in range(600):
            h = lg.zufallsmenge(rng, vars_, 2)
            diff = sum(x != y for x, y in zip(lg.tafel(h, vars_), ziel))
            if lg.mengen_tex(h) != lg.mengen_tex(f) and lg.groesse(h) >= 3 and ((gleich and diff == 0) or (not gleich and 1 <= diff <= 2)):
                g = h
                break
        if g is None:
            l, r = rng.choice(_MENGEN_IDENT)
            f, g = lg.mengen_parse(l), lg.mengen_parse(r)
    if rng.random() < 0.5:
        f, g = g, f
    gleich, zeile = lg.aequivalent(f, g)
    tab = [["x ∈ A", "x ∈ B", "x ∈ C", "x ∈ links", "x ∈ rechts"]] + [
        ["W" if b[v] else "F" for v in vars_] + ["W" if lg.wert(f, b) else "F", "W" if lg.wert(g, b) else "F"] for b in lg.belegungen(vars_)]
    return {
        "frage": f"Gilt für **alle** Mengen $A, B, C$:\n\n$$ {lg.mengen_tex(f)} = {lg.mengen_tex(g)} \\ ?$$",
        "eingabe": {"typ": "auswahl", "optionen": ["Ja, gilt immer", "Nein, nicht immer"]},
        "check": {"typ": "auswahl", "richtig": [0 if gleich else 1]},
        "loesung": ("**Ja.** Die Aussagen „$x$ ∈ linke Seite“ und „$x$ ∈ rechte Seite“ haben dieselbe Wahrheitstafel." if gleich else
                    "**Nein.** Gegenbeispiel: $" + lg.gegenbeispiel_mengen({v: zeile.get(v, False) for v in vars_})
                    + f"$. Dann ist $1$ {'in' if lg.wert(f, zeile) else 'nicht in'} der linken, aber {'in' if lg.wert(g, zeile) else 'nicht in'} der rechten Menge."),
        "tabelle": tab,
        "tipps": ["Übersetze: $x \\in A\\cup B \\Leftrightarrow x\\in A \\vee x\\in B$, $x\\in A\\cap B \\Leftrightarrow x\\in A\\wedge x\\in B$, "
                  "$x \\in A\\setminus B \\Leftrightarrow x\\in A \\wedge x\\notin B$.",
                  "Dann Wahrheitstafel mit den Spalten $x\\in A$, $x\\in B$, $x\\in C$ – oder ein Venn-Diagramm zeichnen."],
    }


# ---------------------------------------------------------------------------
# Kapitel 0.3: Abbildungen
# ---------------------------------------------------------------------------

def _abbildungen_katalog(rng):
    a, b, k = rng.choice([2, 3, -2, 5, -1, 4]), rng.randint(-5, 5), rng.randint(2, 4)
    return [
        (f"f(x) = {_lt(a * X + b)}", "\\mathbb R", "\\mathbb R", True, True,
         f"$f(x_1) = f(x_2) \\Rightarrow {a}x_1 {b:+d} = {a}x_2 {b:+d} \\Rightarrow x_1 = x_2$.", f"Zu $y$ ist $x = \\frac{{y {-b:+d}}}{{{a}}}$ ein Urbild."),
        ("f(x) = x^2", "\\mathbb R", "\\mathbb R", False, False, "$f(-1) = f(1) = 1$.", "$-1$ wird nicht getroffen, da $x^2 \\ge 0$."),
        ("f(x) = x^2", "[0,\\infty)", "\\mathbb R", True, False, "Für $x_1, x_2 \\ge 0$: $x_1^2 = x_2^2 \\Rightarrow x_1 = x_2$.", "Negative Zahlen werden nicht getroffen."),
        ("f(x) = x^2", "\\mathbb R", "[0,\\infty)", False, True, "$f(-1) = f(1)$.", "Zu $y \\ge 0$ ist $\\sqrt{y}$ ein Urbild."),
        ("f(x) = x^2", "[0,\\infty)", "[0,\\infty)", True, True, "Auf $[0,\\infty)$ ist $x^2$ streng monoton wachsend.", "Zu $y \\ge 0$ ist $\\sqrt y$ ein Urbild."),
        (f"f(n) = n + {k}", "\\mathbb Z", "\\mathbb Z", True, True, f"$n_1 + {k} = n_2 + {k} \\Rightarrow n_1 = n_2$.", f"$f(m - {k}) = m$ für jedes $m \\in \\mathbb Z$."),
        (f"f(n) = {k}n", "\\mathbb Z", "\\mathbb Z", True, False, f"${k}n_1 = {k}n_2 \\Rightarrow n_1 = n_2$.", f"$1$ wird nicht getroffen ($1/{k} \\notin \\mathbb Z$)."),
        ("f(n) = n + 1", "\\mathbb N", "\\mathbb N", True, False, "$n_1 + 1 = n_2 + 1 \\Rightarrow n_1 = n_2$.", "$1$ wird nicht getroffen ($0 \\notin \\mathbb N$)."),
        ("f(n) = \\lfloor n/2 \\rfloor", "\\mathbb Z", "\\mathbb Z", False, True, "$f(0) = f(1) = 0$.", "$f(2m) = m$."),
        ("f(x) = e^x", "\\mathbb R", "\\mathbb R", True, False, "$e^x$ ist streng monoton wachsend.", "$e^x > 0$ – negative Zahlen werden nicht getroffen."),
        ("f(x) = e^x", "\\mathbb R", "(0,\\infty)", True, True, "Streng monoton wachsend.", "Zu $y > 0$ ist $\\ln y$ ein Urbild."),
        ("f(x) = |x|", "\\mathbb R", "\\mathbb R", False, False, "$f(-1) = f(1)$.", "$-1$ wird nicht getroffen."),
        ("f(x) = x^3", "\\mathbb R", "\\mathbb R", True, True, "Streng monoton wachsend.", "Zu $y$ ist $\\sqrt[3]{y}$ (bzw. $-\\sqrt[3]{|y|}$) ein Urbild."),
        ("f(n) = n^2", "\\mathbb N", "\\mathbb N", True, False, "Auf $\\mathbb N$ streng monoton wachsend.", "$2$ ist keine Quadratzahl."),
        ("f(n) = n \\bmod 2", "\\mathbb Z", "\\{0, 1\\}", False, True, "$f(0) = f(2) = 0$.", "$f(0) = 0$, $f(1) = 1$."),
        ("f(x) = \\frac{1}{x}", "\\mathbb R\\setminus\\{0\\}", "\\mathbb R\\setminus\\{0\\}", True, True, "$\\frac1{x_1} = \\frac1{x_2} \\Rightarrow x_1 = x_2$.", "$f(1/y) = y$."),
        ("f(x) = x^2 - 2x", "\\mathbb R", "\\mathbb R", False, False, "$f(0) = f(2) = 0$.", "$f(x) = (x-1)^2 - 1 \\ge -1$, also wird $-2$ nicht getroffen."),
        ("f(x) = \\sin x", "\\mathbb R", "[-1, 1]", False, True, "$\\sin 0 = \\sin \\pi = 0$.", "Jeder Wert in $[-1,1]$ wird angenommen."),
    ]


@generator("ana.abbildungen", "analysis", "Abbildungen", "Injektiv, surjektiv, bijektiv?", 1)
def _abbildungen(rng):
    """Eigenschaften einer Abbildung bestimmen – Definitions- und Bildmenge beachten (Bemerkung 3)."""
    f, D, Z, inj, surj, w_inj, w_surj = rng.choice(_abbildungen_katalog(rng))
    richtig = [i for i, ok in ((0, inj), (1, surj), (2, inj and surj)) if ok] or [3]
    return {
        "frage": f"Welche Eigenschaften hat die Abbildung\n\n$$ f: {D} \\to {Z},\\quad {f} \\ ?$$\n\n(Alle zutreffenden auswählen.)",
        "eingabe": {"typ": "auswahl", "mehrfach": True, "optionen": ["injektiv", "surjektiv", "bijektiv", "weder injektiv noch surjektiv"]},
        "check": {"typ": "auswahl", "richtig": richtig},
        "loesung": f"**{'injektiv' if inj else 'nicht injektiv'}**: {w_inj}\n\n**{'surjektiv' if surj else 'nicht surjektiv'}**: {w_surj}"
                   + ("\n\nInjektiv und surjektiv ⇒ **bijektiv**." if inj and surj else ""),
        "tipps": ["Injektiv: aus $f(x_1) = f(x_2)$ folgt $x_1 = x_2$. Widerlegen: zwei verschiedene $x$ mit gleichem Bild.",
                  "Surjektiv: zu **jedem** $y$ der Zielmenge gibt es ein $x$ mit $f(x) = y$. Achte genau auf Definitions- und Zielmenge!"],
    }


@generator("ana.bild_urbild", "analysis", "Abbildungen", "Bild und Urbild")
def _bild_urbild(rng):
    """f(M) und f⁻¹(N) bei einer endlichen Abbildung (Definition 0.3.1)."""
    A = list(range(1, 7))
    werte = [rng.randint(1, 6) for _ in A]
    while len(set(werte)) > 5:
        werte = [rng.randint(1, 6) for _ in A]
    f = dict(zip(A, werte))
    M = sorted(rng.sample(A, rng.randint(2, 3)))
    bild = sorted({f[a] for a in M})
    getroffen = sorted(set(werte))
    Nm = sorted(set(rng.sample(getroffen, min(2, len(getroffen))) + [rng.randint(1, 6)]))
    urbild = sorted(a for a in A if f[a] in Nm)
    inj, surj = len(set(werte)) == 6, len(set(werte)) == 6
    tab = [["x"] + [str(a) for a in A], ["f(x)"] + [str(f[a]) for a in A]]
    menge = lambda s: "\\{" + ", ".join(map(str, s)) + "\\}"  # noqa: E731
    teile = [
        {"frage": f"Bestimme das Bild $f(M)$ von $M = {menge(M)}$.", "eingabe": {"typ": "menge"},
         "check": {"typ": "menge", "werte": [str(v) for v in bild]}, "loesung": f"$f(M) = {menge(bild)}$",
         "erklaerung": "Bild: alle Werte $f(a)$ mit $a \\in M$ – doppelte Werte zählen nur einmal."},
        {"frage": f"Bestimme das Urbild $f^{{-1}}(N)$ von $N = {menge(Nm)}$.", "eingabe": {"typ": "menge"},
         "check": {"typ": "menge", "werte": [str(v) for v in urbild]}, "loesung": f"$f^{{-1}}(N) = {menge(urbild)}$",
         "erklaerung": "Urbild: alle $x \\in A$, deren Wert in $N$ liegt. Werte aus $N$, die nie getroffen werden, tragen nichts bei."},
        {"frage": "Ist $f$ injektiv bzw. surjektiv?", "eingabe": {"typ": "auswahl", "optionen": ["injektiv und surjektiv", "nur injektiv", "nur surjektiv", "weder noch"]},
         "check": {"typ": "auswahl", "richtig": [0 if inj else 3]}, "loesung": "weder injektiv noch surjektiv" if not inj else "bijektiv",
         "erklaerung": "Gleich große endliche Mengen: injektiv ⇔ surjektiv ⇔ bijektiv (vgl. Blatt 2, Aufgabe 4c)."},
    ]
    return _gefuehrt(f"Sei $A = B = {menge(A)}$ und $f: A \\to B$ gegeben durch die Tabelle unten.", teile,
                     tabelle_frage=tab,
                     loesung=f"$f(M) = {menge(bild)}$, $f^{{-1}}(N) = {menge(urbild)}$; $f$ ist " + ("bijektiv." if inj else "weder injektiv noch surjektiv (z. B. "
                             + next(f"$f({a}) = f({b}) = {f[a]}$" for a in A for b in A if a < b and f[a] == f[b]) + ")."),
                     tipps=["$f(M) = \\{f(a) \\mid a \\in M\\}$", "$f^{-1}(N) = \\{a \\in A \\mid f(a) \\in N\\}$"])


# ---------------------------------------------------------------------------
# Wiederholung: Ungleichungen, Terme, Polynomdivision (Blatt 1/2)
# ---------------------------------------------------------------------------

@generator("ana.ungleichung", "analysis", "Ungleichungen und Terme", "Ungleichung lösen (Lösungsmenge)")
def _ungleichung(rng):
    """Beträge und Brüche mit Fallunterscheidung (Blatt 1/2, Aufgabe 2 bzw. 1)."""
    x = X
    art = rng.choice(["betrag", "bruch", "quadrat_betrag", "zwei_betraege", "quadratisch", "summe_betraege", "bruch"])
    if art == "betrag":
        a, b, c = rng.choice([1, 2, 3]), rng.randint(-6, 6), rng.randint(1, 7)
        rel = rng.choice(["<", "<=", ">", ">="])
        lhs, rhs = sp.Abs(a * x + b), c
        krit = [sp.Rational(-b, a)]
    elif art == "bruch":
        c = rng.randint(-3, 4)
        d = rng.choice([1, 2, -1])
        a = rng.choice([1, 2, 3]) + (d if rng.random() < 0.5 else 0)
        if a == d:
            a += 1
        b = rng.randint(-5, 5)
        rel = rng.choice([">", "<", ">=", "<="])
        lhs, rhs = (a * x + b) / (x - c), d
        krit = [sp.Integer(c)]
    elif art == "quadrat_betrag":
        k = rng.choice([1, 2, 3])
        rel = rng.choice(["<=", ">"])
        lhs, rhs = sp.Abs(x**2 - k**2), sp.Abs(x - k)
        krit = [sp.Integer(-k), sp.Integer(k)]
    elif art == "zwei_betraege":
        a, b = sorted(rng.sample(range(-5, 6), 2))
        rel = rng.choice(["<", ">="])
        lhs, rhs = sp.Abs(x - a), sp.Abs(x - b)
        krit = [sp.Integer(a), sp.Integer(b)]
    elif art == "quadratisch":
        r1, r2 = sorted(rng.sample(range(-5, 6), 2))
        rel = rng.choice(["<", ">=", "<=", ">"])
        lhs, rhs = sp.expand((x - r1) * (x - r2)), 0
        krit = [sp.Integer(r1), sp.Integer(r2)]
    else:
        a, b = sorted(rng.sample(range(-4, 5), 2))
        c = (b - a) + rng.randint(1, 4)
        rel = rng.choice(["<=", "<"])
        lhs, rhs = sp.Abs(x - a) + sp.Abs(x - b), c
        krit = [sp.Integer(a), sp.Integer(b)]
    ops = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
    loes = sp.solveset(ops[rel](lhs, rhs), x, sp.S.Reals)
    tex_rel = {"<": "<", "<=": "\\le", ">": ">", ">=": "\\ge"}[rel]
    krit_tex = ", ".join(f"${_lt(k)}$" for k in sorted(set(krit)))
    return {
        "frage": f"Bestimme alle $x \\in \\mathbb R$ (wo der Ausdruck definiert ist) mit\n\n$$ {_lt(lhs)} {tex_rel} {_lt(rhs)}. $$\n\n"
                 "Gib die Lösungsmenge in Intervall-Schreibweise an.",
        "eingabe": {"typ": "intervall"},
        "check": {"typ": "intervall", "wert": str(loes), "beispiel": intervall_text(loes)},
        "loesung": f"$$ \\mathbb L = {_lt(loes)} $$",
        "schritte": [{"text": f"Kritische Stellen (Nullstellen in den Beträgen bzw. Nenner): {krit_tex}. Sie zerlegen $\\mathbb R$ in Bereiche – in jedem Bereich die Beträge auflösen.", "tex": ""},
                     {"text": "Beim Multiplizieren mit einem negativen Term dreht sich das Ungleichheitszeichen um (Fall $x - c < 0$ getrennt behandeln).", "tex": ""},
                     {"text": "Lösungsmengen der Fälle mit dem jeweiligen Bereich schneiden und vereinigen:", "tex": f"\\mathbb L = {_lt(loes)}"}],
        "tipps": [f"Fallunterscheidung an den kritischen Stellen {krit_tex}.",
                  "Bei Brüchen: Nenner > 0 und Nenner < 0 getrennt – im zweiten Fall dreht sich das Zeichen um.",
                  "Schreibweise: (-oo, 2] ∪ (3, oo), einzelne Punkte als {1}, leere Menge als ∅."],
    }


def _lange_division(p, d):
    """Polynomdivision Schritt für Schritt (für den Rechenweg)."""
    schritte = []
    rest = sp.Poly(p, X)
    dp = sp.Poly(d, X)
    q = sp.Poly(0, X)
    while not rest.is_zero and rest.degree() >= dp.degree():
        t = sp.Poly(rest.LC() / dp.LC() * X ** (rest.degree() - dp.degree()), X)
        q += t
        abzug = t * dp
        schritte.append({"text": f"${_lt(rest.as_expr())} : ({_lt(d)})$ – Leitterm geteilt: ${_lt(t.as_expr())}$",
                         "tex": f"{_lt(rest.as_expr())} - ({_lt(abzug.as_expr())}) = {_lt((rest - abzug).as_expr())}"})
        rest = rest - abzug
    return q.as_expr(), rest.as_expr(), schritte


@generator("ana.polynomdivision", "analysis", "Ungleichungen und Terme", "Polynomdivision mit Rest", 1)
def _polynomdivision(rng):
    """p(x) : d(x) = q(x) Rest r(x) (Blatt 1, Aufgabe 3)."""
    if rng.random() < 0.6:
        d = X - rng.choice([-3, -2, -1, 1, 2, 3])
    else:
        d = rng.choice([X**2 + rng.randint(1, 3), X**2 + rng.choice([-2, 2, 3]) * X, X**2 - 1])
    q = sum(rng.randint(-3, 4) * X**i for i in range(rng.randint(1, 3))) + X ** rng.randint(2, 3)
    r = rng.randint(-6, 6) if sp.degree(d, X) == 1 else rng.randint(-5, 5) * X + rng.randint(-5, 5)
    p = sp.expand(q * d + r)
    q2, r2, schritte = _lange_division(p, d)
    return {
        "frage": f"Führe die Polynomdivision durch:\n\n$$ \\left({_lt(p)}\\right) : \\left({_lt(d)}\\right) $$\n\nGib Quotient $q(x)$ und Rest $r(x)$ an.",
        "eingabe": {"typ": "felder", "felder": [{"name": "q", "label": "Quotient q(x)"}, {"name": "r", "label": "Rest r(x)"}]},
        "check": {"typ": "terme", "felder": {"q": str(q2), "r": str(r2)}},
        "loesung": f"$q(x) = {_lt(q2)}$, Rest $r(x) = {_lt(r2)}$, also $p(x) = ({_lt(q2)})({_lt(d)}) {'+' if not str(r2).startswith('-') else ''} {_lt(r2)}$.",
        "schritte": schritte,
        "tipps": ["Höchste Potenz durch höchste Potenz teilen, zurückmultiplizieren, abziehen – wiederholen.",
                  "Fehlende Potenzen (z. B. kein $x^3$) als $0 \\cdot x^3$ mitschreiben.", "Probe: $q \\cdot d + r = p$."],
    }


@generator("ana.nullstellen", "analysis", "Ungleichungen und Terme", "Nullstelle raten, Linearfaktoren", 1)
def _nullstellen(rng):
    """Polynom 3. Grades: eine Nullstelle gegeben → Polynomdivision → alle Nullstellen (Blatt 1, Aufgabe 4)."""
    r = rng.sample([-3, -2, -1, 1, 2, 3, 4], 3)
    p = sp.expand((X - r[0]) * (X - r[1]) * (X - r[2]))
    q = sp.expand((X - r[1]) * (X - r[2]))
    teile = [
        {"frage": f"Führe die Polynomdivision $p(x) : (x {-r[0]:+d})$ durch.", "eingabe": {"typ": "ausdruck"},
         "check": {"typ": "ausdruck", "wert": str(q)}, "loesung": f"${_lt(q)}$", "erklaerung": "Kein Rest – $x = " + str(r[0]) + "$ ist ja Nullstelle."},
        {"frage": "Gib **alle** Nullstellen von $p$ an.", "eingabe": {"typ": "menge"},
         "check": {"typ": "menge", "werte": [str(v) for v in r]}, "loesung": f"${', '.join(map(str, sorted(r)))}$",
         "erklaerung": f"Quadratische Lösungsformel oder Vieta: $x_1 + x_2 = {r[1] + r[2]}$, $x_1 x_2 = {r[1] * r[2]}$. "
                       f"Also $p(x) = (x {-r[0]:+d})(x {-r[1]:+d})(x {-r[2]:+d})$."},
    ]
    return _gefuehrt(f"Gegeben ist $p(x) = {_lt(p)}$. Überprüfe durch Einsetzen: $x = {r[0]}$ ist eine Nullstelle.", teile,
                     loesung=f"$p(x) = (x {-r[0]:+d})(x {-r[1]:+d})(x {-r[2]:+d})$",
                     tipps=["Nach der Division bleibt ein quadratisches Polynom – Lösungsformel oder Vieta."])


# ---------------------------------------------------------------------------
# Kapitel 1: Vollständige Induktion, Binomialkoeffizienten
# ---------------------------------------------------------------------------

K = sp.Symbol("k", integer=True, nonnegative=True)


def _induktions_katalog(rng):
    a, b = rng.randint(1, 5), rng.randint(-3, 4)
    return [  # (Summand/Faktor in k, rechte Seite in n, Startwert, "sum"/"prod")
        (K, N * (N + 1) / 2, 1, "sum"), (K**2, N * (N + 1) * (2 * N + 1) / 6, 1, "sum"), (K**3, N**2 * (N + 1) ** 2 / 4, 1, "sum"),
        (2 * K - 1, N**2, 1, "sum"), (1 / (K * (K + 1)), N / (N + 1), 1, "sum"), (1 / ((2 * K - 1) * (2 * K + 1)), N / (2 * N + 1), 1, "sum"),
        (K * sp.factorial(K), sp.factorial(N + 1) - 1, 1, "sum"), (2**K, 2 ** (N + 1) - 1, 0, "sum"), (3**K, (3 ** (N + 1) - 1) / 2, 0, "sum"),
        (K * 2**K, (N - 1) * 2 ** (N + 1) + 2, 1, "sum"), (K * (K + 1), N * (N + 1) * (N + 2) / 3, 1, "sum"),
        (a * K + b, a * N * (N + 1) / 2 + b * N, 1, "sum"), (1 / 2**K, 1 - 1 / 2**N, 1, "sum"), (K / 2**K, 2 - (N + 2) / 2**N, 1, "sum"),
        (1 - 1 / K**2, (N + 1) / (2 * N), 2, "prod"), (1 + 1 / K, N + 1, 1, "prod"), (1 - 1 / K, 1 / N, 2, "prod"),
        (1 + 1 / (K * (K + 2)), 2 * (N + 1) / (N + 2), 1, "prod"),
    ]


@generator("ana.induktion", "analysis", "Vollständige Induktion", "Induktionsbeweis: Summen und Produkte")
def _induktion(rng):
    """Beweis-Trainer: Induktionsanfang, -behauptung, -schritt mit IV (wie Blatt 3 und Skript Bsp. 6/7)."""
    return induktions_aufgabe(*rng.choice(_induktions_katalog(rng)))


def induktions_aufgabe(term, f, n0: int, art: str) -> dict:
    """Geführter Induktionsbeweis für Summen-/Produktformeln (auch für Sheet-Aufgaben)."""
    zeichen = "\\sum" if art == "sum" else "\\prod"
    lhs = f"{zeichen}_{{k={n0}}}^{{n}} {_lt(term) if art == 'sum' else '\\left(' + _lt(term) + '\\right)'}"
    lhs1 = lhs.replace("^{n}", "^{n+1}")
    neu = term.subs(K, N + 1)
    wert0 = term.subs(K, n0)
    f1 = f.subs(N, N + 1)
    verbindung = sp.factor(sp.together(f + neu)) if art == "sum" else sp.factor(sp.together(f * neu))
    zw = "" if _lt(verbindung) == _lt(f1) else _lt(verbindung) + " = "  # Zwischenschritt nur, wenn er anders aussieht
    op = "+" if art == "sum" else "\\cdot"
    neu_tex = _lt(neu) if art == "sum" else f"\\left({_lt(neu)}\\right)"
    teile = [
        {"frage": f"**Induktionsanfang** $n = {n0}$: Berechne die linke Seite.", "eingabe": {"typ": "zahl"},
         "check": {"typ": "zahl", "wert": str(wert0)}, "loesung": f"${_lt(wert0)}$",
         "erklaerung": f"Rechte Seite: ${_lt(f.subs(N, n0))}$ – stimmt überein ✓"},
        {"frage": "**Induktionsbehauptung**: Was muss für $n+1$ auf der rechten Seite stehen? (Term in $n$)", "eingabe": {"typ": "ausdruck", "hinweis": "Term in n, z. B. (n+1)(n+2)/2"},
         "check": {"typ": "ausdruck", "wert": str(f1)}, "loesung": f"${_lt(f1)}$",
         "erklaerung": f"Zu zeigen ist also $\\displaystyle {lhs1} = {_lt(f1)}$."},
        {"frage": f"**Induktionsschritt**: ${lhs1} = \\left({lhs}\\right) {op} \\;?$ – Welcher {'Summand' if art == 'sum' else 'Faktor'} kommt dazu?",
         "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"}, "check": {"typ": "ausdruck", "wert": str(neu)}, "loesung": f"${_lt(neu)}$",
         "erklaerung": f"Das ist der {'Summand' if art == 'sum' else 'Faktor'} für $k = n+1$."},
        {"frage": f"Setze die **IV** ein und vereinfache: ${_lt(f)} {op} {neu_tex} = \\;?$", "eingabe": {"typ": "ausdruck", "hinweis": "vereinfachter Term in n"},
         "check": {"typ": "ausdruck", "wert": str(f1)}, "loesung": f"${zw}{_lt(f1)}$",
         "erklaerung": "Genau die Induktionsbehauptung – fertig! ∎"},
    ]
    beweis = (f"**Induktionsanfang** ($n = {n0}$): ${lhs.replace('^{n}', '^{' + str(n0) + '}')} = {_lt(wert0)} = {_lt(f.subs(N, n0))}$ ✓\n\n"
              f"**Induktionsvoraussetzung (IV)**: Für ein $n \\ge {n0}$ gelte $\\displaystyle {lhs} = {_lt(f)}$.\n\n"
              f"**Induktionsbehauptung**: $\\displaystyle {lhs1} = {_lt(f1)}$.\n\n"
              f"**Induktionsschritt** $n \\to n+1$:\n\n$$ {lhs1} = \\Big({lhs}\\Big) {op} {neu_tex} \\overset{{\\text{{IV}}}}{{=}} {_lt(f)} {op} {neu_tex} = {zw}{_lt(f1)} $$")
    return _gefuehrt(f"Beweise mit vollständiger Induktion: Für alle $n \\ge {n0}$ gilt\n\n$$ {lhs} = {_lt(f)}. $$", teile,
                     loesung=beweis,
                     tipps=["Schema aus dem Skript: Induktionsbasis, Induktionsvoraussetzung, Induktionsbehauptung, Induktionsschritt.",
                            f"Spalte den letzten {'Summanden' if art == 'sum' else 'Faktor'} ab (Bemerkung 7) und setze für den Rest die IV ein.",
                            "Markiere in der Klausur die Stelle, an der du die IV benutzt (z. B. „$\\overset{IV}{=}$“)."])


_TEILBARKEIT = [  # f(n), Teiler d, Faktor c mit f(n+1) - c f(n) durch d teilbar, Anzeige
    (N**3 - N, 3, 1, None), (N**3 + 2 * N, 3, 1, None), (N**5 - N, 5, 1, None), (N**2 + N, 2, 1, None),
    (3**N - 1, 2, 3, None), (5**N - 1, 4, 5, None), (7**N - 1, 6, 7, None), (6**N - 1, 5, 6, None),
    (4**N + 6 * N - 1, 9, 4, None), (11**N - 4**N, 7, 11, None), (9**N - 1, 8, 9, "3^{2n} - 1"), (8**N - 1, 7, 8, "2^{3n} - 1"),
    (5**N + 2 * 11**N, 3, 11, "5^n + 2 \\cdot 11^n"),
]


@generator("ana.teilbarkeit", "analysis", "Vollständige Induktion", "Induktionsbeweis: Teilbarkeit")
def _teilbarkeit(rng):
    """Beweis-Trainer: f(n) ist durch d teilbar (Blatt 3, Aufgabe 5)."""
    return teilbarkeits_aufgabe(*rng.choice(_TEILBARKEIT))


def teilbarkeits_aufgabe(f, d: int, c: int, tex: str | None = None) -> dict:
    """Geführter Induktionsbeweis „f(n) ist durch d teilbar“ (auch für Sheet-Aufgaben)."""
    tex = tex or _lt(f)
    rest = sp.expand(sp.powsimp(sp.expand(f.subs(N, N + 1) - c * f, power_exp=True)))
    quot = sp.simplify(rest / d)
    c_text = "" if c == 1 else f" (Faktor ${c}$, damit sich die Potenz ${c}^{{n+1}}$ gut mit ${c}\\cdot {c}^n$ vergleichen lässt)"
    teile = [
        {"frage": "**Induktionsanfang** $n = 1$: Berechne $f(1)$.", "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(f.subs(N, 1))},
         "loesung": f"${f.subs(N, 1)}$", "erklaerung": f"${f.subs(N, 1)} = {d} \\cdot {f.subs(N, 1) // d}$ ✓"},
        {"frage": f"**Induktionsschritt**: Berechne $f(n+1) - {c if c != 1 else ''}{'' if c == 1 else ' '}f(n)$ und vereinfache{c_text}.",
         "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"}, "check": {"typ": "ausdruck", "wert": str(rest)}, "loesung": f"${_lt(rest)}$",
         "erklaerung": f"Also $f(n+1) = {'' if c == 1 else str(c) + ' '}f(n) + {_lt(rest) if not str(rest).startswith('-') else '(' + _lt(rest) + ')'}$."},
        {"frage": f"Dieser Rest ist durch ${d}$ teilbar: ${_lt(rest)} = {d} \\cdot \\;?$", "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"},
         "check": {"typ": "ausdruck", "wert": str(quot)}, "loesung": f"${_lt(quot)}$",
         "erklaerung": f"Mit IV $f(n) = {d}m$: $f(n+1) = {d}\\big({'' if c == 1 else str(c)}m + {_lt(quot)}\\big)$ – durch ${d}$ teilbar ∎"},
    ]
    return _gefuehrt(f"Beweise mit vollständiger Induktion: Für alle $n \\in \\mathbb N$ ist $f(n) = {tex}$ durch ${d}$ teilbar.", teile,
                     loesung=(f"**IA** ($n=1$): $f(1) = {f.subs(N, 1)} = {d} \\cdot {f.subs(N, 1) // d}$ ✓\n\n**IV**: $f(n) = {d}m$ für ein $m \\in \\mathbb Z$.\n\n"
                              f"**IS**: $f(n+1) = {'' if c == 1 else str(c) + ' '}f(n) + ({_lt(rest)}) \\overset{{\\text{{IV}}}}{{=}} {'' if c == 1 else str(c) + ' '}\\cdot {d}m + {d}\\cdot({_lt(quot)}) "
                              f"= {d}\\big({'' if c == 1 else str(c)}m + {_lt(quot)}\\big)$ ∎"),
                     tipps=["Teilbarkeit durch $d$ schreibt man als „$= d \\cdot k$ für ein $k \\in \\mathbb Z$“.",
                            "Drücke $f(n+1)$ durch $f(n)$ aus – der Rest muss ein Vielfaches von $d$ sein."])


_INDUKTION_UNGL = [  # links(n), rechts(n), Faktor c mit links(n+1) = c * links(n), strikt?
    (2**N, N**2, 2, True), (sp.factorial(N), 2**N, N + 1, True), (2**N, N + 1, 2, False), (3**N, N**3, 3, True),
    (2**N, 2 * N + 1, 2, True), (sp.factorial(N), 2 ** (N - 1), N + 1, False), (4**N, N**4, 4, True),
]


@generator("ana.induktion_ungl", "analysis", "Vollständige Induktion", "Induktionsbeweis: Ungleichung")
def _induktion_ungl(rng):
    """Beweis-Trainer: 2ⁿ > n², n! > 2ⁿ … ab einem Startwert (Skript Bsp. 8/9, Blatt 3/3)."""
    l, r, c, strikt = rng.choice(_INDUKTION_UNGL)
    gilt = lambda m: (l.subs(N, m) > r.subs(N, m)) if strikt else (l.subs(N, m) >= r.subs(N, m))  # noqa: E731
    n0 = next(m for m in range(1, 40) if all(gilt(j) for j in range(m, 60)))
    diff = sp.expand(c * r - r.subs(N, N + 1))
    ab = next(m for m in range(1, 40) if all(sp.simplify(diff.subs(N, j)) >= 0 for j in range(m, 60)))
    rel = ">" if strikt else "\\ge"
    teile = [
        {"frage": f"Ab welchem $n_0 \\in \\mathbb N$ gilt ${_lt(l)} {rel} {_lt(r)}$ für **alle** $n \\ge n_0$? (Probiere kleine $n$.)",
         "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(n0)}, "loesung": f"$n_0 = {n0}$",
         "erklaerung": f"Induktionsanfang $n = {n0}$: ${_lt(l.subs(N, n0))} {rel} {_lt(r.subs(N, n0))}$ ✓"
                       + (f" (für $n = {n0 - 1}$: ${_lt(l.subs(N, n0 - 1))}$ vs. ${_lt(r.subs(N, n0 - 1))}$ – falsch)" if n0 > 1 else "")},
        {"frage": f"Im Induktionsschritt gilt ${_lt(l.subs(N, N + 1))} = {_lt(c)} \\cdot {_lt(l)} \\overset{{IV}}{{{rel}}} {_lt(c)} \\cdot \\left({_lt(r)}\\right)$. "
                  f"Zu zeigen bleibt ${_lt(c)} \\cdot \\left({_lt(r)}\\right) \\ge {_lt(r.subs(N, N + 1))}$. Berechne die Differenz "
                  f"${_lt(c)}\\cdot\\left({_lt(r)}\\right) - \\left({_lt(r.subs(N, N + 1))}\\right)$.",
         "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"}, "check": {"typ": "ausdruck", "wert": str(diff)}, "loesung": f"${_lt(sp.factor(diff))}$"},
        {"frage": "Ab welchem $n$ ist diese Differenz $\\ge 0$ (für alle größeren $n$)?", "eingabe": {"typ": "zahl"},
         "check": {"typ": "zahl", "wert": str(ab)}, "loesung": f"ab $n = {ab}$",
         "erklaerung": f"Da im Induktionsschritt $n \\ge n_0 = {n0} \\ge {ab}$ ist, ist die Differenz $\\ge 0$ – der Schritt funktioniert ∎"},
    ]
    return _gefuehrt(f"Beweise mit vollständiger Induktion: ${_lt(l)} {rel} {_lt(r)}$ für alle $n \\ge n_0$.", teile,
                     loesung=(f"**IA** ($n = {n0}$): ${_lt(l.subs(N, n0))} {rel} {_lt(r.subs(N, n0))}$ ✓\n\n**IV**: ${_lt(l)} {rel} {_lt(r)}$ für ein $n \\ge {n0}$.\n\n"
                              f"**IS**: ${_lt(l.subs(N, N + 1))} = {_lt(c)}\\cdot {_lt(l)} \\overset{{IV}}{{{rel}}} {_lt(c)}\\left({_lt(r)}\\right) "
                              f"= {_lt(r.subs(N, N + 1))} + \\underbrace{{{_lt(sp.factor(diff))}}}_{{\\ge 0 \\text{{ für }} n \\ge {ab}}} \\ge {_lt(r.subs(N, N + 1))}$ ∎"),
                     tipps=["Erst testen: Für welche kleinen $n$ stimmt die Ungleichung? (Skript Beispiel 9: $2^n > n^2$ erst ab $n = 5$.)",
                            "Schritt: linke Seite für $n+1$ durch die für $n$ ausdrücken, IV einsetzen, dann den Rest abschätzen."])


@generator("ana.binomial", "analysis", "Vollständige Induktion", "Binomialkoeffizienten und Abzählen", 1)
def _binomial(rng):
    """n über k, Binomischer Lehrsatz (Satz 1.1.4), Variationen/Kombinationen (Beispiel 11)."""
    art = rng.choice(["wert", "koeffizient", "summe", "abzaehlen", "abzaehlen", "koeffizient"])
    if art == "wert":
        nn, k = rng.randint(4, 12), rng.randint(2, 5)
        k = min(k, nn)
        w = sp.binomial(nn, k)
        return {"frage": f"Berechne $\\displaystyle\\binom{{{nn}}}{{{k}}}$.", "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(w)},
                "loesung": f"$\\binom{{{nn}}}{{{k}}} = \\frac{{{nn}!}}{{{k}!\\,{nn - k}!}} = {w}$",
                "tipps": [f"$\\binom{{n}}{{k}} = \\frac{{n(n-1)\\cdots(n-k+1)}}{{k!}}$ – im Zähler $k$ Faktoren."]}
    if art == "koeffizient":
        a, b = rng.choice([1, 2, 3, -1, -2]), rng.choice([1, 2, -1, 3])
        nn, k = rng.randint(3, 7), None
        k = rng.randint(1, nn - 1)
        w = sp.binomial(nn, k) * a**k * b ** (nn - k)
        return {"frage": f"Welchen Koeffizienten hat $x^{{{k}}}$ in $({_lt(a * X + b)})^{{{nn}}}$?", "eingabe": {"typ": "zahl"},
                "check": {"typ": "zahl", "wert": str(w)},
                "loesung": f"Binomischer Lehrsatz: $\\binom{{{nn}}}{{{k}}} ({a})^{{{k}}} ({b})^{{{nn - k}}} = {w}$",
                "tipps": ["$(x+y)^n = \\sum_{k=0}^n \\binom{n}{k} x^k y^{n-k}$ – setze $x \\to ax$, $y \\to b$.", "Vorzeichen bei negativen Zahlen beachten!"]}
    if art == "summe":
        nn, a = rng.randint(3, 7), rng.choice([1, 2, 3, -1])
        w = (1 + a) ** nn
        return {"frage": f"Berechne $\\displaystyle\\sum_{{k=0}}^{{{nn}}} \\binom{{{nn}}}{{k}} {'' if a == 1 else '(' + str(a) + ')^k'}$ **ohne** alle Summanden einzeln auszurechnen.",
                "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(w)},
                "loesung": f"Binomischer Lehrsatz mit $x = {a}$, $y = 1$: $\\sum_k \\binom{{{nn}}}{{k}} {a}^k 1^{{{nn}-k}} = ({a}+1)^{{{nn}}} = {w}$",
                "tipps": ["Lies die Summe als $(x+y)^n$ mit passenden $x, y$ (Blatt 3, Aufgabe 4b: $\\sum \\binom nk = 2^n$)."]}
    nn, k = rng.randint(5, 10), rng.randint(2, 4)
    variante = rng.choice(["kombination", "variation", "permutation"])
    if variante == "kombination":
        w, txt = sp.binomial(nn, k), f"Wie viele Möglichkeiten gibt es, aus {nn} verschiedenen Objekten {k} **ohne** Berücksichtigung der Reihenfolge auszuwählen?"
        lo = f"Kombinationen: $\\binom{{{nn}}}{{{k}}} = {w}$"
    elif variante == "variation":
        w = sp.factorial(nn) / sp.factorial(nn - k)
        txt = f"Wie viele Möglichkeiten gibt es, aus {nn} verschiedenen Objekten {k} **mit** Berücksichtigung der Reihenfolge auszuwählen?"
        lo = f"Variationen: ${nn} \\cdot {nn - 1} \\cdots {nn - k + 1} = \\frac{{{nn}!}}{{{nn - k}!}} = {w}$"
    else:
        w, txt = sp.factorial(k + 3), f"Auf wie viele Arten kann man {k + 3} verschiedene Bücher in ein Regal stellen?"
        lo = f"Permutationen: ${k + 3}! = {w}$"
    return {"frage": txt, "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(w)}, "loesung": lo,
            "tipps": ["Skript Beispiel 10/11: Anordnungen $n!$, mit Reihenfolge $n(n-1)\\cdots(n-k+1)$, ohne Reihenfolge durch $k!$ teilen."]}


# ---------------------------------------------------------------------------
# Kapitel 2: Folgen
# ---------------------------------------------------------------------------

@generator("ana.eps_n", "analysis", "Folgen und Grenzwerte", "Grenzwert mit der Definition beweisen (ε-N)", 3)
def _eps_n(rng):
    """Beweis-Trainer: |aₙ − a| < ε für n > N(ε) (Definition 2.6.2, Beispiel 15, Blatt 4/2–3)."""
    if rng.random() < 0.55:
        while True:
            p, q, r, s = rng.randint(1, 5), rng.randint(-6, 6), rng.randint(1, 4), rng.randint(1, 7)
            if q * r - p * s != 0:
                break
        a_n = (p * N + q) / (r * N + s)
    else:
        while True:
            p, q, t, r = rng.randint(1, 5), rng.randint(-8, 8), rng.randint(-6, 12), rng.randint(1, 3)
            s = rng.randint(-r + 1, 3)
            if (q * r - p * s) != 0 or t != 0:
                break
        a_n = (p * N**2 + q * N + t) / (r * N**2 + s * N)
    return eps_n_aufgabe(a_n)


def eps_n_aufgabe(a_n) -> dict:
    """Geführter ε-N-Beweis für eine konvergente Folge aₙ (auch für Sheet-Aufgaben)."""
    a = sp.limit(a_n, N, sp.oo)
    d = sp.factor(sp.together(a_n - a))
    dn = sp.lambdify(N, d * N)
    C = max(sp.ceiling(sp.limit(sp.Abs(d) * N, N, sp.oo) * 4) / 4, sp.ceiling(max(abs(dn(m)) for m in range(1, 400)) * 4) / 4)
    teile = [
        {"frage": "Bestimme zuerst den Grenzwert $a$ (Rechenregeln, durch die höchste Potenz kürzen).", "eingabe": {"typ": "zahl"},
         "check": {"typ": "zahl", "wert": str(a)}, "loesung": f"$a = {_lt(a)}$"},
        {"frage": "Bringe $a_n - a$ auf einen Bruch und vereinfache.", "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"},
         "check": {"typ": "ausdruck", "wert": str(d)}, "loesung": f"$a_n - a = {_lt(d)}$"},
        {"frage": "Schätze ab: Finde eine Konstante $C$ mit $|a_n - a| \\le \\frac{C}{n}$ für **alle** $n \\ge 1$.", "eingabe": {"typ": "zahl"},
         "check": {"typ": "schranke", "term": str(d), "beispiel": str(C)}, "loesung": f"z. B. $C = {_lt(C)}$",
         "erklaerung": "Zähler nach oben, Nenner nach unten abschätzen (z. B. $2n^2 - n \\ge n^2$ für $n \\ge 1$). Jedes größere $C$ geht auch."},
        {"frage": "Wähle $N(\\varepsilon)$ so, dass $|a_n - a| < \\varepsilon$ für alle $n > N(\\varepsilon)$ (schreibe `eps` für $\\varepsilon$).",
         "eingabe": {"typ": "ausdruck", "hinweis": "Term in eps, z. B. 4/eps"}, "check": {"typ": "n_von_eps", "folge": str(a_n), "grenzwert": str(a), "beispiel": f"{C}/eps"},
         "loesung": f"z. B. $N(\\varepsilon) = \\frac{{{_lt(C)}}}{{\\varepsilon}}$",
         "erklaerung": f"Für $n > N$ gilt $|a_n - a| \\le \\frac{{{_lt(C)}}}{{n}} < \\frac{{{_lt(C)}}}{{N}} = \\varepsilon$ ∎"},
    ]
    return _gefuehrt(f"Beweise **direkt mit der Definition** des Grenzwerts, dass\n\n$$ a_n = {_lt(a_n)} $$\n\nkonvergiert.", teile,
                     visual={"werkzeug": "epsband", "f": str(a_n).replace("**", "^"), "a": str(a), "C": str(C)},
                     loesung=(f"Grenzwert $a = {_lt(a)}$. Es gilt $|a_n - a| = \\left|{_lt(d)}\\right| \\le \\frac{{{_lt(C)}}}{{n}}$ für alle $n \\ge 1$.\n\n"
                              f"Sei $\\varepsilon > 0$ beliebig. Wähle $N = \\left\\lceil \\frac{{{_lt(C)}}}{{\\varepsilon}} \\right\\rceil$. Dann gilt für alle $n > N$:\n\n"
                              f"$$ |a_n - a| \\le \\frac{{{_lt(C)}}}{{n}} < \\frac{{{_lt(C)}}}{{N}} \\le \\varepsilon. $$\n\nNach Definition 2.6.2 konvergiert $a_n$ gegen ${_lt(a)}$ ∎"),
                     tipps=["Ziel: $|a_n - a|$ durch etwas Einfaches wie $\\frac{C}{n}$ nach oben abschätzen.",
                            "Zähler vergrößern (Beträge, $|{-17}| = 17$), Nenner verkleinern (Terme weglassen, die positiv sind).",
                            "Dann $\\frac{C}{n} < \\varepsilon \\Leftrightarrow n > \\frac{C}{\\varepsilon}$ – so findet man $N$."])


@generator("ana.grenzwerte", "analysis", "Folgen und Grenzwerte", "Grenzwerte mit Rechenregeln (wie Blatt 4/5)")
def _grenzwerte(rng):
    """Rationale Folgen, Exponentialterme, Fakultäten, Produkte, Differenzen (Satz 2.6.19)."""
    art = rng.choice(["rational", "differenz", "exponential", "fakultaet", "produkt", "wurzel", "rational", "exponential"])
    if art == "rational":
        gz, gn = rng.randint(1, 3), rng.randint(1, 3)
        a = sum(rng.randint(-5, 6) * N**i for i in range(gz)) + rng.randint(1, 6) * N**gz
        b = sum(rng.randint(-5, 6) * N**i for i in range(gn)) + rng.randint(1, 6) * N**gn
        expr = a / b
        trick = f"Durch die höchste Potenz im Nenner ($n^{{{gn}}}$) kürzen."
    elif art == "differenz":
        p, q = rng.sample(range(-3, 4), 2)
        expr = N**2 / (N + p) - N**2 / (N + q)
        trick = "Auf einen Bruch bringen, dann durch $n^2$ kürzen."
    elif art == "exponential":
        b1, b2 = sorted(rng.sample([2, 3, 4, 5], 2))
        c1, c2 = rng.randint(1, 4), rng.randint(1, 4)
        k = rng.choice([0, 1])
        expr = (c1 * sp.Integer(b1) ** N + c2 * sp.Integer(b2) ** N) / (sp.Integer(b2) ** (N + k) - sp.Integer(b1) ** N)
        trick = f"Durch die dominante Potenz ${b2}^n$ kürzen; $({b1}/{b2})^n \\to 0$."
    elif art == "fakultaet":
        c = rng.randint(1, 4)
        expr = rng.choice([(sp.factorial(N + 2) - c * sp.factorial(N)) / (sp.factorial(N + 2) + sp.factorial(N)),
                           sp.factorial(N + 1) / ((c * N + 1) * sp.factorial(N)), (sp.factorial(N + 1) + sp.factorial(N)) / (sp.factorial(N + 1) - c * sp.factorial(N))])
        trick = "Durch $n!$ kürzen: $(n+2)! = (n+2)(n+1)\\,n!$."
    elif art == "produkt":
        a, b, c = rng.sample(range(1, 7), 3)
        expr = (a + sp.Integer(a) / N) * (b + sp.Integer(b) / N) * (c + sp.Integer(c) / N)
        trick = "Jeder Faktor konvergiert – Produktregel für Grenzwerte."
    else:
        a = rng.randint(1, 6)
        expr = sp.sqrt(N**2 + a * N) - N
        trick = "Mit $\\sqrt{n^2 + an} + n$ erweitern (3. binomische Formel)."
    g = sp.limit(expr, N, sp.oo)
    tex = f"\\left(\\sqrt{{n^2 + {a}n}} - n\\right)" if art == "wurzel" else _lt(expr)
    return {
        "frage": f"Berechne mit den Rechenregeln für Grenzwerte\n\n$$ \\lim_{{n\\to\\infty}} {tex} $$\n\n(Für „unendlich“ schreibe `oo`.)",
        "eingabe": {"typ": "zahl"},
        "check": {"typ": "zahl", "wert": str(g)},
        "loesung": f"$\\displaystyle\\lim_{{n\\to\\infty}} a_n = {_lt(g)}$",
        "schritte": [{"text": trick, "tex": ""}, {"text": "Dann die Rechenregeln (Satz 2.6.19) mit $\\frac1n \\to 0$, $q^n \\to 0$ für $|q|<1$ anwenden:", "tex": f"\\lim a_n = {_lt(g)}"}],
        "tipps": [trick, "Achtung bei „∞ − ∞“: erst umformen, dann Grenzwert bilden."],
    }


@generator("ana.e_folgen", "analysis", "Folgen und Grenzwerte", "Grenzwerte mit e", 2)
def _e_folgen(rng):
    """(1 + a/n)ⁿ → eᵃ und Verwandte (Skript 2.8, Blatt 6)."""
    art = rng.choice(["a/n", "b n", "bruch", "minus"])
    if art == "a/n":
        a = rng.choice([2, 3, -1, -2, 5])
        expr, g = (1 + sp.Integer(a) / N) ** N, sp.exp(a)
        trick = "Es gilt $\\left(1 + \\frac{a}{n}\\right)^n \\to e^a$ (für $a = 2$: Bonus Blatt 6)."
    elif art == "b n":
        b = rng.choice([2, 3])
        expr, g = (1 + 1 / N) ** (b * N), sp.exp(b)
        trick = f"$\\left(1+\\frac1n\\right)^{{{b}n}} = \\left(\\left(1+\\frac1n\\right)^n\\right)^{{{b}}} \\to e^{{{b}}}$."
    elif art == "bruch":
        a, b = rng.sample(range(-2, 4), 2)
        expr, g = ((N + a) / (N + b)) ** N, sp.exp(a - b)
        trick = "$\\frac{n+a}{n+b} = \\frac{1 + a/n}{1 + b/n}$ – Zähler und Nenner getrennt mit $(1 + c/n)^n \\to e^c$."
    else:
        expr, g = (1 - 1 / N) ** N, sp.exp(-1)
        trick = "Blatt 6, Aufgabe 2: $(1 + \\frac1n)^n(1 - \\frac1n)^n = (1 - \\frac1{n^2})^n \\to 1$, also $(1-\\frac1n)^n \\to \\frac1e$."
    return {"frage": f"Berechne $\\displaystyle\\lim_{{n\\to\\infty}} {_lt(expr)}$. (Schreibe `e` für die Eulersche Zahl.)",
            "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(g)}, "loesung": f"${_lt(g)}$",
            "schritte": [{"text": trick, "tex": f"\\lim = {_lt(g)}"}], "tipps": [trick]}


@generator("ana.haeufungswerte", "analysis", "Folgen und Grenzwerte", "Häufungswerte, lim sup, lim inf")
def _haeufungswerte(rng):
    """Häufungswerte über Teilfolgen bestimmen (Definition 2.6.12, Blatt 5/2)."""
    art = rng.choice(["produkt", "alternierend", "cos", "mod3", "produkt"])
    if art == "produkt":
        c, p, q = rng.randint(1, 3), rng.randint(1, 4), rng.randint(1, 3)
        expr = (1 + sp.Integer(c) / N) * (p + q * (-1) ** N)
        hw = sorted({p + q, p - q})
        tex = f"\\left(1 + \\frac{{{c}}}{{n}}\\right)\\left({p} {'+' if q > 0 else '-'} {abs(q) if abs(q) != 1 else ''}(-1)^n\\right)"
        teilfolgen = f"$a_{{2k}} \\to {p + q}$ (gerade $n$), $a_{{2k+1}} \\to {p - q}$ (ungerade $n$)"
    elif art == "alternierend":
        p, r, s = rng.randint(1, 5), rng.randint(1, 3), rng.randint(1, 5)
        expr = (-1) ** N * (p * N + 1) / (r * N + s)
        g = sp.Rational(p, r)
        hw = sorted({g, -g})
        tex = _lt(expr)
        teilfolgen = f"gerade $n$: $\\to {_lt(g)}$, ungerade $n$: $\\to {_lt(-g)}$"
    elif art == "cos":
        c = rng.randint(1, 4)
        expr = sp.cos(N * sp.pi / 2) + sp.Integer(c) / N
        hw = [-1, 0, 1]
        tex = f"\\cos\\left(\\frac{{n\\pi}}{{2}}\\right) + \\frac{{{c}}}{{n}}"
        teilfolgen = "$\\cos(n\\pi/2)$ durchläuft $0, -1, 0, 1, \\dots$ (Periode 4): Teilfolgen $a_{4k+1} \\to 0$, $a_{4k+2} \\to -1$, $a_{4k} \\to 1$"
    else:
        c = rng.randint(1, 3)
        expr = sp.Mod(N, 3) + sp.Integer(c) / N
        hw = [0, 1, 2]
        tex = f"(n \\bmod 3) + \\frac{{{c}}}{{n}}"
        teilfolgen = "$n \\bmod 3$ durchläuft $1, 2, 0, 1, 2, 0, \\dots$: Teilfolgen $a_{3k} \\to 0$, $a_{3k+1} \\to 1$, $a_{3k+2} \\to 2$"
    teile = [
        {"frage": "Bestimme **alle** Häufungswerte.", "eingabe": {"typ": "menge"}, "check": {"typ": "menge", "werte": [str(h) for h in hw]},
         "loesung": f"${', '.join(_lt(h) for h in hw)}$", "erklaerung": "Teilfolgen: " + teilfolgen + " – jeder Teilfolgen-Grenzwert ist Häufungswert (Bemerkung 10)."},
        {"frage": "Gib $\\limsup a_n$ und $\\liminf a_n$ an.", "eingabe": {"typ": "felder", "felder": [{"name": "sup", "label": "lim sup"}, {"name": "inf", "label": "lim inf"}]},
         "check": {"typ": "felder", "felder": {"sup": str(max(hw)), "inf": str(min(hw))}}, "loesung": f"$\\limsup = {_lt(max(hw))}$, $\\liminf = {_lt(min(hw))}$",
         "erklaerung": "lim sup = größter, lim inf = kleinster Häufungswert (Definition 2.8.11)."},
        {"frage": "Ist die Folge konvergent?", "eingabe": {"typ": "auswahl", "optionen": ["Ja", "Nein"]}, "check": {"typ": "auswahl", "richtig": [1]},
         "loesung": "Nein", "erklaerung": "Mehrere Häufungswerte ⇒ keine Konvergenz (sonst wäre lim sup = lim inf, Bemerkung 21)."},
    ]
    return _gefuehrt(f"Gegeben ist die Folge\n\n$$ a_n = {tex}, \\quad n \\ge 1. $$", teile,
                     loesung=f"Häufungswerte: ${', '.join(_lt(h) for h in hw)}$. " + teilfolgen + ".",
                     tipps=["Teile die Folge in Teilfolgen auf (gerade/ungerade $n$ bzw. nach Rest).", "Der Teil $\\frac{c}{n}$ geht gegen 0 und ändert die Häufungswerte nicht."])


@generator("ana.rekursiv", "analysis", "Folgen und Grenzwerte", "Rekursive Folge: Konvergenz und Grenzwert")
def _rekursiv(rng):
    """aₙ₊₁ = f(aₙ): Monotonie, Beschränktheit/Kontraktion, Fixpunkt (Beispiele 16–18, Blatt 5/4–5)."""
    if rng.random() < 0.65:
        p, q = rng.randint(1, 6), rng.randint(2, 5)
        a1 = rng.choice([0, 0, 1, 5])
        f = lambda v: (v + p) / sp.Integer(q)  # noqa: E731
        L = sp.Rational(p, q - 1)
        rekursion = f"a_{{n+1}} = \\frac{{a_n + {p}}}{{{q}}}"
        vis_f = f"(x + {p})/{q}"
        alpha = sp.Rational(1, q)
        kontraktion = f"$|a_{{n+1}} - a_n| = \\frac{{1}}{{{q}}}|a_n - a_{{n-1}}|$"
    else:
        m = rng.choice([2, 3, 4])
        c = m * (m - 1)
        a1 = rng.choice([0, 1])
        f = lambda v: sp.sqrt(c + v)  # noqa: E731
        vis_f = f"sqrt({c} + x)"
        L = sp.Integer(m)
        rekursion = f"a_{{n+1}} = \\sqrt{{{c} + a_n}}"
        alpha = None
    a2, a3 = f(sp.Integer(a1)), f(f(sp.Integer(a1)))
    if a1 == L:
        a1 = 0
        a2, a3 = f(sp.Integer(0)), f(f(sp.Integer(0)))
    mono = 0 if a1 < L else 1
    teile = [
        {"frage": "Berechne $a_2$ und $a_3$.", "eingabe": {"typ": "vektor", "labels": ["a₂", "a₃"]}, "check": {"typ": "vektor", "werte": [str(a2), str(a3)]},
         "loesung": f"$a_2 = {_lt(a2)}$, $a_3 = {_lt(a3)}$"},
        {"frage": "Ist die Folge monoton wachsend oder fallend?", "eingabe": {"typ": "auswahl", "optionen": ["monoton wachsend", "monoton fallend"]},
         "check": {"typ": "auswahl", "richtig": [mono]}, "loesung": ["monoton wachsend", "monoton fallend"][mono],
         "erklaerung": "Beweis per Induktion wie in Beispiel 17: aus $a_n \\lessgtr a_{n+1}$ folgt $f(a_n) \\lessgtr f(a_{n+1})$, weil $f$ monoton wachsend ist."},
    ]
    if alpha is not None:
        teile.append({"frage": "Cauchy-Argument (Beispiel 16): Mit welchem $\\alpha < 1$ gilt $|a_{n+1} - a_n| \\le \\alpha\\,|a_n - a_{n-1}|$?",
                      "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(alpha)}, "loesung": f"$\\alpha = {_lt(alpha)}$",
                      "erklaerung": kontraktion + " – mit der geometrischen Summe folgt die Cauchy-Eigenschaft."})
    teile.append({"frage": "Bestimme den Grenzwert $a$ über die Fixpunktgleichung $a = f(a)$.", "eingabe": {"typ": "zahl"},
                  "check": {"typ": "zahl", "wert": str(L)}, "loesung": f"$a = {_lt(L)}$",
                  "erklaerung": "Konvergenz ist gezeigt (monoton + beschränkt, Satz 2.6.18) – also darf man $n \\to \\infty$ in der Rekursion bilden."})
    return _gefuehrt(f"Die Folge ist rekursiv definiert durch $a_1 = {a1}$ und $\\; {rekursion}$.", teile,
                     visual={"werkzeug": "spinnweb", "f": vis_f, "a1": str(a1)},
                     loesung=(f"Die Folge ist {['monoton wachsend', 'monoton fallend'][mono]} und durch ${_lt(L)}$ {'nach oben' if mono == 0 else 'nach unten'} beschränkt "
                              f"(beides per Induktion). Nach Satz 2.6.18 konvergiert sie; aus $a = f(a)$ folgt $a = {_lt(L)}$."),
                     tipps=["Erst ein paar Glieder ausrechnen, um Monotonie und Schranke zu raten.", "Schranke = vermuteter Grenzwert (Beispiel 18).",
                            "Grenzwert: in $a_{n+1} = f(a_n)$ beide Seiten gegen $a$ gehen lassen."])


# ---------------------------------------------------------------------------
# Kapitel 2.7/2.8: Reihen
# ---------------------------------------------------------------------------

@generator("ana.reihenwert", "analysis", "Reihen", "Wert einer Reihe (geometrisch, Teleskop)")
def _reihenwert(rng):
    """Geometrische Reihe (Bemerkung 12) und Teleskopsummen mit Partialbruchzerlegung (Blatt 6/3–4, Beispiel 19)."""
    if rng.random() < 0.5:
        zaehler, nenner = rng.choice([(1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (2, 5)])
        q = sp.Rational(zaehler, nenner) * rng.choice([1, 1, -1])
        c, start = rng.choice([1, 2, 3, 4]), rng.choice([0, 1, 2])
        wert = c * q**start / (1 - q)
        basis = f"\\left({_lt(q)}\\right)"
        return {"frage": f"Berechne $\\displaystyle\\sum_{{n={start}}}^{{\\infty}} {'' if c == 1 else str(c) + ' \\cdot '}{basis}^n$.",
                "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(wert)},
                "loesung": f"Geometrische Reihe mit $q = {_lt(q)}$, $|q| < 1$: $\\sum_{{n={start}}}^\\infty c\\,q^n = \\frac{{c\\,q^{{{start}}}}}{{1-q}} = {_lt(wert)}$",
                "tipps": ["$\\sum_{n=0}^\\infty q^n = \\frac{1}{1-q}$ für $|q|<1$.", "Startet die Summe später, $q^{\\text{Start}}$ ausklammern."]}
    a, b = rng.choice([(1, 0), (2, -1), (3, -2), (1, 1), (2, 1), (1, 2)])
    k = a * rng.choice([1, 2]) if (a, b) != (1, 0) else rng.choice([1, 2, 3])
    u = a * N + b
    term = 1 / (u * (u + k))
    A = sp.Rational(1, k)
    m = k // a  # die Terme verschieben sich um m Indizes
    s_N = sp.factor(sp.together(A * sum(1 / (a * j + b) - 1 / (a * (N + j) + b) for j in range(1, m + 1))))
    wert = A * sum(sp.Rational(1, a * j + b) for j in range(1, m + 1))
    teile = [
        {"frage": f"Partialbruchzerlegung: Finde $A, B$ mit $\\displaystyle {_lt(term)} = \\frac{{A}}{{{_lt(u)}}} - \\frac{{B}}{{{_lt(u + k)}}}$.",
         "eingabe": {"typ": "felder", "felder": [{"name": "A", "label": "A"}, {"name": "B", "label": "B"}]},
         "check": {"typ": "felder", "felder": {"A": str(A), "B": str(A)}}, "loesung": f"$A = B = {_lt(A)}$",
         "erklaerung": f"Gleichnamig machen: $A({_lt(u + k)}) - B({_lt(u)}) = 1$ für alle $n$ ⇒ $A = B$ und $A \\cdot {k} = 1$."},
        {"frage": "Teleskopsumme: Gib eine geschlossene Formel für die Partialsumme $s_n = \\sum_{k=1}^{n} \\dots$ an (Term in $n$).",
         "eingabe": {"typ": "ausdruck", "hinweis": "Term in n"}, "check": {"typ": "ausdruck", "wert": str(s_N)}, "loesung": f"$s_n = {_lt(s_N)}$",
         "erklaerung": "Fast alle Terme heben sich weg – nur die ersten positiven und die letzten negativen bleiben."},
        {"frage": "Wert der Reihe $\\lim_{n\\to\\infty} s_n$?", "eingabe": {"typ": "zahl"}, "check": {"typ": "zahl", "wert": str(wert)}, "loesung": f"${_lt(wert)}$",
         "erklaerung": "Die Folge der Partialsummen konvergiert ⇒ Reihe konvergiert (Definition 2.7.3)."},
    ]
    return _gefuehrt(f"Untersuche die Reihe $\\displaystyle\\sum_{{n=1}}^{{\\infty}} {_lt(term)}$.", teile,
                     loesung=f"$s_n = {_lt(s_N)} \\to {_lt(wert)}$, also $\\sum_{{n=1}}^\\infty {_lt(term)} = {_lt(wert)}$.",
                     tipps=["Partialbruchzerlegung: Differenz zweier einfacher Brüche.", "Schreib $s_n$ für $n = 3$ aus – was hebt sich weg?"])


@generator("ana.konvergenz", "analysis", "Reihen", "Konvergenz-Trainer: Kriterium wählen und begründen", 2)
def _konvergenz(rng):
    """Welches Kriterium? Kenngröße ausrechnen, Ergebnis begründen – wie Blatt 7."""
    r = rh.zufallsreihe(rng)
    return {
        "frage": f"Untersuche die Reihe auf Konvergenz:\n\n$$ \\sum_{{n={r['start']}}}^{{\\infty}} {r['tex']} $$",
        "eingabe": {"typ": "konvergenz", "kriterien": [{"id": k, "name": name} for k, name in rh.KRITERIEN],
                    "ergebnisse": [{"id": k, "name": v} for k, v in rh.ERGEBNIS_TEXT.items()]},
        "check": r["check"],
        "loesung": r["check"]["erklaerung"],
        "tipps": ["Zuerst immer: Gehen die Glieder gegen 0? Wenn nicht ⇒ divergent.",
                  "Fakultäten oder $c^n$ ⇒ Quotientenkriterium. Alles hoch $n$ ⇒ Wurzelkriterium. Brüche aus Polynomen ⇒ Vergleich mit $\\sum 1/n^p$.",
                  "$(-1)^n$ ⇒ Leibniz für Konvergenz, $\\sum|a_n|$ getrennt für absolute Konvergenz."],
    }


from . import aufgaben_ana2  # noqa: E402,F401  (weitere Analysis-Übungsmethoden)
from . import aufgaben_ana3  # noqa: E402,F401  (PC-Übungen Analysis)
from . import aufgaben_ana4  # noqa: E402,F401  (Blatt-Aufgaben als Klick-Variante)
from . import aufgaben_ana5  # noqa: E402,F401  (ε-N von Null, Beweise aus Bausteinen)
from . import aufgaben_ana6  # noqa: E402,F401  (weitere PC-Übungen)
from . import aufgaben_ana7  # noqa: E402,F401  (Klausur-Stil nach den Altklausuren)
from . import aufgaben_ana8  # noqa: E402,F401  (Kurzchecks: schwer, quer gemischt)
