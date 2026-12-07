# Schacht 9

Zombie-Survival-Shooter in der Ich-Perspektive, gebaut mit **Godot 4.7.2**. Spielt in einem unterirdischen Forschungsbunker:
Shooter-Look der frühen 2000er mit modernem Licht (globale Beleuchtung, Spiegelungen, Volumen-Nebel).

Bauplan: <https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb> · Umsetzung Schritt 1: [`doku/plan-schritt-1.md`](doku/plan-schritt-1.md) ·
Schritt 2: [`doku/schritt-2-bunker.md`](doku/schritt-2-bunker.md)

## Stand: Schritt 2 – der Bunker

Ab hier ist es ein Spiel: Man startet mit der Dienstpistole und 500 Punkten in der Eingangsschleuse, Welle um Welle
kriechen Zombies aus Lüftungsschächten, Rohren und Bodengittern.

- **Map** mit sechs Bereichen im Kreis: Eingangsschleuse, Lager, Kantine und Quartiere, Labor, Generatorraum, Reaktorhalle
- **Schotte** zwischen den Bereichen kosten Punkte (750 bis 1250) und fahren rumpelnd hoch; Zombies kommen nur aus offenen Bereichen
- **Wellen**: jede bringt mehr, zähere und schnellere Zombies; Punkte für Treffer (10) und Kills (60, Kopfschuss 100)
- **Strom**: Bis der Hebel im Generatorraum umgelegt ist, brennen nur Notlicht und Akku-Scheinwerfer. Danach springen
  die Lampen vom Generator aus nacheinander an, der Reaktor leuchtet.
- **Munitionsschrank** in der Schleuse (250 Punkte), Benutzen mit E
- **HUD**: Punkte, Welle, Munition, Kaufhinweis, roter Rand und Richtungsanzeige bei Schlägen; das Leben heilt nach
  kurzer Ruhe von selbst. Nach dem Tod: Statistik, Schwierigkeit mit 1/2/3 wählen, Enter startet neu.
- Der **Schießstand** aus Schritt 1 ist geblieben: F3 wechselt zwischen Bunker und Schießstand.
- Bewegung und Dienstpistole wie in Schritt 1 (Zielen, Rückstoß, Trefferanzeige, Schadenszahlen)
- Bildrate oben links; Ziel sind mindestens 100 fps in 2560 × 1440 (RTX 4060). F2 schaltet die Grafikstufe:
  Ultra, Hoch (Standard), Mittel, Leistung (mit FSR 2).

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
R nachladen · E benutzen (Schott, Munition, Hebel) · +/− Mausempfindlichkeit · F2 Grafikstufe · F3 Schießstand/Bunker ·
Esc Pause · F11 Vollbild

## Entwickeln

```bash
export GODOT=/pfad/zu/Godot_v4.7.2-stable_linux.x86_64           # optional; sonst sucht/lädt bauen.py Godot selbst
$GODOT --path schacht-9/spiel                                      # im Editor öffnen bzw. starten
python3 schacht-9/pruefen.py                                       # alle Tests, streng: jeder Skriptfehler zählt als rot
python3 schacht-9/bauen.py                                         # App exportieren → build/schacht-9.zip
```

Aufbau von `spiel/`:

| Ordner | Inhalt |
|---|---|
| `skripte/logik/` | Rechenlogik ohne Szene (Schaden, Rückstoß, Magazin, Wellen, Punktekonto, Gesundheit) – headless getestet |
| `skripte/` | Spieler, Waffe, HUD, Effekte, Klänge, Zombies (`zombie.gd`, `zombie_koerper.gd`), Schießstand, Eingabe |
| `skripte/bunker/` | Die Map: Grundriss (`plan.gd`), Baukasten, Materialien, Licht und Strom, Einrichtung, Schotte, Einstiege, Kaufpunkte, Regie der Wellen |
| `szenen/` | `haupt.tscn` (Bunker) und `schiessstand.tscn`; beide bauen sich beim Start aus Code auf |
| `daten/waffen/` | Waffenwerte als Ressourcen (`WaffenDaten`) |
| `assets/` | Modelle und Klänge von Quaternius und Kenney (CC0), siehe `CREDITS.md` |
| `shader/` | eigene Shader |
| `tests/` | `test_logik.gd`, `test_ablauf.gd` (ganze Partie im Bunker), `foto.gd` (Bildschirmfotos zur Sichtkontrolle) |

Spielstände und Einstellungen landen in `~/.local/share/schacht-9/`. Die exportierte App (`build/`) kommt nicht ins Git.
