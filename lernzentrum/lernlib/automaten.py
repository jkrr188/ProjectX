"""Endliche Automaten und reguläre Ausdrücke.

Ein Automat ist JSON-freundlich:
    {"zustaende": ["q0", "q1"], "alphabet": ["a", "b"], "start": "q0", "akzeptierend": ["q1"],
     "uebergaenge": [{"von": "q0", "zeichen": "a", "nach": "q1"}, ...]}
ε-Übergänge haben das Zeichen "ε" (oder ""). Deterministisch ist er, wenn es pro (Zustand, Zeichen)
höchstens einen Übergang und keine ε-Übergänge gibt.

Wichtigste Funktionen: akzeptiert, potenzmenge (NFA→DFA), minimieren, aequivalent (mit Gegenbeispiel),
regex_zu_nfa, sprache_beispiele.
"""

from __future__ import annotations

from collections import deque
from itertools import product

EPS = "ε"


class Automat:
    def __init__(self, zustaende, alphabet, start, akzeptierend, uebergaenge):
        self.zustaende = list(dict.fromkeys(str(z) for z in zustaende))
        self.alphabet = sorted({str(a) for a in alphabet if str(a) not in ("", EPS)})
        self.start = str(start)
        self.akzeptierend = {str(z) for z in akzeptierend}
        self.delta: dict[tuple[str, str], set[str]] = {}
        for von, zeichen, nach in uebergaenge:
            zeichen = EPS if zeichen in ("", EPS, "eps", "epsilon") else str(zeichen)
            self.delta.setdefault((str(von), zeichen), set()).add(str(nach))
            for z in (str(von), str(nach)):
                if z not in self.zustaende:
                    self.zustaende.append(z)
        if self.start not in self.zustaende:
            self.zustaende.insert(0, self.start)

    # -- Ein- und Ausgabe --

    @classmethod
    def aus_json(cls, d: dict) -> "Automat":
        if not isinstance(d, dict) or not d.get("start"):
            raise ValueError("Der Automat braucht einen Startzustand.")
        ue = [(t["von"], t.get("zeichen", ""), t["nach"]) for t in d.get("uebergaenge", [])]
        alphabet = d.get("alphabet") or sorted({z for _, z, _ in ue if z not in ("", EPS)})
        return cls(d.get("zustaende", []), alphabet, d["start"], d.get("akzeptierend", []), ue)

    def als_json(self) -> dict:
        return {
            "zustaende": self.zustaende, "alphabet": self.alphabet, "start": self.start,
            "akzeptierend": [z for z in self.zustaende if z in self.akzeptierend],
            "uebergaenge": [{"von": v, "zeichen": z, "nach": n} for (v, z), ns in self.delta.items() for n in sorted(ns)],
        }

    # -- Eigenschaften --

    def ist_dfa(self, vollstaendig: bool = False) -> tuple[bool, str]:
        for (v, z), ns in self.delta.items():
            if z == EPS:
                return False, f"ε-Übergang bei {v}"
            if len(ns) > 1:
                return False, f"Von {v} gibt es mit '{z}' mehrere Übergänge"
        if vollstaendig:
            for q, a in product(self.zustaende, self.alphabet):
                if (q, a) not in self.delta:
                    return False, f"Von {q} fehlt ein Übergang mit '{a}'"
        return True, ""

    def huelle(self, menge) -> frozenset:
        """ε-Hülle einer Zustandsmenge."""
        stack, seen = list(menge), set(menge)
        while stack:
            q = stack.pop()
            for n in self.delta.get((q, EPS), ()):
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        return frozenset(seen)

    def schritt(self, menge, zeichen) -> frozenset:
        out = set()
        for q in menge:
            out |= self.delta.get((q, zeichen), set())
        return self.huelle(out)

    def akzeptiert(self, wort: str, spur: bool = False):
        """Liest das Wort; mit spur=True auch die Folge der Zustandsmengen."""
        aktuell = self.huelle({self.start})
        verlauf = [sorted(aktuell)]
        for c in wort:
            if c not in self.alphabet:
                aktuell = frozenset()
            else:
                aktuell = self.schritt(aktuell, c)
            verlauf.append(sorted(aktuell))
        ok = bool(aktuell & self.akzeptierend)
        return (ok, verlauf) if spur else ok


