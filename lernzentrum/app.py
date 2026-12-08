"""Lernzentrum – Übungs-App für die Uni-Fächer.

Start:
    pip install -r requirements.txt
    python app.py            -> http://127.0.0.1:5100

Umgebungsvariablen:
    LERNZENTRUM_PORT=5100
    LERNZENTRUM_OLLAMA=http://127.0.0.1:11434   (lokale KI, optional)
    LERNZENTRUM_MODELL=qwen2.5:7b               (Standardmodell, optional)
"""

from __future__ import annotations

import json
import os
import random
import re
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file, send_from_directory

from lernlib import aufgaben, automaten, bericht, c_lab, ki, linalg, material, pruefen, srs
from lernlib.form import EingabeFehler, tex_matrix

ROOT = Path(__file__).resolve().parent
FAECHER = ROOT / "faecher"
STATIC = ROOT / "static"
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024


# ---------------------------------------------------------------------------
# Sicherheit: nur lokal, API nur mit eigenem Header (der Server führt C-Code aus!)
# ---------------------------------------------------------------------------

def _hostname(host: str) -> str:
    """'localhost:5100' -> 'localhost', '[::1]:5100' -> '::1'."""
    host = host.strip().lower()
    if host.startswith("["):
        return host[1:host.find("]")]
    return host.rsplit(":", 1)[0] if host.count(":") == 1 else host


@app.before_request
def _schutz():
    if _hostname(request.host) not in ALLOWED_HOSTS:
        abort(403)
    if request.path.startswith("/api/") and request.method == "POST" and request.headers.get("X-Lernzentrum") != "1":
        abort(403)


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(413)
def _fehler(err):
    if request.path.startswith("/api/"):
        return jsonify(fehler=getattr(err, "description", str(err))), err.code
    return err


# ---------------------------------------------------------------------------
# Fächer und Inhalte
# ---------------------------------------------------------------------------

def _json(pfad: Path, default):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def faecher() -> list[dict]:
    out = []
    for d in sorted(FAECHER.iterdir()):
        info = _json(d / "fach.json", None)
        if info:
            out.append(info)
    return out


def fach(fach_id: str) -> dict:
    info = _json(FAECHER / fach_id / "fach.json", None) if re.fullmatch(r"[a-z0-9_-]+", fach_id or "") else None
    if not info:
        abort(404, description=f"Unbekanntes Fach: {fach_id}")
    return info


def karten(fach_id: str) -> list[dict]:
    return _json(FAECHER / fach_id / "karten.json", [])


def sheets(fach_id: str) -> list[dict]:
    out = []
    for f in sorted((FAECHER / fach_id / "aufgaben").glob("*.json")):
        data = _json(f, {})
        if data.get("aufgaben"):
            out.append({"datei": f.name, "titel": data.get("titel", f.stem), "quelle": data.get("quelle", ""), "abgabe": data.get("abgabe", ""), "aufgaben": data["aufgaben"]})
    return out


def sheet_aufgabe(fach_id: str, aufgabe_id: str) -> dict:
    for s in sheets(fach_id):
        for a in s["aufgaben"]:
            if a.get("id") == aufgabe_id:
                return a
    abort(404, description="Aufgabe nicht gefunden")


def _ohne_loesung(a: dict) -> dict:
    """Musterlösungen von C-Aufgaben nicht schon in der Liste mitschicken."""
    return {k: v for k, v in a.items() if k not in ("loesung_code",)}


@app.get("/")
def index():
    return send_from_directory(STATIC, "index.html")


@app.get("/static/<path:name>")
def statisch(name):
    return send_from_directory(STATIC, name)


@app.get("/api/faecher")
def api_faecher():
    out = []
    for info in faecher():
        st = srs.statistik(info["id"])
        k = karten(info["id"])
        due = srs.faellige(info["id"], [c["id"] for c in k])
        out.append({**info, "statistik": st, "karten": len(k), "karten_heute": len(due["faellig"]) + len(due["neu"]),
                    "generatoren": len(aufgaben.liste(info["id"])), "sheets": sum(len(s["aufgaben"]) for s in sheets(info["id"])),
                    "material": len(material.liste(info["id"]))})
    return jsonify(faecher=out, serie=srs.serie(), gesamt=srs.statistik())


