# Hinweise für Claude

Monorepo: ein Ordner pro Projekt (`lernzentrum/`, `playground/`, `app-generator/`, `lerntyp-test/`, `ctf-werkbank/`, `schacht-9/`). Projekte sind
unabhängig – keine Imports zwischen den Ordnern. Neue Projekte bekommen einen eigenen Ordner und
einen Eintrag in der Tabelle der Haupt-`README.md`.

Sprache: Oberfläche, Kommentare, Commit-Nachrichten und Antworten auf **Deutsch**.

## Lernzentrum (`lernzentrum/`)

Übungs-App für die Uni-Fächer. Fach-Ordner: `faecher/nrla` (Numerisches Rechnen und Lineare
Algebra), `faecher/analysis`, `faecher/isp` (C: malloc/realloc, Zeiger, Strings, Structs),
`faecher/automaten` (Automata Theory).

Der Nutzer lädt Skripte und Übungsblätter nach `faecher/<fach>/material/{skript,sheets,notizen}/` hoch.
Wenn er neues Material erwähnt oder nach Übungen fragt:

1. Das Material lesen (PDFs mit dem Read-Tool, Seitenbereiche angeben).
2. Daraus **praxisnahe** Inhalte erstellen – Fokus auf Üben, keine Lesetexte:
   - Sheet-Aufgaben nach `faecher/<fach>/aufgaben/<blatt>.json` (Format: `INHALTE.md`), mit gestuften
     Tipps, Musterlösung und – wo möglich – automatischem Check (`zahl`, `ausdruck`, `matrix`, `c`, `automat`, `regex` …).
     Notation und Bezeichnungen aus dem Skript übernehmen; `quelle` auf die Datei setzen.
   - Karteikarten (`karten.json`, neue Karten hinten anhängen, IDs nie ändern) und Quizfragen (`quiz.json`).
   - Für wiederkehrende Rechenaufgaben einen Generator in `lernlib/aufgaben.py` (immer mit lernlib/sympy rechnen).
3. `python tests/test_lernlib.py` ausführen – muss grün sein.
4. Bei neuen Themen `themen` in `fach.json` ergänzen.
5. Steht eine Prüfung an: `klausur` (Probeklausur-Blöcke, Trainer), `lernplan` und `randnotizen` in `fach.json`
   (Format: `INHALTE.md`). Beweise als geführte Aufgaben (`schritte`), Reihen als `konvergenz`.
   Ein Lernplan-Tag mit `bloecke` (statt `aufgaben`) ist an dem Tag „Dein Plan für heute“ auf der Startseite (`heutePlan()` in `klausur.js`).

Wochenblatt (sparsam arbeiten): nur das neue Blatt-PDF lesen, **eine** Datei `aufgaben/blattNN.json` schreiben (mit `abgabe`,
je Aufgabe 2–3 Tipps, Check und Musterlösung – der Blatt-Modus zeigt die Lösung erst nach einem eigenen Versuch), dann nur
`python tests/test_lernlib.py`. Karten/Quiz/Generatoren nur ergänzen, wenn ausdrücklich gewünscht.

Analysis: **Nachklausur** Kapitel 0–2 am 9.12.2026 (Skript erlaubt, ohne komplexe Zahlen; die 1. Klausur war am 28.11.2026).
Format laut Altklausuren (`material/sheets/Klausur_1_*`, `EGIRAFFE … 2026WS`): 5 Aufgaben à 4 Punkte – ε-N/Induktion/Mengen,
rekursive Folge/Grenzwerte/Abbildungen, vier Reihen mit Kriterium, Induktion, vier Aussagen Richtig/Falsch. Generatoren dafür:
`lernlib/aufgaben_ana7.py` (`ana.kl_*`), Altklausuren als Aufgaben: `aufgaben/klausur_*.json`. Klausur 2 (Ableitungen) ist nicht Stoff.
Skript-Seite = PDF-Seite − 5.
Lösungen zu den Blättern 1–3 liegen als PDF bei; Blatt 4–7 sind selbst gelöst.

