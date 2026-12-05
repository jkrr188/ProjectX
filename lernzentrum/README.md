# Lernzentrum

Übungs-App für die Uni – **üben statt lesen**. Für jedes Fach gibt es unendlich viele
Rechenaufgaben mit Lösungsweg, Sheet-Aufgaben mit gestuften Tipps, Karteikarten,
Quiz, interaktive Werkzeuge und einen KI-Tutor, der dein Skript kennt.

Aktuelle Fächer: **NRLA** · **Analysis** · **ISP (C)** · **Automata Theory**

Aussehen: dunkel und ruhig wie ein Streamingdienst – oben die nächste Klausur mit Countdown, darunter Reihen aus Kacheln
für Klausuraufgaben, Lernplan, Trainer und Fächer. Gebaut für Laptop und großen Bildschirm. Antworten zum Ankreuzen
(Tasten 1–9, Enter, T für Tipp, L für Lösung, ? für alle Kürzel), Rundenende nach 10 Aufgaben.

## Starten

### Per Doppelklick (Linux)

Einmal im Terminal, im Ordner des Repos:

```bash
python3 lernzentrum/starten.py --verknuepfung
```

Danach liegt **Lernzentrum** im App-Menü und auf dem Schreibtisch (per Rechtsklick lässt es sich
ans Dock heften). Ein Klick darauf

- richtet beim allerersten Mal die Python-Pakete ein (`.venv/`, etwa eine Minute),
- startet den Server und – falls installiert und noch nicht aktiv – Ollama,
- öffnet das Lernzentrum als eigenes Fenster ohne Adressleiste (mit Chrome oder Chromium; sonst als Tab im normalen Browser).

Fenster schließen beendet auch den Server. Rechtsklick aufs Symbol bietet außerdem „Neueste Version holen und starten“
(`git pull`, dann Start) und „Lernzentrum beenden“. Geht etwas schief, erscheint ein Dialog; Einzelheiten stehen in
`daten/start.log`. Wenn du den Ordner verschiebst, den Befehl oben noch einmal ausführen.

Das eigene Fenster hat ein eigenes Browser-Profil: Das KI-Modell wählst du dort einmal neu aus, dein Lernfortschritt
liegt wie immer in `daten/` und ist überall derselbe.

### Von Hand

```bash
cd lernzentrum
```

```bash
pip install -r requirements.txt
```

```bash
python app.py
```

