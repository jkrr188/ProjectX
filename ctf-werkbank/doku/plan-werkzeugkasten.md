# Plan: Werkzeugkasten – installierte Tools mit Formular statt Kommandozeile

Für die nächste Sitzung (Opus). Stand: Batch 1 ist gebaut (dieser PR). Hier steht, wie es aufgebaut ist
und wie du es weiterführst. Grundlagen und Regeln: `../CLAUDE.md` im Ordner zuerst lesen.

## Ziel (von Joni)

Unter dem Reiter „Werkzeuge" soll man installierte CTF-Tools (hashcat, John the Ripper und viele mehr)
direkt öffnen und benutzen – mit Eingabefeldern und Einstellungen, nicht nur über die Kommandozeile.
Fehlt ein Tool, zeigt die App das mit dem Installationsweg. Joni macht nur CTFs; Tools, die zu weit gehen
(Angriffe auf fremde Systeme, Massen-Scans, Spuren verwischen), bleiben draußen.

## Entwurf: ein datengetriebener Katalog

Neuer Bereich „Knacken & Dateien" (Kennung `kasten`) im Reiter Werkzeuge. Jedes Tool ist ein Eintrag im
Katalog `werkbank/werkzeugkasten.py`. Ein Eintrag beschreibt nur Daten – Felder und einen Bauplan – kein
Python pro Tool. So fügt man ein Tool hinzu, ohne neue ausführende Logik zu schreiben.

```
{
  "id": "john", "name": "John the Ripper", "prog": "john", "gruppe": "Krypto & Hashes",
  "wozu": "Hashes aus einer Datei gegen eine Wortliste prüfen",
  "felder": [ <Feld>, … ],
  "bauplan": [ "literal", {"wahl": "schluessel"}, {"wert": "schluessel", "praefix": "--wordlist="}, … ],
}
```

Das Programm (`prog`) muss in `system.PROGRAMME` stehen. Daraus kommen „installiert?" und der
Installationsbefehl von allein (die Oberfläche liest `system.werkzeuge[prog].da`). Steht ein Tool noch nicht
in `PROGRAMME`, dort eintragen (Paketname, Gruppe, Zweck).

### Feldarten (alle JSON, gehen an die Oberfläche)

- `auswahl`: feste Optionen, jede trägt ihre `args` (z. B. `--format=md5crypt`). Kein Freitext → sicher.
- `schalter`: an/aus, trägt feste `args`.
- `zahl`: Ganzzahl mit `min`/`max`, optional `flagge` (eigenes Token, z. B. `-n 8`).
- `datei`: Pfad zu einer vorhandenen Datei. Wird über den Dateidialog oder von Hand gesetzt.
- `wortliste`: wie `datei`, zusätzlich eine Auswahl der auf dem Rechner gefundenen Wortlisten.
- `text`: Freitext gegen ein festes `muster` (Regex), mit Längengrenze. Sparsam einsetzen.
- `ausgabe`: Pfad für eine zu schreibende Datei (Elternordner muss existieren).

### Bauplan

Geordnete Liste. Jeder Eintrag ist:
- ein String → wörtliches Argument,
- `{"wahl": key}` → die `args` der gewählten Option bzw. des Schalters,
- `{"wert": key, "praefix": "", "noetig": true}` → der geprüfte Wert des Feldes (Präfix wird in dasselbe
  Token gezogen, z. B. `--wordlist=/pfad`). Leere, nicht nötige Werte fallen weg.

`werkzeugkasten.bauen(id, werte, daten_ordner)` prüft jeden Wert streng und gibt `{argv, titel}` zurück –
immer eine Argumentliste aus geprüften Teilen, nie eine Shell-Zeile. Ausgeführt wird in einem Terminal
(Terminal-Art `werkzeug`), erst auf Knopfdruck, sichtbar. Genau wie bei SSH/Netcat/Skripten.

## Sicherheit (gleiche Regeln wie der Rest)

- Dateipfade: über argv übergeben (keine Shell), auf vorhandene Datei geprüft, kein NUL/Zeilenumbruch.
- Auswahl/Schalter liefern nur vordefinierte `args`. Freitext nur mit `muster` und Längengrenze.
- Zahlen im Bereich. Ziele über `verbinden.host_pruefen` (ein einzelner Rechner).
- Jedes neue Tool bekommt in `tests/test_werkbank.py` auch einen Test für die **Abweisung** (unbekanntes
  Tool, ungültige Option, fehlende Datei, Pfad außerhalb des Erlaubten, Zahl außerhalb des Bereichs).