Design „Abend“ (`static/style.css`, Tokens oben): dunkle, ruhige Oberfläche wie bei einem Streamingdienst, gebaut für Laptop und
großen Bildschirm (Inhalt bis 1760 px breit, schmale Fenster sind zweitrangig). Oben eine feste Leiste (`.nav`) mit den Fächern, darunter
die „Bühne“ der nächsten Klausur (`buehne()` in `klausur.js`: Countdown, Titel, ein weißer Hauptknopf, große Zahl der Resttage), dann
Reihen aus Kacheln: `.abschnitt` mit Reihentitel `.rand`, darin `.liste` mit `.zeile`. Die Klausuraufgaben stehen als Kachelreihe
(`punktetabelle()`). Aufgaben, Karten und Chat sitzen mittig in Lesebreite (`--lese`). Eine Schrift (Geist, Code in Geist Mono, Formeln KaTeX).
Farben: fast schwarzer Grund (`--grund`), Flächen nur eine Stufe heller, ein einziger Akzent (`--akzent`), pro Ansicht genau ein weißer
Hauptknopf (`.btn.primary`); Grün/Rot nur für richtig/falsch, Gelb nur für „heute“ und Tipps. Keine Emojis, keine Großbuchstaben-Labels,
keine „→“ an Knöpfen, keine Fachfarben, keine bunten Verläufe außerhalb der Bühne. Bewegung nur beim Auftritt der Bühne und als Antwort
auf Zeigen/Klicken. Jeder Reiter hat einen Reihentitel (`RAND` in `app.js`). Trainer in `klausur.trainer` bekommen eine `gruppe`.
Neue Komponenten mit den vorhandenen Tokens bauen; `--fach`, `--text`, `--panel` usw. sind Hex-Aliasse für `visual.js`.

Starter `starten.py` (Doppelklick-Symbol, nur Standardbibliothek): prüft die Pakete aus `requirements.txt` über `PAKETE` –
bei neuen Abhängigkeiten dort mit eintragen (`python tests/test_starten.py` merkt es sonst).

Die lernlib ist auch das Werkzeug-Set der lokalen KI (`lernlib/ki.py`); neue Fähigkeiten dort als Werkzeug ergänzen.

## Playground (`playground/`)

Statische Seite, alles läuft im Browser (Pyodide, Babel, esm.sh). Starten: `python3 playground/serve.py`.

## App-Generator (`app-generator/`)

Flask-App mit Ollama. Starten: `cd app-generator && python app.py`.

## CTF-Werkbank (`ctf-werkbank/`)

Desktop-App für CTFs (OverTheWire, TryHackMe …): Ziele mit Notizen, Terminal (SSH, Netcat), Portscan, Kodier-Werkzeuge
und ein Reiter „Werkzeuge“ (frei: Scan, SSH, Netcat, DNS, Web-Abruf; Spickzettel je Kategorie; Einrichtung mit
Installieren fehlender Programme und „Als Geschenk verpacken“).
**Zuerst `ctf-werkbank/CLAUDE.md` lesen** – dort stehen Aufbau, Dateien, Regeln und Stolperfallen ausführlich.
Starten: `python3 ctf-werkbank/starten.py` (Symbol: `--verknuepfung`). Nur Standardbibliothek, keine `requirements.txt`, kein Build-Schritt.

- Server in `werkbank/` (HTTP, eigenes WebSocket, PTY-Terminals, nmap, `netz.py` für Web/DNS, `paket.py` fürs ZIP), Oberfläche in `static/` (ES-Module, xterm.js und IBM Plex liegen bei).
- Der Server startet Programme. Deshalb gilt: nur `127.0.0.1`, jede Anfrage braucht den Sitzungsschlüssel, Host und Origin werden geprüft,
  Befehle entstehen als Argumentliste aus geprüften Teilen (`verbinden.py`), gescannt wird nur ein einzelner Rechner. Neue Werkzeuge
  genauso bauen und in `tests/test_werkbank.py` auch die Abweisung prüfen.
- Nutzerdaten liegen in `~/.local/share/ctf-werkbank/`, nie im Repo. Format von `daten.json` nur abwärtskompatibel ändern.
- Reiter „Claude“ (`static/js/assistent.js`): Chat über lokales Claude Code (`werkbank/assistent.py`, `claude -p … --output-format stream-json`,
  eng gehalten – `--disallowed-tools`, `--permission-mode manual`, leerer Arbeitsordner, Umgebung ohne `CTF_WERKBANK_*`) und eigene Skripte.
  Schlüssel/Logins nie ins Repo; wer die App geschenkt bekommt, braucht eigenes Claude Code. Claude-Pfad überschreibbar mit `CTF_WERKBANK_CLAUDE`;
  sonst sucht `assistent.pfad()` im Pfad und an den üblichen Orten (`~/.local/bin` …), weil die App übers Menü ohne Login-Pfad startet.
  Fehlt Claude Code, zeigt der Reiter Installationsbefehl und Anmelde-Knopf (`assistent.anmeldung`, Terminal-Art `claude-anmelden` mit festem Befehl).
- Der Server-Code wird nur beim Start geladen, `static/` bei jedem Abruf. Nach einem Update passen beide erst nach einem Neustart zusammen:
  `werkbank.stand()` ist der Fingerabdruck des Server-Codes, der Server meldet `system.veraltet`, die Oberfläche zeigt das Band „Neu starten“,
  und `starten.py` ersetzt einen veralteten Server von selbst. `zeichnen()` in `app.js` fängt Fehler einer Ansicht ab – nie alten Inhalt stehen lassen.
