"""Hilfen fürs Darstellen (LaTeX) und Einlesen (Zahlen, Brüche, Terme) von Antworten."""

from __future__ import annotations

import re
from fractions import Fraction

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor, rationalize)
SYMBOLS = {name: sp.Symbol(name, real=True) for name in "xyzt"}
SYMBOLS.update({"n": sp.Symbol("n", positive=True, integer=True), "k": sp.Symbol("k", integer=True)})
EPS = sp.Symbol("epsilon", positive=True)
NAMES = {
    **SYMBOLS,
    "e": sp.E, "E": sp.E, "pi": sp.pi, "π": sp.pi, "inf": sp.oo, "oo": sp.oo, "unendlich": sp.oo,
    "sqrt": sp.sqrt, "wurzel": sp.sqrt, "ln": sp.log, "log": sp.log, "exp": sp.exp,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "arctan": sp.atan, "atan": sp.atan, "arcsin": sp.asin,
    "arccos": sp.acos, "sinh": sp.sinh, "cosh": sp.cosh, "abs": sp.Abs,
    "eps": EPS, "epsilon": EPS, "ε": EPS, "binomial": sp.binomial, "binom": sp.binomial,
    "floor": sp.floor, "ceil": sp.ceiling, "ceiling": sp.ceiling, "factorial": sp.factorial,
}


class EingabeFehler(ValueError):
    pass


def frac(x) -> Fraction:
    return x if isinstance(x, Fraction) else Fraction(x)


def tex_zahl(x) -> str:
    """Bruch/Zahl als LaTeX: 3/4 -> \\frac{3}{4}, -2 -> -2."""
    if isinstance(x, sp.Basic):
        return sp.latex(x)
    f = frac(x)
    if f.denominator == 1:
        return str(f.numerator)
    sign = "-" if f < 0 else ""
    return f"{sign}\\frac{{{abs(f.numerator)}}}{{{f.denominator}}}"


def tex_matrix(M, aug: int | None = None, klammer="pmatrix") -> str:
    """Matrix (Liste von Listen) als LaTeX. aug = Spalte, vor der ein senkrechter Strich steht."""
    rows = [[tex_zahl(v) for v in row] for row in M]
    if aug is None:
        body = r" \\ ".join(" & ".join(r) for r in rows)
        return rf"\begin{{{klammer}}} {body} \end{{{klammer}}}"
    cols = len(rows[0])
    spec = "r" * aug + "|" + "r" * (cols - aug)
    body = r" \\ ".join(" & ".join(r) for r in rows)
    return rf"\left(\begin{{array}}{{{spec}}} {body} \end{{array}}\right)"


def tex_vektor(v) -> str:
    return tex_matrix([[x] for x in v])


def tex(expr) -> str:
    return sp.latex(expr)


def ausdruck(text: str):
    """Liest einen mathematischen Ausdruck ein: 'x^2 + 3x', '2 sin(x)cos(x)', 'e^(2x)', '1/2'."""
    if text is None:
        raise EingabeFehler("Keine Eingabe")
    t = str(text).strip()
    if not t:
        raise EingabeFehler("Keine Eingabe")
    if len(t) > 300:
        raise EingabeFehler("Eingabe zu lang")
    if re.search(r"__|import|lambda|[\[\]{};]", t):
        raise EingabeFehler("Ungültige Zeichen in der Eingabe")
    t = t.replace("·", "*").replace("×", "*").replace("−", "-")
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)          # Dezimalkomma: 2,5 -> 2.5
    t = t.replace("√", "sqrt").replace("²", "^2").replace("³", "^3")
    t = re.sub(r"\be\^", "E^", t)
    try:
        return parse_expr(t, local_dict=dict(NAMES), transformations=TRANSFORMS, evaluate=True)
    except Exception as exc:  # sympy wirft viele verschiedene Fehler
        raise EingabeFehler(f"Konnte „{text}“ nicht lesen") from exc


def zahl(text: str):
    """Zahl, Bruch oder Konstante ('3/4', '-2.5', 'sqrt(2)', 'pi/3') als sympy-Zahl."""
    v = ausdruck(text)
    if v.free_symbols:
        raise EingabeFehler("Hier wird eine Zahl erwartet, kein Term mit Variablen")
    return v


