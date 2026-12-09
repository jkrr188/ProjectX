# Inhalte erstellen – Formate

Für Claude, die lokale KI und dich: So sehen die Dateien eines Fachs aus.
Nach jeder Änderung `python tests/test_lernlib.py` laufen lassen.

## `faecher/<id>/fach.json`

```json
{
  "id": "nrla", "name": "NRLA", "langname": "Numerisches Rechnen und Lineare Algebra",
  "icon": "🧮", "farbe": "#22c55e", "beschreibung": "…",
  "themen": ["Lineare Gleichungssysteme", "Matrizen"],
  "werkzeuge": ["matrix", "plotter"]
}
```

Werkzeuge: `matrix`, `automat`, `c`, `plotter`.

### Klausur, Lernplan, Randnotizen (optional)

Steht eine Prüfung an, bekommt `fach.json` zusätzlich einen Block `klausur` – dann erscheint der Tab
**🎓 Klausur** (bis zum Datum als Start-Tab) mit Countdown, Probeklausur, Trainern, Lernplan und Randnotizen.
Im Üben-Tab stehen die Klausurthemen dann oben.

```json
"klausur": {
  "titel": "Analysis-Klausur: Kapitel 0–2", "datum": "2026-12-09", "dauer": 90,
  "stoff": "Kapitel 0–2 …", "hilfsmittel": "Skript",
  "themen": ["Logik und Mengen", "Reihen"],
  "bloecke": [
    {"titel": "Logik", "punkte": 6, "generatoren": ["ana.normalform", "ana.verneinung"]},
    {"titel": "Richtig oder falsch?", "punkte": 4, "quiz": 4}
  ],
  "kurzcheck": {"titel": "Kurzchecks, schwer", "link": "#/fach/analysis/ueben/ana.kurzcheck", "text": "…"},
  "trainer": [{"titel": "Konvergenz-Trainer", "gruppe": "Folgen und Reihen", "text": "…", "link": "#/fach/analysis/ueben/ana.konvergenz"}]
},
"lernplan": {"titel": "Lernplan", "tage": [
  {"datum": "2026-12-05", "titel": "Kapitel 0", "aufgaben": [
    {"text": "Blatt 1 durcharbeiten", "link": "#/fach/analysis/sheets/ana-b1-1", "sheet": "ana-b1-"},
    {"text": "Verneinen – 5 richtig", "link": "#/fach/analysis/ueben/ana.verneinung", "generator": "ana.verneinung", "ziel": 5},
    {"text": "Probeklausur schreiben", "link": "#/fach/analysis/klausur/start", "probeklausur": true}
  ]}
]},
"randnotizen": [{"seite": "S. 2", "wo": "Subjunktion", "text": "¬(A→B) ⇔ A ∧ ¬B"}]
```

Ein Lernplan-Tag kann statt `aufgaben` auch `bloecke` haben – dann erscheint er an diesem Tag als **„Dein Plan für heute“**
auf der Startseite und im Klausur-Tab, Blöcke nebeneinander, der erste offene Block gelb hervorgehoben:

```json
{"datum": "2026-12-08", "titel": "…", "bloecke": [
  {"titel": "Beweise", "zeit": "bis ca. 16:00", "fuer": "Klausuraufgabe 1 und 4", "aufgaben": [
    {"text": "Grenzwert per Definition im Klausur-Stil", "link": "#/fach/analysis/ueben/ana.kl_eps", "generator": "ana.kl_eps", "ziel": 2},
    {"text": "Betragsungleichung aus Blatt 1", "link": "#/fach/analysis/sheets/ana-b1-2", "aufgabe": "ana-b1-2"},
    {"text": "Ergebnis kopieren und Claude schicken", "bericht": true},
    {"text": "10 Minuten Pause", "pause": true}
  ]}
]}
```

