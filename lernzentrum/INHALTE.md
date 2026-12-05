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
