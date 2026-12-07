# ProjectX

Sammel-Repo für meine Projekte – **ein Ordner pro Projekt**, damit nicht jedes Projekt ein eigenes Repo braucht.

| Projekt | Ordner | Was es ist | Start |
|---|---|---|---|
| 🎓 **Lernzentrum** | [`lernzentrum/`](lernzentrum/) | Übungs-App für die Uni (NRLA, Analysis, ISP, Automata Theory): Aufgaben mit Lösungsweg, Karteikarten, Werkzeuge, KI-Tutor | Doppelklick aufs Symbol (einmalig `python3 lernzentrum/starten.py --verknuepfung`) oder `cd lernzentrum && python app.py` → <http://127.0.0.1:5100> |
| ▶️ **Code-Playground** | [`playground/`](playground/) | Python, HTML/CSS/JS, React und TypeScript direkt im Browser ausführen – inkl. tkinter, pygame, KI-Assistent | `python3 playground/serve.py` → <http://127.0.0.1:8000> |
| 🧭 **Lerntyp-Test** | [`lerntyp-test/`](lerntyp-test/) | Fragebogen zu Lernvorlieben und -gewohnheiten: Profil, Erklär-Hinweise und Klausur-Tipps, Ergebnis als `lerntyp.json` | `python3 lerntyp-test/serve.py` → <http://127.0.0.1:8100> |
| 🚩 **CTF-Werkbank** | [`ctf-werkbank/`](ctf-werkbank/) | Desktop-App für CTFs: Ziele mit Notizen (OverTheWire, TryHackMe …), eingebautes Terminal für SSH und Netcat, Portscan mit nmap, Kodier-Werkzeuge | Doppelklick aufs Symbol (einmalig `python3 ctf-werkbank/starten.py --verknuepfung`) oder `python3 ctf-werkbank/starten.py` |
| 🧟 **Schacht 9** | [`schacht-9/`](schacht-9/) | Zombie-Survival-Shooter (Godot 4.7) im Forschungsbunker: Pistole mit Trefferfeedback, modernes Licht, Zombie-Ziele; als Linux-App mit Symbol | `python3 schacht-9/bauen.py`, dann `python3 schacht-9/build/schacht-9/installieren.py` |
| 🧩 **Claude-Mods** | [`claude-mods/`](claude-mods/) | Eigene Mods für Claude Code, z. B. die Ladeleiste (Fortschritt über der Eingabe) | `.plugin`-Datei in Claude.ai speichern oder `claude --plugin-dir claude-mods/ladeleiste` |
| ✨ **App-Generator (ProjektX)** | [`app-generator/`](app-generator/) | Lokaler KI-Builder für Websites, Python- und C-Programme mit Ollama | `cd app-generator && python app.py` → <http://127.0.0.1:5000> |

Jedes Projekt hat eine eigene README mit allen Details.

## Neues Projekt anlegen

1. Neuen Ordner im Hauptverzeichnis anlegen, z. B. `mein-projekt/` (Kleinbuchstaben, Bindestriche).
2. Darin eine `README.md` (was ist es, wie startet man es) und – falls Python – eine eigene `requirements.txt`.
3. Das Projekt oben in die Tabelle eintragen.

Projekte sind unabhängig voneinander: eigene Abhängigkeiten, eigene Ports, keine gemeinsamen Imports.
Persönliche Daten (Fortschritt, Caches, generierte Dateien) kommen in die `.gitignore`.

## Voraussetzungen

- Python 3.10+
- für C-Übungen bzw. den C-Modus: `gcc` (`sudo apt install build-essential`)
- für KI-Funktionen (optional): [Ollama](https://ollama.com) mit einem Modell, z. B. `ollama pull qwen2.5-coder`