Im Tagesplan zählt nur, was **heute** richtig war – mit `"ab": "15:50"` an einem Block nur, was heute ab dieser Uhrzeit
richtig war (für einen Plan, der mitten am Tag neu getaktet wird). Bekommt der Tag dabei `"fassung": 2`, fängt das Abhaken von Hand
neu an, statt alte Häkchen auf neue Punkte zu übertragen. `aufgabe` (eine Sheet-Aufgabe) hakt sich ab, sobald sie heute richtig ist,
`bericht` zeigt den Kopier-Knopf für Claude, `pause` ist leise gesetzt. `#/fach/<id>/klausur/randnotizen` springt zu den Randnotizen.

Probeklausur: pro Block wird ein zufälliger Generator gezogen (bzw. `quiz` Fragen aus den Klausurthemen).
Lernplan-Punkte mit `generator` (auch Liste) + `ziel` haken sich nach so vielen richtigen Aufgaben ab,
`sheet` (ID-Präfix) nach Bearbeitung aller passenden Sheet-Aufgaben, `probeklausur` nach der ersten Probeklausur.
Mehrere Generatoren in einem Link mit Komma trennen: `#/fach/analysis/ueben/ana.induktion,ana.teilbarkeit`.

## `karten.json` (Karteikarten)

```json
[{"id": "nrla-001", "thema": "Matrizen", "vorne": "Frage mit $LaTeX$", "hinten": "Antwort"}]
```

IDs niemals ändern (sonst geht der Lernstand der Karte verloren) – neue Karten hinten anhängen.

## `quiz.json`

```json
[{"id": "nrla-q001", "thema": "…", "frage": "…", "optionen": ["A", "B", "C"], "richtig": [1], "erklaerung": "…"}]
```

## `aufgaben/<name>.json` (Sheet-Aufgaben)

```json
{
  "titel": "Blatt 4", "quelle": "material/sheets/blatt4.pdf",
  "aufgaben": [
    {
      "id": "nrla-b4-1", "titel": "…", "thema": "…",
      "frage": "Markdown mit $LaTeX$ und ```c Code```",
      "tipps": ["Tipp 1", "Tipp 2", "Tipp 3"],
      "loesung": "Musterlösung (Markdown/LaTeX)",
      "check": {"typ": "zahl", "wert": "3/4"}
    }
  ]
}
```

Optional `"abgabe": "2026-12-11"` (Termin der Übung) – das Blatt mit dem nächsten Termin steht im Sheets-Tab oben als
„aktuelles Blatt“. Im Blatt-Modus setzt man je Aufgabe den Status (offen / gelöst / unsicher / kann ich vorrechnen →
Kreuzerl-Liste); die Musterlösung öffnet sich erst nach einem eigenen Versuch (Antwort geprüft, Ansatz geschrieben oder
alle Tipps genutzt). Deshalb: **immer 2–3 gestufte Tipps** und wo möglich einen automatischen Check angeben.

Dateinamen-Vorschlag: `blatt04.json`, `skript-kapitel3.json`. Aufgaben-IDs müssen pro Fach eindeutig sein.

### Prüf-Typen (`check`)

