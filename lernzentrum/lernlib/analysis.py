"""Analysis mit sympy: Zufallsfunktionen, Term-Vergleich, Ableitung, Grenzwerte, Taylor, Integrale."""

from __future__ import annotations

import random

import sympy as sp

from lernlib.form import SYMBOLS

x = SYMBOLS["x"]
n = SYMBOLS["n"]

# Bausteine für Zufallsfunktionen, nach Schwierigkeit
_INNEN = [lambda r: r.randint(2, 5) * x, lambda r: x**2 + r.randint(1, 4), lambda r: r.randint(2, 4) * x + r.randint(1, 5),
          lambda r: x**2, lambda r: 1 - x**2]
_AUSSEN = [sp.sin, sp.cos, sp.exp, lambda u: sp.log(u), lambda u: sp.sqrt(u), lambda u: u**3, lambda u: 1 / u]
_GRUND = [lambda r: x ** r.randint(2, 5), lambda r: sp.sin(x), lambda r: sp.cos(x), lambda r: sp.exp(x), lambda r: sp.log(x),
          lambda r: sp.sqrt(x), lambda r: r.randint(2, 6) * x ** r.randint(2, 4) - r.randint(1, 9) * x, lambda r: 1 / x]


def zufallsfunktion(rng: random.Random, stufe: int = 2):
    """stufe 1: Grundfunktion/Polynom, 2: Kette, 3: Produkt/Quotient mit Kette."""
    if stufe <= 1:
        return rng.choice(_GRUND)(rng)
    kette = rng.choice(_AUSSEN)(rng.choice(_INNEN)(rng))
    if stufe == 2:
        return kette
    andere = rng.choice(_GRUND)(rng)
    return kette * andere if rng.random() < 0.6 else andere / (x**2 + rng.randint(1, 4))


def gleich(a, b, var=None, tol: float = 1e-8) -> bool:
    """Sind zwei Terme mathematisch gleich? Erst symbolisch, sonst numerisch an Testpunkten.

    Funktioniert mit beliebig vielen Variablen (x, y, n, ε …); ganzzahlige Variablen wie n
    werden an ganzen Zahlen getestet (wichtig für n!, (-1)^n usw.).
    """
    a, b = sp.sympify(a), sp.sympify(b)
    try:
        if sp.simplify(a - b) == 0:
            return True
    except Exception:
        pass
    symbole = sorted(a.free_symbols | b.free_symbols, key=str)
    reell = [0.37, 1.13, 1.91, 2.7, 0.61, 3.3, 4.2]
    ganz = [1, 2, 3, 5, 8, 13, 4]
    getroffen = 0
    for i in range(len(reell)):
        werte = {s: (ganz[(i + j) % len(ganz)] if s.is_integer else reell[(i + 2 * j) % len(reell)] + 0.05 * j) for j, s in enumerate(symbole)}
        try:
            va, vb = complex(a.subs(werte).evalf()), complex(b.subs(werte).evalf())
        except Exception:
            continue
        if any(map(lambda v: v != v or abs(v) == float("inf"), (va, vb))):
            continue
        if abs(va - vb) > tol * max(1.0, abs(va), abs(vb)):
            return False
        getroffen += 1
    return getroffen >= 3


def ableitung(f):
    return sp.diff(f, x)


def ableitung_regeln(f) -> list[str]:
    """Welche Regeln braucht man für f? (für Tipps)"""
    regeln = []
    if f.is_Mul and any(a.has(x) for a in f.args if not a.is_number) and sum(1 for a in f.args if a.has(x)) > 1:
        regeln.append("Produktregel: (uv)' = u'v + uv'")
    if any(isinstance(a, sp.Pow) and a.exp.is_negative and a.base != x for a in sp.preorder_traversal(f)):
        regeln.append("Quotientenregel bzw. Potenz mit negativem Exponenten")
    for a in sp.preorder_traversal(f):
        if isinstance(a, (sp.sin, sp.cos, sp.exp, sp.log)) or (isinstance(a, sp.Pow) and a.base != x and a.base.has(x)):
            inner = a.args[0]
            if inner != x and inner.has(x):
                regeln.append("Kettenregel: (g(h(x)))' = g'(h(x)) · h'(x)")
                break
    return regeln or ["Potenzregel bzw. Grundableitungen"]


def grenzwert(expr, var=n, punkt=sp.oo, richtung="+"):
    return sp.limit(expr, var, punkt, richtung) if punkt != sp.oo else sp.limit(expr, var, sp.oo)


def taylor(f, x0, grad: int):
    """Taylorpolynom von f um x0 bis zum gegebenen Grad (ohne Restglied)."""
    return sp.expand(sp.series(f, x, x0, grad + 1).removeO())


def stammfunktion_ok(F, f) -> bool:
    """F ist Stammfunktion von f, wenn F' = f (Konstante egal)."""
    return gleich(sp.diff(F, x), f)


# Bekannte Reihen mit passendem Kriterium – für Konvergenz-Aufgaben
REIHEN = [
    (lambda r: 1 / n ** r.choice([2, 3, 4]), True, "Vergleich mit der konvergenten Reihe ∑ 1/n^p (p > 1)"),
    (lambda r: 1 / n, False, "Harmonische Reihe – divergent"),
    (lambda r: 1 / sp.sqrt(n), False, "∑ 1/n^p mit p = 1/2 ≤ 1 → divergent"),
    (lambda r: sp.Rational(1, r.choice([2, 3, 5])) ** n, True, "Geometrische Reihe mit |q| < 1"),
    (lambda r: r.choice([2, 3]) ** n / sp.factorial(n), True, "Quotientenkriterium: a_{n+1}/a_n → 0 < 1"),
    (lambda r: sp.factorial(n) / r.choice([2, 5, 10]) ** n, False, "Quotientenkriterium: a_{n+1}/a_n → ∞ (bzw. Glieder → ∞)"),
    (lambda r: (-1) ** n / n, True, "Leibniz-Kriterium: alternierend, Beträge monoton fallend gegen 0"),
    (lambda r: n / (n + r.randint(1, 5)), False, "Glieder gehen gegen 1 ≠ 0 → Nullfolgen-Kriterium verletzt → divergent"),
    (lambda r: n**2 / sp.Integer(2) ** n, True, "Wurzel- oder Quotientenkriterium: Grenzwert 1/2 < 1"),
    (lambda r: 1 / (n * (n + 1)), True, "Teleskopsumme bzw. Vergleich mit 1/n²"),
    (lambda r: sp.sin(n) ** 2 / n**2, True, "Majorante 1/n²"),
    (lambda r: (1 + 1 / n) ** n, False, "Glieder → e ≠ 0 → divergent"),
]
