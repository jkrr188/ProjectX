"""Noch mehr PC-Übungen für Analysis Kapitel 0–2 – alles zum Anklicken oder Sortieren."""
from fractions import Fraction
from math import comb

from .aufgaben import generator
from .aufgaben_ana3 import _b, _wahl
from .aufgaben_ana5 import _bloecke

F, R, L, A, I, U, Z = ("Folgen und Grenzwerte", "Reihen", "Logik und Mengen", "Abbildungen", "Vollständige Induktion", "Ungleichungen und Terme", "Zahlbereiche")


def _m(s):
    return "\\emptyset" if not s else "\\{" + ",".join(map(str, sorted(s))) + "\\}"


@generator("ana.klick_mengen", "analysis", L, "Mengenoperationen (Klick)", stufe=1)
def _klick_mengen(rng):
    """Vereinigung, Schnitt, Differenz und symmetrische Differenz kleiner Mengen."""
    while True:
        Am, Bm = set(rng.sample(range(1, 9), rng.randint(3, 5))), set(rng.sample(range(1, 9), rng.randint(3, 5)))
        erg = {"A \\cup B": Am | Bm, "A \\cap B": Am & Bm, "A \\setminus B": Am - Bm, "B \\setminus A": Bm - Am, "A \\,\\triangle\\, B": Am ^ Bm}
        if len({frozenset(v) for v in erg.values()}) == 5:
            break
    op = rng.choice(list(erg))
    return _wahl(rng, f"$A = {_m(Am)}$, $B = {_m(Bm)}$. Was ist ${op}$?", f"${_m(erg[op])}$", [f"${_m(v)}$" for k, v in erg.items() if k != op][:3],
                 f"${op} = {_m(erg[op])}$", ["$\\setminus$: in der ersten, aber nicht in der zweiten Menge. $\\triangle$: in genau einer der beiden."])


_NEG = [
    ("\\forall x \\in M:\\ x > 0", "\\exists x \\in M:\\ x \\le 0", ["\\forall x \\in M:\\ x \\le 0", "\\exists x \\in M:\\ x < 0", "\\forall x \\notin M:\\ x > 0"]),
    ("\\exists x \\in \\mathbb{R}:\\ x^2 = 2", "\\forall x \\in \\mathbb{R}:\\ x^2 \\ne 2", ["\\exists x \\in \\mathbb{R}:\\ x^2 \\ne 2", "\\forall x \\notin \\mathbb{R}:\\ x^2 = 2", "\\exists x \\notin \\mathbb{R}:\\ x^2 \\ne 2"]),
    ("\\forall \\varepsilon > 0\\ \\exists N\\ \\forall n > N:\\ |a_n - a| < \\varepsilon", "\\exists \\varepsilon > 0\\ \\forall N\\ \\exists n > N:\\ |a_n - a| \\ge \\varepsilon",
     ["\\exists \\varepsilon > 0\\ \\exists N\\ \\forall n > N:\\ |a_n - a| \\ge \\varepsilon", "\\forall \\varepsilon > 0\\ \\exists N\\ \\forall n > N:\\ |a_n - a| \\ge \\varepsilon", "\\exists \\varepsilon \\le 0\\ \\forall N\\ \\exists n \\le N:\\ |a_n - a| \\ge \\varepsilon"]),
    ("\\exists C\\ \\forall n:\\ |a_n| \\le C", "\\forall C\\ \\exists n:\\ |a_n| > C", ["\\forall C\\ \\forall n:\\ |a_n| > C", "\\exists C\\ \\forall n:\\ |a_n| > C", "\\forall n\\ \\exists C:\\ |a_n| > C"]),
    ("A \\Rightarrow B", "A \\land \\neg B", ["\\neg A \\Rightarrow \\neg B", "\\neg A \\land B", "B \\Rightarrow A"]),
    ("A \\land B", "\\neg A \\lor \\neg B", ["\\neg A \\land \\neg B", "A \\lor B", "\\neg A \\lor B"]),
    ("\\forall x\\ \\forall y:\\ (x < y \\Rightarrow f(x) < f(y))", "\\exists x\\ \\exists y:\\ (x < y \\land f(x) \\ge f(y))",
     ["\\exists x\\ \\exists y:\\ (x \\ge y \\land f(x) \\ge f(y))", "\\forall x\\ \\forall y:\\ (x < y \\Rightarrow f(x) \\ge f(y))", "\\exists x\\ \\exists y:\\ (x < y \\Rightarrow f(x) \\ge f(y))"]),
    ("\\forall x \\in A:\\ x \\in B", "\\exists x \\in A:\\ x \\notin B", ["\\forall x \\in A:\\ x \\notin B", "\\exists x \\notin A:\\ x \\in B", "\\exists x \\in B:\\ x \\notin A"]),
]


