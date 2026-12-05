"""Aussagenlogik und Mengenlehre (Analysis Kapitel 0): Formeln lesen, Wahrheitstafeln,
Normalformen, Äquivalenz – und Mengen-Identitäten über die zugehörige Aussage „x ∈ …“.

Schreibweisen (wie im Skript, aber auch per Tastatur):
    ¬A  !A  ~A  nicht A          A ∧ B  A & B  A und B          A ∨ B  A | B  A oder B
    A → B  A -> B  A => B        A ↔ B  A <-> B  A <=> B         Konstanten W/1/wahr, F/0/falsch
Mengen:  A ∪ B,  A ∩ B,  A \\ B,  A^c (Komplement)

Reihenfolge der Bindung: ¬ vor ∧ vor ∨ vor → vor ↔ (→ ist rechtsassoziativ).
Wahrheitstafeln laufen wie im Skript von W W W … bis F F F.
"""

from __future__ import annotations

import itertools
import random
import re

# Formeln sind Tupel:  ("var", "A") | ("const", True) | ("nicht", f) | ("und"|"oder"|"folgt"|"gdw", f, g)


class LogikFehler(ValueError):
    pass


_TOKENS = [
    (r"<->|<=>|↔|⇔|\bgdw\b", "gdw"),
    (r"->|=>|→|⇒", "folgt"),
    (r"&&|&|∧|\*|\bund\b|\band\b|/\\", "und"),
    (r"\|\||\||∨|\+|\boder\b|\bor\b|\\/", "oder"),
    (r"!|~|¬|\bnicht\b|\bnot\b", "nicht"),
    (r"\(", "("), (r"\)", ")"),
    (r"\bwahr\b|\bW\b|\b1\b|\bT\b", "W"), (r"\bfalsch\b|\bF\b|\b0\b", "F"),
    (r"[A-EG-SU-VX-Za-z]\b", "var"),
]
_TOKEN_RE = re.compile("|".join(f"(?P<t{i}>{p})" for i, (p, _) in enumerate(_TOKENS)))


