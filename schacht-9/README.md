# Schacht 9

Zombie-Survival-Shooter in der Ich-Perspektive, gebaut mit **Godot 4.7.2**. Spielt in einem unterirdischen Forschungsbunker:
Shooter-Look der frühen 2000er mit modernem Licht (globale Beleuchtung, Spiegelungen, Volumen-Nebel).

Bauplan: <https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb> · Umsetzung Schritt 1: [`doku/plan-schritt-1.md`](doku/plan-schritt-1.md)

## Stand: Schritt 1 – Grundgerüst

- Testraum „Schießstand“ mit Neonröhren, rotem Rundumlicht, nassem Boden und Zombie-Zielen auf 10, 25 und 40 m
- Bewegung: laufen, sprinten, ducken, springen, Kopfwippen, Landung
- Dienstpistole: Zielen über Kimme und Korn, Rückstoß, Streuung, Mündungsfeuer, Hülsen, Einschusslöcher, Funken
- Trefferanzeige (weiß Treffer, gelb Kopfschuss, rot Kill) mit eigenen Klängen, Schadenszahlen
- Bildrate oben links; Ziel sind mindestens 100 fps in 2560 × 1440 (RTX 4060)

## Spielen

App aus der Zip installieren (Symbol im App-Menü und auf dem Schreibtisch):

```bash
unzip schacht-9.zip && cd schacht-9
python3 installieren.py              # entfernen: python3 installieren.py --entfernen
```

Ohne entpackte Zip geht es auch direkt aus dem Repo: `python3 schacht-9/installieren.py` sucht die neueste
`schacht-9*.zip` im Download-Ordner; `python3 schacht-9/installieren.py --bauen` baut die App vorher selbst.
Godot muss dafür nicht installiert sein (es gibt kein `apt`-Paket): `bauen.py` lädt Godot 4.7.2 nach
`~/.cache/schacht-9/` und holt aus dem Vorlagenpaket nur die Linux-Vorlage (rund 75 MB statt 1,3 GB).

Steuerung: WASD laufen · Shift sprinten · Strg ducken · Leertaste springen · Linksklick schießen · Rechtsklick zielen ·
R nachladen · Esc Pause · F11 Vollbild

## Entwickeln

```bash
export GODOT=/pfad/zu/Godot_v4.7.2-stable_linux.x86_64           # optional; sonst sucht/lädt bauen.py Godot selbst
$GODOT --path schacht-9/spiel                                      # im Editor öffnen bzw. starten
python3 schacht-9/tests/pruefen.py                                 # alle Tests, streng: jeder Skriptfehler zählt als rot
python3 schacht-9/bauen.py                                         # App exportieren → build/schacht-9.zip
```

Aufbau von `spiel/`:

| Ordner | Inhalt |
|---|---|
| `skripte/logik/` | Rechenlogik ohne Szene (Schaden, Rückstoß, Magazin, Wellen, Punktekonto, Gesundheit) – headless getestet |
| `skripte/` | Spieler, Waffe, HUD, Effekte, Klänge (prozedural), Zombie-Ziele, Testraum, Eingabe |
| `daten/waffen/` | Waffenwerte als Ressourcen (`WaffenDaten`) |
| `assets/` | Modelle von Quaternius (CC0), siehe `CREDITS.md` |
| `shader/` | eigene Shader |

Spielstände und Einstellungen landen in `~/.local/share/schacht-9/`. Die exportierte App (`build/`) kommt nicht ins Git.