@generator("ana.klick_verneinung", "analysis", L, "Aussage verneinen (Klick)", stufe=1)
def _klick_verneinung(rng):
    """Quantoren tauschen, Aussage umdrehen – die richtige Verneinung anklicken."""
    a, r, f = rng.choice(_NEG)
    return _wahl(rng, f"Welche Aussage ist die Verneinung von\n\n$${a}\\ ?$$", f"${r}$", [f"${x}$" for x in f], f"${r}$\n\nRegel: $\\forall \\leftrightarrow \\exists$ tauschen, die Bedingung hinter dem Quantor bleibt, die Aussage am Ende wird verneint. $\\neg(A \\Rightarrow B) \\equiv A \\land \\neg B$.",
                 ["Der Bereich hinter dem Quantor (z. B. $\\varepsilon > 0$, $n > N$) ändert sich nicht."])


@generator("ana.klick_binomial", "analysis", I, "Binomialkoeffizient (Klick)", stufe=1)
def _klick_binomial(rng):
    """Binomialkoeffizienten und Koeffizienten in (x+a)ⁿ."""
    n, k = rng.randint(4, 8), 0
    k = rng.randint(1, n - 1)
    if rng.random() < 0.5:
        w = comb(n, k)
        return _wahl(rng, f"Wie groß ist $\\binom{{{n}}}{{{k}}}$?", str(w), [str(x) for x in {comb(n, k - 1), comb(n - 1, k), n * k, comb(n + 1, k), w + n} if x != w][:3],
                     f"$\\binom{{{n}}}{{{k}}} = \\frac{{{n}!}}{{{k}!\\,{n - k}!}} = {w}$", ["Pascalsches Dreieck oder $\\frac{n(n-1)\\cdots(n-k+1)}{k!}$."])
    a = rng.choice([2, 3, -1, -2])
    w = comb(n, k) * a ** (n - k)
    falsch = [str(x) for x in {comb(n, k), comb(n, k) * a**k, a ** (n - k), -w, comb(n, k) * a} if x != w][:3]
    return _wahl(rng, f"Welchen Koeffizienten hat $x^{{{k}}}$ in $(x {'+' if a > 0 else '-'} {abs(a)})^{{{n}}}$?", str(w), falsch,
                 f"Binomischer Lehrsatz: $\\binom{{{n}}}{{{k}}} x^{{{k}}} \\cdot ({a})^{{{n - k}}}$, also ${comb(n, k)} \\cdot {a ** (n - k)} = {w}$.", ["$(x+a)^n = \\sum_k \\binom{n}{k} x^k a^{n-k}$"])


