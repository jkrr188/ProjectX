# CTF-Werkbank – Übergabe für Claude

Diese Datei reicht, um ohne Vorwissen weiterzuarbeiten. Regeln fürs ganze Repo stehen in `../CLAUDE.md`
(Sprache Deutsch, ein Ordner pro Projekt). Für Nutzer geschrieben ist `README.md`.

## Worum es geht

Eine Desktop-App für CTFs (OverTheWire, TryHackMe, HackTheBox, picoCTF) auf Ubuntu. Sie startet per
Doppelklick, soll sich als Toolkit verschenken lassen und nur CTF-Übungsziele bedienen. Ein kleiner
Python-Server läuft lokal, die Oberfläche ist eine Webseite in einem eigenen Chrome-Fenster.

Feste Entscheidungen: nur Python-Standardbibliothek, kein Build-Schritt, keine `requirements.txt`,
Oberfläche als ES-Module ohne Framework. Daran nichts ändern, ohne zu fragen.

## Starten und prüfen

```
python3 starten.py                 # Server + Fenster (Symbol anlegen: --verknuepfung, beenden: --beenden)
python3 -m werkbank --port 8300    # nur der Server; gibt eine Adresse mit Einmal-Code aus
python3 tests/test_werkbank.py     # Server-Tests, müssen grün sein
node tests/test_codec.mjs          # Kodier-Tests, müssen grün sein
```

Zum Ausprobieren ohne echte Daten: `CTF_WERKBANK_DATEN=/tmp/irgendwas python3 -m werkbank --port 8300`.
Der Einmal-Code in der ausgegebenen Adresse gilt genau einmal – für jeden Browser-Lauf den Server neu starten.

Neue oder geänderte JS-Dateien immer als Modul prüfen, `node --check datei.js` reicht nicht:

```
cp static/js/datei.js /tmp/datei.mjs && node --check /tmp/datei.mjs
```

Änderungen an der Oberfläche im Browser ansehen (Playwright ist CommonJS):
`import pkg from "/opt/node-tools/node_modules/playwright/index.js"; const { chromium } = pkg;`

## Wo was liegt

```
starten.py            Starter fürs Symbol: Server starten oder wiederfinden, Fenster öffnen, aktualisieren
werkbank/             der Server (wird nur beim Start geladen)
  __init__.py         APP, stand() = Fingerabdruck des Server-Codes
  server.py           HTTP, Routen (Liste ROUTEN), Zentrale (hält alles zusammen), Wächter, Ereignisse (SSE)
  speicher.py         daten.json lesen/schreiben, alle Prüfungen der Nutzerdaten, Fehler-Klasse
  verbinden.py        baut Befehle als Argumentliste: ssh, nc, vpn, frei, installieren, skript
  terminal.py         PTY-Sitzungen, pty_start.py ist der Helfer im Kindprozess
  websocket.py        eigenes WebSocket fürs Terminal
  scan.py             nmap und eingebauter Schnellscan, FREI = Scan ohne gespeichertes Ziel
  netz.py             Web-Abruf und DNS für den Reiter Werkzeuge
  werkzeugkasten.py   Katalog „Knacken & Dateien“ (Felder + Bauplan je Tool), prüft Eingaben, baut argv
  system.py           PROGRAMME/PAKETE (was die App kennt und per apt installieren darf), VPN, Version
  assistent.py        Chat über lokales Claude Code, Fundorte, Anmeldestatus
  vorlagen.py         Vorlagen der Spiele (Bandit, Natas …)
  writeup.py          Export der Notizen als Markdown
  paket.py            „Als Geschenk verpacken“ (ZIP ohne Nutzerdaten)
static/               die Oberfläche (wird bei jedem Abruf frisch gelesen)
  index.html          Gerüst: Leiste, Spiele, Mitte, Terminal-Dock
  style.css           Design „Werkbank“, Tokens ganz oben, danach ein Block je Bereich
  js/kern.js          zustand, h() zum Bauen von Elementen, bild(), api(), melden(), versuchen()
  js/app.js           Einstieg: Reiter umschalten, Leiste, Ereignisse des Servers, Neustart-Band
  js/ziele.js         Reiter Ziele: Spiele, Maßband, Level-Ansicht, Flags, Notizen
  js/werkzeuge.js     Reiter Werkzeuge: Netzwerk, Web, Knacken & Dateien (Formulare), Spickzettel, Einrichtung
  js/spick.js         Daten der Spickzettel
  js/scan.js          Portscan-Bereich, für Ziele und für freie Adressen („Quelle“)
  js/kodierung.js     Reiter Kodierung, rechnet mit js/codec.js
  js/assistent.js     Reiter Claude: Chat, Einrichtung, eigene Werkzeuge
  js/terminal.js      Terminal-Dock mit xterm.js
  js/palette.js       Schnellsuche (Strg+K) über Reiter, Ziele, Befehle, Aktionen
  vendor/, schrift/   xterm.js und IBM Plex, liegen bei
tests/                test_werkbank.py (Server), test_codec.mjs (Kodierung)
doku/                 Pläne für größere Ausbauten, z. B. plan-werkzeugkasten.md (nächste Schritte)
```