- Eigene Skripte liegen in `daten.json` und laufen nur auf Knopfdruck im Terminal (`verbinden.skript`, Interpreter aus `verbinden.INTERPRETER`,
  Aufruf als `[Interpreter, Datei]`). Neue ausführende Funktionen genauso streng bauen und die Abweisung testen.
- Design „Werkbank“ (`static/style.css`, Tokens oben): stahlblauer Grund, Messing als einziger Akzent, Grün nur für „gelöst“, das Maßband
  für Level-Ketten. Ein Hauptknopf (`.btn.haupt`) pro Ansicht.
- Neue Werkzeuge ohne Ziel laufen über eine freie Adresse (`verbinden.frei`, Scan-Kennung `scan.FREI`); frei
  eingegebene Programmlisten nur gegen `system.PAKETE` erlauben. Spickzettel-Befehle stehen in `static/js/spick.js`
  (Platzhalter `{ziel}`, `{datei}`), jeder Eintrag nennt sein Programm aus `system.PROGRAMME`.
- Tests: `python3 ctf-werkbank/tests/test_werkbank.py` und `node ctf-werkbank/tests/test_codec.mjs` – beide müssen grün sein.

## Schacht 9 (`schacht-9/`)

Zombie-Survival-Shooter in Godot 4.7.2 (Forward+, GDScript), Linux-App. Bauplan und Stand: `schacht-9/README.md`, Aufbau des Bunkers:
`schacht-9/doku/schritt-2-bunker.md`. Tests: `python3 schacht-9/pruefen.py` (lädt Godot bei Bedarf selbst) – muss grün sein.

- `spiel/` ist nach Bereichen geordnet: `kern/` (Steuerung, Grafik), `spieler/`, `waffen/` (Werte in `waffen/daten/*.tres`), `gegner/`,
  `kaufen/` (Konto, Kaufpunkte), `modi/wellen/`, `maps/<map>/` plus `maps/baukasten/`, `tarnung/`, `ui/`, `effekte/`, `klang/`; fremde Dateien nur in
  `assets/`. Neues kommt in den Ordner seines Bereichs (Tabelle „Was kommt wohin“ in `schacht-9/README.md`), ein neuer Bereich bekommt einen
  eigenen Ordner. Beim Verschieben alle `res://`-Pfade (`.gd`, `.tscn`, `.tres`, `project.godot`) mitziehen und `.uid`-Dateien mitnehmen.
- Szenen bauen sich aus Code auf (keine großen `.tscn`): Map in `spiel/maps/<map>/` (Bunker: Grundriss in `plan.gd`), alles Feste über
  `Bau` (`maps/baukasten/`), damit Kollision und Navigationsnetz stimmen. Rechenlogik ohne Szene liegt im Ordner ihres Bereichs
  (z. B. `waffen/schaden.gd`, `modi/wellen/wellen.gd`) mit Tests in `spiel/tests/test_logik.gd`.
  Was im Bunker passiert, prüft `spiel/tests/test_ablauf.gd` – neue Mechaniken dort mit aufnehmen.
- Startszene ist das Hauptmenü (`ui/menue.tscn`); F3 führt aus jeder Map dorthin zurück. Eine neue Map bekommt einen Pfad in
  `Steuerung` (`kern/eingabe.gd`) und einen Eintrag in `Hauptmenue.EINTRAEGE`. Die Maus fängt der Spieler beim Start (`Steuerung.fangen`).
- Kollisionsebene 16 (`Spieler.EBENE_SPERRE`) sind Sperren nur für den Spieler (Geländer der Zombie-Grube); Schüsse und Zombies gehen durch.
- `pruefen.py` wertet jede Godot-Zeile mit `ERROR:` oder `SCRIPT ERROR` als rot, auch Warnungen beim Beenden.
- Jede Lampe beleuchtet nur die Render-Ebene ihres Bereichs (`Bunker.ebene_von`), sonst scheint Licht durch Wände. Neue Lampen über `Beleuchtung`.
- Tarnung (`doku/tarnung.md`): Zombies jagen nur, wen sie sehen (Licht am Spieler aus dem `Lichtmesser`, Ducken, Tempo) oder hören.
  Neue laute Dinge rufen `Tarnung.laerm(baum, ort, weite)` auf; Zeitpunkte der Tarnung laufen über `spieler.tarnung.uhr` (Spielzeit).
- Nur frei lizenzierte Assets (CC0, CC-BY, MIT), jede Quelle in `spiel/CREDITS.md`. Keine Herstellernamen, nichts aus CoD.
- Ohne Grafikkarte: Sichtkontrolle mit `spiel/tests/foto.gd` unter Xvfb (Kompatibilitäts-Renderer, ohne SDFGI und Nebel). Bildrate misst Joni.