# ---------------------------------------------------------------------------
# NFA -> DFA, Vervollständigen, Minimieren
# ---------------------------------------------------------------------------

def mengen_name(menge) -> str:
    return "{" + ",".join(sorted(menge)) + "}" if menge else "∅"


def potenzmenge(a: Automat):
    """Potenzmengenkonstruktion. Rückgabe (DFA, Tabelle) – Tabelle zeilenweise für den Rechenweg."""
    start = a.huelle({a.start})
    queue, seen, tabelle, ue = deque([start]), {start}, [], []
    while queue:
        s = queue.popleft()
        zeile = {"menge": mengen_name(s), "akzeptierend": bool(s & a.akzeptierend), "nach": {}}
        for c in a.alphabet:
            t = a.schritt(s, c)
            zeile["nach"][c] = mengen_name(t)
            ue.append((mengen_name(s), c, mengen_name(t)))
            if t not in seen:
                seen.add(t)
                queue.append(t)
        tabelle.append(zeile)
    zust = [mengen_name(s) for s in seen]
    acc = [mengen_name(s) for s in seen if s & a.akzeptierend]
    return Automat(zust, a.alphabet, mengen_name(start), acc, ue), tabelle


def vervollstaendigen(a: Automat, falle: str = "∅") -> Automat:
    """Fehlende Übergänge in einen Fallenzustand umleiten (nur für DFAs sinnvoll)."""
    ue = [(v, z, n) for (v, z), ns in a.delta.items() for n in ns]
    fehlt = [(q, c) for q in a.zustaende for c in a.alphabet if (q, c) not in a.delta]
    if fehlt:
        ue += [(q, c, falle) for q, c in fehlt] + [(falle, c, falle) for c in a.alphabet]
    return Automat(a.zustaende + ([falle] if fehlt and falle not in a.zustaende else []), a.alphabet, a.start, a.akzeptierend, ue)


def als_dfa(a: Automat) -> Automat:
    ok, _ = a.ist_dfa()
    return vervollstaendigen(a if ok else potenzmenge(a)[0])


def erreichbar(a: Automat) -> list[str]:
    seen, queue = {a.start}, deque([a.start])
    while queue:
        q = queue.popleft()
        for c in a.alphabet + [EPS]:
            for n in a.delta.get((q, c), ()):
                if n not in seen:
                    seen.add(n)
                    queue.append(n)
    return [q for q in a.zustaende if q in seen]


def minimieren(a: Automat):
    """Minimaler DFA mit dem Tabellenfüll-Verfahren. Rückgabe (DFA, Schritte)."""
    d = als_dfa(a)
    zust = erreichbar(d)
    delta = {(q, c): next(iter(d.delta[(q, c)])) for q in zust for c in d.alphabet}
    paare = [(p, q) for i, p in enumerate(zust) for q in zust[i + 1:]]
    markiert = {}
    schritte = []
    runde0 = [(p, q) for p, q in paare if (p in d.akzeptierend) != (q in d.akzeptierend)]
    for pq in runde0:
        markiert[pq] = "akzeptierend/nicht akzeptierend"
    schritte.append({"text": f"Runde 0: {len(runde0)} Paare markiert (genau einer akzeptiert)", "paare": [list(p) for p in runde0]})
    runde = 1
    while True:
        neu = []
        for p, q in paare:
            if (p, q) in markiert or (q, p) in markiert:
                continue
            for c in d.alphabet:
                p2, q2 = delta[(p, c)], delta[(q, c)]
                if p2 != q2 and ((p2, q2) in markiert or (q2, p2) in markiert):
                    neu.append(((p, q), f"mit '{c}' nach ({p2}, {q2}), das schon markiert ist"))
                    break
        if not neu:
            break
        for pq, why in neu:
            markiert[pq] = why
        schritte.append({"text": f"Runde {runde}: {len(neu)} weitere Paare markiert", "paare": [list(pq) for pq, _ in neu]})
        runde += 1
    # Klassen bilden
    klasse = {q: q for q in zust}

    def find(q):
        while klasse[q] != q:
            q = klasse[q]
        return q

    for p, q in paare:
        if (p, q) not in markiert:
            klasse[find(q)] = find(p)
    gruppen: dict[str, list[str]] = {}
    for q in zust:
        gruppen.setdefault(find(q), []).append(q)
    name = {q: ("[" + ",".join(g) + "]" if len(g) > 1 else g[0]) for g in gruppen.values() for q in g}
    ue = {(name[q], c, name[delta[(q, c)]]) for q in zust for c in d.alphabet}
    acc = {name[q] for q in zust if q in d.akzeptierend}
    zs = list(dict.fromkeys(name[q] for q in zust))
    schritte.append({"text": f"Unmarkierte Paare verschmelzen → {len(zs)} Zustände", "paare": []})
    return Automat(zs, d.alphabet, name[d.start], acc, sorted(ue)), schritte


