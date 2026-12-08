"""Bericht für Claude: der Lernstand eines Fachs als reiner Text zum Kopieren.

Der Text soll für sich verständlich sein (Claude sieht die App nicht): Klausur, Ergebnisse je
Klausuraufgabe und Thema, welche Aufgabentypen oft falsch sind und – bei den letzten Fehlern –
die Aufgabe, die eigene Antwort und was richtig gewesen wäre.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from collections import OrderedDict

from lernlib import aufgaben, srs

TAG = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MAX_DETAILS = 12      # so viele Fehler mit Aufgabe und Antwort
MAX_TYPEN = 15        # so viele Zeilen „Fehler je Aufgabentyp“
ERGEBNISSE = {"absolut": "absolut konvergent", "bedingt": "konvergent, aber nicht absolut", "divergent": "divergent"}


# ---------------------------------------------------------------------------
# Kleine Helfer
# ---------------------------------------------------------------------------

def _kurz(text, n: int = 300) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _datum(iso: str, jahr: bool = False) -> str:
    d = dt.date.fromisoformat(iso[:10])
    return f"{TAG[d.weekday()]} {d.day}.{d.month}." + (str(d.year) if jahr else "")


def _zeit(iso: str) -> str:
    return f"{_datum(iso)}, {iso[11:16]}" if len(iso) >= 16 else _datum(iso)


def _prozent(richtig: int, n: int) -> str:
    return f"{round(100 * richtig / n)} %" if n else "–"


def _mal(n: int) -> str:
    return "1-mal" if n == 1 else f"{n}-mal"


def _optionen(eingabe: dict | None, a: dict | None = None) -> list:
    return (eingabe or {}).get("optionen") or (a or {}).get("optionen") or []


def _antwort_text(antwort, eingabe: dict | None = None, a: dict | None = None) -> str:
    """Eine gespeicherte Antwort lesbar machen (Auswahl als Text, Bausteine als Text)."""
    if antwort is None or antwort == "" or antwort == []:
        return "(leer gelassen)"
    eingabe = eingabe or {}
    opts = _optionen(eingabe, a)
    if opts and (isinstance(antwort, int) or (isinstance(antwort, list) and all(isinstance(x, int) for x in antwort))):
        idx = antwort if isinstance(antwort, list) else [antwort]
        try:
            return " / ".join(f"„{_kurz(opts[i], 160)}“" for i in idx)
        except (IndexError, TypeError):
            pass
    if eingabe.get("typ") == "bloecke" and isinstance(antwort, list):
        texte = {b.get("id"): b.get("text", "") for b in eingabe.get("bloecke", [])}
        return " | ".join(_kurz(texte.get(str(x), str(x)), 90) for x in antwort)
    if isinstance(antwort, str):
        return antwort
    return json.dumps(antwort, ensure_ascii=False)


def _richtig_text(check: dict | None, eingabe: dict | None = None, loesung: str = "", a: dict | None = None) -> str:
    """Kurz, was richtig gewesen wäre: wo möglich der Sollwert, sonst der Anfang der Musterlösung."""
    check = check or {}
    typ = check.get("typ")
    opts = _optionen(eingabe, a)
    if typ == "auswahl" and opts:
        try:
            return " / ".join(f"„{_kurz(opts[i], 160)}“" for i in check.get("richtig", []))
        except (IndexError, TypeError):
            pass
    if typ in ("zahl", "ausdruck") and "wert" in check and not loesung:
        return str(check["wert"])
    if typ in ("vektor", "menge") and "werte" in check and not loesung:
        return ", ".join(map(str, check["werte"]))
    return _kurz(loesung, 350) if loesung else ""


# ---------------------------------------------------------------------------
# Aufgaben zu den gespeicherten Versuchen wiederfinden
# ---------------------------------------------------------------------------

class _Quellen:
    def __init__(self, sheets: list[dict], quiz: list[dict]):
        self.sheet = {}
        for s in sheets:
            for a in s.get("aufgaben", []):
                self.sheet[a.get("id")] = {**a, "_blatt": s.get("titel", "")}
        self.quiz = {q.get("id"): q for q in quiz}
        self._cache: dict = {}

    def quelle(self, v: dict) -> str:
        if v.get("quelle"):
            return v["quelle"]
        if v["aufgabe"] in aufgaben.GENERATOREN:
            return "generator"
        if v["aufgabe"] in self.quiz:
            return "quiz"
        return "sheet"

    def titel(self, v: dict) -> str:
        q = self.quelle(v)
        if q == "generator":
            g = aufgaben.GENERATOREN.get(v["aufgabe"])
            return g["titel"] if g else v["aufgabe"]
        if q == "quiz":
            return f"Quiz: {_kurz((self.quiz.get(v['aufgabe']) or {}).get('frage', v['aufgabe']), 80)}"
        a = self.sheet.get(v["aufgabe"])
        return f"{a['_blatt']} – {a.get('titel', v['aufgabe'])}" if a else v["aufgabe"]

    def aufgabe(self, v: dict) -> dict | None:
        """Die Aufgabe so, wie sie gestellt war (Generatoren mit gespeichertem Seed neu erzeugt)."""
        q = self.quelle(v)
        if q == "generator":
            if "seed" not in v or v["aufgabe"] not in aufgaben.GENERATOREN:
                return None
            key = (v["aufgabe"], v["seed"])
            if key not in self._cache:
                try:
                    self._cache[key] = aufgaben.erzeugen(v["aufgabe"], int(v["seed"]))
                except Exception:  # ein kaputter Generator darf den Bericht nicht verhindern
                    self._cache[key] = None
            return self._cache[key]
        if q == "quiz":
            f = self.quiz.get(v["aufgabe"])
            return f and {"titel": "Quizfrage", "frage": f.get("frage", ""), "eingabe": {"typ": "auswahl", "optionen": f.get("optionen", [])},
                          "check": {"typ": "auswahl", "richtig": f.get("richtig", [])}, "loesung": f.get("erklaerung", "")}
        return self.sheet.get(v["aufgabe"])


# ---------------------------------------------------------------------------
# Ein Fehler im Detail
# ---------------------------------------------------------------------------

def _fehler_konvergenz(a: dict, v: dict) -> list[str]:
    eingabe, check = a.get("eingabe") or {}, a.get("check") or {}
    namen = {k["id"]: k["name"] for k in eingabe.get("kriterien", [])}
    erg = {e["id"]: e["name"] for e in eingabe.get("ergebnisse", [])}
    passend = [namen.get(kid, kid) for kid, k in (check.get("kriterien") or {}).items() if k.get("passt")]
    richtig = f"passende Kriterien: {'; '.join(passend) or '–'}; Ergebnis: {ERGEBNISSE.get(check.get('ergebnis'), check.get('ergebnis', '–'))}"
    zeilen = []
    if isinstance(v.get("antwort"), dict):  # Probeklausur: alles auf einmal
        x = v["antwort"]
        zeilen.append(f"- Meine Antwort: Kriterium „{namen.get(x.get('kriterium'), x.get('kriterium') or '–')}“, Kenngröße {x.get('wert') or '–'}, "
                      f"Ergebnis „{erg.get(x.get('ergebnis'), x.get('ergebnis') or '–')}“")
    for f in v.get("fehler") or []:
        s, ant = f.get("schritt"), f.get("antwort")
        if f.get("gezeigt"):
            zeilen.append(f"- Schritt „{s}“: nicht gewusst, Lösung angezeigt")
        elif s == "kriterium":
            zeilen.append(f"- Falsches Kriterium gewählt: „{namen.get(ant, ant)}“")
        elif s == "ergebnis":
            zeilen.append(f"- Falsches Ergebnis gewählt: „{erg.get(ant, ant)}“")
        else:
            zeilen.append(f"- Kenngröße falsch berechnet: {ant}")
    zeilen.append(f"- Richtig: {richtig}")
    return zeilen


def _fehler_schritte(a: dict, v: dict) -> list[str]:
    teile = a.get("teile") or []
    checks = (a.get("check") or {}).get("teile") or []
    pro_teil: "OrderedDict[int, list]" = OrderedDict()
    for f in v.get("fehler") or []:
        if isinstance(f.get("teil"), int):
            pro_teil.setdefault(f["teil"], []).append(f)
    zeilen = []
    for i, liste in pro_teil.items():
        t = teile[i] if i < len(teile) else {}
        c = checks[i] if i < len(checks) else {}
        versuche = [_antwort_text(f.get("antwort"), t.get("eingabe"), t) for f in liste if not f.get("gezeigt")]
        gezeigt = any(f.get("gezeigt") for f in liste)
        was = ("meine Antwort: " + "; dann ".join(versuche)) if versuche else ""
        if gezeigt:
            was = (was + " – danach " if was else "") + "Schritt anzeigen lassen"
        zeilen.append(f"- Teil {i + 1}: {_kurz(t.get('frage', ''), 220)}")
        zeilen.append(f"  {was or 'falsch'}; richtig: {_richtig_text(c, t.get('eingabe'), t.get('loesung', ''), t) or '–'}")
    return zeilen


def _detail(nr: int, v: dict, q: _Quellen, kontext: str, danach: str) -> list[str]:
    a = q.aufgabe(v)
    kopf = f"### {nr}. {q.titel(v)}"
    meta = [x for x in (v.get("thema"), kontext, _zeit(v["zeit"])) if x]
    zeilen = [kopf, " · ".join(meta)]
    if a and a.get("frage"):
        zeilen.append(f"Aufgabe: {_kurz(a['frage'], 450)}")
    check = (a or {}).get("check") or {}
    if v.get("selbst"):
        zeilen.append("Selbsteinschätzung nach dem Lösungsweg: konnte ich noch nicht.")
    elif a and check.get("typ") == "konvergenz":
        zeilen += _fehler_konvergenz(a, v)
    elif a and check.get("typ") == "schritte" and v.get("fehler"):
        zeilen.append("Falsche Teile:")
        zeilen += _fehler_schritte(a, v)
    elif "antwort" in v:
        zeilen.append(f"Meine Antwort: {_kurz(_antwort_text(v['antwort'], (a or {}).get('eingabe'), a), 400)}")
        richtig = _richtig_text(check, (a or {}).get("eingabe"), (a or {}).get("loesung", ""), a)
        if richtig:
            zeilen.append(f"Richtig wäre: {richtig}")
    if v.get("meldung"):
        zeilen.append(f"Rückmeldung der App: {_kurz(v['meldung'], 200)}")
    if danach:
        zeilen.append(danach)
    return zeilen


# ---------------------------------------------------------------------------
# Der Bericht
# ---------------------------------------------------------------------------

def bericht(info: dict, sheets: list[dict], quiz: list[dict], data: dict | None = None, jetzt: dt.datetime | None = None) -> str:
    data = data or srs._laden()
    jetzt = jetzt or dt.datetime.now()
    fach = info["id"]
    q = _Quellen(sheets, quiz)
    vs = [v for v in data.get("versuche", []) if v.get("fach") == fach]
    st = srs.statistik(fach)
    kl = info.get("klausur")
    heute = jetzt.date().isoformat()
    klausur_aktiv = bool(kl and kl.get("datum", "") >= heute)
    aus: list[str] = []

    aus.append(f"# Mein Lernstand {info.get('langname') or info.get('name')} – Auswertung aus meinem Lernzentrum")
    aus.append(f"Erstellt am {_datum(heute, True)} um {jetzt:%H:%M}. Das Lernzentrum ist meine Übungs-App: Aufgaben werden automatisch "
               "geprüft, Beweise schätze ich selbst ein. Formeln stehen in LaTeX.")

    # --- Klausur ---
    if klausur_aktiv:
        rest = (dt.date.fromisoformat(kl["datum"]) - jetzt.date()).days
        wann = "heute" if rest == 0 else "morgen" if rest == 1 else f"in {rest} Tagen"
        aus += ["", "## Klausur", f"{kl.get('titel', 'Klausur')} am {_datum(kl['datum'], True)} ({wann})"
                + (f", {kl['dauer']} Minuten" if kl.get("dauer") else "") + "."]
        if kl.get("stoff"):
            aus.append(f"Format: {kl['stoff']}")
        if kl.get("hilfsmittel"):
            aus.append(f"Erlaubt: {kl['hilfsmittel']}")

    # --- Überblick ---
    richtig = sum(v["richtig"] for v in vs)
    heute_n = sum(1 for v in vs if v["zeit"].startswith(heute))
    aus += ["", "## Überblick"]
    if not vs:
        aus.append("- Noch keine Aufgabe in diesem Fach gerechnet.")
    else:
        tage = sorted({v["zeit"][:10] for v in vs})
        aus.append(f"- {len(vs)} Aufgaben gerechnet, {richtig} davon richtig ({_prozent(richtig, len(vs))}), heute {heute_n}.")
        aus.append(f"- Geübt an einem Tag ({_datum(tage[0])})." if len(tage) == 1
                   else f"- Geübt an {len(tage)} Tagen, vom {_datum(tage[0])} bis {_datum(tage[-1])}")
    klausuren = st.get("klausuren") or []
    if klausuren:
        verlauf = ", ".join(f"{_zahl(k['punkte'])}/{_zahl(k['max'])} ({_datum(k['zeit'])})" for k in klausuren[-5:])
        aus.append(f"- Probeklausuren geschrieben: {len(klausuren)}; Punkte zuletzt: {verlauf}.")
    elif klausur_aktiv:
        aus.append("- Noch keine Probeklausur geschrieben.")

    # --- Klausuraufgaben ---
    pro_aufgabe = st.get("aufgaben") or {}
    nie_geuebt = []
    if klausur_aktiv and kl.get("bloecke"):
        letzte = klausuren[-1] if klausuren else None
        aus += ["", "## Ergebnisse je Klausuraufgabe"]
        for i, b in enumerate(kl["bloecke"], 1):
            gens = b.get("generatoren") or []
            n = sum((pro_aufgabe.get(g) or {}).get("versuche", 0) for g in gens)
            r = sum((pro_aufgabe.get(g) or {}).get("richtig", 0) for g in gens)
            teile = [f"{_kurz(b['titel'].split('. ', 1)[-1], 90)} ({_zahl(b.get('punkte', 0))} P.)"]
            if gens:
                teile.append(f"geübt {_mal(n)}, {r} richtig" if n else "noch nicht geübt")
            else:
                teile.append("wird aus dem Quiz gezogen")
            erg = letzte and next((x for x in letzte.get("bloecke", []) if x.get("titel") == b["titel"]), None)
            if erg:
                teile.append(f"letzte Probeklausur {_zahl(erg['punkte'])} von {_zahl(erg['max'])} P.")
            aus.append(f"{i}. " + "; ".join(teile))
            typen = []
            for g in gens:
                s = pro_aufgabe.get(g) or {}
                titel = aufgaben.GENERATOREN.get(g, {}).get("titel", g).replace("Klausur-Stil: ", "")
                if s.get("versuche"):
                    typen.append(f"{titel}: {s['richtig']} von {s['versuche']} richtig")
                else:
                    nie_geuebt.append(titel)
            if len(gens) > 1 and typen:
                aus.append("   " + "; ".join(typen))

    # --- Themen ---
    themen = st.get("themen") or {}
    if themen:
        reihe = list(kl.get("themen") or []) if klausur_aktiv else []
        sortiert = sorted(themen.items(), key=lambda kv: (kv[1]["quote"], -kv[1]["versuche"]))
        aus += ["", "## Themen (Trefferquote der letzten 10 Versuche, schwächste zuerst)"]
        for name, t in sortiert:
            zusatz = "" if not reihe or name in reihe else " – nicht Klausurstoff"
            aus.append(f"- {name}: {t['quote']} % ({sum(t['letzte'])} von {len(t['letzte'])}); insgesamt {t['versuche']} Versuche, "
                       f"{t['richtig']} richtig{zusatz}")
        if reihe:
            ohne = [t for t in reihe if t not in themen]
            if ohne:
                aus.append(f"- Noch gar nicht geübt: {', '.join(ohne)}")

    # --- Fehler je Aufgabentyp ---
    gruppen: dict[str, dict] = {}
    for v in vs:
        quelle = q.quelle(v)
        key = f"quiz:{v.get('thema') or ''}" if quelle == "quiz" else v["aufgabe"]
        g = gruppen.setdefault(key, {"titel": f"Quizfragen {v.get('thema') or ''}".strip() if quelle == "quiz" else q.titel(v),
                                     "thema": v.get("thema", ""), "n": 0, "falsch": 0, "letzt_falsch": "", "danach": [0, 0]})
        g["n"] += 1
        if not v["richtig"]:
            g["falsch"] += 1
            g["letzt_falsch"] = v["zeit"]
            g["danach"] = [0, 0]
        elif g["letzt_falsch"]:
            g["danach"][0] += 1
            g["danach"][1] += 1
    mit_fehler = sorted((g for g in gruppen.values() if g["falsch"]), key=lambda g: (-g["falsch"] / g["n"], -g["falsch"], g["letzt_falsch"]))
    if mit_fehler:
        aus += ["", "## Fehler je Aufgabentyp (höchster Fehleranteil zuerst)"]
        for g in mit_fehler[:MAX_TYPEN]:
            seit = g["danach"]
            nachher = (f"; danach {seit[0]}-mal in Folge richtig" if seit[1] else "; seitdem nicht mehr geübt")
            aus.append(f"- {g['titel']}" + (f" [{g['thema']}]" if g["thema"] else "")
                       + f": {g['falsch']} von {g['n']} falsch, zuletzt falsch {_datum(g['letzt_falsch'])}{nachher}")
        if len(mit_fehler) > MAX_TYPEN:
            aus.append(f"- … und {len(mit_fehler) - MAX_TYPEN} weitere Aufgabentypen mit einzelnen Fehlern.")

    # --- Die letzten Fehler im Detail ---
    gesehen, details = set(), []
    for idx in range(len(vs) - 1, -1, -1):
        v = vs[idx]
        if v["richtig"] or not ("antwort" in v or v.get("fehler") or v.get("selbst")):
            continue
        key = (v["aufgabe"], v.get("seed"))
        if key in gesehen:
            continue
        gesehen.add(key)
        details.append(idx)
        if len(details) >= MAX_DETAILS:
            break
    if vs:
        aus += ["", "## Meine letzten Fehler im Detail (neueste zuerst)"]
    if vs and not details:
        aus.append("Noch keine gespeicherten Antworten. (Das Lernzentrum merkt sich die Antworten erst seit dem 8.12.2026; "
                   "ältere Fehler stehen oben nur als Anzahl.)")
    for nr, idx in enumerate(details, 1):
        v = vs[idx]
        quelle = q.quelle(v)
        kontext = "in der Probeklausur" if v.get("probeklausur") else {"quiz": "Quiz", "sheet": "Übungsblatt"}.get(quelle, "Übung")
        spaeter = [w for w in vs[idx + 1:] if w["aufgabe"] == v["aufgabe"]]
        danach = (f"Danach diesen Aufgabentyp {_mal(len(spaeter))} gerechnet, {sum(w['richtig'] for w in spaeter)} davon richtig."
                  if spaeter else "")
        aus.append("")
        aus += _detail(nr, v, q, kontext, danach)

    # --- Unsicher und nie geübt ---
    unsicher = [k for k, s in (st.get("blatt") or {}).items() if s == "unsicher"]
    if unsicher:
        aus += ["", "## Selbst als „unsicher“ markiert"]
        for aid in unsicher:
            a = q.sheet.get(aid)
            aus.append(f"- {a['_blatt']} – {a.get('titel', aid)}" + (f" [{a['thema']}]" if a.get("thema") else "") if a else f"- {aid}")
    if nie_geuebt:
        aus += ["", "## Klausur-Aufgabentypen, die ich noch nie geübt habe", *[f"- {t}" for t in dict.fromkeys(nie_geuebt)]]

    # --- Bitte an Claude ---
    aus += ["", "---"]
    if klausur_aktiv:
        aus.append("Bitte bereite mich damit gezielt auf die Klausur vor: Erkläre mir zuerst kurz die Denkfehler hinter meinen falschen "
                   "Antworten. Gib mir dann zu meinen schwächsten Themen Aufgaben im Stil der Klausur, eine nach der anderen und ohne "
                   "Lösung – ich schicke dir meinen Lösungsweg und du korrigierst ihn wie bei der Klausur. Sag mir am Ende, worauf ich mich "
                   "in der verbleibenden Zeit konzentrieren soll.")
    else:
        aus.append("Bitte hilf mir mit meinen Schwachstellen: Erkläre die Denkfehler hinter meinen falschen Antworten und gib mir zu den "
                   "schwächsten Themen passende Übungsaufgaben, eine nach der anderen und ohne Lösung – ich schicke dir meinen Lösungsweg.")
    return "\n".join(aus) + "\n"


def _zahl(x) -> str:
    x = float(x or 0)
    return str(int(x)) if x == int(x) else f"{x:.1f}".replace(".", ",")
