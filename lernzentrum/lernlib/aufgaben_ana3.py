"""PC-Übungen für Analysis (Kapitel 0–2): alles per Mausklick oder Zifferntaste lösbar, ohne Blatt und ohne Formeleingabe."""
from fractions import Fraction
from itertools import product

from .aufgaben import generator

F = "Folgen und Grenzwerte"


def _b(q):
    """Bruch als TeX."""
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    return ("-" if q < 0 else "") + f"\\frac{{{abs(q.numerator)}}}{{{q.denominator}}}"


def _poly(k, var="n"):
    """Koeffizienten [a2, a1, a0] als TeX-Polynom."""
    teile = []
    for i, c in enumerate(k):
        grad = len(k) - 1 - i
        if c == 0:
            continue
        v = "" if grad == 0 else var if grad == 1 else f"{var}^{grad}"
        z = str(abs(c)) if (abs(c) != 1 or grad == 0) else ""
        teile.append(("-" if c < 0 else "+") + z + v)
    s = "".join(teile).lstrip("+")
    return s or "0"


def _wahl(rng, frage, richtig, falsch, loesung, tipps=None, mischen=True):
    opt = []
    for o in [richtig] + list(falsch):
        if o not in opt:
            opt.append(o)
    if mischen:
        rng.shuffle(opt)
    return {"frage": frage, "eingabe": {"typ": "auswahl", "optionen": opt}, "check": {"typ": "auswahl", "richtig": [opt.index(richtig)]},
            "loesung": loesung, "tipps": tipps or []}


@generator("ana.klick_grenzwert", "analysis", F, "Grenzwert auf einen Blick", stufe=1)
def _klick_grenzwert(rng):
    """Grenzwert einer rationalen Folge erkennen – nur anklicken."""
    gz, gn = rng.choice([(2, 2), (2, 2), (1, 2), (2, 1), (1, 1)])
    z = [rng.choice([-4, -3, -2, 2, 3, 4, 5, 6])] + [rng.randint(-5, 5) for _ in range(gz)]
    n = [rng.choice([2, 3, 4, 5, 7])] + [rng.randint(1, 6) for _ in range(gn)]
    if gz == gn:
        richtig, grund = f"${_b(Fraction(z[0], n[0]))}$", "Gleicher Grad: Quotient der Leitkoeffizienten."
    elif gz < gn:
        richtig, grund = "$0$", "Nennergrad größer: Nullfolge."
    else:
        richtig, grund = ("$+\\infty$" if z[0] > 0 else "$-\\infty$") + " (bestimmt divergent)", "Zählergrad größer: die Folge ist unbeschränkt."
    falsch = [f"${_b(Fraction(z[0], n[0]))}$", "$0$", "$+\\infty$ (bestimmt divergent)", f"${_b(Fraction(n[0], z[0]))}$", f"${_b(Fraction(z[-1], n[-1]))}$", "$1$"]
    falsch = [x for x in falsch if x != richtig][:4]
    return _wahl(rng, f"Wogegen strebt $a_n = \\dfrac{{{_poly(z)}}}{{{_poly(n)}}}$ für $n\\to\\infty$?", richtig, falsch[:3],
                 f"**{richtig}** – {grund} (Höchste Potenz von $n$ ausklammern.)", ["Vergleiche den Grad von Zähler und Nenner."])