def umbenennen(a: Automat, praefix: str = "q") -> Automat:
    """Zustände in Lesereihenfolge (Breitensuche ab Start) zu q0, q1, … umbenennen – für lesbare Anzeigen."""
    reihenfolge, queue = [a.start], deque([a.start])
    while queue:                                       # Breitensuche: Reihenfolge, in der man die Zustände "liest"
        q = queue.popleft()
        for c in a.alphabet + [EPS]:
            for n in sorted(a.delta.get((q, c), ())):
                if n not in reihenfolge:
                    reihenfolge.append(n)
                    queue.append(n)
    reihenfolge += [z for z in a.zustaende if z not in reihenfolge]
    neu = {z: f"{praefix}{i}" for i, z in enumerate(reihenfolge)}
    ue = [(neu[v], z, neu[n]) for (v, z), ns in a.delta.items() for n in sorted(ns)]
    return Automat([neu[z] for z in reihenfolge], a.alphabet, neu[a.start], [neu[z] for z in a.akzeptierend], ue)


def aequivalent(a: Automat, b: Automat):
    """Gleiche Sprache? Rückgabe (True, None, None) oder (False, kürzestes Gegenbeispiel, wer es akzeptiert)."""
    alphabet = sorted(set(a.alphabet) | set(b.alphabet))
    sa, sb = a.huelle({a.start}), b.huelle({b.start})
    queue = deque([(sa, sb, "")])
    seen = {(sa, sb)}
    while queue:
        x, y, w = queue.popleft()
        ax, by = bool(x & a.akzeptierend), bool(y & b.akzeptierend)
        if ax != by:
            return False, w, ("erster" if ax else "zweiter")
        for c in alphabet:
            nx = a.schritt(x, c) if c in a.alphabet else frozenset()
            ny = b.schritt(y, c) if c in b.alphabet else frozenset()
            if (nx, ny) not in seen:
                seen.add((nx, ny))
                queue.append((nx, ny, w + c))
    return True, None, None


def sprache_beispiele(a: Automat, max_laenge: int = 6, anzahl: int = 8):
    """Ein paar akzeptierte und abgelehnte Wörter (kürzeste zuerst)."""
    ja, nein = [], []
    for laenge in range(max_laenge + 1):
        for t in product(a.alphabet, repeat=laenge):
            w = "".join(t)
            (ja if a.akzeptiert(w) else nein).append(w)
            if len(ja) >= anzahl and len(nein) >= anzahl:
                return ja[:anzahl], nein[:anzahl]
    return ja[:anzahl], nein[:anzahl]


# ---------------------------------------------------------------------------
# Reguläre Ausdrücke (Thompson-Konstruktion)
# ---------------------------------------------------------------------------
# Syntax: a b c … Zeichen, | oder + zwischen zwei Ausdrücken = oder, * Stern, ? optional,
# + direkt hinter einem Ausdruck (und nicht vor einem weiteren) = eins oder mehr, ( ), ε und ∅.

class RegexFehler(ValueError):
    pass


