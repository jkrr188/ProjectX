"""Lokale KI (Ollama) mit Werkzeugen aus der lernlib.

Lokale Modelle verrechnen sich gern – deshalb bekommen sie Werkzeuge, die exakt arbeiten:
    material_suchen     Stellen im Skript/in den Sheets finden (mit Seitenzahl)
    aufgabe_erzeugen    garantiert korrekte Aufgabe aus einem Generator holen
    rechnen             exakt rechnen mit sympy (ableiten, integrieren, Grenzwert, Matrizen …)
    c_ausfuehren        C-Code mit AddressSanitizer ausführen
    sprache_vergleichen zwei reguläre Ausdrücke vergleichen (mit Gegenbeispiel)

Das Modell entscheidet selbst, wann es welches Werkzeug ruft (Ollama "tools", z. B. mit qwen2.5, llama3.1+).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

import sympy as sp

from lernlib import aufgaben, automaten, c_lab, linalg, logik, material
from lernlib.form import SYMBOLS, EingabeFehler, ausdruck

OLLAMA = os.environ.get("LERNZENTRUM_OLLAMA", "http://127.0.0.1:11434").rstrip("/")
MAX_RUNDEN = 6


class KIFehler(RuntimeError):
    pass


def _post(pfad: str, body: dict, timeout: float = 300) -> dict:
    req = urllib.request.Request(OLLAMA + pfad, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read())
    except urllib.error.HTTPError as exc:
        try:
            msg = json.loads(exc.read()).get("error", "")
        except Exception:
            msg = ""
        if "not found" in msg:
            raise KIFehler(f"Modell nicht gefunden – laden mit: ollama pull {body.get('model')}") from None
        if "does not support tools" in msg:
            raise KIFehler(f"Das Modell {body.get('model')} kann keine Werkzeuge benutzen. Nimm z. B. qwen2.5 oder llama3.1.") from None
        raise KIFehler(msg or f"Ollama-Fehler {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        raise KIFehler(f"Ollama nicht erreichbar unter {OLLAMA} – läuft „ollama serve“?") from exc


def modelle() -> list[str]:
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=4) as res:
            return sorted(m["name"] for m in json.loads(res.read()).get("models", []))
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Werkzeuge
# ---------------------------------------------------------------------------

def _tool(name, beschreibung, parameter, pflicht):
    return {"type": "function", "function": {"name": name, "description": beschreibung,
                                             "parameters": {"type": "object", "properties": parameter, "required": pflicht}}}


def werkzeuge(fach: str) -> list[dict]:
    gens = ", ".join(f"{g['id']} ({g['titel']})" for g in aufgaben.liste(fach))
    return [
        _tool("material_suchen", "Sucht im hochgeladenen Skript und in den Übungsblättern des Fachs nach passenden Textstellen (mit Datei und Seite). "
              "Nutze das, bevor du dich auf Inhalte, Notation oder Definitionen der Vorlesung beziehst.",
              {"suchbegriffe": {"type": "string", "description": "Stichwörter, z. B. 'LU-Zerlegung Pivot'"}}, ["suchbegriffe"]),
        _tool("aufgabe_erzeugen", f"Erzeugt eine neue, garantiert korrekte Übungsaufgabe mit Lösung und Rechenweg. Verfügbare Generatoren: {gens or 'keine'}",
              {"generator": {"type": "string", "description": "ID des Generators"}}, ["generator"]),
        _tool("rechnen", "Rechnet exakt mit sympy. operation: vereinfachen, ableiten, integrieren, grenzwert, gleichung_loesen, "
              "ungleichung_loesen (z. B. 'Abs(x**2-1) <= Abs(x-1)', Lösungsmenge in ℝ), reihe (Term a_n in n: Grenzwert der Glieder, "
              "Quotienten- und Wurzelkriterium), taylor, faktorisieren, det, inverse, rref, eigenwerte, lgs. "
              "Terme in Python/sympy-Syntax (x**2, exp(x), sqrt(x), factorial(n)).",
              {"operation": {"type": "string"}, "ausdruck": {"type": "string", "description": "Term (für Analysis-Operationen)"},
               "variable": {"type": "string", "description": "Variable, Standard x"},
               "punkt": {"type": "string", "description": "Grenzwert-/Entwicklungspunkt, z. B. 0 oder oo"},
               "grad": {"type": "integer"},
               "matrix": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}, "description": "Matrix für det/inverse/rref/eigenwerte/lgs"},
               "rechte_seite": {"type": "array", "items": {"type": "string"}, "description": "b für lgs"}}, ["operation"]),
        _tool("c_ausfuehren", "Kompiliert C-Code mit gcc und AddressSanitizer und führt ihn aus. Liefert Ausgabe und erklärte Speicherfehler.",
              {"code": {"type": "string"}, "stdin": {"type": "string"}}, ["code"]),
        _tool("logik", "Aussagenlogik und Mengen: operation 'tafel' (Wahrheitstafel einer Formel), 'aequivalent' (formel vs. formel_b, "
              "mit Gegenbeispiel-Belegung), 'normalform' (DNF, KNF und vereinfachte Formel zur Formel), 'mengen' (gilt die Mengengleichung "
              "formel = formel_b für alle Mengen? z. B. '(A ∩ B) \\ C'). Formeln mit ¬ ∧ ∨ → ↔ oder ! & | -> <->.",
              {"operation": {"type": "string"}, "formel": {"type": "string"}, "formel_b": {"type": "string"}}, ["operation", "formel"]),
        _tool("sprache_vergleichen", "Vergleicht zwei reguläre Ausdrücke (Syntax: | oder +, *, ?, Klammern, ε). Liefert, ob sie dieselbe Sprache "
              "beschreiben, sonst ein kürzestes Gegenbeispiel.",
              {"regex_a": {"type": "string"}, "regex_b": {"type": "string"}}, ["regex_a", "regex_b"]),
    ]


def _rechnen(args: dict):
    op = args.get("operation", "")
    var = sp.Symbol(args.get("variable") or "x", real=True)
    if op in ("det", "inverse", "rref", "eigenwerte", "lgs"):
        A = linalg.M([[sp.Rational(str(v)) if "/" in str(v) or str(v).lstrip("-").isdigit() else sp.nsimplify(str(v)) for v in row]
                      for row in args.get("matrix") or []])
        if op == "det":
            v, schritte = linalg.det_schritte(A)
            return {"ergebnis": str(v), "schritte": [s["text"] for s in schritte]}
        if op == "inverse":
            inv, _ = linalg.inverse(A)
            return {"ergebnis": None if inv is None else [[str(v) for v in r] for r in inv]}
        if op == "rref":
            R, _, piv, _ = linalg.zeilenstufenform(A, reduziert=True)
            return {"ergebnis": [[str(v) for v in r] for r in R], "rang": len(piv)}
        if op == "eigenwerte":
            return {"ergebnis": {str(k): v for k, v in sp.Matrix([[sp.nsimplify(v) for v in r] for r in A]).eigenvals().items()}}
        art, x, _ = linalg.lgs_loesen(A, [sp.nsimplify(str(v)) for v in args.get("rechte_seite") or []])
        return {"art": art, "loesung": None if x is None else [str(v) for v in x]}
    f = ausdruck(args.get("ausdruck", ""))
    if op == "vereinfachen":
        return {"ergebnis": str(sp.simplify(f))}
    if op == "faktorisieren":
        return {"ergebnis": str(sp.factor(f))}
    if op == "ableiten":
        return {"ergebnis": str(sp.simplify(sp.diff(f, var)))}
    if op == "integrieren":
        return {"ergebnis": str(sp.integrate(f, var))}
    if op == "grenzwert":
        p = sp.oo if str(args.get("punkt", "oo")) in ("oo", "inf", "unendlich") else sp.nsimplify(str(args.get("punkt")))
        sym = next(iter(f.free_symbols), var)
        return {"ergebnis": str(sp.limit(f, sym, p))}
    if op == "gleichung_loesen":
        return {"ergebnis": [str(s) for s in sp.solve(f, var)]}
    if op == "ungleichung_loesen":
        x = SYMBOLS["x"]
        return {"loesungsmenge": str(sp.solveset(f, x, sp.S.Reals))}
    if op == "reihe":
        n = SYMBOLS["n"]
        betrag = sp.Abs(f)
        out = {}
        for name, term in (("lim_glieder", f), ("quotient", sp.combsimp(betrag.subs(n, n + 1) / betrag)), ("wurzel", betrag ** (1 / n))):
            try:
                grenz = sp.limit(term, n, sp.oo)
            except Exception:
                grenz = None
            if name == "lim_glieder" and (grenz is None or not grenz.is_comparable and not grenz.is_infinite):
                try:  # alternierende Folgen: |a_n| → 0 heißt a_n → 0
                    grenz = sp.Integer(0) if sp.limit(betrag, n, sp.oo) == 0 else grenz
                except Exception:
                    pass
            try:  # sympy irrt sich manchmal (z. B. bei Wurzeln aus Fakultäten) – numerisch gegenprüfen
                naeherung = float(sp.N(term.subs(n, 400), 20))
            except (TypeError, ValueError, OverflowError):
                naeherung = None
            if grenz is not None and (naeherung is None or (grenz.is_finite and abs(float(grenz) - naeherung) <= 0.05 * max(1.0, abs(float(grenz))))
                                      or (not grenz.is_finite and abs(naeherung) > 50)):
                out[name] = str(grenz)
            elif naeherung is not None:
                out[name] = f"≈ {naeherung:.4g} (numerisch bei n = 400 – exakten Wert selbst begründen)"
            else:
                out[name] = "nicht berechenbar"
        try:
            out["lim_betrag"] = str(sp.limit(betrag, n, sp.oo))
        except Exception:
            out["lim_betrag"] = "nicht berechenbar"
        out["hinweis"] = ("Quotient/Wurzel < 1 ⇒ konvergent, > 1 ⇒ divergent, = 1 ⇒ keine Aussage; lim_betrag ≠ 0 ⇒ divergent "
                          "(dann existiert lim_glieder evtl. gar nicht, z. B. bei (-1)^n).")
        return out
    if op == "taylor":
        p = sp.nsimplify(str(args.get("punkt", 0)))
        return {"ergebnis": str(sp.series(f, var, p, int(args.get("grad", 3)) + 1).removeO())}
    return {"fehler": f"Unbekannte Operation {op}"}


def _logik(args: dict) -> dict:
    op = args.get("operation", "")
    if op == "mengen":
        f, g = logik.mengen_parse(args["formel"]), logik.mengen_parse(args.get("formel_b", ""))
        gleich, b = logik.aequivalent(f, g)
        return {"gilt_immer": gleich, "gegenbeispiel": None if gleich else "x liegt genau in: " + (", ".join(m for m, v in b.items() if v) or "keiner Menge")}
    f = logik.parse(args["formel"])
    if op == "aequivalent":
        g = logik.parse(args.get("formel_b", ""))
        gleich, b = logik.aequivalent(f, g)
        return {"aequivalent": gleich, "gegenbeispiel": None if gleich else {k: "W" if v else "F" for k, v in b.items()}}
    vars_ = logik.variablen(f)
    werte = logik.tafel(f, vars_)
    if op == "normalform":
        return {"dnf": logik.text(logik.dnf(werte, vars_)), "knf": logik.text(logik.knf(werte, vars_)), "vereinfacht": logik.text(logik.minimal(werte, vars_))}
    return {"tafel": logik.tafel_zeilen([("Formel", f)], vars_), "tautologie": all(werte), "erfuellbar": any(werte)}


def werkzeug_ausfuehren(fach: str, name: str, args: dict) -> dict:
    try:
        if name == "material_suchen":
            treffer = material.suchen(fach, args.get("suchbegriffe", ""), k=4)
            return {"treffer": [{"datei": t["datei"], "seite": t["seite"], "text": t["text"][:900]} for t in treffer]
                    or "Keine Treffer – vermutlich ist noch kein passendes Material hochgeladen."}
        if name == "aufgabe_erzeugen":
            a = aufgaben.erzeugen(args.get("generator", ""))
            return {k: a[k] for k in ("id", "seed", "titel", "frage", "loesung", "tipps")} | {"schritte": [s["text"] + " " + s["tex"] for s in a["schritte"]]}
        if name == "rechnen":
            return _rechnen(args)
        if name == "c_ausfuehren":
            r = c_lab.ausfuehren(args.get("code", ""), stdin=args.get("stdin", ""))
            return {k: r.get(k) for k in ("ok", "phase", "ausgabe", "fehler", "erklaerungen")}
        if name == "logik":
            return _logik(args)
        if name == "sprache_vergleichen":
            a, b = automaten.regex_zu_nfa(args["regex_a"]), automaten.regex_zu_nfa(args["regex_b"])
            gleich, wort, wer = automaten.aequivalent(a, b)
            return {"gleich": gleich, "gegenbeispiel": wort, "akzeptiert_von": {"erster": "regex_a", "zweiter": "regex_b"}.get(wer)}
        return {"fehler": f"Unbekanntes Werkzeug {name}"}
    except (EingabeFehler, ValueError, KeyError, TypeError, automaten.RegexFehler, logik.LogikFehler) as exc:
        return {"fehler": str(exc)}


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

def system_prompt(fach_info: dict) -> str:
    return (
        f"Du bist ein geduldiger Tutor für das Uni-Fach „{fach_info['name']}“ ({fach_info.get('beschreibung', '')}). "
        "Antworte auf Deutsch. Fokus auf Üben und Verstehen, nicht auf lange Texte: kurze Erklärungen, dann konkrete Aufgaben "
        "oder Rückfragen. Schreibe Mathe in LaTeX mit $...$ bzw. $$...$$, Code in ```c Blöcken.\n"
        "WICHTIG: Rechne nichts im Kopf, wenn ein Werkzeug es exakt kann – nutze 'rechnen', 'logik', 'c_ausfuehren' und 'sprache_vergleichen'. "
        "Wenn du dich auf die Vorlesung beziehst, suche zuerst mit 'material_suchen' und nenne Datei und Seite. "
        "Für Übungsaufgaben nimm bevorzugt 'aufgabe_erzeugen' (die Lösungen sind garantiert richtig) und verrate die Lösung erst, "
        "wenn der Lernende es möchte.\n\n"
        f"Themen des Fachs: {', '.join(fach_info.get('themen', []))}\n"
        f"Vorhandenes Material:\n{material.uebersicht(fach_info['id'])}"
    )


def chat(fach_info: dict, verlauf: list[dict], modell: str) -> dict:
    """Ein Chat-Zug mit Werkzeug-Schleife. Rückgabe {antwort, werkzeuge: [...]}."""
    nachrichten = [{"role": "system", "content": system_prompt(fach_info)}] + [
        {"role": m["role"], "content": str(m.get("content", ""))} for m in verlauf[-12:] if m.get("role") in ("user", "assistant")]
    spur = []
    tools = werkzeuge(fach_info["id"])
    for _ in range(MAX_RUNDEN):
        res = _post("/api/chat", {"model": modell, "messages": nachrichten, "tools": tools, "stream": False,
                                  "options": {"temperature": 0.3, "num_ctx": 16384}})
        msg = res.get("message", {})
        calls = msg.get("tool_calls") or []
        if not calls:
            return {"antwort": msg.get("content", ""), "werkzeuge": spur}
        nachrichten.append({"role": "assistant", "content": msg.get("content", ""), "tool_calls": calls})
        for call in calls:
            fn = call.get("function", {})
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            ergebnis = werkzeug_ausfuehren(fach_info["id"], fn.get("name", ""), args)
            spur.append({"name": fn.get("name"), "argumente": args, "ergebnis": ergebnis})
            nachrichten.append({"role": "tool", "content": json.dumps(ergebnis, ensure_ascii=False, default=str)[:6000],
                                "tool_name": fn.get("name")})
    return {"antwort": "(Die KI hat zu viele Werkzeug-Aufrufe gebraucht – stell die Frage bitte genauer.)", "werkzeuge": spur}


def feedback(fach_info: dict, aufgabe: dict, versuch: str, modell: str) -> str:
    """Kurzes Feedback zu einem Lösungsversuch (Beweis, Rechnung, Code …)."""
    prompt = (
        f"Aufgabe:\n{aufgabe.get('frage', '')}\n\nMusterlösung (nur für dich, nicht einfach abschreiben):\n{aufgabe.get('loesung', '')}\n\n"
        f"Lösungsversuch des Lernenden:\n{versuch}\n\n"
        "Gib kurzes, konkretes Feedback auf Deutsch: Was ist richtig? Wo ist der erste Fehler oder die erste Lücke? "
        "Gib einen Hinweis für den nächsten Schritt, aber verrate nicht die komplette Lösung. Höchstens 8 Sätze."
    )
    res = _post("/api/chat", {"model": modell, "messages": [{"role": "system", "content": system_prompt(fach_info)},
                                                            {"role": "user", "content": prompt}],
                              "stream": False, "options": {"temperature": 0.2, "num_ctx": 16384}})
    return res.get("message", {}).get("content", "")


AUFGABE_SCHEMA = (
    'Antworte NUR mit einem JSON-Objekt (ohne Markdown) dieser Form: {"titel": "...", "thema": "...", "frage": "Markdown mit LaTeX", '
    '"tipps": ["Tipp 1", "Tipp 2"], "loesung": "vollständige Musterlösung", "check": {"typ": "zahl", "wert": "..."} } . '
    'Für check nimm {"typ":"zahl","wert":"3/4"}, {"typ":"ausdruck","wert":"2*x"} oder {"typ":"selbst"} bei Beweisen/Text.'
)


def aufgabe_entwerfen(fach_info: dict, wunsch: str, modell: str) -> dict:
    """Die KI entwirft mit Werkzeugen eine neue Aufgabe im Stil des Skripts. Rückgabe: Aufgaben-dict."""
    verlauf = [{"role": "user", "content": f"Erstelle eine neue Übungsaufgabe: {wunsch}. Suche zuerst im Material nach dem Thema, "
                                            f"rechne die Lösung mit den Werkzeugen nach. {AUFGABE_SCHEMA}"}]
    res = chat(fach_info, verlauf, modell)
    text = res["antwort"].strip()
    start, ende = text.find("{"), text.rfind("}")
    if start < 0 or ende < start:
        raise KIFehler("Die KI hat keine gültige Aufgabe geliefert – versuch es noch einmal oder mit einem anderen Modell.")
    try:
        aufgabe = json.loads(text[start:ende + 1])
    except json.JSONDecodeError as exc:
        raise KIFehler(f"Die Antwort der KI war kein gültiges JSON ({exc.msg}).") from None
    aufgabe.setdefault("check", {"typ": "selbst"})
    aufgabe.setdefault("tipps", [])
    aufgabe["quelle"] = "ki"
    aufgabe["werkzeuge"] = [w["name"] for w in res["werkzeuge"]]
    return aufgabe
