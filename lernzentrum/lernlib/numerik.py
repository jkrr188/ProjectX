"""Numerik: Gleitkommazahlen, Nullstellenverfahren, Interpolation, Quadratur – mit Rechenweg."""

from __future__ import annotations

import math
import struct
from fractions import Fraction

import sympy as sp

from lernlib.form import SYMBOLS

x = SYMBOLS["x"]


# ---------------------------------------------------------------------------
# Gleitkommazahlen (IEEE 754)
# ---------------------------------------------------------------------------

FORMATE = {"single": (8, 23, ">f", ">I"), "double": (11, 52, ">d", ">Q")}


def ieee_zerlegen(wert: float, fmt: str = "single") -> dict:
    """Zerlegt eine Zahl in Vorzeichen, Exponent und Mantisse (IEEE 754)."""
    e_bits, m_bits, pf, pi = FORMATE[fmt]
    bits = struct.unpack(pi, struct.pack(pf, wert))[0]
    total = 1 + e_bits + m_bits
    s = bits >> (total - 1)
    e = (bits >> m_bits) & ((1 << e_bits) - 1)
    m = bits & ((1 << m_bits) - 1)
    bias = (1 << (e_bits - 1)) - 1
    binstr = format(bits, f"0{total}b")
    return {
        "vorzeichen": s, "exponent_bits": binstr[1:1 + e_bits], "mantisse_bits": binstr[1 + e_bits:],
        "exponent_gespeichert": e, "bias": bias, "exponent": e - bias,
        "bits": binstr, "hex": format(bits, f"0{total // 4}X"),
        "gespeichert": struct.unpack(pf, struct.pack(pf, wert))[0],
    }


def als_binaer(f: Fraction, max_stellen: int = 24) -> tuple[str, bool]:
    """Dezimalbruch -> Binärdarstellung (z. B. 6.25 -> '110.01'). Zweites Ergebnis: endlich?"""
    f = Fraction(f)
    neg = f < 0
    f = abs(f)
    ganz = int(f)
    rest = f - ganz
    stellen = ""
    seen = 0
    while rest and seen < max_stellen:
        rest *= 2
        bit = int(rest)
        stellen += str(bit)
        rest -= bit
        seen += 1
    s = ("-" if neg else "") + format(ganz, "b") + ("." + stellen if stellen else "")
    return s, rest == 0


def normalisiert(f: Fraction) -> tuple[str, int]:
    """6.25 -> ('1.1001', 2) bedeutet 1.1001₂ · 2²."""
    f = abs(Fraction(f))
    if f == 0:
        return "0", 0
    e = 0
    while f >= 2:
        f /= 2
        e += 1
    while f < 1:
        f *= 2
        e -= 1
    b, _ = als_binaer(f)
    return b, e


def maschinengenauigkeit(fmt: str = "single") -> float:
    return 2.0 ** -FORMATE[fmt][1]


# ---------------------------------------------------------------------------
# Nullstellen
# ---------------------------------------------------------------------------

def newton(f, x0, schritte: int = 3):
    """Newton-Verfahren x_{k+1} = x_k - f(x_k)/f'(x_k), exakt mit sympy wo möglich."""
    f = sp.sympify(f)
    df = sp.diff(f, x)
    xs = [sp.nsimplify(x0)]
    weg = []
    for k in range(schritte):
        xk = xs[-1]
        fx, dfx = f.subs(x, xk), df.subs(x, xk)
        if dfx == 0:
            weg.append({"text": f"f'(x_{k}) = 0 → Newton bricht ab", "tex": ""})
            break
        nxt = sp.nsimplify(sp.simplify(xk - fx / dfx))
        weg.append({
            "text": f"Schritt {k + 1}",
            "tex": f"x_{{{k + 1}}} = x_{{{k}}} - \\frac{{f(x_{{{k}}})}}{{f'(x_{{{k}}})}} = {sp.latex(xk)} - \\frac{{{sp.latex(fx)}}}{{{sp.latex(dfx)}}} = {sp.latex(nxt)} \\approx {float(nxt):.6f}",
        })
        xs.append(nxt)
    return xs, weg


def bisektion(f, a, b, schritte: int = 4):
    f = sp.sympify(f)
    a, b = Fraction(a), Fraction(b)
    fa = f.subs(x, sp.Rational(a.numerator, a.denominator))
    weg = []
    for k in range(schritte):
        m = (a + b) / 2
        fm = f.subs(x, sp.Rational(m.numerator, m.denominator))
        links = (fa * fm) < 0
        weg.append({
            "text": f"Schritt {k + 1}: m = (a+b)/2, f(m) {'<' if fm < 0 else '>' if fm > 0 else '='} 0 → Nullstelle im {'linken' if links else 'rechten'} Teil",
            "tex": f"[{float(a):g}, {float(b):g}] \\to m = {float(m):g},\\ f(m) \\approx {float(fm):.4f} \\to [{float(a if links else m):g}, {float(m if links else b):g}]",
        })
        if fm == 0:
            a = b = m
            break
        if links:
            b = m
        else:
            a, fa = m, fm
    return (a, b), weg


def fixpunkt(phi, x0, schritte: int = 4):
    phi = sp.sympify(phi)
    xs = [sp.nsimplify(x0)]
    for _ in range(schritte):
        xs.append(sp.nsimplify(phi.subs(x, xs[-1])))
    return xs


# ---------------------------------------------------------------------------
# Interpolation und Quadratur
# ---------------------------------------------------------------------------

def lagrange(punkte):
    """Interpolationspolynom durch die Punkte [(x0, y0), …] – Lagrange-Form, vereinfacht."""
    terme = []
    p = 0
    for i, (xi, yi) in enumerate(punkte):
        Li = 1
        for j, (xj, _) in enumerate(punkte):
            if i != j:
                Li *= (x - xj) / sp.nsimplify(xi - xj)
        terme.append(sp.nsimplify(yi) * Li)
        p += sp.nsimplify(yi) * Li
    return sp.expand(p), terme


def newton_dividierte_differenzen(punkte):
    """Schema der dividierten Differenzen; Rückgabe (Koeffizienten, Tabelle)."""
    xs = [sp.nsimplify(px) for px, _ in punkte]
    tab = [[sp.nsimplify(py) for _, py in punkte]]
    for k in range(1, len(punkte)):
        prev = tab[-1]
        tab.append([(prev[i + 1] - prev[i]) / (xs[i + k] - xs[i]) for i in range(len(prev) - 1)])
    return [col[0] for col in tab], tab


def trapez(f, a, b, n: int):
    f = sp.sympify(f)
    h = sp.nsimplify(b - a) / n
    pts = [sp.nsimplify(a) + i * h for i in range(n + 1)]
    vals = [f.subs(x, p) for p in pts]
    return sp.nsimplify(h / 2 * (vals[0] + 2 * sum(vals[1:-1]) + vals[-1]))


def simpson(f, a, b, n: int = 2):
    if n % 2:
        raise ValueError("Simpson braucht eine gerade Anzahl Teilintervalle")
    f = sp.sympify(f)
    h = sp.nsimplify(b - a) / n
    vals = [f.subs(x, sp.nsimplify(a) + i * h) for i in range(n + 1)]
    return sp.nsimplify(h / 3 * (vals[0] + 4 * sum(vals[1:-1:2]) + 2 * sum(vals[2:-1:2]) + vals[-1]))


def relativer_fehler(exakt, naeherung) -> float:
    return abs(float(exakt) - float(naeherung)) / abs(float(exakt))


def ist_nahe(a, b, rel=1e-9, abs_tol=1e-12) -> bool:
    return math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_tol)
