# Ladeleiste

Eine Mod für Claude Code: eine feste Zeile direkt über der Eingabe, die zeigt, wie weit Claude mit der aktuellen Arbeit ist.

```
Arbeitet  [██████████░░░░░░] Aufgaben 5/8   schreibt spieler.gd  ·  3 Dateien  ·  1:24
```

- **Fortschrittsbalken** aus der Aufgabenliste (erledigte / alle Aufgaben aus TaskCreate/TaskUpdate oder TodoWrite).
  Ohne Aufgabenliste läuft ein Drehsymbol, bis der Zug fertig ist.
- **Tätigkeit**: die aktive Aufgabe oder das, was gerade passiert (schreibt/liest Datei, führt Befehl aus, sucht, recherchiert …).
- **Geänderte Dateien** im aktuellen Zug und **Laufzeit** (zählt sekündlich mit).
- Nach dem Zug bleibt die Leiste mit „Fertig“, „Abgebrochen“ oder „Fehler“ stehen.

Die Leiste lässt sich mit `[-]` oder Strg+X Strg+A einklappen. Eine laufende Umfrage hat Vorrang.

## Einbinden

- **Dauerhaft in jeder Sitzung:** die Datei `ladeleiste.plugin` in Claude.ai speichern („Save plugin“, dann „Continue“).
- **Aus diesem Ordner, nur für eine Sitzung:** `claude --plugin-dir claude-mods/ladeleiste`
- **Tests:** `claude plugin test claude-mods/ladeleiste`