So fließen die Daten: `GET /api/zustand` füllt `zustand` in `kern.js`. Jede Ansicht hat eine Funktion
`…Zeichnen(zeichner)`, die `#mitte` komplett neu baut; `zeichner` ruft sie nach einer Änderung wieder auf.
Der Server meldet Änderungen über `/api/ereignisse` (SSE: `system`, `terminals`, `scan`, `assistent`).

## Werkzeugkasten („Knacken & Dateien“)

Ein Tool ist ein Eintrag in `WERKZEUGE` in `werkbank/werkzeugkasten.py`: Felder (`auswahl`, `schalter`, `zahl`,
`datei`, `wortliste`, `text`, `host`) und ein Bauplan, aus dem der Server die Argumentliste baut. Die Oberfläche
bekommt den Katalog über `zustand.werkzeugkasten`, baut daraus das Formular und zeigt eine Vorschau des Befehls –
ausgeführt wird aber nur, was der Server aus `werkzeug_id` und den Werten selbst baut (Terminal-Art `werkzeug`).
Auswahlen sind feste Listen, Dateien müssen existieren, Text hat Länge und Muster, `host` geht durch
`verbinden.host_pruefen` (genau ein Rechner). Der Bauplan-Baustein `{"url": {"schema","host","port"}}` baut in
`_url()` eine Adresse `schema://host:port/` für die Web-Tools (gobuster, whatweb) – nur eigene/Übungsziele. Das
Hash-Feld von John/hashcat hat `hash_einfuegen=True`: ein eingefügter Hash wird über `/api/hash-datei`
(`hash_speichern`) als Datei im Datenordner abgelegt, nie ausgeführt. Neues Tool: Eintrag anlegen, Programm in
`system.PROGRAMME` (und `PAKETE`), Test für Bau und Abweisung in `WerkzeugkastenTest`. Für ein Web-Tool die
Abweisung von Bereichen, Netzen und Optionen im Host mitprüfen. Wie es weitergeht, steht in
`doku/plan-werkzeugkasten.md`.

## Regeln, die nicht verhandelbar sind

Der Server startet Programme auf dem Rechner des Nutzers. Deshalb:

- Er lauscht nur auf `127.0.0.1`. Jede Anfrage braucht den Sitzungsschlüssel, Host und Origin werden geprüft.
- Befehle entstehen immer als Argumentliste aus geprüften Teilen in `verbinden.py`, nie als Shell-Zeichenkette
  aus Eingaben. Hosts gehen durch `verbinden.host_pruefen`, gescannt wird nur ein einzelner Rechner.
