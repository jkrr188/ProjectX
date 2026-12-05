"""Weitere Übungsmethoden für Analysis (Kapitel 0–2): Fehler finden, Gegenbeispiele, Beweis-Puzzle, Wahr/Falsch mit Begründung."""
from .aufgaben import generator

F = "Folgen und Grenzwerte"
R = "Reihen"
I = "Vollständige Induktion"
L = "Logik und Mengen"
A = "Abbildungen"


def _wahl(rng, frage, richtig, falsch, loesung, tipps=None):
    """Auswahl-Aufgabe: eine richtige Option, der Rest falsch – Reihenfolge gewürfelt."""
    opt = [richtig] + list(falsch)
    rng.shuffle(opt)
    return {"frage": frage, "eingabe": {"typ": "auswahl", "optionen": opt}, "check": {"typ": "auswahl", "richtig": [opt.index(richtig)]},
            "loesung": loesung, "tipps": tipps or []}


# --- Fehler finden: ein „Beweis“ mit genau einem falschen Schritt -------------------------------------------------

_FEHLER = [
    ("**Behauptung:** Aus $a_n \\to 0$ folgt, dass $\\sum a_n$ konvergiert.",
     ["Sei $a_n \\to 0$.", "Dann werden die Summanden beliebig klein.", "Also ändern sich die Partialsummen $s_n$ irgendwann kaum noch, und damit ist $(s_n)$ eine Cauchy-Folge.", "Cauchy-Folgen in $\\mathbb{R}$ konvergieren."],
     2, "Kleine **einzelne** Summanden reichen nicht: Für Cauchy muss $|a_{n+1}+\\dots+a_m|$ klein werden. Gegenbeispiel: harmonische Reihe $\\sum \\frac1n$."),
    ("**Behauptung:** $\\sum \\frac{1}{n}$ konvergiert nach dem Quotientenkriterium.",
     ["Es ist $\\left|\\frac{a_{n+1}}{a_n}\\right| = \\frac{n}{n+1}$.", "Für alle $n$ gilt $\\frac{n}{n+1} < 1$.", "Also ist das Quotientenkriterium erfüllt und die Reihe konvergiert."],
     2, "Das Quotientenkriterium verlangt ein festes $q<1$ mit $\\left|\\frac{a_{n+1}}{a_n}\\right| \\le q$. Hier geht der Quotient gegen $1$ – keine Aussage."),
    ("**Behauptung:** Alle natürlichen Zahlen sind gleich (Induktion über die Größe $n$ einer Menge: je $n$ Zahlen sind gleich).",
     ["Induktionsanfang $n=1$: In einer einelementigen Menge sind alle Zahlen gleich.", "Induktionsschritt: Gegeben $n+1$ Zahlen. Die ersten $n$ sind nach IV gleich, die letzten $n$ ebenfalls.", "Beide Teilmengen überlappen sich, also sind alle $n+1$ Zahlen gleich."],
     2, "Für $n=1$ (Schritt von 1 auf 2) überlappen sich die beiden Teilmengen **nicht**. Der Induktionsschritt gilt nicht für alle $n \\ge 1$."),
    ("**Behauptung:** $\\lim_{n\\to\\infty} \\left(1+\\frac1n\\right)^n = 1$.",
     ["Es gilt $1+\\frac1n \\to 1$.", "Also gilt $\\left(1+\\frac1n\\right)^n \\to 1^n$.", "Und $1^n = 1$ für alle $n$."],
     1, "Der Exponent hängt selbst von $n$ ab – die Grenzwertsätze gelten nur für **feste** Anzahl von Faktoren. Richtig: Grenzwert $e$."),
    ("**Behauptung:** Jede beschränkte Folge konvergiert.",
     ["Sei $(a_n)$ beschränkt.", "Nach Bolzano-Weierstraß besitzt $(a_n)$ eine konvergente Teilfolge mit Grenzwert $a$.", "Also konvergiert auch $(a_n)$ gegen $a$."],
     2, "Eine konvergente Teilfolge liefert nur einen **Häufungswert**. Gegenbeispiel: $a_n=(-1)^n$."),
    ("**Behauptung:** $\\sum_{n\\ge1} \\frac{(-1)^n}{\\sqrt n}$ konvergiert absolut.",
     ["$\\frac{1}{\\sqrt n}$ ist eine monoton fallende Nullfolge.", "Nach Leibniz konvergiert die Reihe.", "Also konvergiert auch $\\sum \\frac{1}{\\sqrt n}$, die Reihe ist absolut konvergent."],
     2, "Leibniz liefert nur Konvergenz. $\\sum n^{-1/2}$ divergiert ($p=\\frac12 \\le 1$) – die Reihe ist nur **bedingt** konvergent."),
    ("**Behauptung:** Für alle $x \\in \\mathbb{R}$ mit $\\frac{1}{x} < 2$ gilt $x > \\frac12$.",
     ["Multipliziere $\\frac1x < 2$ mit $x$.", "Das ergibt $1 < 2x$.", "Division durch $2$: $x > \\frac12$."],
     0, "Beim Multiplizieren mit $x$ braucht man eine Fallunterscheidung: Für $x<0$ dreht sich das Zeichen um. Alle $x<0$ lösen die Ungleichung ebenfalls."),
    ("**Behauptung:** $\\lim (a_n - b_n) = 0$ für $a_n = n+1$, $b_n = n$.",
     ["$a_n \\to \\infty$ und $b_n \\to \\infty$.", "Nach den Grenzwertsätzen ist $\\lim(a_n-b_n) = \\lim a_n - \\lim b_n$.", "Also $\\infty - \\infty = 0$."],
     1, "Die Grenzwertsätze gelten nur für **konvergente** Folgen; $\\infty-\\infty$ ist unbestimmt. Tatsächlich ist $a_n-b_n = 1$."),
]


