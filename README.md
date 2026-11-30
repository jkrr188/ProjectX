# ProjektX

Lokaler KI-Builder für **Websites**, **Python-** und **C-Programme**.
Du beschreibst in normaler Sprache, was du willst – ein lokales Modell über
[Ollama](https://ollama.com) schreibt den Code, und ProjektX zeigt ihn als
Live-Vorschau an (Web) oder führt ihn direkt aus (Python/C).
Jede Generierung wird als Version gespeichert, mit Verlauf und Rückgängig.

## Code-Playground

Im Ordner [`playground/`](playground/) liegt ein eigenständiger **Code-Playground**:
Code (z. B. von einer KI) links einfügen, rechts läuft die App – Python inklusive
numpy/pandas/matplotlib, tkinter, turtle und pygame sowie HTML, CSS, JavaScript,
React und TypeScript mit automatisch geladenen Libraries. Alles läuft im Browser.

```bash
python3 playground/serve.py
```

Mit **✨ KI** gibt es dort außerdem einen Chat-Assistenten und Inline-Vorschläge über dein lokales Ollama.

In ProjektX öffnet der Knopf **▶ Playground** den aktuellen Web- oder Python-Code
direkt dort. Details in [playground/README.md](playground/README.md).

## Voraussetzungen

- Python 3.10+
- [Ollama](https://ollama.com/download), lokal laufend, mit einem Modell:
  ```bash
  ollama pull qwen2.5-coder
  ```
- Für den C-Modus: `gcc` oder `clang` (unter Debian/Ubuntu `sudo apt install build-essential`)

## Start

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
PROJEKTX_MODEL=qwen2.5-coder python app.py
```

Dann <http://127.0.0.1:5000> öffnen.

## Modi

| Modus | Ergebnis | Anzeige |
|---|---|---|
| 🌐 Web | Eine komplette HTML-Seite (optional mit Tailwind, Alpine.js, Chart.js, Three.js) | Vorschau im Sandbox-iframe |
| 🐍 Python | Ein Python-3-Skript | Ausführen mit stdin und Zeitlimit |
| ⚙️ C | Eine C11-Datei | Kompilieren und ausführen |

Neue Modi kommen in `plugins.py` dazu, die Oberfläche baut sich daraus automatisch auf.

## Bessere Websites: Design-Stile und Inspiration

Im Web-Modus bekommt das Modell deutlich mehr als nur „bau eine Seite“:

- **Design-Stil:** Swiss/Minimal, Editorial, Dark Tech/SaaS, Neo-Brutalismus,
  Warm/Organisch, Luxus oder Verspielt. Jeder Stil bringt echte Google Fonts,
  eine Farbpalette als CSS-Variablen und konkrete Gestaltungsregeln mit.
  Bei „Automatisch“ sucht sich das Modell einen passenden Stil aus.
- **Qualitätsregeln gegen „AI-Look“:** echte Texte statt Floskeln, klare
  Typo-Hierarchie, abwechslungsreiche Layouts, keine Emoji-Icons, keine
  lila Verläufe. Das Modell schreibt zuerst einen kurzen Design-Brief als
  HTML-Kommentar und baut dann genau den.
- **Bibliotheken:** echte Fotos (Picsum), Lucide-Icons, GSAP für
  Scroll-Animationen, dazu Tailwind, Alpine.js, Chart.js und Three.js.
- **Inspiration:** Trag eine Webseite ein (z. B. `linear.app`). ProjektX lädt
  sie, fasst Aufbau, Schriften und Farben zu einem kurzen Steckbrief zusammen
  und gibt ihn dem Modell als Vorlage – ohne Texte oder Marke zu kopieren.
  Lokale und private Adressen werden blockiert.

Neue Stile kommen in `design.py` dazu.

Wie gut das Ergebnis wird, hängt stark vom Modell ab. Für Websites lohnt sich
ein Code-Modell mit mindestens 14B Parametern (z. B. `qwen2.5-coder:14b` oder
`qwen2.5-coder:32b`) und ein größeres Kontextfenster
(`PROJEKTX_NUM_CTX=32768`), falls dein RAM/VRAM das hergibt.

## Konfiguration

| Variable | Standard | Bedeutung |
|---|---|---|
| `PROJEKTX_MODEL` | `qwen2.5` | Modellname aus `ollama list` |
| `PROJEKTX_NUM_CTX` | `16384` | Kontextfenster (mehr = mehr RAM/VRAM) |
| `PROJEKTX_TEMPERATURE` | `0.4` | Kreativität des Modells |
| `PROJEKTX_PORT` | `5000` | Port des Servers |
| `PROJEKTX_DEBUG` | – | `1` für den Flask-Debugmodus |
| `PROJEKTX_RUN_TIMEOUT` | `10` | Zeitlimit beim Ausführen in Sekunden |
| `PROJEKTX_WORKSPACE` | `./workspace` | Wo die Versionen gespeichert werden |
| `PROJEKTX_ALLOWED_HOSTS` | – | Weitere erlaubte Hostnamen, kommagetrennt |
| `PROJEKTX_PLAYGROUND_URL` | `http://127.0.0.1:8000/` | Adresse des Code-Playgrounds |

## Projektstruktur

```
app.py            Flask-Server, Weboberfläche und API
nlp_processor.py  Anbindung an Ollama, Code aus der Antwort extrahieren
plugins.py        Modi (Web/Python/C), System-Prompts, Bibliotheken
design.py         Design-Stile und Qualitätsregeln für den Web-Modus
inspiration.py    Design-Steckbrief von einer echten Webseite erstellen
runner.py         Python/C ausführen mit Zeitlimit
workspace.py      Versionen und Verlauf pro Modus
templates/        HTML der Oberfläche (index.html)
static/           JavaScript und CSS der Oberfläche
playground/       Eigenständiger Code-Playground (läuft komplett im Browser)
```

## Sicherheit

**Generierter Python- und C-Code läuft ohne Sandbox mit deinen Benutzerrechten.**
Deshalb lauscht der Server nur auf `127.0.0.1`, die API nimmt nur
JSON-Anfragen mit eigenem Header an, und Anfragen mit fremdem `Host`-Header
werden abgelehnt (Schutz gegen DNS-Rebinding). Den Server nicht ins Netz
freigeben.