@app.get("/api/fach/<fach_id>")
def api_fach(fach_id):
    info = fach(fach_id)
    return jsonify(fach=info, generatoren=aufgaben.liste(fach_id), statistik=srs.statistik(fach_id),
                   sheets=[{**s, "aufgaben": [_ohne_loesung(a) for a in s["aufgaben"]]} for s in sheets(fach_id)],
                   material=material.liste(fach_id), quiz=len(_json(FAECHER / fach_id / "quiz.json", [])),
                   karten=len(karten(fach_id)))


# ---------------------------------------------------------------------------
# Training (Generatoren)
# ---------------------------------------------------------------------------

@app.get("/api/aufgabe/<gen_id>")
def api_aufgabe(gen_id):
    seed = request.args.get("seed", type=int)
    try:
        return jsonify(aufgaben.erzeugen(gen_id, seed))
    except KeyError:
        abort(404, description="Unbekannter Generator")


@app.post("/api/pruefen")
def api_pruefen():
    d = request.get_json(silent=True) or {}
    if d.get("generator"):
        try:
            a = aufgaben.erzeugen(d["generator"], int(d.get("seed", 0)))
        except KeyError:
            abort(404, description="Unbekannter Generator")
        fach_id, thema, aufgabe_id = a["fach"], a["thema"], a["id"]
        wieder, seed = True, int(d.get("seed", 0))
    elif d.get("quiz"):
        fach_id = d.get("fach", "")
        fach(fach_id)
        q = next((q for q in _json(FAECHER / fach_id / "quiz.json", []) if q.get("id") == d["quiz"]), None)
        if not q:
            abort(404, description="Quizfrage nicht gefunden")
        a = {"id": q["id"], "check": {"typ": "auswahl", "richtig": q["richtig"]}}
        thema, aufgabe_id = q.get("thema", ""), q["id"]
    else:
        fach_id = d.get("fach", "")
        fach(fach_id)
        a = sheet_aufgabe(fach_id, d.get("aufgabe", ""))
        thema, aufgabe_id = a.get("thema", ""), a["id"]
    if not d.get("generator"):
        wieder, seed = not d.get("quiz"), None
    antwort = d.get("antwort")
    ergebnis = pruefen.pruefen(a["check"], antwort)
    # Geführte Aufgaben: einzelne Schritte zählen nicht – das Gesamtergebnis meldet die App über /api/selbst
    einzelschritt = isinstance(antwort, dict) and (("teil" in antwort and a["check"]["typ"] == "schritte")
                                                    or ("schritt" in antwort and a["check"]["typ"] == "konvergenz"))
    if not ergebnis.get("eingabefehler") and not ergebnis.get("selbst") and not einzelschritt:
        # Klausur-Modus geführter Aufgaben: welche Teile falsch waren, für den Bericht an Claude
        fehler = None
        if isinstance(antwort, dict) and isinstance(antwort.get("alle"), list) and ergebnis.get("teile"):
            alle = antwort["alle"]
            fehler = [{"teil": i, "antwort": alle[i] if i < len(alle) else None} for i, t in enumerate(ergebnis["teile"]) if not t.get("richtig")]
        srs.versuch(fach_id, aufgabe_id, thema, ergebnis["richtig"], seed=seed, wieder=wieder,
                    antwort=None if fehler else antwort, meldung=ergebnis.get("meldung", ""), fehler=fehler,
                    quelle="generator" if d.get("generator") else "quiz" if d.get("quiz") else "sheet",
                    probeklausur=bool(d.get("klausur")))
    return jsonify(ergebnis)


@app.post("/api/selbst")
def api_selbst():
    """Selbstkontrolle bei Aufgaben ohne Auto-Check (Beweise): 'konnte ich' / 'konnte ich nicht'."""
    d = request.get_json(silent=True) or {}
    fach(d.get("fach", ""))
    seed = d.get("seed") if isinstance(d.get("seed"), int) else None
    fehler = d.get("fehler") if isinstance(d.get("fehler"), list) else None
    quelle = d.get("quelle") if d.get("quelle") in ("generator", "sheet", "quiz") else None
    srs.versuch(d["fach"], d.get("aufgabe", ""), d.get("thema", ""), bool(d.get("richtig")), seed=seed, wieder=True,
                antwort=d.get("antwort"), fehler=fehler, quelle=quelle, selbst=bool(d.get("selbst")))
    return jsonify(ok=True)