_FOLGEN = [  # (TeX, monoton, beschränkt, konvergent, Erklärung)
    ("\\frac{1}{n}", 1, 1, 1, "fällt monoton gegen $0$"), ("(-1)^n", 0, 1, 0, "springt zwischen $\\pm1$"), ("n^2", 1, 0, 0, "wächst unbeschränkt"),
    ("\\frac{(-1)^n}{n}", 0, 1, 1, "Nullfolge mit wechselndem Vorzeichen"), ("1-\\frac{1}{n}", 1, 1, 1, "wächst monoton gegen $1$"),
    ("\\left(1+\\frac1n\\right)^n", 1, 1, 1, "wächst monoton gegen $e$"), ("2^{-n}", 1, 1, 1, "geometrische Nullfolge"), ("-n", 1, 0, 0, "fällt unbeschränkt"),
    ("\\sqrt[n]{n}\\ (n\\ge 3)", 1, 1, 1, "fällt ab $n=3$ monoton gegen $1$"), ("(-1)^n + \\frac1n", 0, 1, 0, "zwei Häufungswerte $\\pm1$"),
    ("\\frac{n}{n+1}", 1, 1, 1, "wächst monoton gegen $1$"), ("\\sqrt{n}", 1, 0, 0, "wächst unbeschränkt"), ("\\frac{n^2}{2^n}\\ (n\\ge 3)", 1, 1, 1, "fällt ab $n=3$ gegen $0$"),
    ("\\sin\\left(\\frac{n\\pi}{2}\\right)", 0, 1, 0, "durchläuft $1,0,-1,0,\\dots$"),
]


@generator("ana.klick_folge", "analysis", F, "Folge: monoton, beschränkt, konvergent?", stufe=1)
def _klick_folge(rng):
    """Eigenschaften einer Folge anklicken (mehrere möglich)."""
    t, m, b, k, e = rng.choice(_FOLGEN)
    opt = ["monoton", "beschränkt", "konvergent"]
    richtig = [i for i, x in enumerate((m, b, k)) if x]
    return {"frage": f"Welche Eigenschaften hat $a_n = {t}$? Klicke **alle** zutreffenden an.", "eingabe": {"typ": "auswahl", "optionen": opt, "mehrfach": True},
            "check": {"typ": "auswahl", "richtig": richtig}, "loesung": f"**{', '.join(opt[i] for i in richtig)}** – die Folge {e}.",
            "tipps": ["Schreib dir im Kopf die ersten vier Glieder hin.", "Konvergent ⇒ beschränkt. Monoton + beschränkt ⇒ konvergent."]}


_FORMELN = [
    ("A \\to B", "AB", lambda A, B: (not A) or B), ("\\neg A \\lor B", "AB", lambda A, B: (not A) or B), ("A \\leftrightarrow B", "AB", lambda A, B: A == B),
    ("\\neg(A \\land B)", "AB", lambda A, B: not (A and B)), ("A \\land \\neg B", "AB", lambda A, B: A and not B), ("\\neg A \\to B", "AB", lambda A, B: A or B),
    ("(A \\to B) \\land C", "ABC", lambda A, B, C: ((not A) or B) and C), ("A \\lor (B \\land C)", "ABC", lambda A, B, C: A or (B and C)),
    ("(A \\land B) \\to C", "ABC", lambda A, B, C: (not (A and B)) or C), ("A \\leftrightarrow (B \\lor C)", "ABC", lambda A, B, C: A == (B or C)),
    ("\\neg A \\land (B \\to C)", "ABC", lambda A, B, C: (not A) and ((not B) or C)), ("(A \\lor B) \\land \\neg C", "ABC", lambda A, B, C: (A or B) and not C),
]


@generator("ana.klick_tafel", "analysis", "Logik und Mengen", "Wahrheitstafel klicken", stufe=1)
def _klick_tafel(rng):
    """Alle Belegungen anklicken, für die die Formel wahr ist."""
    tex, vs, f = rng.choice(_FORMELN)
    zeilen = list(product([True, False], repeat=len(vs)))
    opt = [",\\ ".join(f"{v}={'W' if x else 'F'}" for v, x in zip(vs, z)) for z in zeilen]
    richtig = [i for i, z in enumerate(zeilen) if f(*z)]
    return {"frage": f"Für welche Belegungen ist ${tex}$ **wahr**? Klicke alle an.", "eingabe": {"typ": "auswahl", "optionen": [f"${o}$" for o in opt], "mehrfach": True},
            "check": {"typ": "auswahl", "richtig": richtig}, "loesung": "Wahr für: " + "; ".join(f"${opt[i]}$" for i in richtig),
            "tipps": ["$A \\to B$ ist nur falsch, wenn $A$ wahr und $B$ falsch ist.", "Gehe Zeile für Zeile durch und werte von innen nach außen aus."]}