@generator("ana.fehler_finden", "analysis", F, "Fehler im Beweis finden", stufe=2)
def _fehler_finden(rng):
    """Ein scheinbarer Beweis – welcher Schritt ist falsch?"""
    beh, schritte, falsch, erkl = rng.choice(_FEHLER)
    frage = beh + "\n\n" + "\n\n".join(f"**({i + 1})** {s}" for i, s in enumerate(schritte)) + "\n\nWelcher Schritt ist **nicht** zulässig?"
    opt = [f"Schritt ({i + 1})" for i in range(len(schritte))]
    return {"frage": frage, "eingabe": {"typ": "auswahl", "optionen": opt}, "check": {"typ": "auswahl", "richtig": [falsch]},
            "loesung": f"**Schritt ({falsch + 1})** ist der Fehler. {erkl}", "tipps": ["Prüfe bei jedem Schritt: Welcher Satz wird benutzt – und sind seine Voraussetzungen erfüllt?"]}


# --- Gegenbeispiel wählen ---------------------------------------------------------------------------------------

_GEGEN = [
    (F, "Jede beschränkte Folge ist konvergent.", "$a_n = (-1)^n$", ["$a_n = \\frac1n$", "$a_n = n$", "$a_n = 1 - \\frac1n$"], "$(-1)^n$ ist beschränkt, hat aber die zwei Häufungswerte $\\pm1$."),
    (F, "Jede Folge mit genau einem Häufungswert konvergiert.", "$a_n = n$ für gerades $n$, $a_n = 0$ sonst", ["$a_n = (-1)^n$", "$a_n = \\frac{(-1)^n}{n}$", "$a_n = n$"], "Einziger Häufungswert ist $0$, aber die Folge ist unbeschränkt. ($a_n=n$ hat gar keinen Häufungswert.)"),
    (F, "Ist $(a_n \\cdot b_n)$ konvergent, so sind $(a_n)$ und $(b_n)$ konvergent.", "$a_n = b_n = (-1)^n$", ["$a_n = \\frac1n,\\ b_n = 2$", "$a_n = b_n = \\frac1n$", "$a_n = n,\\ b_n = n$"], "$a_nb_n = 1$ konvergiert, die Faktoren nicht."),
    (F, "Jede monotone Folge konvergiert.", "$a_n = n$", ["$a_n = 1-\\frac1n$", "$a_n = (-1)^n$", "$a_n = \\frac1n$"], "Monoton, aber unbeschränkt. Monoton **und** beschränkt ⇒ konvergent."),
    (F, "Aus $a_n > 0$ für alle $n$ und $a_n \\to a$ folgt $a > 0$.", "$a_n = \\frac1n$", ["$a_n = 1+\\frac1n$", "$a_n = -\\frac1n$", "$a_n = 2$"], "Strikte Ungleichungen werden im Grenzwert nur zu $\\ge$: hier $a = 0$."),
    (R, "Ist $(a_n)$ eine Nullfolge, so konvergiert $\\sum a_n$.", "$a_n = \\frac1n$", ["$a_n = \\frac{1}{n^2}$", "$a_n = \\frac{1}{2^n}$", "$a_n = 1$"], "Die harmonische Reihe divergiert, obwohl $\\frac1n \\to 0$."),
    (R, "Jede konvergente Reihe konvergiert absolut.", "$\\sum \\frac{(-1)^n}{n}$", ["$\\sum \\frac{(-1)^n}{n^2}$", "$\\sum \\frac1n$", "$\\sum (-1)^n$"], "Konvergent nach Leibniz, aber $\\sum\\frac1n$ divergiert."),
    (R, "Konvergieren $\\sum a_n$ und $\\sum b_n$, so konvergiert $\\sum a_n b_n$.", "$a_n = b_n = \\frac{(-1)^n}{\\sqrt n}$", ["$a_n = b_n = \\frac{1}{n^2}$", "$a_n = b_n = \\frac1n$", "$a_n = \\frac{1}{2^n},\\ b_n = \\frac{1}{3^n}$"], "Beide konvergieren nach Leibniz, aber $a_nb_n = \\frac1n$. (Bei $\\frac1n$ konvergieren die Ausgangsreihen gar nicht – kein Gegenbeispiel.)"),
    (R, "Gilt $\\left|\\frac{a_{n+1}}{a_n}\\right| < 1$ für alle $n$, so konvergiert $\\sum a_n$.", "$a_n = \\frac1n$", ["$a_n = \\frac{1}{2^n}$", "$a_n = n$", "$a_n = \\frac{1}{n!}$"], "Quotient $\\frac{n}{n+1}<1$, aber kein festes $q<1$ – die Reihe divergiert."),
    (A, "Ist $g \\circ f$ injektiv, so ist $g$ injektiv.", "$f:\\{1\\}\\to\\{1,2\\},\\ f(1)=1$ und $g:\\{1,2\\}\\to\\{1\\}$ konstant", ["$f = g = \\mathrm{id}_{\\mathbb{R}}$", "$f(x)=x^2,\\ g(x)=x$ auf $\\mathbb{R}$", "$f(x) = 2x,\\ g(x)=x+1$ auf $\\mathbb{R}$"], "$g\\circ f$ ist injektiv (nur ein Element), $g$ nicht. Es folgt nur: $f$ injektiv."),
    (L, "Für alle Mengen gilt $A \\setminus (B \\setminus C) = (A \\setminus B) \\setminus C$.", "$A = C = \\{1\\},\\ B = \\emptyset$", ["$A = B = C = \\{1\\}$", "$A=\\{1\\},\\ B = C = \\emptyset$", "$A = \\emptyset$"], "Links $\\{1\\}$, rechts $\\emptyset$."),
]