@generator("ana.klick_summe", "analysis", I, "Summen- und Produktzeichen lesen (Klick)", stufe=1)
def _klick_summe(rng):
    """Eine kurze Summe oder ein Produkt ausrechnen."""
    s, n = rng.randint(0, 2), rng.randint(3, 5)
    a, b = rng.randint(1, 3), rng.randint(-2, 3)
    if rng.random() < 0.6:
        w = sum(a * k + b for k in range(s, n + 1))
        term = f"({a if a > 1 else ''}k {'+' if b >= 0 else '-'} {abs(b)})"
        falsch = {sum(a * k + b for k in range(s + 1, n + 1)), sum(a * k + b for k in range(s, n)), sum(a * k for k in range(s, n + 1)) + b, w + a}
        return _wahl(rng, f"Wie groß ist $\\sum_{{k={s}}}^{{{n}}} {term}$?", str(w), [str(x) for x in falsch if x != w][:3],
                     "$" + " + ".join(f"({a * k + b})" if a * k + b < 0 else str(a * k + b) for k in range(s, n + 1)) + f" = {w}$", [f"Es sind ${n - s + 1}$ Summanden: $k = {s}, \\dots, {n}$."])
    s = max(s, 1)
    w = 1
    for k in range(s, n + 1):
        w *= k + 1
    falsch = {w // (s + 1), w * (n + 2), sum(k + 1 for k in range(s, n + 1)), w - 1}
    return _wahl(rng, f"Wie groß ist $\\prod_{{k={s}}}^{{{n}}} (k+1)$?", str(w), [str(x) for x in falsch if x != w][:3],
                 "$" + " \\cdot ".join(str(k + 1) for k in range(s, n + 1)) + f" = {w}$", ["Produktzeichen: Faktoren multiplizieren, nicht addieren."])


_SUP = [  # Menge, sup, inf, max?, min?
    ("[{a},{b})", "{b}", "{a}", 0, 1), ("({a},{b}]", "{b}", "{a}", 1, 0), ("({a},{b})", "{b}", "{a}", 0, 0), ("[{a},{b}]", "{b}", "{a}", 1, 1),
    ("\\left\\{{ {a} + \\tfrac1n : n \\in \\mathbb{{N}} \\right\\}}", "{a1}", "{a}", 1, 0), ("\\left\\{{ {b} - \\tfrac1n : n \\in \\mathbb{{N}} \\right\\}}", "{b}", "{b1}", 0, 1),
    ("\\left\\{{ \\tfrac{{(-1)^n}}{{n}} : n \\in \\mathbb{{N}} \\right\\}}", "\\tfrac12", "-1", 1, 1), ("\\{{ x \\in \\mathbb{{Q}} : x^2 < 2 \\}}", "\\sqrt2", "-\\sqrt2", 0, 0),
]


@generator("ana.klick_supinf", "analysis", Z, "Supremum, Infimum, Maximum, Minimum (Klick)", stufe=2)
def _klick_supinf(rng):
    """Zu einer Menge Supremum und Infimum bestimmen und entscheiden, ob sie angenommen werden."""
    a = rng.randint(-3, 2)
    b = a + rng.randint(2, 5)
    m, sup, inf, mx, mn = rng.choice(_SUP)
    f = dict(a=a, b=b, a1=a + 1, b1=b - 1)
    m, sup, inf = m.format(**f), sup.format(**f), inf.format(**f)

    def o(mx, mn):
        return f"$\\sup M = {sup}$ ({'ist' if mx else 'kein'} Maximum), $\\inf M = {inf}$ ({'ist' if mn else 'kein'} Minimum)"

    return _wahl(rng, f"$M = {m}$. Was stimmt?", o(mx, mn), [o(1 - mx, mn), o(mx, 1 - mn), o(1 - mx, 1 - mn)],
                 f"**{o(mx, mn)}** – Maximum/Minimum heißt: die Schranke gehört selbst zu $M$.", ["Gehört der Randpunkt zur Menge? Wird der Wert für ein $n$ wirklich angenommen?"])


@generator("ana.klick_quotient", "analysis", R, "Quotientenkriterium: Grenzwert (Klick)", stufe=2)
def _klick_quotient(rng):
    """Den Grenzwert von |aₙ₊₁/aₙ| erkennen und die Folgerung ziehen."""
    c, k = rng.choice([2, 3, 4, 5]), rng.randint(1, 3)
    art = rng.choice(["pot", "fak", "kehr", "nn", "p"])
    tex, q, folg = {
        "pot": (f"\\frac{{n^{k}}}{{{c}^n}}", f"\\frac{{1}}{{{c}}}", "konvergiert absolut"), "fak": (f"\\frac{{{c}^n}}{{n!}}", "0", "konvergiert absolut"),
        "kehr": (f"\\frac{{{c}^n}}{{n^{k}}}", f"{c}", "divergiert"), "nn": ("\\frac{n!}{n^n}", "\\frac{1}{e}", "konvergiert absolut"),
        "p": (f"\\frac{{1}}{{n^{k + 1}}}", "1", "keine Aussage möglich (die Reihe konvergiert trotzdem, als $p$-Reihe)"),
    }[art]
    richtig = f"$q = {q}$ – {folg}"
    falsch = [f"$q = {x}$ – {y}" for x, y in [(f"\\frac{{1}}{{{c}}}", "konvergiert absolut"), ("0", "konvergiert absolut"), (f"{c}", "divergiert"), ("1", "divergiert"), ("1", "konvergiert absolut"), ("\\infty", "divergiert")]]
    return _wahl(rng, f"Für $\\sum a_n$ mit $a_n = {tex}$: Welchen Grenzwert $q$ hat $\\left|\\frac{{a_{{n+1}}}}{{a_n}}\\right|$ – und was folgt?", richtig, [x for x in falsch if x != richtig][:3],
                 f"**{richtig}**. $q<1$: absolut konvergent, $q>1$: divergent, $q=1$: keine Aussage.", ["Schreibe $a_{n+1}/a_n$ hin und kürze: $\\frac{(n+1)!}{n!} = n+1$, $\\frac{c^{n+1}}{c^n} = c$.", "$\\left(\\frac{n}{n+1}\\right)^n \\to \\frac1e$"])


@generator("ana.klick_rekursiv", "analysis", F, "Rekursive Folge: Grenzwert (Klick)", stufe=2)
def _klick_rekursiv(rng):
    """Fixpunktgleichung lösen: Wogegen konvergiert die rekursive Folge?"""
    q, d = Fraction(1, rng.choice([2, 3, 4])) * rng.choice([1, 1, -1]), rng.randint(1, 6)
    g = d / (1 - q)
    falsch = [f"${_b(x)}$" for x in {Fraction(d), d / (1 + q), d * q, Fraction(0), d / (1 - q) + 1} if x != g][:3]
    return _wahl(rng, f"$a_1 = {rng.randint(0, 3)}$, $a_{{n+1}} = {_b(q)}\\,a_n + {d}$. Die Folge konvergiert. Gegen welchen Wert?", f"${_b(g)}$", falsch,
                 f"Im Grenzwert gilt $a = {_b(q)}\\,a + {d}$, also $a = \\frac{{{d}}}{{1 - ({_b(q)})}} = {_b(g)}$.", ["Ersetze $a_{n+1}$ und $a_n$ beide durch den Grenzwert $a$ und löse die Gleichung."])


@generator("ana.klick_efolge", "analysis", F, "Folgen mit e (Klick)", stufe=2)
def _klick_efolge(rng):
    """(1 + x/n)ⁿ und Verwandte erkennen."""
    x, k = rng.choice([2, 3, -1, -2, 5]), rng.choice([2, 3])
    tex, w = rng.choice([
        (f"\\left(1 {'+' if x > 0 else '-'} \\frac{{{abs(x)}}}{{n}}\\right)^n", f"e^{{{x}}}"), (f"\\left(1 + \\frac1n\\right)^{{{k}n}}", f"e^{{{k}}}"),
        ("\\left(\\frac{n}{n+1}\\right)^n", "e^{-1}"), (f"\\left(1 + \\frac1n\\right)^{{n+{k}}}", "e"), (f"\\left(1 + \\frac{{1}}{{{k}n}}\\right)^n", f"e^{{1/{k}}}"),
        ("\\left(1 + \\frac{1}{n^2}\\right)^n", "1"),
    ])
    falsch = [f"${y}$" for y in ["e", "1", f"e^{{{x}}}", f"e^{{{k}}}", "e^{-1}", "\\infty", f"e^{{1/{k}}}"] if y != w]
    rng.shuffle(falsch)
    return _wahl(rng, f"Wogegen strebt $a_n = {tex}$?", f"${w}$", falsch[:3], f"**${w}$** – Grundbaustein: $\\left(1+\\frac{{x}}{{n}}\\right)^n \\to e^x$; Exponenten mit Potenzgesetzen darauf zurückführen.",
                 ["Bringe den Ausdruck in die Form $\\left(1+\\frac{x}{m}\\right)^m$."])


@generator("ana.klick_wurzel", "analysis", F, "Wurzel-Differenzen (Klick)", stufe=2)
def _klick_wurzel(rng):
    """Grenzwerte vom Typ ∞ − ∞ mit der dritten binomischen Formel."""
    a = rng.choice([2, 4, 6, 3, 5])
    tex, w, grund = rng.choice([
        (f"\\sqrt{{n^2 + {a}n}} - n", _b(Fraction(a, 2)), f"Erweitern: $\\frac{{{a}n}}{{\\sqrt{{n^2+{a}n}}+n}} \\to \\frac{{{a}}}{{2}}$"),
        (f"\\sqrt{{n + {a}}} - \\sqrt{{n}}", "0", f"Erweitern: $\\frac{{{a}}}{{\\sqrt{{n+{a}}}+\\sqrt n}} \\to 0$"),
        (f"\\sqrt{{n^2 + {a}}} - n", "0", f"Erweitern: $\\frac{{{a}}}{{\\sqrt{{n^2+{a}}}+n}} \\to 0$"),
        (f"n\\left(\\sqrt{{n^2 + {a}}} - n\\right)", _b(Fraction(a, 2)), f"Erweitern: $\\frac{{{a}n}}{{\\sqrt{{n^2+{a}}}+n}} \\to \\frac{{{a}}}{{2}}$"),
    ])
    falsch = [f"${y}$" for y in ["0", _b(Fraction(a, 2)), str(a), "\\infty", "1"] if y != w]
    return _wahl(rng, f"Wogegen strebt $a_n = {tex}$?", f"${w}$", falsch[:3], f"**${w}$** – {grund}.", ["Mit der Summe der beiden Terme erweitern (3. binomische Formel)."])


@generator("ana.klick_bild", "analysis", A, "Bild und Urbild (Klick)", stufe=2)
def _klick_bild(rng):
    """Bild und Urbild von Intervallen unter f(x) = x² oder f(x) = |x|."""
    a, b = rng.randint(1, 3), rng.randint(2, 4)
    if rng.random() < 0.5:
        hi = max(a, b) ** 2
        return _wahl(rng, f"$f: \\mathbb{{R}} \\to \\mathbb{{R}},\\ f(x) = x^2$. Was ist das Bild $f([-{a}, {b}])$?", f"$[0, {hi}]$",
                     [f"$[{min(a, b) ** 2}, {hi}]$", f"$[{a * a}, {b * b}]$" if a != b else f"$[-{a * a}, {b * b}]$", f"$[-{a * a}, {b * b}]$" if a != b else f"$(0, {hi})$", f"$[0, {min(a, b) ** 2}]$"][:3],
                     f"Das Intervall enthält $0$, also ist der kleinste Wert $0$; der größte ist $\\max({a}^2, {b}^2) = {hi}$.", ["Skizziere die Parabel über dem Intervall."])
    c = a + rng.randint(1, 2)
    return _wahl(rng, f"$f: \\mathbb{{R}} \\to \\mathbb{{R}},\\ f(x) = x^2$. Was ist das Urbild $f^{{-1}}([{a * a}, {c * c}])$?", f"$[-{c}, -{a}] \\cup [{a}, {c}]$",
                 [f"$[{a}, {c}]$", f"$[-{c}, {c}]$", f"$[{a ** 4}, {c ** 4}]$"], f"$x^2 \\in [{a * a}, {c * c}] \\iff |x| \\in [{a}, {c}]$ – auch die negativen $x$ gehören dazu.", ["Urbild: alle $x$, deren Funktionswert im Intervall landet."])


_AEQ = [("\\neg(A \\land B)", "\\neg A \\lor \\neg B", ["\\neg A \\land \\neg B", "A \\lor B", "\\neg A \\lor B"]), ("\\neg(A \\lor B)", "\\neg A \\land \\neg B", ["\\neg A \\lor \\neg B", "A \\land B", "A \\land \\neg B"]),
        ("A \\Rightarrow B", "\\neg B \\Rightarrow \\neg A", ["B \\Rightarrow A", "\\neg A \\Rightarrow \\neg B", "A \\land \\neg B"]), ("A \\Rightarrow B", "\\neg A \\lor B", ["A \\lor \\neg B", "\\neg A \\land B", "A \\land B"]),
        ("A \\Leftrightarrow B", "(A \\Rightarrow B) \\land (B \\Rightarrow A)", ["(A \\Rightarrow B) \\lor (B \\Rightarrow A)", "(A \\land B) \\lor (A \\lor B)", "A \\Rightarrow B"]),
        ("A \\land (B \\lor C)", "(A \\land B) \\lor (A \\land C)", ["(A \\lor B) \\land (A \\lor C)", "(A \\land B) \\lor C", "A \\lor (B \\land C)"]),
        ("\\neg(A \\Rightarrow B)", "A \\land \\neg B", ["\\neg A \\Rightarrow \\neg B", "\\neg A \\land B", "\\neg A \\lor B"])]


@generator("ana.klick_aequivalent", "analysis", L, "Äquivalente Formel finden (Klick)", stufe=1)
def _klick_aequivalent(rng):
    """De Morgan, Kontraposition, Distributivgesetz – welche Formel bedeutet dasselbe?"""
    a, r, f = rng.choice(_AEQ)
    return _wahl(rng, f"Welche Formel ist äquivalent zu ${a}$?", f"${r}$", [f"${x}$" for x in f], f"${a} \\equiv {r}$", ["Im Zweifel: die Belegung $A$ wahr, $B$ falsch testen."])


_WACHSTUM = ["\\ln n", "\\sqrt{n}", "n", "n \\ln n", "n^2", "n^5", "2^n", "3^n", "n!", "n^n"]


@generator("ana.sortier_wachstum", "analysis", F, "Wachstum sortieren", stufe=1)
def _sortier_wachstum(rng):
    """Folgen nach Wachstumsgeschwindigkeit ordnen – per Klick oder Drag & Drop."""
    idx = sorted(rng.sample(range(len(_WACHSTUM)), 5))
    return _bloecke(rng, "Ordne von **langsam** nach **schnell** wachsend (für $n \\to \\infty$).", [f"${_WACHSTUM[i]}$" for i in idx],
                    tipps=["Logarithmus ≪ Potenz ≪ Exponentialfunktion ≪ Fakultät ≪ $n^n$."])


@generator("ana.sortier_zahlen", "analysis", Z, "Grenzwerte der Größe nach sortieren", stufe=2)
def _sortier_zahlen(rng):
    """Vier Folgen: Grenzwerte im Kopf bestimmen und aufsteigend ordnen."""
    k = rng.sample([2, 3, 4, 5, 6], 2)
    pool = [(f"\\frac{{{k[0]}n+1}}{{n+3}}", k[0]), (f"\\frac{{n}}{{{k[1]}n+1}}", Fraction(1, k[1])), ("\\frac{n+1}{n^2}", 0), ("\\sqrt[n]{n}", 1), ("\\left(1+\\frac1n\\right)^n", Fraction(27183, 10000)),
            (f"-\\frac{{{k[1]}n}}{{n+2}}", -k[1]), ("\\frac{(-1)^n}{n} - \\frac12", Fraction(-1, 2)), (f"\\frac{{{k[0]}n^2}}{{2n^2+1}}", Fraction(k[0], 2))]
    while True:
        wahl = rng.sample(pool, 4)
        if len({w for _, w in wahl}) == 4:
            break
    wahl.sort(key=lambda x: x[1])
    a = _bloecke(rng, "Ordne die Folgen nach ihrem **Grenzwert**, vom kleinsten zum größten.", [f"$a_n = {t}$" for t, _ in wahl], tipps=["Bestimme zu jeder Folge zuerst den Grenzwert im Kopf.", "$\\sqrt[n]{n} \\to 1$, $(1+\\frac1n)^n \\to e \\approx 2{,}72$."])
    a["loesung"] = "\n\n".join(f"{i + 1}. $a_n = {t}$ mit Grenzwert ${'e' if w == Fraction(27183, 10000) else _b(w)}$" for i, (t, w) in enumerate(wahl))
    return a