| typ | Angabe | Eingabe in der App |
|---|---|---|
| `zahl` | `"wert": "3/4"` (optional `"toleranz": 1e-4`) | Feld; Brüche, `sqrt(2)`, `pi`, `oo` |
| `vektor` | `"werte": ["1", "-2"]` | ein Feld pro Komponente (`"eingabe": {"labels": ["x","y"]}`) |
| `menge` | `"werte": ["2", "3"]` | Reihenfolge egal |
| `matrix` | `"werte": [["1","0"],["0","1"]]` | Matrix-Gitter |
| `matrizen` | `"matrizen": {"L": [[…]], "U": [[…]]}` | mehrere Gitter |
| `ausdruck` | `"wert": "2*x*cos(x**2)"` | Term (mathematisch gleich reicht) |
| `stammfunktion` | `"f": "x*exp(x)"` | Term, geprüft über F' = f |
| `auswahl` | `"richtig": [0]` + `"eingabe": {"typ": "auswahl", "optionen": [...], "mehrfach": false}` | Knöpfe |
| `felder` | `"felder": {"name": "wert"}` + `"eingabe": {"typ": "felder", "felder": [{"name": …, "label": …}]}` | mehrere Felder |
| `automat` | `"referenz": {Automat}`, `"nur_dfa": true` | Automaten-Editor |
| `regex` | `"referenz": {Automat}` | Regex-Feld |
| `c` | `"tests": "int main(void) { … CHECK(…); TESTS_FERTIG(); }"` + `"vorlage"` + `"loesung_code"` | C-Editor |
| `selbst` | – | Textfeld, Selbstkontrolle, KI-Feedback (für Beweise) |
| `terme` | `"felder": {"q": "x**2+1", "r": "3"}` + `"eingabe": {"typ": "felder", …}` | mehrere Terme, je mathematisch gleich |
| `intervall` | `"wert": "Union(Interval(-2, 0), FiniteSet(1))"` | Lösungsmenge: `(-oo, -2) ∪ [3; oo)`, `]1;3[`, `{1}`, `∅` |
| `logik` | `"tafel": "WWFFWFWF", "variablen": ["A","B","C"]` | jede Formel mit dieser Wahrheitstafel (¬ ∧ ∨ → ↔ bzw. ! & \| -> <->) |
| `schranke` | `"term": "-17/(4*n+10)"` (optional `"potenz": 0`) | Konstante C mit \|term\| ≤ C/n für alle n ≥ 1 |
| `n_von_eps` | `"folge": "(3*n-1)/(2*n+5)", "grenzwert": "3/2"` | N(ε) mit \|aₙ − a\| < ε für n > N(ε) (`eps` für ε) |
| `schritte` | `"teile": [check, check, …]` + oberste Ebene `"teile": [{frage, eingabe, erklaerung, loesung}]` | geführte Aufgabe, Schritt für Schritt (Beweis-Trainer) |
| `konvergenz` | von `lernlib.reihen.bewerten(...)` erzeugt | Konvergenz-Trainer: Kriterium → Kenngröße → Ergebnis |

Für Tests kann jede Prüf-Angabe ein `"beispiel"` mit einer richtigen Antwort enthalten (Pflicht bei `schranke`, `n_von_eps`).
Eine Wahrheitstafel o. Ä. unter der Frage zeigt `"tabelle_frage": [[Kopf…], [Zeile…]]`, in der Lösung `"tabelle"`.

Geführte Aufgaben am einfachsten aus der lernlib bauen: `aufgaben.induktions_aufgabe(term, f, n0, "sum"|"prod")`,
`aufgaben.teilbarkeits_aufgabe(f, d, c)`, `aufgaben.eps_n_aufgabe(a_n)`; Reihen für den Konvergenz-Trainer mit
`reihen.bewerten(tex, "absolut"|"bedingt"|"divergent", term=…, p=…, c=…, quotient=…, wurzel=…, …)`.

Automat-Format: `{"zustaende": [...], "alphabet": ["a","b"], "start": "q0", "akzeptierend": [...], "uebergaenge": [{"von": "q0", "zeichen": "a", "nach": "q1"}]}`

C-Tests: Makros `CHECK(bedingung, "text %d", wert)`, `CHECK_EQ_INT(ist, soll, "name")`,
`CHECK_EQ_STR(ist, soll, "name")`, am Ende `TESTS_FERTIG();`. Kompiliert wird mit
`-Wall -Wextra -fsanitize=address,undefined`; Lecks zählen als Fehler.

## Aufgaben-Generatoren (`lernlib/aufgaben.py`)

```python
@generator("nrla.meins", "nrla", "Thema", "Titel", stufe=2)
def _meins(rng):
    """Kurzbeschreibung (erscheint in der App)."""
    ...                      # rng = random.Random – nur damit würfeln!
    return {"frage": …, "eingabe": {…}, "check": {…}, "loesung": …, "schritte": [{"text": …, "tex": …}], "tipps": [...]}
```

Rechnen immer mit der lernlib (Brüche, sympy), nie mit float-Rundungen.
Der Test `test_generatoren` prüft automatisch, dass die eigene Lösung angenommen wird.