@generator("ana.klick_abbildung", "analysis", "Abbildungen", "Injektiv, surjektiv, bijektiv?", stufe=1)
def _klick_abbildung(rng):
    """Eine Abbildung zwischen endlichen Mengen einordnen."""
    nx, ny = rng.choice([(3, 3), (3, 4), (4, 3), (4, 4), (3, 3)])
    X, Y = list(range(1, nx + 1)), list("abcd"[:ny])
    art = rng.choice(["inj", "sur", "bij", "weder"])
    if art in ("inj", "bij") and nx <= ny:
        bild = rng.sample(Y, nx)
    elif art == "sur" and nx >= ny:
        bild = Y + [rng.choice(Y) for _ in range(nx - ny)]
        rng.shuffle(bild)
    else:
        bild = [rng.choice(Y) for _ in X]
    inj, sur = len(set(bild)) == nx, set(bild) == set(Y)
    opt = ["bijektiv", "injektiv, aber nicht surjektiv", "surjektiv, aber nicht injektiv", "weder injektiv noch surjektiv"]
    r = 0 if inj and sur else 1 if inj else 2 if sur else 3
    doppelt = next((y for y in Y if bild.count(y) > 1), None)
    fehlt = next((y for y in Y if y not in bild), None)
    grund = ("Jedes Element von $Y$ wird genau einmal getroffen." if r == 0 else "") + (f" Nicht injektiv: ${doppelt}$ wird mehrfach getroffen." if doppelt else "") + (f" Nicht surjektiv: ${fehlt}$ wird nicht getroffen." if fehlt else "")
    frage = (f"$f: \\{{{','.join(map(str, X))}\\}} \\to \\{{{','.join(Y)}\\}}$ mit " + ",\\ ".join(f"$f({x})={y}$" for x, y in zip(X, bild)) + ". Die Abbildung ist …")
    return {"frage": frage, "eingabe": {"typ": "auswahl", "optionen": opt}, "check": {"typ": "auswahl", "richtig": [r]}, "loesung": f"**{opt[r]}**.{' ' + grund.strip()}",
            "tipps": ["Injektiv: kein Wert doppelt. Surjektiv: jeder Wert der Zielmenge kommt vor."]}


@generator("ana.klick_reihe", "analysis", "Reihen", "Reihe: absolut, bedingt, divergent?", stufe=2)
def _klick_reihe(rng):
    """Konvergenzverhalten einer Standardreihe erkennen – nur anklicken."""
    opt = ["konvergiert absolut", "konvergiert, aber nicht absolut", "divergiert"]
    art = rng.choice(["geo", "p", "alt", "nicht0", "fak", "ratio"])
    if art == "geo":
        q = Fraction(rng.choice([-5, -3, -2, 2, 3, 4, 5, 7]), rng.choice([2, 3, 4, 5]))
        tex, r = f"\\sum_{{n=0}}^\\infty \\left({_b(q)}\\right)^n", 0 if abs(q) < 1 else 2
        grund = f"Geometrische Reihe mit $|q| = {_b(abs(q))}$ – konvergent genau für $|q|<1$."
    elif art == "p":
        p = rng.choice([Fraction(1, 2), Fraction(1), Fraction(3, 2), Fraction(2), Fraction(3), Fraction(2, 3)])
        tex, r = f"\\sum_{{n=1}}^\\infty \\frac{{1}}{{n^{{{_b(p)}}}}}", 0 if p > 1 else 2
        grund = f"$\\sum n^{{-p}}$ konvergiert genau für $p>1$ (hier $p={_b(p)}$)."
    elif art == "alt":
        p = rng.choice([Fraction(1, 2), Fraction(1), Fraction(2), Fraction(3, 2), Fraction(1, 3)])
        tex, r = f"\\sum_{{n=1}}^\\infty \\frac{{(-1)^n}}{{n^{{{_b(p)}}}}}", 0 if p > 1 else 1
        grund = f"Leibniz ⇒ konvergent. Betragsreihe $\\sum n^{{-{_b(p)}}}$ " + ("konvergiert." if p > 1 else "divergiert, also nur bedingt konvergent.")
    elif art == "nicht0":
        a, b = rng.randint(1, 5), rng.randint(2, 6)
        vz = rng.choice(["", "(-1)^n"])
        tex, r = f"\\sum_{{n=1}}^\\infty {vz}\\frac{{{a}n+1}}{{{b}n+3}}", 2
        grund = f"Die Glieder gehen (im Betrag) gegen ${_b(Fraction(a, b))} \\ne 0$ – keine Nullfolge, also divergent."
    elif art == "fak":
        c = rng.randint(2, 9)
        tex, r = rng.choice([(f"\\sum_{{n=0}}^\\infty \\frac{{{c}^n}}{{n!}}", 0), (f"\\sum_{{n=1}}^\\infty \\frac{{n!}}{{{c}^n}}", 2)])
        grund = "Quotientenkriterium: Quotient → $0$." if r == 0 else "Quotient → $\\infty$, die Glieder sind keine Nullfolge."
    else:
        k, c = rng.randint(1, 3), rng.choice([2, 3, 5])
        tex, r = f"\\sum_{{n=1}}^\\infty \\frac{{n^{k}}}{{{c}^n}}", 0
        grund = f"Quotienten- oder Wurzelkriterium: Grenzwert $\\frac{{1}}{{{c}}} < 1$."
    return {"frage": f"Die Reihe ${tex}$ …", "eingabe": {"typ": "auswahl", "optionen": opt}, "check": {"typ": "auswahl", "richtig": [r]},
            "loesung": f"**{opt[r]}** – {grund}", "tipps": ["Zuerst: Bilden die Glieder überhaupt eine Nullfolge?", "Geometrisch? $\\sum n^{-p}$? Alternierend (Leibniz)? Fakultät/Potenz (Quotient)?"]}