def _tokens(s: str):
    s = s.replace(" ", "").replace("eps", EPS).replace("∪", "|")
    out = []
    for i, ch in enumerate(s):
        if ch == "+":
            nxt = s[i + 1] if i + 1 < len(s) else ""
            # "+" zwischen zwei Ausdrücken = oder; sonst Kleene-Plus
            out.append("|" if nxt and (nxt.isalnum() or nxt in "(" + EPS + "∅") else "PLUS")
        else:
            out.append(ch)
    return out


def regex_zu_nfa(regex: str, alphabet=None) -> Automat:
    toks = _tokens(regex)
    pos = 0
    counter = [0]
    ue: list[tuple[str, str, str]] = []

    def neu():
        counter[0] += 1
        return f"s{counter[0]}"

    def peek():
        return toks[pos] if pos < len(toks) else None

    def eat():
        nonlocal pos
        pos += 1
        return toks[pos - 1]

    def atom():
        t = peek()
        if t is None:
            raise RegexFehler("Ausdruck endet unerwartet")
        if t == "(":
            eat()
            if peek() == ")":
                eat()
                s = neu()
                return s, s
            frag = alt()
            if peek() != ")":
                raise RegexFehler("Schließende Klammer fehlt")
            eat()
            return frag
        if t in ("|", ")", "*", "?", "PLUS"):
            raise RegexFehler(f"Unerwartetes Zeichen '{'+' if t == 'PLUS' else t}'")
        eat()
        s, e = neu(), neu()
        if t == "∅":
            return s, e
        ue.append((s, EPS if t == EPS else t, e))
        return s, e

    def wiederholung():
        s, e = atom()
        while peek() in ("*", "?", "PLUS"):
            op = eat()
            ns, ne = neu(), neu()
            ue.extend([(ns, EPS, s), (e, EPS, ne)])
            if op in ("*", "?"):
                ue.append((ns, EPS, ne))
            if op in ("*", "PLUS"):
                ue.append((e, EPS, s))
            s, e = ns, ne
        return s, e

    def verkettung():
        s, e = wiederholung()
        while peek() not in (None, "|", ")"):
            s2, e2 = wiederholung()
            ue.append((e, EPS, s2))
            e = e2
        return s, e

    def alt():
        s, e = verkettung()
        while peek() == "|":
            eat()
            s2, e2 = verkettung()
            ns, ne = neu(), neu()
            ue.extend([(ns, EPS, s), (ns, EPS, s2), (e, EPS, ne), (e2, EPS, ne)])
            s, e = ns, ne
        return s, e

    if not toks:
        s = neu()
        return Automat([s], alphabet or [], s, [s], [])
    start, ende = alt()
    if pos != len(toks):
        raise RegexFehler(f"Unerwartetes Zeichen '{toks[pos]}' an Stelle {pos + 1}")
    zust = [f"s{i}" for i in range(1, counter[0] + 1)]
    alph = set(alphabet or []) | {z for _, z, _ in ue if z != EPS}
    return Automat(zust, alph, start, [ende], ue)


# ---------------------------------------------------------------------------
# Hilfen zum Bauen von Referenz-Automaten
# ---------------------------------------------------------------------------

def dfa_aus_funktion(alphabet, zustaende, start, akzeptierend, f) -> Automat:
    """DFA aus einer Übergangsfunktion f(zustand, zeichen) -> zustand."""
    ue = [(q, c, f(q, c)) for q in zustaende for c in alphabet]
    return Automat(zustaende, alphabet, start, akzeptierend, ue)


def zeichne_tabelle(a: Automat) -> list[list[str]]:
    """Übergangstabelle als Liste von Zeilen (für die Anzeige)."""
    kopf = [""] + a.alphabet + ([EPS] if any(z == EPS for _, z in a.delta) else [])
    zeilen = [kopf]
    for q in a.zustaende:
        mark = ("→" if q == a.start else "") + ("*" if q in a.akzeptierend else "")
        zeilen.append([f"{mark}{q}"] + [",".join(sorted(a.delta.get((q, c), set()))) or "–" for c in kopf[1:]])
    return zeilen
