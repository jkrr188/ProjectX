# Schacht 9 – Schritt 2: der Bunker

Stand nach Schritt 2 des [Bauplans](https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb): Bunker-Map mit sieben Bereichen (seit Dezember 2026 mit Schachthalle und Werkstatt), Licht und
Nebel, Zombies, Wellen, Punkte, Schotte und HUD. Diese Seite erklärt, wie die Teile zusammenhängen und wo man etwas ändert.

## Grundriss

```
                [Reaktorhalle]
                /            \
  [Labor] ── Schott      Schott ── [Generatorraum]
     |          [Werkstatt]              |
   Schott           |                  Schott
     |            Schott                 |
  [Lager] ── Schott ─ [Schachthalle] ─ Schott ── [Kantine]
                       [Schleuse]
```

Die Schachthalle (Start, früher Eingangsschleuse) ist 6 m hoch; in der Mitte steckt der Förderkorb, über ihm führt der Schacht durch
ein Loch in der Decke (`deckenloch` in `RAEUME`, Lage in `BunkerPlan.SCHACHT`) 14 m nach oben. Das Gitter des Korbs ist eine Sperre nur
für den Spieler (Ebene 16), Schüsse gehen hindurch. Die Werkstatt hält in `BunkerPlan.PLAETZE` je einen Platz für Upgrade-Maschine und
Werkbank frei. Sie liegt auf Render-Ebene 11, weil Ebene 10 den Zombies gehört (`Bunker.ebene_von`).

Meter, Boden auf y = 0, Norden ist −z.

**Rohmaß und Streckung:** Der Grundriss und die Einrichtung sind in einem Rohmaß notiert (`RAEUME_ROH`, `EINSTIEGE_ROH`, die
Koordinaten in `einrichtung.gd`). Im Spiel wird alles um `BunkerPlan.SKALA` (1,4) gestreckt: Räume, Gänge und Abstände wachsen, Möbel,
Türen und Höhen bleiben gleich groß. `BunkerPlan.strecken()` rechnet einen Ort um und lässt dabei alles, was nah an einer Wand steht
(bis 1,2 m), an seiner Wand. In `einrichtung.gd` stehen Orte als `_s(Vector3(...))`, Versätze innerhalb eines Möbels bleiben ungestreckt.
Große Räume bekommen von selbst Deckenträger und Eckpfeiler (`Bunker._traeger`). Alles steht in `spiel/maps/bunker/plan.gd`:

| Konstante | Inhalt |
|---|---|
| `RAEUME` | Rechtecke mit Höhe und Bodenart; Gänge haben `gang = true`. Wo zwei Räume aneinanderliegen, entsteht von selbst ein Durchgang. |
| `SCHOTTE` | Welche Bereiche ein Schott trennt und was es kostet (750 / 1000 / 1250). Die Lage ergibt sich aus dem Durchgang. |
| `EINSTIEGE` | Lüftungsschächte, Rohre und Bodengitter, aus denen Zombies kommen, je Bereich. |

Wer alle Schotte öffnet, kann im Kreis laufen. `test_ablauf.gd` prüft, dass Räume nicht überlappen, alles zusammenhängt und jeder
Einstieg in seinem Bereich liegt.

## Wer macht was