@app.get("/api/bericht/<fach_id>")
def api_bericht(fach_id):
    """Auswertung als reiner Text zum Kopieren – für ein Gespräch mit Claude über die Schwachstellen."""
    info = fach(fach_id)
    return jsonify(text=bericht.bericht(info, sheets(fach_id), _json(FAECHER / fach_id / "quiz.json", [])))


@app.get("/api/fehler")
def api_fehler():
    """Fehler-Wiederholung: fällige, zuletzt falsch gelöste Aufgaben (Generator mit Seed oder Sheet-Aufgabe)."""
    fach_id = request.args.get("fach")
    out = [{"aufgabe": f["aufgabe"], "seed": f["seed"], "stufe": f["stufe"]} for f in srs.fehler_liste(fach_id)
           if f["seed"] is None or f["aufgabe"] in aufgaben.GENERATOREN]
    return jsonify(aufgaben=out[:30], gesamt=len(srs.fehler_liste(fach_id, False)))


@app.post("/api/blatt-status")
def api_blatt_status():
    """Blatt-Modus: Status einer Sheet-Aufgabe (offen / gelöst / unsicher / kann ich vorrechnen)."""
    d = request.get_json(silent=True) or {}
    fach(d.get("fach", ""))
    try:
        srs.blatt_status(d["fach"], str(d.get("aufgabe", "")), d.get("status", ""))
    except ValueError as e:
        abort(400, description=str(e))
    return jsonify(ok=True)


@app.get("/api/mix")
def api_mix():
    """'Heute üben': gemischte Aufgaben, schwache Themen kommen öfter."""
    fach_id = request.args.get("fach")
    gens = aufgaben.liste(fach_id)
    nur = [g for g in request.args.get("generatoren", "").split(",") if g]
    if nur:
        gens = [g for g in gens if g["id"] in nur]
    if not gens:
        return jsonify(aufgaben=[])
    gewichte = []
    stats = {f["id"]: srs.statistik(f["id"])["themen"] for f in faecher()}
    for g in gens:
        t = stats.get(g["fach"], {}).get(g["thema"])
        gewichte.append(3.0 if t is None else 1.0 + (100 - t["quote"]) / 25)
    wahl = random.choices(gens, weights=gewichte, k=int(request.args.get("anzahl", 8)))
    return jsonify(aufgaben=[{"generator": g["id"], "seed": random.randrange(1, 2**31)} for g in wahl])


# ---------------------------------------------------------------------------
# Karteikarten und Quiz
# ---------------------------------------------------------------------------

@app.get("/api/karten/<fach_id>")
def api_karten(fach_id):
    fach(fach_id)
    alle = karten(fach_id)
    due = srs.faellige(fach_id, [c["id"] for c in alle])
    by_id = {c["id"]: c for c in alle}
    heute = [by_id[i] for i in due["faellig"]] + [{**by_id[i], "neu": True} for i in due["neu"]]
    return jsonify(heute=heute, alle=alle, neu_gesamt=due["neu_gesamt"])


@app.post("/api/karten/<fach_id>/bewerten")
def api_karte_bewerten(fach_id):
    fach(fach_id)
    d = request.get_json(silent=True) or {}
    return jsonify(srs.karte_bewerten(fach_id, str(d.get("karte")), int(d.get("note", 2))))


@app.get("/api/quiz/<fach_id>")
def api_quiz(fach_id):
    fach(fach_id)
    fragen = _json(FAECHER / fach_id / "quiz.json", [])
    themen = [t for t in request.args.get("themen", "").split(",") if t]
    if themen:
        fragen = [q for q in fragen if q.get("thema") in themen]
    random.shuffle(fragen)
    return jsonify(fragen=fragen[: int(request.args.get("anzahl", 10))])


@app.post("/api/klausur/<fach_id>")
def api_klausur(fach_id):
    """Ergebnis einer Probeklausur speichern (für Verlauf und Lernplan)."""
    fach(fach_id)
    d = request.get_json(silent=True) or {}
    return jsonify(srs.klausur_speichern(fach_id, float(d.get("punkte", 0)), float(d.get("max", 0)), int(d.get("minuten", 0)),
                                         d.get("bloecke", [])[:20]))


# ---------------------------------------------------------------------------
# Werkzeuge: C, Automaten, Matrix
# ---------------------------------------------------------------------------

@app.post("/api/c/ausfuehren")
def api_c():
    d = request.get_json(silent=True) or {}
    return jsonify(c_lab.ausfuehren(str(d.get("code", "")), stdin=str(d.get("stdin", "")), tests=d.get("tests") or None))