def _klammer_passt(t: str) -> bool:
    """Umschließt das erste Klammerpaar den ganzen Text? '(1, 2)' ja, '(1)+(2)' nein."""
    tiefe = 0
    for i, ch in enumerate(t):
        tiefe += ch in "([{"
        tiefe -= ch in ")]}"
        if tiefe == 0 and i < len(t) - 1:
            return False
    return True


def zahlenliste(text: str) -> list:
    """'1, -2, 3/4' / '1 -2 3/4' / '1; 2,5; 3' -> Liste sympy-Zahlen."""
    t = str(text).strip()
    if len(t) >= 2 and (t[0], t[-1]) in (("(", ")"), ("[", "]"), ("{", "}")) and _klammer_passt(t):
        t = t[1:-1]
    if ";" in t:
        parts = t.split(";")
    else:
        parts = re.split(r"[,\s]+", t)
    parts = [p.strip() for p in parts if p.strip()]
    if not parts:
        raise EingabeFehler("Keine Zahlen gefunden")
    return [zahl(p) for p in parts]


def intervalle(text: str):
    """Lösungsmenge in Intervall-Schreibweise lesen.

    Erlaubt: (-oo, -2) ∪ (3, oo)   [-2; 0] u {1}   ]1;3[   {1, 2}   R   ∅ / leer
    Trenner zwischen Teilen: ∪, u, U, oder. Grenzen dürfen Brüche/Wurzeln sein.
    """
    t = str(text or "").strip()
    if not t:
        raise EingabeFehler("Keine Eingabe")
    if len(t) > 300:
        raise EingabeFehler("Eingabe zu lang")
    t = t.replace("−", "-").replace("∞", "oo").replace("infty", "oo").replace("\\cup", "∪")
    if t.lower() in ("∅", "{}", "leer", "leere menge", "keine"):
        return sp.S.EmptySet
    teile = re.split(r"\s*(?:∪|\bu\b|\bU\b|\boder\b|\bor\b|\|)\s*", t)
    menge = sp.S.EmptySet
    for teil in teile:
        teil = teil.strip()
        if not teil:
            continue
        if teil in ("R", "ℝ", "IR", "reell"):
            menge = menge.union(sp.S.Reals)
            continue
        if teil.lower() in ("∅", "{}", "leer"):
            continue
        m = re.fullmatch(r"\{(.*)\}", teil)
        if m:
            werte = [w for w in re.split(r"[;,]", m.group(1)) if w.strip()]
            menge = menge.union(sp.FiniteSet(*[zahl(w) for w in werte]))
            continue
        m = re.fullmatch(r"([\[\(\]])(.+)([\]\)\[])", teil)
        if not m:
            raise EingabeFehler(f"„{teil}“ ist kein Intervall. Schreib z. B. (-oo, 2] oder [1; 3)")
        links, innen, rechts = m.groups()
        trenner = ";" if ";" in innen else ","
        if innen.count(trenner) != 1:
            raise EingabeFehler(f"In „{teil}“ fehlt der Trenner zwischen den Grenzen (Komma oder Strichpunkt).")
        a, b = (zahl(v) for v in innen.split(trenner))
        menge = menge.union(sp.Interval(a, b, left_open=links != "[", right_open=rechts != "]"))
    return menge


def intervall_text(menge) -> str:
    """sympy-Menge in der Eingabe-Schreibweise der App: (-oo, -2) ∪ [3, oo) ∪ {5}."""
    if menge == sp.S.EmptySet:
        return "∅"
    if menge == sp.S.Reals:
        return "R"
    teile = menge.args if isinstance(menge, sp.Union) else (menge,)
    out = []
    for t in sorted(teile, key=lambda m: float(m.inf) if m.inf.is_finite else -1e300):
        if isinstance(t, sp.Interval):
            out.append(f"{'(' if t.left_open else '['}{t.start}, {t.end}{')' if t.right_open else ']'}")
        elif isinstance(t, sp.FiniteSet):
            out.append("{" + ", ".join(str(v) for v in t.args) + "}")
        else:
            raise ValueError(f"Menge {t} nicht darstellbar")
    return " ∪ ".join(out)