Pfade relativ zu `spiel/`; die ganze Ordnerübersicht steht in der [README](../README.md#aufbau-von-spiel).

| Datei | Aufgabe |
|---|---|
| `maps/bunker/bunker.gd` | Map des Wellen-Modus: baut Räume und Wände aus dem Grundriss, Umgebung (Nebel, SDFGI, SSR), Navigationsnetz, startet die Partie |
| `maps/baukasten/bau.gd` | Baukasten: Blöcke, Zylinder, Modelle. Alles Feste landet in `hindernisse` – daraus wird das Navigationsnetz gebacken |
| `maps/baukasten/stoffe.gd` | Materialien (Beton, nasser Boden, Fliesen, Metall, Glas, Leuchtflächen), prozedural und zwischengespeichert |
| `maps/baukasten/beleuchtung.gd` | Neonröhren, Hängelampen, Notlicht, Scheinwerfer, Rundumlicht; Stromnetz mit Einschalt-Folge und Flackern |
| `maps/bunker/einrichtung.gd` | Möbel, Maschinen, Tanks, Reaktor, Schilder und Lampen je Bereich; Geräusche der Umgebung |
| `maps/bunker/schott.gd`, `kaufen/kaufpunkt.gd` | Panzerschott und alles, was man mit E benutzt (Schott, Munitionsschrank, Stromhebel) |
| `maps/baukasten/einstieg.gd` | Schacht, Rohr oder Gitter mit Staubwolke; liefert Startlage und Ausgang für Zombies |
| `modi/wellen/regie.gd` | Wellen-Modus: schickt Zombies aus offenen Bereichen, verbucht Punkte, holt Nachzügler näher, meldet das Ende |
| `gegner/zombie.gd` | Zombie: auftauchen, Wegfindung mit Ausweichen, Schlag, Trefferreaktion, Tod |
| `gegner/zombie_koerper.gd` | Blockmänner: Sorten (Maße, Farben, Kleidung), Kästen aus der Ruhelage des Skeletts, Atlas, gehäutete Netze |
| `gegner/blockfigur.gd` | Ein Blockmann in der Szene: Trefferzonen = Kästen, Kopf abschießen und wieder aufsetzen |
| `gegner/blockmaler.gd` | Pixeltexturen: Haut, Kleidung, Gesicht mit glühenden Augen, Blut und Dreck |

Die Zahlen des Wellen-Modus (Anzahl, Leben, Tempo, Schaden je Schwierigkeit) stehen in `modi/wellen/wellen.gd`,
Punkte in `kaufen/konto.gd`, das Leben des Spielers in `spieler/gesundheit.gd`.

## Regeln, die man kennen muss

- **Licht bleibt im Raum.** Jeder Bereich hat eine Render-Ebene (`Bunker.ebene_von`), Lampen beleuchten nur ihre Ebene plus
  Effekte, Waffe und Zombies. Vor dem Bauen `bau.ebene` setzen und Lampen über `Beleuchtung` anlegen.
- **Fest heißt: über `Bau`.** Nur was über `bau.block(…)`, `bau.modell(…)` oder `bau.kollision(…)` entsteht, kennt die
  Wegfindung. Nach dem Öffnen eines Schotts wird das Netz neu gebacken (`navigation_backen`).
- **Am Netz oder nicht.** `am_netz = true` (Standard) heißt: dunkel, bis der Hebel im Generatorraum umgelegt ist. Notlampen und
  Scheinwerfer brennen immer.
- **Kollisionsebenen:** 1 Welt, 2 Spieler, 4 Trefferzonen der Zombies, 8 Zombie-Körper.

## Leistung

Ziel sind mindestens 100 fps in 2560 × 1440 auf einer RTX 4060. Dafür: Verdecker an allen Wänden und Decken (was hinter Wänden
liegt, wird nicht gezeichnet), Lampen blenden mit dem Abstand aus, nur wenige werfen Schatten, Materialien werden geteilt.
Die Grafikstufen (F2, `kern/grafik.gd`) schalten ab: Ultra alles, Hoch ohne SSIL und mit halb aufgelöster globaler
Beleuchtung, Mittel ohne SDFGI, Leistung zusätzlich ohne Schatten, SSR und SSAO und mit FSR 2.

Gemessen wird auf Jonis Rechner – die Bau-Umgebung hat keine Grafikkarte.

## Sichtkontrolle ohne Grafikkarte

```bash
xvfb-run -a godot --path schacht-9/spiel --rendering-method gl_compatibility --resolution 1280x720 --windowed \
  --script res://tests/foto.gd -- /tmp/fotos strom=1 "ansichten=labor:-17.5:-15.5:45;reaktor:0:-18:0"
```

Der Kompatibilitäts-Renderer zeigt Aufbau, Licht und HUD, aber weder SDFGI noch Volumen-Nebel oder Spiegelungen.

## Noch nicht drin (kommt laut Bauplan später)

Weitere Waffen, Wandkauf, Zufallskiste und Werkbank (Schritt 3), Upgrade-Maschine (4), Spezialgegner und Bosse (5),
Karten, Zauber und Skilltree (6), Run-Modus (7), Menüs und Abendmodus (8). Die Schwierigkeit wählt man bis dahin nach dem Tod
mit 1/2/3.
