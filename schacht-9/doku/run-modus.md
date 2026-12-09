# Run-Modus

Der ernste Gegenpol zu den Endlos-Wellen: feste Länge, ein Ziel, ein Ende. Ein Run spielt im bestehenden Bunker und
führt auf einer festen Strecke durch drei Abschnitte. Im Hauptmenü ist er der Eintrag „Run“ (lädt dieselbe Map wie
„Bunker“, `Steuerung.modus = Steuerung.RUN`).

Joni hat am 9.12.2026 den Vorschlag so bestätigt: fester Weg Schachthalle → Lager → Labor → Reaktorhalle, je Abschnitt ein
anderes Ziel, danach drei Karten zur Wahl, ein erster Endboss, 25 bis 35 Minuten, Kernsplitter je geschafftem Abschnitt.
Die offene Frage „jedes Mal anders oder feste Strecke“ ist so entschieden: feste Strecke, zufällig sind die Karten und
welche Kühlschränke im Labor eine Probe haben.

## Ablauf

| Abschnitt | Ziel | Was passiert |
|---|---|---|
| Start | – | Nach drei Sekunden fährt das Schott zum Lager von selbst hoch. |
| 1 Lager | 4 Wellen halten | Wellen wie im Wellen-Modus (Welle 1 bis 4). |
| 2 Labor | 5 Proben bergen | Sieben Kühlschränke, fünf davon mit leuchtender Probe. Zombies rücken ohne Pause nach (so zäh wie Welle 5, jede Probe eine Welle mehr), jede Probe löst Alarm aus und lockt drei zusätzlich an. Wer nicht ins Labor geht, hat 25 Sekunden Ruhe. Danach die letzten erledigen. |
| 3 Reaktorhalle | Reaktorwesen besiegen | Ruhig, bis man die Halle betritt. Neben dem Eingang steht eine Munitionskiste (kostenlos, alle 30 s). Das Reaktorwesen erwacht hinter dem Kern, dazu bis zu vier Begleiter. |

Nach Lager und Labor kommt die Kartenwahl (drei Karten, eine nehmen), danach sind alle getragenen Waffen voll und das
Schott zum nächsten Abschnitt öffnet sich. Die Schotte auf dem Weg lassen sich nicht kaufen (`Schott.sperren`), das
Schott Generator → Reaktor bleibt den ganzen Run zu. Kantine, Werkstatt und Generatorraum sind Nebenräume wie im
Wellen-Modus (Werkbank, Resonanzkammer, Strom, Rohrpost, Anzugstation).

Der Tod beendet den Run. Kernsplitter: 10 je geschafftem Abschnitt, 25 extra für den ganzen Run, dazu einer je acht
Kills (`Run.splitter_roh`, Kernsinn aus dem Skilltree gibt den Bonus obendrauf). Der Skilltree wirkt im Run genauso wie
im Wellen-Modus.

## Karten (`modi/runs/karten.gd`)

Kräfte gibt es je Run nur einmal: Kopfjäger (+25 % Kopfschussschaden), Blutdurst (Kill heilt 8), Flinke Hände (20 %
schneller nachladen), Dickes Fell (+25 Leben), Kopfgeld (+50 % Punkte), Leichtfuß (10 % schneller sprinten) und selten
Kettenreaktion (Getötete platzen und verletzen Nachbarn). Dazu Karten aus dem, was es im Bunker schon gibt:
Werkbank-Paket (ein passender Aufsatz an die Waffe in der Hand, zuerst für leere Plätze), Anzugmodul, selten
Resonanzfunke (Resonanz Stufe I oder eine Stufe mehr) und Kriegskasse (1000/1500/2000 Punkte). Höchstens eine seltene
Karte pro Zug, was gerade nichts bringt (voller Anzug, Resonanz III, Sonderwaffe ohne Aufsätze), kommt nicht.

## Reaktorwesen (`gegner/boss/reaktorwesen.gd`)

Ein Blockmann in 1,7-facher Größe (passt mit 3 m noch durch die Schotte) mit glühendem Kern in der Brust
(`ZombieKoerper.SORTEN.reaktorwesen`, Extra `kern` in `blockmaler.gd`). 12 000 Leben auf Normal (Leicht/Schwer über
`Wellen.LEBEN_FAKTOR`). Er weiß immer, wo der Spieler ist.

- **Ansturm**: steht der Spieler 7 bis 24 m entfernt in freier Sicht, holt er aus, brüllt und rennt geradeaus los
  (9,5 m/s, bis 1,7 s, prallt an Wänden ab). Wer im Weg steht, nimmt 50 Schaden.
- **Stampfer**: steht der Spieler näher als 3,6 m, stampft er auf: 40 Schaden im Umkreis von 5,5 m, außen die Hälfte.
- **Helfer**: bei zwei Dritteln und einem Drittel seines Lebens brüllt er und ruft fünf Zombies.
- Stirbt er, reißt der Kern alle übrigen Zombies mit, nach vier Sekunden kommt das Endbild.

## Dateien

| Datei | Inhalt |
|---|---|
| `modi/runs/run.gd` | Zahlen und Texte (Abschnitte, Splitter, Ziele), headless getestet |
| `modi/runs/runregie.gd` | `RunRegie extends Regie`: Ablauf in der Szene, Kühlschränke, Munitionskiste, Boss |
| `modi/runs/karten.gd` | `Runkarten`: Karten und Ziehen |
| `modi/runs/probenschrank.gd` | Kühlschrank mit Probe (Kaufpunkt) |
| `gegner/boss/reaktorwesen.gd` | Verhalten des Endbosses |
| `ui/kartenwahl.gd`, `ui/runanzeige.gd` | Kartenwahl, Abschnitte, Ziel und Boss-Balken im HUD |

Tests: `teste_run`, `teste_runkarten` in `tests/test_logik.gd`, `teste_run` in `tests/test_ablauf.gd` (ein ganzer Run
im Zeitraffer). Fotos: `foto.gd … run=1 [karten=1] [boss=1]`.