def _tokenize(text: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    text = text.strip()
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise LogikFehler(f"Unbekanntes Zeichen „{text[pos]}“ an Stelle {pos + 1}")
        art = _TOKENS[int(m.lastgroup[1:])][1]
        out.append((art, m.group()))
        pos = m.end()
    return out


def parse(text: str):
    """Formel lesen. Variablen sind einzelne Buchstaben (außer F, T, W – die sind Konstanten)."""
    if not str(text or "").strip():
        raise LogikFehler("Keine Formel eingegeben")
    if len(text) > 400:
        raise LogikFehler("Formel zu lang")
    toks = _tokenize(str(text))
    pos = 0

    def peek():
        return toks[pos][0] if pos < len(toks) else None

    def nimm(art=None):
        nonlocal pos
        if pos >= len(toks):
            raise LogikFehler("Formel endet zu früh")
        t = toks[pos]
        if art and t[0] != art:
            raise LogikFehler(f"Erwartet „{art}“, gefunden „{t[1]}“")
        pos += 1
        return t

    def gdw():
        f = folgt()
        while peek() == "gdw":
            nimm()
            f = ("gdw", f, folgt())
        return f

    def folgt():
        f = oder()
        if peek() == "folgt":
            nimm()
            return ("folgt", f, folgt())
        return f

    def oder():
        f = und()
        while peek() == "oder":
            nimm()
            f = ("oder", f, und())
        return f

    def und():
        f = nicht()
        while peek() == "und":
            nimm()
            f = ("und", f, nicht())
        return f

    def nicht():
        if peek() == "nicht":
            nimm()
            return ("nicht", nicht())
        return atom()

    def atom():
        art, wert = nimm()
        if art == "(":
            f = gdw()
            nimm(")")
            return f
        if art == "var":
            return ("var", wert.upper())
        if art in ("W", "F"):
            return ("const", art == "W")
        raise LogikFehler(f"Unerwartet: „{wert}“")

    f = gdw()
    if pos != len(toks):
        raise LogikFehler(f"Unerwartet: „{toks[pos][1]}“")
    return f


def variablen(f) -> list[str]:
    if f[0] == "var":
        return [f[1]]
    if f[0] == "const":
        return []
    return sorted(set(sum((variablen(g) for g in f[1:]), [])))


def wert(f, belegung: dict) -> bool:
    op = f[0]
    if op == "var":
        return belegung[f[1]]
    if op == "const":
        return f[1]
    if op == "nicht":
        return not wert(f[1], belegung)
    a, b = wert(f[1], belegung), wert(f[2], belegung)
    return {"und": a and b, "oder": a or b, "folgt": (not a) or b, "gdw": a == b}[op]


def belegungen(vars_: list[str]):
    """Alle Belegungen in Skript-Reihenfolge: W W W, W W F, …, F F F."""
    for werte in itertools.product([True, False], repeat=len(vars_)):
        yield dict(zip(vars_, werte))


def tafel(f, vars_: list[str] | None = None) -> list[bool]:
    vars_ = vars_ or variablen(f)
    return [wert(f, b) for b in belegungen(vars_)]


def wf(werte) -> str:
    return "".join("W" if v else "F" for v in werte)


def _darstellen(f, zeichen: dict, var, const, nicht, klammer, eltern=None) -> str:
    op = f[0]
    if op == "var":
        return var(f[1])
    if op == "const":
        return const(f[1])
    if op == "nicht":
        return nicht + _darstellen(f[1], zeichen, var, const, nicht, klammer, "nicht")
    s = (_darstellen(f[1], zeichen, var, const, nicht, klammer, op) + zeichen[op]
         + _darstellen(f[2], zeichen, var, const, nicht, klammer, op + "_rechts"))
    # ∧- und ∨-Ketten brauchen keine inneren Klammern (assoziativ)
    if eltern is None or (eltern == op and op in ("und", "oder")):
        return s
    return klammer(s)


def text(f) -> str:
    """Formel mit den Zeichen aus dem Skript (¬ ∧ ∨ → ↔)."""
    return _darstellen(f, {"und": " ∧ ", "oder": " ∨ ", "folgt": " → ", "gdw": " ↔ "}, lambda v: v,
                       lambda c: "W" if c else "F", "¬", lambda s: f"({s})")


def tex(f) -> str:
    return _darstellen(f, {"und": r" \wedge ", "oder": r" \vee ", "folgt": r" \to ", "gdw": r" \leftrightarrow "}, lambda v: v,
                       lambda c: r"\mathrm{W}" if c else r"\mathrm{F}", r"\neg ", lambda s: rf"({s})")


def aequivalent(f, g) -> tuple[bool, dict | None]:
    vars_ = sorted(set(variablen(f)) | set(variablen(g)))
    for b in belegungen(vars_):
        if wert(f, b) != wert(g, b):
            return False, b
    return True, None


# ---------------------------------------------------------------------------
# Normalformen
# ---------------------------------------------------------------------------

def _konj(literale):
    f = None
    for lit in literale:
        f = lit if f is None else ("und", f, lit)
    return f or ("const", True)


def _disj(teile):
    f = None
    for t in teile:
        f = t if f is None else ("oder", f, t)
    return f or ("const", False)


def dnf(werte: list[bool], vars_: list[str]):
    """Disjunktive Normalform: alle Zeilen mit W ver-oder-n (wie Beispiel 4 im Skript)."""
    teile = []
    for b, w in zip(belegungen(vars_), werte):
        if w:
            teile.append(_konj([("var", v) if b[v] else ("nicht", ("var", v)) for v in vars_]))
    return _disj(teile)


def knf(werte: list[bool], vars_: list[str]):
    """Konjunktive Normalform: für jede F-Zeile eine Disjunktion, alles ver-und-en."""
    teile = []
    for b, w in zip(belegungen(vars_), werte):
        if not w:
            teile.append(_disj([("nicht", ("var", v)) if b[v] else ("var", v) for v in vars_]))
    f = None
    for t in teile:
        f = t if f is None else ("und", f, t)
    return f or ("const", True)


def minimal(werte: list[bool], vars_: list[str]):
    """Möglichst kurze DNF (Quine-McCluskey + gierige Überdeckung) – „so weit wie möglich vereinfacht“."""
    n = len(vars_)
    # Minterme als Bitmuster: Bit = 1 heißt Variable wahr (Zeile 0 = alles wahr)
    minterme = [tuple(int(v) for v in b.values()) for b, w in zip(belegungen(vars_), werte) if w]
    if not minterme:
        return ("const", False)
    if len(minterme) == 2 ** n:
        return ("const", True)
    gruppe = {m: {m} for m in minterme}  # Implikant (mit None = egal) -> abgedeckte Minterme
    primimplikanten = {}
    while gruppe:
        neu, benutzt = {}, set()
        liste = list(gruppe)
        for i, a in enumerate(liste):
            for b in liste[i + 1:]:
                diff = [k for k in range(n) if a[k] != b[k]]
                if len(diff) == 1 and a[diff[0]] is not None and b[diff[0]] is not None:
                    c = tuple(None if k == diff[0] else a[k] for k in range(n))
                    neu[c] = gruppe[a] | gruppe[b]
                    benutzt.update((a, b))
        for a in liste:
            if a not in benutzt:
                primimplikanten[a] = gruppe[a]
        gruppe = neu
    offen = set(minterme)
    wahl = []
    while offen:
        best = max(primimplikanten, key=lambda p: (len(primimplikanten[p] & offen), -sum(v is not None for v in p)))
        wahl.append(best)
        offen -= primimplikanten[best]
    teile = []
    for p in sorted(wahl, key=lambda p: [(-1 if v is None else -v) for v in p]):
        teile.append(_konj([("var", vars_[k]) if v == 1 else ("nicht", ("var", vars_[k])) for k, v in enumerate(p) if v is not None]))
    return _disj(teile)


def tafel_zeilen(formeln: list[tuple[str, object]], vars_: list[str]) -> list[list[str]]:
    """Wahrheitstafel als Tabelle (für die Anzeige): Kopf + Zeilen mit W/F."""
    kopf = list(vars_) + [name for name, _ in formeln]
    zeilen = [kopf]
    for b in belegungen(vars_):
        zeilen.append(["W" if b[v] else "F" for v in vars_] + ["W" if wert(f, b) else "F" for _, f in formeln])
    return zeilen


# ---------------------------------------------------------------------------
# Zufallsformeln
# ---------------------------------------------------------------------------

def zufallsformel(rng: random.Random, vars_: list[str], tiefe: int = 2, ops=("und", "oder", "folgt")):
    if tiefe <= 0 or rng.random() < 0.2:
        v = ("var", rng.choice(vars_))
        return ("nicht", v) if rng.random() < 0.25 else v
    op = rng.choice(ops)
    f = (op, zufallsformel(rng, vars_, tiefe - 1, ops), zufallsformel(rng, vars_, tiefe - 1, ops))
    return ("nicht", f) if rng.random() < 0.15 else f


def groesse(f) -> int:
    return 1 if f[0] in ("var", "const") else 1 + sum(groesse(g) for g in f[1:])


# ---------------------------------------------------------------------------
# Mengen: A ∪ B, A ∩ B, A \ B, A^c  ->  Aussage über x
# ---------------------------------------------------------------------------

_MENGEN_RE = re.compile(r"\s*(∪|∩|\\setminus|\\|∖|-|\^c|ᶜ|\(|\)|[A-Z])")


def mengen_parse(text: str):
    """Mengenausdruck lesen und in eine Formel über „x ∈ A“ (Variable A) übersetzen."""
    t = str(text or "").replace(" u ", " ∪ ").replace(" n ", " ∩ ").strip()
    toks, pos = [], 0
    while pos < len(t):
        if t[pos].isspace():
            pos += 1
            continue
        m = _MENGEN_RE.match(t, pos)
        if not m:
            raise LogikFehler(f"Unbekanntes Zeichen „{t[pos]}“")
        tok = m.group(1)
        toks.append({"\\setminus": "\\", "∖": "\\", "-": "\\", "ᶜ": "^c"}.get(tok, tok))
        pos = m.end()
    i = 0

    def peek():
        return toks[i] if i < len(toks) else None

    def ausdruck():
        nonlocal i
        f = faktor()
        while peek() in ("∪", "∩", "\\"):
            op = toks[i]
            i += 1
            g = faktor()
            f = {"∪": ("oder", f, g), "∩": ("und", f, g), "\\": ("und", f, ("nicht", g))}[op]
        return f

    def faktor():
        nonlocal i
        if peek() is None:
            raise LogikFehler("Ausdruck endet zu früh")
        tok = toks[i]
        i += 1
        if tok == "(":
            f = ausdruck()
            if peek() != ")":
                raise LogikFehler("Klammer fehlt")
            i += 1
        elif re.fullmatch(r"[A-Z]", tok):
            f = ("var", tok)
        else:
            raise LogikFehler(f"Unerwartet: „{tok}“")
        while peek() == "^c":
            i += 1
            f = ("nicht", f)
        return f

    f = ausdruck()
    if i != len(toks):
        raise LogikFehler(f"Unerwartet: „{toks[i]}“")
    return f


def mengen_tex(f, eltern=None) -> str:
    """Formel (aus mengen_parse oder zufallsmenge) wieder als Mengenausdruck in LaTeX."""
    op = f[0]
    if op == "var":
        return f[1]
    if op == "nicht":
        return mengen_tex(f[1], "nicht") + "^c"
    if op == "und" and f[2][0] == "nicht":
        op = "ohne"
        s = mengen_tex(f[1], op) + r" \setminus " + mengen_tex(f[2][1], "ohne_rechts")
    else:
        s = mengen_tex(f[1], op) + {"und": r" \cap ", "oder": r" \cup "}[op] + mengen_tex(f[2], op)
    if eltern is None or (eltern == op and op in ("und", "oder")):
        return s
    return rf"({s})"


def zufallsmenge(rng: random.Random, vars_: list[str], tiefe: int = 2):
    """Zufälliger Mengenausdruck aus ∪, ∩, \\ (ohne Komplement)."""
    if tiefe <= 0 or rng.random() < 0.15:
        return ("var", rng.choice(vars_))
    op = rng.choice(["oder", "und", "ohne"])
    a, b = zufallsmenge(rng, vars_, tiefe - 1), zufallsmenge(rng, vars_, tiefe - 1)
    return ("und", a, ("nicht", b)) if op == "ohne" else (op, a, b)


def gegenbeispiel_mengen(belegung: dict) -> str:
    """Konkrete Mengen, an denen eine falsche Mengengleichung scheitert: x = 1 liegt genau in den wahren Mengen."""
    return ", ".join(f"{m} = " + ("\\{1\\}" if drin else "\\emptyset") for m, drin in belegung.items())