- Pakete zum Installieren nur aus `system.PAKETE`, Interpreter nur aus `verbinden.INTERPRETER`.
- Der Chat darf nichts ausführen (`--disallowed-tools`, `--permission-mode manual`, leerer Arbeitsordner).
  Skripte laufen nur auf Knopfdruck, sichtbar im Terminal.
- Jede neue ausführende Funktion bekommt in `tests/test_werkbank.py` auch einen Test für die Abweisung.
- Nutzerdaten liegen in `~/.local/share/ctf-werkbank/`, nie im Repo. `daten.json` nur abwärtskompatibel ändern.
- Schlüssel und Logins kommen nie ins Repo.

Inhaltlich: Es geht um erlaubte Übungsziele. Keine Werkzeuge für Massen-Scans, Angriffe auf fremde Systeme
oder das Verstecken von Spuren einbauen, auch nicht auf Wunsch.

## Design „Werkbank“

Stahlblauer Grund (`--bank`), Flächen eine Stufe heller (`--platte`), Messing (`--messing`) als einziger
Akzent, Grün (`--flagge`) nur für „gelöst“, Rot nur für Fehler. Das Maßband ist das Erkennungszeichen
(Level-Ketten, Kante unter der Leiste). Schrift: IBM Plex Sans, Titel in Plex Sans Condensed, alles
Tippbare in Plex Mono. Pro Ansicht genau ein Hauptknopf (`.btn.haupt`). Keine Emojis, keine
Großbuchstaben-Labels, keine Pfeile an Knöpfen. Bewegung nur als Antwort auf eine Handlung, und
`prefers-reduced-motion` beachten. Neue Teile mit den vorhandenen Tokens und Klassen bauen
(`.abschnitt`, `.feld`, `.eingabe`, `.btn`, `.leise`, `.hinweis`).

## Stolperfallen, die schon einmal gekostet haben

- **Deutsche Anführungszeichen in JS:** `„Text"` mit geradem Schlusszeichen beendet die Zeichenkette.
  Die Seite bleibt dann leer. Entweder `„Text“` mit typografischem Schluss oder umformulieren. Die
  `.mjs`-Prüfung oben findet das.
- **Alter Server nach Update:** Der Server lädt seinen Code nur beim Start. Passt er nicht mehr zur Oberfläche,
  zeigt sie das Band „Neu starten“ (`system.veraltet`, `werkbank.stand()`), und `starten.py` ersetzt ihn.
  Wer am Server etwas ändert und im Browser nichts davon sieht: Server neu starten.
- **Über das App-Menü gestartet fehlt der Login-Pfad** (`~/.local/bin` u. a.). Programme deshalb nie nur
  über `PATH` suchen, wenn sie dort liegen können (`assistent.pfad()` macht es vor).
- **Neu zeichnen verschluckt Klicks**, wenn es zwischen Drücken und Loslassen passiert. Für Zeichnen aus
  Server-Ereignissen `spaeter()` aus `kern.js` nehmen.
- **`zeichnen()` in `app.js` fängt Fehler einer Ansicht ab.** Nie so bauen, dass der Inhalt des vorigen
  Reiters stehen bleibt.
- **GitHub:** nur `gh api` funktioniert. Gepusht wird auf den Branch, den die Sitzung vorgibt; neue Branches
  und Force-Push werden abgelehnt. Joni mergt selbst und sofort, PRs deshalb gleich auf „bereit“ stellen.

## Nicht in der Cloud prüfbar

Echte Verbindungen zu OverTheWire und TryHackMe, das Chrome-App-Fenster unter Ubuntu, die echte Installation
und Anmeldung von Claude Code. Meldet Joni dort ein Problem, zuerst nachfragen, was genau zu sehen ist, und
ob die Werkbank einmal ganz beendet und neu gestartet wurde.

## Ideen, noch nicht zugesagt

- Datei-Analyse mit eigener Ergebnis-Ansicht (Hashes, Hexdump) statt nur im Terminal – siehe Plan.
- Mehr Vorlagen für Plattformen, die Joni nutzt.
