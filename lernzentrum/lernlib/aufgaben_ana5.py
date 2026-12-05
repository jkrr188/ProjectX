"""ε-N von Null und Beweise aus Bausteinen (Analysis Kapitel 2) – alles am PC mit Maus/Tastatur."""
from fractions import Fraction

from .aufgaben import _gefuehrt, generator
from .aufgaben_ana2 import _PUZZLE
from .aufgaben_ana3 import _b, _poly, _wahl
from .aufgaben_ana4 import _IND

F = "Folgen und Grenzwerte"
IDEE = ("**Die Idee:** Jemand gibt dir eine Toleranz $\\varepsilon > 0$ vor – so klein er will. Du antwortest mit einer Stelle $N(\\varepsilon)$, "
        "ab der **alle** Folgenglieder näher als $\\varepsilon$ am Grenzwert liegen: $|a_n - a| < \\varepsilon$ für alle $n > N(\\varepsilon)$.")


def _bloecke(rng, frage, schritte, falsche=(), **rest):
    """Baustein-Aufgabe: schritte in richtiger Reihenfolge, falsche = Bausteine, die nicht in den Beweis gehören."""
    alle = [(t, i) for i, t in enumerate(schritte)] + [(t, None) for t in falsche]
    rng.shuffle(alle)
    while [i for _, i in alle if i is not None] == list(range(len(schritte))) and len(schritte) > 1:
        rng.shuffle(alle)
    bloecke = [{"id": f"b{k}", "text": t} for k, (t, _) in enumerate(alle)]
    richtig = [f"b{k}" for i in range(len(schritte)) for k, (_, j) in enumerate(alle) if j == i]
    return {"frage": frage, "eingabe": {"typ": "bloecke", "bloecke": bloecke}, "check": {"typ": "bloecke", "richtig": richtig, "beispiel": richtig},
            "loesung": "\n\n".join(f"{i + 1}. {s}" for i, s in enumerate(schritte)), **rest}


def _folge(rng):
    while True:
        a, b, c, d = rng.randint(1, 5), rng.randint(-4, 6), rng.randint(2, 5), rng.randint(1, 6)
        D = abs(b * c - a * d)
        if D and b:
            return a, b, c, d, D, _b(Fraction(a, c)), f"\\dfrac{{{_poly([a, b])}}}{{{c}n+{d}}}", f"{c}({c}n+{d})"