@generator("ana.gegenbeispiel", "analysis", F, "Gegenbeispiel finden", stufe=2)
def _gegenbeispiel(rng):
    """Eine falsche Aussage – welches Beispiel widerlegt sie?"""
    thema, aussage, richtig, falsch, erkl = rng.choice(_GEGEN)
    a = _wahl(rng, f"Die folgende Aussage ist **falsch**:\n\n> {aussage}\n\nWelches Beispiel widerlegt sie?", richtig, falsch, f"**{richtig}** – {erkl}",
              ["Ein Gegenbeispiel muss die Voraussetzung erfüllen und die Folgerung verletzen – prüfe beides."])
    a["thema"] = thema
    return a


# --- Beweis-Puzzle: Schritte in die richtige Reihenfolge bringen --------------------------------------------------

_PUZZLE = [
    (F, "Beweise: Der Grenzwert einer konvergenten Folge ist eindeutig.",
     ["Angenommen $a_n \\to a$ und $a_n \\to b$ mit $a \\ne b$. Setze $\\varepsilon = \\frac{|a-b|}{2} > 0$.", "Wähle $N$ so, dass für $n > N$ sowohl $|a_n - a| < \\varepsilon$ als auch $|a_n - b| < \\varepsilon$ gilt.",
      "Dann ist $|a-b| \\le |a-a_n| + |a_n-b| < 2\\varepsilon$.", "Also $|a-b| < |a-b|$ – Widerspruch."]),
    (F, "Beweise: Jede konvergente Folge ist beschränkt.",
     ["Sei $a_n \\to a$. Zu $\\varepsilon = 1$ gibt es $N$ mit $|a_n - a| < 1$ für $n > N$.", "Für $n > N$ folgt $|a_n| \\le |a_n - a| + |a| < 1 + |a|$.",
      "Setze $C = \\max\\{|a_1|,\\dots,|a_N|,\\,1+|a|\\}$.", "Dann gilt $|a_n| \\le C$ für alle $n$."]),
    (I, "Beweise per Induktion: $\\sum_{k=1}^n k = \\frac{n(n+1)}{2}$.",
     ["$n=1$: $1 = \\frac{1\\cdot 2}{2}$ ✓", "Die Formel gelte für ein $n$ (IV).", "$\\sum_{k=1}^{n+1} k = \\frac{n(n+1)}{2} + (n+1)$ nach IV.", "$= \\frac{(n+1)(n+2)}{2}$ – das ist die Formel für $n+1$."]),
    (R, "Beweise: Konvergiert $\\sum a_n$, so ist $(a_n)$ eine Nullfolge.",
     ["Sei $s_n = \\sum_{k=1}^n a_k$ mit $s_n \\to s$.", "Dann gilt auch $s_{n-1} \\to s$.", "Es ist $a_n = s_n - s_{n-1}$.", "Nach den Grenzwertsätzen folgt $a_n \\to s - s = 0$."]),
    (F, "Beweise: $a_n \\to a$ und $b_n \\to b$ ⇒ $a_n + b_n \\to a+b$.",
     ["Sei $\\varepsilon > 0$.", "Wähle $N_1, N_2$ mit $|a_n-a| < \\frac\\varepsilon2$ für $n>N_1$ und $|b_n-b| < \\frac\\varepsilon2$ für $n>N_2$.",
      "Setze $N = \\max\\{N_1, N_2\\}$.", "Für $n>N$: $|(a_n+b_n)-(a+b)| \\le |a_n-a|+|b_n-b| < \\varepsilon$."]),
    (R, "Beweise das Majorantenkriterium: $|a_n| \\le b_n$ und $\\sum b_n$ konvergent ⇒ $\\sum a_n$ konvergiert absolut.",
     ["Die Partialsummen $t_n = \\sum_{k=1}^n |a_k|$ sind monoton wachsend.", "Es gilt $t_n \\le \\sum_{k=1}^n b_k \\le \\sum_{k=1}^\\infty b_k$.", "Also ist $(t_n)$ monoton und beschränkt.", "Damit konvergiert $(t_n)$, d. h. $\\sum |a_n|$ konvergiert."]),
]