Dann <http://127.0.0.1:5100> öffnen. Für die C-Aufgaben braucht es `gcc`
(`sudo apt install build-essential`). Die KI-Funktionen sind optional und nutzen
[Ollama](https://ollama.com) – unten links das Modell wählen (z. B. `ollama pull qwen2.5:7b`).

## Was es gibt

| Bereich | Was du machst |
|---|---|
| 🎓 **Klausur** | (wenn eine Prüfung eingetragen ist) Countdown, Probeklausur mit Timer und Teilpunkten, Beweis-, Konvergenz- und Logik-Trainer, Lernplan mit automatischem Abhaken, Randnotizen fürs Skript. |
| 🎯 **Üben** | Zufallsaufgaben pro Thema mit automatischem Check, Tipps und komplettem Rechenweg. „Gemischt üben“ bevorzugt deine schwachen Themen. |
| 📝 **Sheets** | Blatt-Modus fürs Wochenblatt: Status je Aufgabe, Kreuzerl-Liste, passende Zusatzübungen; Lösung erst nach eigenem Versuch. Aufgaben aus Übungsblättern: Rechnungen (automatisch geprüft), Beweise (Selbstkontrolle + KI-Feedback), C-Code mit Tests, Automaten, Regex. |
| 🃏 **Karten** | Definitionen und Sätze mit Wiederholung im Abstand (Leertaste umdrehen, 1–4 bewerten). |
| ❓ **Quiz** | Multiple Choice mit Erklärung. |
| 🛠 **Werkzeuge** | Matrix-Werkstatt (Gauß, det, Inverse, LU mit Rechenweg, eigene Zeilenumformungen), Automaten-Werkstatt (Editor, Wort simulieren, NFA→DFA, Minimieren, Regex→Automat), C-Werkstatt mit AddressSanitizer, Funktionsplotter mit Tangente und Newton-Schritten. Analysis-Visualisierer: ε-Band (N(ε) live, prüft deine Abschätzung C/n), Spinnweb für rekursive Folgen, Reihen-Labor (Partialsummen, Quotient, Wurzel) – auch direkt unter passenden Aufgaben. |
| 📄 **Unterlagen** | Angaben, Lösungen und Skript als PDF ansehen; Skripte und Sheets hochladen, durchsuchen (mit Seitenzahl). |
| 🤖 **KI-Tutor** | Chat mit deinem lokalen Modell. Es sucht im Skript, rechnet exakt (sympy), führt C aus und holt garantiert richtige Übungsaufgaben. |

Beweise übst du im **Beweis-Trainer** Schritt für Schritt (Induktionsanfang, -behauptung, -schritt mit IV;
ε-N-Beweise mit Abschätzung und N(ε)) – jeder Schritt wird sofort geprüft. Im **Konvergenz-Trainer** wählst du
das Kriterium, rechnest die Kenngröße aus und entscheidest – auch Fallen wie „Quotient = 1, keine Aussage“ werden erklärt.

Antworten werden **mathematisch** geprüft: `2x*cos(x^2)` und `2*cos(x**2)*x` sind gleich,
Stammfunktionen werden abgeleitet, Automaten und Regex über Sprach-Äquivalenz – bei
falschen Antworten bekommst du ein **Gegenbeispiel-Wort**. C-Code läuft mit
AddressSanitizer: Überläufe, Use-after-free und Speicherlecks werden erkannt und erklärt.

## Skripte und Sheets hochladen

**Am besten über GitHub** – dann hat Claude sie in jeder Session und kann daraus Aufgaben bauen:

1. Auf GitHub in den Ordner `lernzentrum/faecher/<fach>/material/skript/` (bzw. `sheets/`, `notizen/`) gehen.
2. „Add file“ → „Upload files“, PDFs reinziehen, committen.
3. Claude bitten: *„Ich habe Blatt 4 in NRLA hochgeladen, mach daraus Übungen.“*

Alternativ im Lernzentrum unter **📄 Unterlagen** hochladen – die Dateien landen im selben
Ordner auf deinem Rechner (zum Teilen mit Claude dann committen und pushen).

Ordner der Fächer: `nrla`, `analysis`, `isp`, `automaten`.

## Neue Inhalte

- **Claude** schreibt neue Sheet-Aufgaben, Karteikarten und Quizfragen als JSON in
  `faecher/<fach>/` und neue Aufgaben-Generatoren in `lernlib/aufgaben.py`.
  Das Format steht in [INHALTE.md](INHALTE.md).
- **Die lokale KI** kann unter 📝 Sheets → „Neue Aufgabe von der lokalen KI“ Aufgaben
  entwerfen. Sie sucht dafür im Material und rechnet mit den Werkzeugen nach;
  gespeicherte Entwürfe landen in `faecher/<fach>/aufgaben/ki-erstellt.json`.

Neues Fach: Ordner `faecher/<id>/` mit `fach.json` anlegen (siehe INHALTE.md) – die App zeigt es automatisch.

## Tests

```bash
python tests/test_lernlib.py
python tests/test_starten.py
```

Prüft alle Generatoren (Lösung wird angenommen, Unsinn abgelehnt) und alle Inhalte
(Musterlösungen bestehen, C-Vorlagen scheitern).

## Aufbau

```
app.py              Flask-Server (nur lokal erreichbar)
starten.py          Doppelklick-Starter: Server, Ollama und Fenster in einem Schritt
lernlib/            die Lern-Bibliothek – exakt rechnen, prüfen, erzeugen
  aufgaben.py       alle Aufgaben-Generatoren (Register)
  pruefen.py        Antworten prüfen
  linalg.py         Gauß, det, Inverse, LU … mit Rechenweg (Brüche)
  numerik.py        IEEE-754, Newton, Bisektion, Interpolation, Quadratur
  analysis.py       Ableitung, Grenzwert, Reihen, Taylor, Term-Vergleich
  automaten.py      DFA/NFA, Regex, Potenzmenge, Minimierung, Äquivalenz
  logik.py          Aussagenlogik, Wahrheitstafeln, Normalformen, Mengengleichungen
  reihen.py         Konvergenzkriterien und Reihen-Familien (Konvergenz-Trainer)
  c_lab.py          C mit gcc + AddressSanitizer
  material.py       Upload, PDF-Text, Suche
  srs.py            Karteikarten-Wiederholung, Fortschritt
  ki.py             Ollama mit Werkzeugen
faecher/<fach>/     fach.json, karten.json, quiz.json, aufgaben/*.json, material/
static/             Oberfläche (HTML, CSS, JS-Module)
daten/              dein Fortschritt und Cache (nicht im Repo)
tests/              Tests
```