@app.post("/api/automat")
def api_automat():
    """Automaten-Werkstatt: simulieren, NFA→DFA, minimieren, Regex→NFA, vergleichen, Beispiele."""
    d = request.get_json(silent=True) or {}
    aktion = d.get("aktion")
    try:
        if aktion == "regex":
            a = automaten.regex_zu_nfa(str(d.get("regex", "")), d.get("alphabet"))
            if d.get("vereinfachen", True):
                a = automaten.umbenennen(automaten.minimieren(a)[0])
            ja, nein = automaten.sprache_beispiele(a, 6, 8)
            return jsonify(automat=a.als_json(), ja=ja, nein=nein)
        a = automaten.Automat.aus_json(d.get("automat") or {})
        if aktion == "simulieren":
            ok, spur = a.akzeptiert(str(d.get("wort", "")), spur=True)
            return jsonify(akzeptiert=ok, spur=spur, dfa=a.ist_dfa()[0])
        if aktion == "potenzmenge":
            dfa, tab = automaten.potenzmenge(a)
            return jsonify(automat=dfa.als_json(), tabelle=tab)
        if aktion == "minimieren":
            m, schritte = automaten.minimieren(a)
            return jsonify(automat=m.als_json(), schritte=schritte, lesbar=automaten.umbenennen(m).als_json())
        if aktion == "beispiele":
            ja, nein = automaten.sprache_beispiele(a, 6, 10)
            return jsonify(ja=ja, nein=nein, dfa=a.ist_dfa()[0], dfa_grund=a.ist_dfa()[1], tabelle=automaten.zeichne_tabelle(a))
        if aktion == "vergleichen":
            b = automaten.regex_zu_nfa(d["regex"]) if d.get("regex") else automaten.Automat.aus_json(d.get("automat2") or {})
            gleich, wort, wer = automaten.aequivalent(a, b)
            return jsonify(gleich=gleich, gegenbeispiel=wort, wer=wer)
    except (automaten.RegexFehler, ValueError, KeyError) as exc:
        return jsonify(fehler=str(exc)), 400
    abort(400, description="Unbekannte Aktion")


@app.post("/api/matrix")
def api_matrix():
    """Matrix-Werkstatt: Gauß, Gauß-Jordan, det, Inverse, LU, Rang – jeweils mit Rechenweg."""
    d = request.get_json(silent=True) or {}
    try:
        from lernlib.form import zahl
        A = [[_frac(zahl(v)) for v in row] for row in d.get("matrix", [])]
        if not A or any(len(r) != len(A[0]) for r in A):
            raise ValueError("Bitte eine rechteckige Matrix eingeben.")
        aktion = d.get("aktion")
        aug = d.get("aug")
        if aktion in ("gauss", "gauss_jordan"):
            R, schritte, piv, _ = linalg.zeilenstufenform(A, aug=aug, reduziert=aktion == "gauss_jordan")
            return jsonify(schritte=schritte, ergebnis=tex_matrix(R, aug), rang=len(piv))
        if aktion == "det":
            if len(A) != len(A[0]):
                raise ValueError("Determinante nur für quadratische Matrizen.")
            v, schritte = linalg.det_schritte(A)
            return jsonify(schritte=schritte, ergebnis=f"\\det A = {_tex(v)}")
        if aktion == "inverse":
            inv, schritte = linalg.inverse(A)
            return jsonify(schritte=schritte, ergebnis=None if inv is None else "A^{-1} = " + tex_matrix(inv))
        if aktion == "lu":
            L, U, schritte = linalg.lu(A)
            return jsonify(schritte=schritte, ergebnis=None if L is None else "L = " + tex_matrix(L) + ",\\ U = " + tex_matrix(U))
        if aktion == "zeilenop":
            # eigene Zeilenumformung: {"op": "tausch"|"mal"|"add", "i", "j", "faktor"}
            op, i, j = d.get("op"), int(d.get("i", 0)), int(d.get("j", 0))
            f = _frac(zahl(str(d.get("faktor", "1"))))
            if op == "tausch":
                A[i], A[j] = A[j], A[i]
            elif op == "mal":
                if f == 0:
                    raise ValueError("Mit 0 multiplizieren ist keine Äquivalenzumformung.")
                A[i] = [v * f for v in A[i]]
            elif op == "add":
                A[i] = [a + f * b for a, b in zip(A[i], A[j])]
            return jsonify(matrix=[[str(v) for v in r] for r in A], tex=tex_matrix(A, aug))
    except (EingabeFehler, ValueError, IndexError) as exc:
        return jsonify(fehler=str(exc)), 400
    abort(400, description="Unbekannte Aktion")


