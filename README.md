# ProjektX

Lokaler KI-Builder für **Websites**, **Python-** und **C-Programme**.
Du beschreibst in normaler Sprache, was du willst – ein lokales Modell über
[Ollama](https://ollama.com) schreibt den Code, und ProjektX zeigt ihn als
Live-Vorschau an (Web) oder führt ihn direkt aus (Python/C).
Jede Generierung wird als Version gespeichert, mit Verlauf und Rückgängig.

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

## Projektstruktur

```
app.py            Flask-Server, Weboberfläche und API
nlp_processor.py  Anbindung an Ollama, Code aus der Antwort extrahieren
plugins.py        Modi (Web/Python/C), System-Prompts, Bibliotheken
runner.py         Python/C ausführen mit Zeitlimit
workspace.py      Versionen und Verlauf pro Modus
templates/        HTML der Oberfläche (index.html)
static/           JavaScript und CSS der Oberfläche
```

## Sicherheit

**Generierter Python- und C-Code läuft ohne Sandbox mit deinen Benutzerrechten.**
Deshalb lauscht der Server nur auf `127.0.0.1`, die API nimmt nur
JSON-Anfragen mit eigenem Header an, und Anfragen mit fremdem `Host`-Header
werden abgelehnt (Schutz gegen DNS-Rebinding). Den Server nicht ins Netz
freigeben.