@generator("ana.eps_zahlen", "analysis", F, "ε-N Stufe 1: mit Zahlen", stufe=1)
def _eps_zahlen(rng):
    """Zu einem konkreten ε das passende N finden – so versteht man die Definition."""
    art = rng.choice(["c/n", "c/n", "1/n2", "1/wurzel"])
    if art == "c/n":
        c, k = rng.choice([1, 2, 3, 5]), rng.choice([10, 20, 100, 50])
        tex, N, rechnung = (f"\\frac{{{c}}}{{n}}", c * k, f"\\frac{{{c}}}{{n}} < \\frac{{1}}{{{k}}} \\iff n > {c * k}")
    elif art == "1/n2":
        w = rng.choice([5, 10, 20])
        k, tex, N, rechnung = w * w, "\\frac{1}{n^2}", w, f"\\frac{{1}}{{n^2}} < \\frac{{1}}{{{w * w}}} \\iff n^2 > {w * w} \\iff n > {w}"
    else:
        w = rng.choice([3, 5, 10])
        k, tex, N, rechnung = w, "\\frac{1}{\\sqrt{n}}", w * w, f"\\frac{{1}}{{\\sqrt n}} < \\frac{{1}}{{{w}}} \\iff \\sqrt n > {w} \\iff n > {w * w}"
    falsch = [str(x) for x in {max(1, N // 2), N * 2 if N * 2 != k else N * 3, k if k != N else N + 5, max(1, N // 10)} if x != N][:3]
    vis_f = {"c/n": lambda: f"{c}/n", "1/n2": lambda: "1/n^2", "1/wurzel": lambda: "1/sqrt(n)"}[art]()
    return {"visual": {"werkzeug": "epsband", "f": vis_f, "a": "0", "C": "" if art == "1/wurzel" else (str(c) if art == "c/n" else "1"), "eps": f"1/{k}"}} | _wahl(rng, f"{IDEE}\n\nKonkret: $a_n = {tex}$ hat den Grenzwert $0$. Die Toleranz sei $\\varepsilon = \\frac{{1}}{{{k}}}$.\n\n"
                 f"Welches ist das **kleinste** $N$, sodass $|a_n - 0| < \\varepsilon$ für **alle** $n > N$ gilt?", str(N), falsch,
                 f"Ungleichung nach $n$ auflösen: ${rechnung}$. Also $N = {N}$.\n\nGenauso geht der allgemeine Beweis – nur mit dem Buchstaben $\\varepsilon$ statt der Zahl.",
                 ["Schreibe $|a_n - 0| < \\varepsilon$ hin und löse nach $n$ auf.", "Kehrwert bilden dreht das Ungleichheitszeichen um."])


@generator("ana.eps_kurs", "analysis", F, "ε-N Stufe 2: geführter Beweis (Klick)", stufe=2)
def _eps_kurs(rng):
    """Ein kompletter ε-N-Beweis in fünf Klick-Schritten – jeder Schritt wird erklärt."""
    a, b, c, d, D, L, an, nen = _folge(rng)
    cc = c * c
    N = f"\\dfrac{{{D}}}{{{cc}\\,\\varepsilon}}"

    def teil(frage, richtig, falsch, erkl):
        t = _wahl(rng, frage, richtig, falsch, richtig)
        t["erklaerung"] = erkl
        return t

    teile = [
        teil("**Schritt 1 – Kandidat.** Gegen welchen Wert $a$ strebt die Folge?", f"$a = {L}$",
             [f"$a = {_b(Fraction(b, d))}$", "$a = 0$", f"$a = {_b(Fraction(a, d))}$"], "Gleicher Grad oben und unten: Quotient der Leitkoeffizienten."),
        teil(f"**Schritt 2 – Abstand ausrechnen.** Was ist $|a_n - {L}|$ (Hauptnenner bilden)?", f"$\\dfrac{{{D}}}{{{nen}}}$",
             [f"$\\dfrac{{{D}}}{{{c}n+{d}}}$", f"$\\dfrac{{{abs(b * c + a * d)}}}{{{nen}}}$", f"$\\dfrac{{{abs(b) + d}}}{{{c}n+{d}}}$"],
             f"$\\dfrac{{{_poly([a, b])}}}{{{c}n+{d}}} - {L} = \\dfrac{{{c}({_poly([a, b])}) - {a}({c}n+{d})}}{{{nen}}}$ – die $n$-Terme heben sich weg."),
        teil("**Schritt 3 – Vereinfachen durch Abschätzen.** Wir wollen etwas der Form $\\frac{C}{n}$. Welche Abschätzung ist richtig?",
             f"$\\dfrac{{{D}}}{{{nen}}} < \\dfrac{{{D}}}{{{cc}\\,n}}$, weil ${c}n+{d} > {c}n$",
             [f"$\\dfrac{{{D}}}{{{nen}}} > \\dfrac{{{D}}}{{{cc}\\,n}}$, weil ${c}n+{d} > {c}n$", f"$\\dfrac{{{D}}}{{{nen}}} < \\dfrac{{{D}}}{{{cc}\\,n^2}}$", f"$\\dfrac{{{D}}}{{{nen}}} = \\dfrac{{{D}}}{{{c * d}}}$, weil $n$ wegfällt"],
             "Nenner **kleiner** machen ⇒ Bruch wird **größer**. Wir dürfen nach oben abschätzen, weil am Ende „$< \\varepsilon$“ herauskommen soll."),
        teil(f"**Schritt 4 – Nach $n$ auflösen.** Für welche $n$ gilt $\\dfrac{{{D}}}{{{cc}\\,n}} < \\varepsilon$?", f"$n > {N}$",
             [f"$n > \\dfrac{{{cc}\\,\\varepsilon}}{{{D}}}$", f"$n < {N}$", f"$n > \\dfrac{{{D}\\,\\varepsilon}}{{{cc}}}$"],
             "Mit $n$ multiplizieren, durch $\\varepsilon$ teilen. Kleines $\\varepsilon$ ⇒ großes $N$ – das passt zur Idee."),
        teil("**Schritt 5 – Aufschreiben.** Welcher Satz ist der fertige Beweis?",
             f"Sei $\\varepsilon > 0$ beliebig. Wähle $N(\\varepsilon) = {N}$. Dann gilt für **alle** $n > N(\\varepsilon)$: $|a_n - {L}| < \\dfrac{{{D}}}{{{cc}\\,n}} < \\varepsilon$.",
             [f"Sei $N$ beliebig. Wähle $\\varepsilon = \\dfrac{{{D}}}{{{cc}\\,N}}$. Dann gilt für alle $n > N$: $|a_n - {L}| < \\varepsilon$.",
              f"Es gibt ein $\\varepsilon > 0$ und ein $N$, sodass für alle $n > N$ gilt: $|a_n - {L}| < \\varepsilon$.",
              f"Sei $\\varepsilon > 0$ beliebig. Dann gibt es **ein** $n > {N}$ mit $|a_n - {L}| < \\varepsilon$."],
             "Reihenfolge der Quantoren: **erst** beliebiges $\\varepsilon$, **dann** $N$ (darf von $\\varepsilon$ abhängen), **dann** alle $n > N$."),
    ]
    return _gefuehrt(f"{IDEE}\n\nZeige mit der Definition: $a_n = {an}$ konvergiert.", teile,
                     visual={"werkzeug": "epsband", "f": f"({a}n+{b})/({c}n+{d})", "a": f"{a}/{c}", "C": f"{D}/{cc}"},
                     loesung=f"Sei $\\varepsilon>0$. Für $n > N(\\varepsilon) = {N}$ gilt $|a_n - {L}| = \\dfrac{{{D}}}{{{nen}}} < \\dfrac{{{D}}}{{{cc}\\,n}} < \\varepsilon$.")


@generator("ana.eps_bloecke", "analysis", F, "ε-N Stufe 3: Beweis aus Bausteinen", stufe=2)
def _eps_bloecke(rng):
    """Den ε-N-Beweis aus Bausteinen zusammensetzen – zwei Bausteine sind falsch."""
    a, b, c, d, D, L, an, nen = _folge(rng)
    cc = c * c
    N = f"\\dfrac{{{D}}}{{{cc}\\,\\varepsilon}}"
    schritte = [
        "Sei $\\varepsilon > 0$ beliebig. Gesucht ist ein passendes $N(\\varepsilon)$.",
        f"Dazu rechnen wir zuerst den Abstand aus: $|a_n - {L}| = \\dfrac{{{D}}}{{{nen}}}$.",
        f"Diesen schätzen wir ab: $\\dfrac{{{D}}}{{{nen}}} < \\dfrac{{{D}}}{{{cc}\\,n}}$, denn ${c}n+{d} > {c}n$.",
        f"Die Schranke ist kleiner als $\\varepsilon$, sobald $n > {N}$. Also wählen wir $N(\\varepsilon) = {N}$.",
        f"Damit gilt für alle $n > N(\\varepsilon)$: $|a_n - {L}| < \\varepsilon$. $\\blacksquare$",
    ]
    falsche = [f"Sei $N \\in \\mathbb{{N}}$ beliebig. Gesucht ist ein passendes $\\varepsilon$.", f"Also wählen wir $\\varepsilon = \\dfrac{{{D}}}{{{cc}\\,N}}$."]
    return _bloecke(rng, f"Setze den Beweis zusammen, dass $a_n = {an}$ gegen ${L}$ konvergiert. **Zwei Bausteine gehören nicht dazu.**", schritte, falsche,
                    visual={"werkzeug": "epsband", "f": f"({a}n+{b})/({c}n+{d})", "a": f"{a}/{c}", "C": f"{D}/{cc}"},
                    tipps=["Jeder ε-N-Beweis beginnt mit „Sei $\\varepsilon > 0$ beliebig“.", "$\\varepsilon$ wird vorgegeben, $N$ wird gewählt – nie umgekehrt.", "Reihenfolge: Abstand ausrechnen → abschätzen → $N$ wählen → Schlusssatz."])


@generator("ana.beweis_bloecke", "analysis", F, "Standardbeweise aus Bausteinen", stufe=2)
def _beweis_bloecke(rng):
    """Die wichtigsten Beweise aus Kapitel 2 per Drag & Drop in die richtige Reihenfolge bringen."""
    thema, ziel, schritte = rng.choice(_PUZZLE)
    return _bloecke(rng, ziel + "\n\nBringe die Bausteine in die richtige Reihenfolge.", schritte,
                    tipps=["Womit muss der Beweis anfangen (Annahme, „Sei ε > 0“, Induktionsanfang)?", "Welcher Baustein benutzt etwas, das ein anderer erst einführt?"])


@generator("ana.induktion_bloecke", "analysis", "Vollständige Induktion", "Induktionsbeweis aus Bausteinen", stufe=2)
def _induktion_bloecke(rng):
    """Einen Induktionsbeweis zusammensetzen – ein Baustein ist falsch."""
    a, Fn, a1, F1, an = rng.choice(_IND)
    s = f"\\sum_{{k=1}}^{{n}} {a}"
    schritte = [
        "**Induktionsanfang** $n=1$: Linke und rechte Seite stimmen überein (einsetzen). ✓",
        f"**Induktionsvoraussetzung:** Für ein festes $n \\ge 1$ gelte ${s} = {Fn}$.",
        f"**Induktionsschritt:** $\\sum_{{k=1}}^{{n+1}} {a} = {s} + {a1}$ (letzten Summanden abspalten)",
        f"$= {Fn} + {a1}$ (nach Induktionsvoraussetzung)",
        f"$= {F1}$ – das ist die Behauptung für $n+1$. $\\blacksquare$",
    ]
    return _bloecke(rng, f"Setze den Induktionsbeweis für ${s} = {Fn}$ zusammen. **Ein Baustein gehört nicht dazu.**", schritte,
                    [f"$= {Fn} + {an}$ (nach Induktionsvoraussetzung)"],
                    tipps=["Reihenfolge: Anfang → Voraussetzung → Schritt.", "Abgespalten wird der Summand mit $k = n+1$, nicht der mit $k=n$."])