@generator("ana.beweis_puzzle", "analysis", F, "Beweis-Puzzle", stufe=2)
def _beweis_puzzle(rng):
    """Die Schritte eines Beweises sind durcheinander – finde die richtige Reihenfolge."""
    thema, ziel, schritte = rng.choice(_PUZZLE)
    n = len(schritte)
    perm = list(range(n))
    while perm == list(range(n)):
        rng.shuffle(perm)
    buchst = "ABCDEF"
    frage = ziel + "\n\nDie Schritte sind durcheinander:\n\n" + "\n\n".join(f"**{buchst[i]}** {schritte[p]}" for i, p in enumerate(perm)) + "\n\nWelche Reihenfolge ergibt den Beweis?"
    richtig = " → ".join(buchst[perm.index(i)] for i in range(n))
    falsch = set()
    while len(falsch) < 3:
        q = list(buchst[:n])
        rng.shuffle(q)
        if " → ".join(q) != richtig:
            falsch.add(" → ".join(q))
    a = _wahl(rng, frage, richtig, sorted(falsch), f"**{richtig}**\n\n" + "\n\n".join(f"{i + 1}. {s}" for i, s in enumerate(schritte)),
              ["Womit muss der Beweis anfangen (Annahme, „Sei ε > 0“, Induktionsanfang)?", "Welcher Schritt benutzt etwas, das erst ein anderer Schritt einführt?"])
    a["thema"] = thema
    return a