@generator("ana.klick_ungleichung", "analysis", "Ungleichungen und Terme", "Lösungsmenge anklicken", stufe=1)
def _klick_ungleichung(rng):
    """Betrags- und quadratische Ungleichungen: die richtige Lösungsmenge wählen."""
    a, b = rng.randint(-5, 5), rng.randint(1, 6)
    lo, hi = a - b, a + b
    innen, innen_zu = f"$({lo},\\,{hi})$", f"$[{lo},\\,{hi}]$"
    aussen, aussen_zu = f"$(-\\infty,{lo}) \\cup ({hi},\\infty)$", f"$(-\\infty,{lo}] \\cup [{hi},\\infty)$"
    xa = f"x {'-' if a > 0 else '+'} {abs(a)}" if a else "x"
    typ = rng.choice(["<", "<=", ">", ">=", "q<", "q>"])
    if typ.startswith("q"):
        lhs = f"({'x' if lo == 0 else f'x {chr(45) if lo > 0 else chr(43)} {abs(lo)}'})({'x' if hi == 0 else f'x {chr(45) if hi > 0 else chr(43)} {abs(hi)}'})"
        lhs = lhs.replace("(x)(", "x(").replace(")(x)", ")\\,x")
        frage, richtig = (f"${lhs} < 0$", innen) if typ == "q<" else (f"${lhs} > 0$", aussen)
        grund = f"Nullstellen ${lo}$ und ${hi}$; die nach oben geöffnete Parabel ist dazwischen negativ, außerhalb positiv."
    else:
        frage = f"$|{xa}| {dict(zip(['<', '<=', '>', '>='], ['<', '\\\\le', '>', '\\\\ge']))[typ]} {b}$"
        richtig = {"<": innen, "<=": innen_zu, ">": aussen, ">=": aussen_zu}[typ]
        grund = f"$|x-a|<b$ heißt: Abstand von $a={a}$ kleiner als ${b}$, also $x \\in ({lo},{hi})$; bei $\\le$ mit Rand, bei $>$ das Äußere."
    return _wahl(rng, f"Welche Menge löst {frage} in $\\mathbb{{R}}$?", richtig, [innen, innen_zu, aussen, aussen_zu],
                 f"**{richtig}** – {grund}", ["Zeichne dir in Gedanken den Zahlenstrahl mit den beiden Randpunkten."])
