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

Steuerung: WASD laufen · Shift sprinten · Strg ducken · Leertaste springen · Linksklick schießen · Rechtsklick zielen ·
R nachladen · Esc Pause · F11 Vollbild

## Entwickeln

```bash
export GODOT=/pfad/zu/Godot_v4.7.2-stable_linux.x86_64           # Export-Vorlagen 4.7.2 müssen installiert sein
$GODOT --path schacht-9/spiel                                      # im Editor öffnen bzw. starten
$GODOT --headless --path schacht-9/spiel --script res://tests/test_logik.gd   # Logik-Tests
python3 schacht-9/tests/test_installieren.py                       # Tests des Installationsskripts
python3 schacht-9/bauen.py                                         # App exportieren → build/schacht-9.zip
```

Aufbau von `spiel/`:

| Ordner | Inhalt |
|---|---|
| `skripte/logik/` | Rechenlogik ohne Szene (Schaden, Rückstoß, Magazin) – headless getestet |
| `skripte/` | Spieler, Waffe, HUD, Effekte, Klänge (prozedural), Zombie-Ziele, Testraum, Eingabe |
| `daten/waffen/` | Waffenwerte als Ressourcen (`WaffenDaten`) |
| `assets/` | Modelle von Quaternius (CC0), siehe `CREDITS.md` |
| `shader/` | eigene Shader |

Spielstände und Einstellungen landen in `~/.local/share/schacht-9/`. Die exportierte App (`build/`) kommt nicht ins Git.