# --- Wahr oder falsch – mit der richtigen Begründung -------------------------------------------------------------

_WF = [
    (F, "Jede Cauchy-Folge in $\\mathbb{R}$ konvergiert.", "Wahr – Vollständigkeit von $\\mathbb{R}$", ["Wahr – weil jede beschränkte Folge konvergiert", "Falsch – Gegenbeispiel $(-1)^n$", "Falsch – nur monotone Cauchy-Folgen konvergieren"]),
    (F, "Jede konvergente Folge besitzt genau einen Häufungswert.", "Wahr – jede Teilfolge konvergiert gegen denselben Grenzwert", ["Falsch – sie kann zusätzlich weitere Häufungswerte haben", "Wahr – weil sie monoton ist", "Falsch – konvergente Folgen haben keinen Häufungswert"]),
    (F, "$\\sqrt[n]{n} \\to 1$.", "Wahr – Standardgrenzwert, ebenso $\\sqrt[n]{c}\\to 1$ für $c>0$", ["Falsch – der Grenzwert ist $\\infty$, weil $n \\to\\infty$", "Falsch – der Grenzwert ist $0$", "Wahr – weil $n^{1/n} = 1$ für alle $n$"]),
    (F, "Ist $(a_n)$ beschränkt und $b_n \\to 0$, so gilt $a_n b_n \\to 0$.", "Wahr – $|a_nb_n| \\le C\\,|b_n| \\to 0$", ["Falsch – $(a_n)$ müsste konvergieren", "Wahr – nach dem Grenzwertsatz für Produkte", "Falsch – Gegenbeispiel $a_n = (-1)^n,\\ b_n=\\frac1n$"]),
    (F, "$\\frac{n!}{n^n} \\to 0$.", "Wahr – $0 < \\frac{n!}{n^n} \\le \\frac1n$ (Einschließung)", ["Falsch – $n!$ wächst schneller als $n^n$", "Falsch – der Grenzwert ist $\\frac1e$", "Wahr – weil Zähler und Nenner gegen $\\infty$ gehen"]),
    (R, "$\\sum_{n\\ge1} \\frac{1}{n^p}$ konvergiert genau für $p > 1$.", "Wahr – Verdichtungskriterium führt auf eine geometrische Reihe", ["Falsch – sie konvergiert für alle $p>0$, da $n^{-p}\\to0$", "Wahr – nach dem Quotientenkriterium", "Falsch – sie konvergiert genau für $p \\ge 1$"]),
    (R, "$\\sum_{n\\ge0} q^n$ konvergiert genau für $|q|<1$, dann mit Wert $\\frac{1}{1-q}$.", "Wahr – $s_n = \\frac{1-q^{n+1}}{1-q}$ und $q^{n+1}\\to0$", ["Falsch – der Wert ist $\\frac{q}{1-q}$", "Falsch – auch für $q=-1$ konvergiert sie nach Leibniz", "Wahr – nach dem Majorantenkriterium mit $\\frac{1}{n^2}$"]),
    (R, "Liefert das Quotientenkriterium den Grenzwert $1$, so divergiert die Reihe.", "Falsch – keine Aussage: $\\sum\\frac1n$ divergiert, $\\sum\\frac1{n^2}$ konvergiert", ["Wahr – nur für $q<1$ konvergiert die Reihe", "Falsch – dann konvergiert sie immer bedingt", "Wahr – weil dann $(a_n)$ keine Nullfolge ist"]),
    (R, "Eine absolut konvergente Reihe darf man beliebig umordnen, ohne den Wert zu ändern.", "Wahr – Umordnungssatz; bei bedingter Konvergenz gilt das nicht", ["Falsch – Umordnen ändert immer den Wert", "Wahr – das gilt für jede konvergente Reihe", "Falsch – nur endlich viele Glieder dürfen vertauscht werden"]),
    (I, "$2^n > n^2$ gilt für alle $n \\ge 5$.", "Wahr – Induktion mit Anfang $n=5$; der Schritt braucht $n^2 > 2n+1$", ["Wahr – es gilt sogar für alle $n \\ge 1$", "Falsch – Gegenbeispiel $n=5$", "Wahr – Induktion mit Anfang $n=1$"]),
    (L, "$\\neg(\\forall x\\, \\exists y:\\ P(x,y))$ ist äquivalent zu $\\exists x\\, \\forall y:\\ \\neg P(x,y)$.", "Wahr – Quantoren tauschen, Aussage verneinen", ["Falsch – richtig wäre $\\forall x\\,\\exists y: \\neg P(x,y)$", "Falsch – richtig wäre $\\exists y\\,\\forall x: \\neg P(x,y)$", "Wahr – weil man Quantoren immer vertauschen darf"]),
    (A, "Für $f: X \\to Y$ und $A \\subseteq X$ gilt stets $f^{-1}(f(A)) = A$.", "Falsch – nur $\\supseteq$; Gleichheit, wenn $f$ injektiv ist", ["Wahr – Urbild und Bild heben sich auf", "Falsch – nur $\\subseteq$; Gleichheit, wenn $f$ surjektiv ist", "Wahr – falls $f$ surjektiv ist"]),
    (F, "$\\left(1 - \\frac1n\\right)^n \\to \\frac1e$.", "Wahr – $\\left(1+\\frac{x}{n}\\right)^n \\to e^x$ mit $x=-1$", ["Falsch – der Grenzwert ist $1$", "Falsch – der Grenzwert ist $0$", "Falsch – der Grenzwert ist $-e$"]),
    (F, "Das Supremum einer nichtleeren, nach oben beschränkten Menge $M \\subseteq \\mathbb{R}$ liegt immer in $M$.", "Falsch – z. B. $M=(0,1)$: $\\sup M = 1 \\notin M$", ["Wahr – Vollständigkeitsaxiom", "Wahr – das Supremum ist das größte Element", "Falsch – ein Supremum muss gar nicht existieren"]),
]


@generator("ana.wahr_falsch", "analysis", F, "Wahr oder falsch – mit Begründung", stufe=1)
def _wahr_falsch(rng):
    """Aussage beurteilen UND die richtige Begründung wählen – wie in der Klausur."""
    thema, aussage, richtig, falsch = rng.choice(_WF)
    a = _wahl(rng, f"> {aussage}\n\nWahr oder falsch – und warum?", richtig, falsch, f"**{richtig}**", ["Suche zuerst nach einem einfachen Gegenbeispiel: $(-1)^n$, $\\frac1n$, $n$."])
    a["thema"] = thema
    return a
