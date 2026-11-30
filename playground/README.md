# Code-Playground

Code einfügen, ausführen, fertig – direkt im Browser, ohne etwas zu installieren.
Links ist der Editor, rechts läuft die App bzw. das Programm.

## Starten

```bash
python3 playground/serve.py
```

Öffnet <http://127.0.0.1:8000>. Alternativ geht jeder statische Webserver,
z. B. `python3 -m http.server -d playground`. Direkt per Doppelklick
(`file://`) geht es nicht, weil Browser dort keine ES-Module laden.

Die Seite ist komplett statisch und kann auch über GitHub Pages o. Ä.
gehostet werden.

## Was geht?

| Sprache | Wie | Libraries |
|---|---|---|
| **Python** | [Pyodide](https://pyodide.org) (Python 3.14 als WebAssembly) | `import` reicht: numpy, pandas, matplotlib, scipy, scikit-learn, requests, Pillow, … werden automatisch geladen, reine Python-Pakete kommen von PyPI |
| **tkinter** | im Browser nachgebaut, Fenster erscheinen rechts | Widgets, ttk, Canvas, Menüs, messagebox, Events, `after()` |
| **turtle** | im Browser nachgebaut, mit Animation | Formen, Füllungen, Text, Tastatur/Maus, Timer |
| **pygame** | pygame-ce auf einem Canvas | Spielschleifen mit `while True` laufen flüssig |
| **HTML / CSS** | sandboxed iframe | Tailwind wird bei Bedarf automatisch eingebunden |
| **JavaScript** | sandboxed iframe | `import x from "paket"` lädt npm-Pakete über esm.sh, `require()` wird umgewandelt |
| **React (JSX/TSX)** | Babel im Browser | Komponenten werden automatisch angezeigt, Tailwind und lucide-react gehen |
| **TypeScript** | Babel im Browser | Typen werden entfernt, dann läuft es wie JS |

Weitere Funktionen:

- **Sprache wird automatisch erkannt**, kann aber auch fest gewählt werden.
- **Code aus dem Chat einfügen:** ```` ```python ```` -Fences und Erklärtext drumherum werden beim Einfügen entfernt.
- **`input()`** fragt über ein Eingabefeld in der Konsole, **`time.sleep()`** pausiert wirklich.
- **Stopp** (oder <kbd>Esc</kbd>) beendet auch Endlosschleifen mit `sleep`, `input` oder pygame.
- **Teilen:** Menü → „Link kopieren“ packt den Code komprimiert in die URL.
- **Dateien öffnen** per Menü oder Drag & Drop, **Herunterladen** mit <kbd>Strg</kbd>+<kbd>S</kbd>.
- Der Code wird im Browser gespeichert und ist beim nächsten Öffnen wieder da.

## KI-Assistent (wie Copilot)

Der Playground spricht direkt mit deinem lokalen [Ollama](https://ollama.com) – ohne eigenen Server.

1. Ollama starten und ein Code-Modell laden, z. B. `ollama pull qwen2.5-coder`.
2. Oben im **Modell-Slot** das Modell wählen (die Liste zeigt alle installierten Modelle, der Punkt zeigt, ob Ollama erreichbar ist).
3. **✨ KI** (oder <kbd>Strg</kbd>+<kbd>I</kbd>) öffnet den Chat. Der Assistent sieht deinen aktuellen Code.
4. Unter jeder Antwort mit Code: **Übernehmen**, **Übernehmen & ▶** (gleich ausführen), **An Cursor**, **Kopieren**.
5. Schnell-Knöpfe: *Erklären*, *Fehler beheben* (schickt die Fehler aus der Konsole mit), *Verbessern*, *Kommentieren*.
6. In den Einstellungen (⚙) gibt es **Inline-Vorschläge**: graue Vervollständigung beim Tippen, <kbd>Tab</kbd> übernimmt.

Läuft der Playground nicht auf `localhost`/`127.0.0.1` (z. B. über GitHub Pages), muss Ollama die Adresse
erlauben: `OLLAMA_ORIGINS="https://deine-seite.example" ollama serve`.

## Demos

Unter **Beispiele** gibt es Demos, die zeigen, was im Browser alles geht:

| Demo | Sprache |
|---|---|
| 🏎️ Neon Racer – 3D-Rennspiel (Standard beim ersten Öffnen) | JavaScript + three.js |
| 🚀 Space Shooter mit Explosionen und Power-ups | Python + pygame |
| 🌌 Galaxie aus 100.000 Sternen | JavaScript + three.js |
| 🔮 Shader-Kunst: flüssiges Metall (Raymarching) | JavaScript + WebGL |
| 🌀 Mandelbrot-Zoom | Python + numpy + pygame |
| 🐦 Vogelschwarm (Boids) | Python + numpy + pygame |
| 🎹 Synthesizer mit Demo-Song und Visualizer | JavaScript + Web Audio |
| 📚 Basics: input(), numpy-Plot, tkinter-Rechner | Python |

Der Code der Demos liegt in [`demos/`](demos/).

## Grenzen

- `input()`, `time.sleep()` und pygame-Spielschleifen brauchen **Chrome oder Edge**
  (dort kann Python per JSPI pausieren). In anderen Browsern fragt `input()`
  über einen Dialog und Schleifen laufen ohne Pause.
- tkinter und turtle sind **Nachbauten** – typische Programme laufen, aber nicht
  jedes Detail verhält sich exakt wie das echte Tk.
- Python-Pakete mit eigenem C-Code laufen nur, wenn Pyodide sie mitbringt
  (das sind viele: numpy, pandas, scipy, scikit-learn, opencv, …).
- Kein Zugriff auf Dateien deines Rechners; Node.js-Module wie `fs` gibt es im Browser nicht.
- Python läuft im Hauptthread: eine Endlosschleife **ohne** `sleep`/`input` friert
  den Tab ein (dann Tab neu laden).
- Beim ersten Start werden Python (~10 MB) und ggf. Pakete aus dem Internet geladen,
  danach kommen sie aus dem Browser-Cache.

## Aufbau

```
index.html          Seite
style.css           Aussehen (inkl. Look der tkinter-Fenster)
serve.py            kleiner lokaler Server
js/main.js          Editor, Konsole, Layout, Teilen, Tastenkürzel
js/detect.js        Spracherkennung, Code-Fences entfernen
js/web.js           HTML/CSS/JS/JSX/TS -> Dokument fürs iframe (Import Map, Babel, Tailwind)
js/python.js        Pyodide laden, Pakete installieren, ausführen, stoppen
js/examples.js      Liste der Demos (Code liegt in demos/)
js/complete.js      Autovervollständigung
js/assistant.js     KI-Assistent (Chat + Inline-Vorschläge über Ollama)
demos/              Code der Demos und Basics
py/_px.py           Brücke: input(), sleep(), matplotlib, pygame, Stopp
py/tkinter/         tkinter-Nachbau (inkl. ttk, messagebox, …)
py/turtle.py        turtle-Nachbau
```
