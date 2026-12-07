# Claude-Mods

Eigene Mods für Claude Code – Erweiterungen der Oberfläche und des Verhaltens (Leisten, Bereiche, Befehle, Hooks).
Jede Mod liegt in einem eigenen Unterordner mit `.claude-plugin/plugin.json`, `hooks/` und Tests.

| Mod | Was sie tut |
|---|---|
| [`ladeleiste/`](ladeleiste/) | Feste Zeile über der Eingabe: Fortschritt der Aufgaben, aktuelle Tätigkeit, geänderte Dateien, Laufzeit |

## Dauerhaft einbinden

Mods aus einer Cloud-Sitzung verschwinden mit deren Container. Damit eine Mod in jeder Sitzung da ist,
die `.plugin`-Datei in Claude.ai speichern („Save plugin“, dann „Continue“) – dann wird sie mit dem Konto synchronisiert.

Lokal geht auch: `claude --plugin-dir claude-mods/<mod>` (nur diese Sitzung).

## Prüfen

```bash
claude plugin validate claude-mods/ladeleiste
claude plugin test claude-mods/ladeleiste
```