- Nur Tools, die auf lokalen Dateien oder auf eigenen/Übungs-Zielen arbeiten. Keine Angriffswerkzeuge gegen
  fremde Systeme, keine Massen-Scans, nichts zum Verwischen von Spuren.

## Oberfläche (`static/js/werkzeuge.js`, Bereich `kasten`)

- Raster aus Tool-Karten, nach Gruppe sortiert. Fehlt das Programm: Karte ausgegraut, „nicht installiert"
  mit Installationsbefehl und Verweis auf den Bereich Einrichtung, „Öffnen" deaktiviert.
- Klick auf ein Tool → Formular aus seinen Feldern (je Feldart ein Eingabetyp). Darunter eine Vorschau des
  Befehls (clientseitig gebaut, rein zur Anzeige) und ein Hauptknopf „Ausführen", der ein Terminal startet.
- Dateifelder haben einen Knopf „Datei wählen" (Desktop-Dialog über `/api/datei-oeffnen`), falls vorhanden,
  und ein Textfeld für den Pfad.
- Stil „Werkbank": vorhandene Tokens und Klassen, ein Hauptknopf pro Ansicht.

## Was schon gebaut ist (Batch 1)

John, hashcat, file, strings, binwalk, exiftool, 7z (Inhalt anzeigen), steghide (extrahieren), pngcheck,
checksec. Alle arbeiten auf lokalen Dateien. Server: `werkzeugkasten.py`, Terminal-Art `werkzeug`,
Endpunkt `/api/datei-oeffnen`, Katalog in `zustand()`. Oberfläche: Bereich `kasten`, jedes Tool auch in der
Schnellsuche (`werkzeugOeffnen(id)`). Tests dazu. Nebenbei behoben: „[beendet]“ kam bei schnellen Programmen vor
der Ausgabe, weil die Terminal-Liste (SSE) das WebSocket überholte – jetzt meldet nur die Leitung das Ende.

## Was in Batch 2 dazukam

- **Datei/Krypto:** `xxd` (Hexdump mit Längenbegrenzung), `openssl dgst` (Prüfsumme, Verfahren als `auswahl`).
- **Web (Gruppe „Web (Übungsziele)"):** `gobuster dir` und `whatweb` gegen ein einzelnes Ziel. Neu dafür:
  Feldart `host` (geht durch `verbinden.host_pruefen`, genau ein Rechner) und der Baustein
  `{"url": {"schema", "host", "port"}}`, der in `_url()` die Adresse `schema://host:port/` baut. Das Host-Feld
  ist klar als „nur eigene/Übungsziele" beschriftet und kann den Host des gewählten Ziels übernehmen.
- **Bonus „Hash einfügen":** am Hash-Feld von John/hashcat (`hash_einfuegen=True`). Der eingefügte Text wird über
  `/api/hash-datei` (→ `werkzeugkasten.hash_speichern`) als Datei im Datenordner (`hashes/`) abgelegt und der Pfad
  eingetragen. Nichts wird ausgeführt.
- **UI:** Suchfeld über den Werkzeugen (`stand.kastenSuche`, tauscht nur die Liste), Anzahl-Abzeichen, mehr
  Hash-Arten in den Auswahllisten von John/hashcat.
- Felder können jetzt ein eigenes `muster` haben (z. B. die Endungen bei gobuster: nur `[A-Za-z0-9,._-]`).

## Noch offen (für die nächste Runde)

1. **Mehr Forensik** (gleicher Bauplan, risikoarm): `foremost`, `sox`-Spektrogramm (brauchen eine Ausgabedatei –
   erst einen sicheren Zielpfad im Datenordner klären, wie `hash_speichern` es vormacht).
2. **Ergebnisse aufgreifen**: nach `john`/`hashcat` den geknackten Wert anzeigen (z. B. „in Kodierung öffnen").
   Vorsichtig: nur anzeigen, nichts automatisch tun.
3. **Hash-Typ-Hinweis**: Der Reiter Kodierung erkennt schon Hash-Arten (`codec.erkennen`). Das ließe sich am
   Hash-Feld als sanfter Hinweis einblenden, ohne eine neue Zuordnungstabelle.

Pro Schritt: Tool(s) ergänzen, Abweisung testen, im Browser ansehen, kleiner Commit, PR gleich auf „bereit".
Joni mergt selbst und sofort. Inhaltlich beim Rahmen bleiben: erlaubte Übungsziele, keine Massen-Scans oder
Angriffe auf fremde Systeme.