def _frac(v):
    from fractions import Fraction
    import sympy as sp
    v = sp.nsimplify(v)
    if not v.is_Rational:
        raise ValueError("Bitte nur Zahlen oder Brüche eingeben.")
    return Fraction(int(v.p), int(v.q))


def _tex(v):
    from lernlib.form import tex_zahl
    return tex_zahl(v)


# ---------------------------------------------------------------------------
# Material
# ---------------------------------------------------------------------------

@app.get("/api/material/<fach_id>")
def api_material(fach_id):
    fach(fach_id)
    q = request.args.get("suche", "").strip()
    return jsonify(dateien=material.liste(fach_id), treffer=material.suchen(fach_id, q, 10) if q else [])


@app.post("/api/material/<fach_id>/hochladen")
def api_hochladen(fach_id):
    fach(fach_id)
    kategorie = request.form.get("kategorie", "skript")
    gespeichert = []
    try:
        for f in request.files.getlist("dateien"):
            gespeichert.append(material.speichern(fach_id, kategorie, f.filename or "datei", f.read()))
    except ValueError as exc:
        return jsonify(fehler=str(exc), gespeichert=gespeichert), 400
    return jsonify(gespeichert=gespeichert)


@app.get("/api/material/<fach_id>/datei/<path:pfad>")
def api_datei(fach_id, pfad):
    fach(fach_id)
    try:
        return send_file(material.datei(fach_id, pfad))
    except FileNotFoundError:
        abort(404)


# ---------------------------------------------------------------------------
# KI (Ollama)
# ---------------------------------------------------------------------------

def _modell(d) -> str:
    m = str(d.get("modell") or os.environ.get("LERNZENTRUM_MODELL", "")).strip()
    if not m:
        abort(400, description="Bitte oben ein KI-Modell auswählen.")
    return m


@app.get("/api/ki/modelle")
def api_modelle():
    return jsonify(modelle=ki.modelle(), standard=os.environ.get("LERNZENTRUM_MODELL", ""), ollama=ki.OLLAMA)


@app.post("/api/ki/chat")
def api_ki_chat():
    d = request.get_json(silent=True) or {}
    info = fach(d.get("fach", ""))
    try:
        return jsonify(ki.chat(info, d.get("verlauf", []), _modell(d)))
    except ki.KIFehler as exc:
        return jsonify(fehler=str(exc)), 502


@app.post("/api/ki/feedback")
def api_ki_feedback():
    d = request.get_json(silent=True) or {}
    info = fach(d.get("fach", ""))
    if d.get("generator"):
        a = aufgaben.erzeugen(d["generator"], int(d.get("seed", 0)))
    else:
        a = sheet_aufgabe(info["id"], d.get("aufgabe", ""))
    try:
        return jsonify(feedback=ki.feedback(info, a, str(d.get("versuch", "")), _modell(d)))
    except ki.KIFehler as exc:
        return jsonify(fehler=str(exc)), 502


@app.post("/api/ki/aufgabe")
def api_ki_aufgabe():
    """Die KI entwirft eine neue Aufgabe; mit speichern=true landet sie in faecher/<fach>/aufgaben/ki-erstellt.json."""
    d = request.get_json(silent=True) or {}
    info = fach(d.get("fach", ""))
    if d.get("speichern") and d.get("aufgabe"):
        datei = FAECHER / info["id"] / "aufgaben" / "ki-erstellt.json"
        data = _json(datei, {"titel": "Von der lokalen KI erstellt", "quelle": "lokale KI", "aufgaben": []})
        a = dict(d["aufgabe"])
        a["id"] = f"ki-{len(data['aufgaben']) + 1:03d}-{random.randrange(1000, 9999)}"
        data["aufgaben"].append(a)
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return jsonify(gespeichert=a["id"])
    try:
        return jsonify(aufgabe=ki.aufgabe_entwerfen(info, str(d.get("wunsch", "")), _modell(d)))
    except ki.KIFehler as exc:
        return jsonify(fehler=str(exc)), 502


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("LERNZENTRUM_PORT", "5100")), debug=os.environ.get("LERNZENTRUM_DEBUG") == "1",
            threaded=True)
