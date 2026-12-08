# Schacht 9 – Verstecken im Dunkeln (Tarnung)

Zombies jagen nur, wen sie bemerkt haben. Wer sich geduckt in eine dunkle Ecke drückt und still hält, an dem laufen sie
vorbei. Wer direkt neben einem Zombie steht, im Licht herumläuft oder schießt, wird entdeckt. Gilt im Wellen-Modus des
Bunkers; die harmlosen Zombies der Grube und die Ziele im Schießstand bleiben, wie sie sind.

## Ablauf

1. **Licht messen** (`tarnung/lichtmesser.gd`, zehnmal pro Sekunde): Helligkeit an Hüfte und Kopf des Spielers aus allen
   Lampen der Map. Abklingen und Lichtkegel rechnet er wie Godots Beleuchtung; für die sechs hellsten Lampen prüft je ein
   Strahl, ob eine Wand, ein Regal oder eine Kiste dazwischen steht (dann zählt nur Streulicht). Im Bunker zählen nur Lampen,
   die den Bereich beleuchten, in dem der Spieler steht (`Bunker.ebene_bei`). Kostet etwa 0,06 ms pro Messung, keine Grafikkarte.
2. **Sichtbarkeit** (`tarnung/tarnung.gd`, `Tarnung.berechne`): Licht als Anteil `L / (L + 0,3)`, nie unter 0,06 (Zombies
   sehen ein wenig im Dunkeln), mal 0,5 beim Ducken, mal 0,75 bis 1,15 je nach Tempo.
3. **Sehen** (`Zombie._wahrnehmung`, fünfmal pro Sekunde): Erkennungsweite = 1,6 m + 26 m × Sichtbarkeit. Der Spieler muss
   im Blickfeld (etwa ±66°) und frei sichtbar sein (Strahl auf Kopf oder Brust). Dann wächst die Aufmerksamkeit, am Rand
   der Weite langsam, nah schnell. Bei 1 jagt der Zombie, knurrt und reißt die Zombies im Umkreis von 8 m mit. Unter 1,6 m
   bemerkt er den Spieler immer, auch von hinten und im Dunkeln.
4. **Hören** (`Tarnung.laerm`): Schuss 30 m, Sprinten 10 m, Gehen 5 m, Landung nach Sprung 7 m, geduckt nichts. Wer im
   ersten Drittel der Hörweite ist, weiß genau, wo der Spieler steht, und jagt. Die anderen laufen zur Stelle (mit etwas
   Ungenauigkeit) und suchen dort. Ein Treffer verrät den Schützen immer.
5. **Suchen**: Ohne Spur wandert ein Zombie der **Witterung** nach, zu einem Punkt im Umkreis von 9 m um den Spieler. Je
   länger der Spieler unentdeckt bleibt, desto enger wird der Umkreis (nach 60 s nur noch 2 m). So endet auch eine Welle,
   in der man sich versteckt. An jeder Stelle bleibt er kurz stehen und sieht sich um.
6. **Verlieren**: Wer jagt, verliert den Spieler, wenn er ihn 3 s lang weder sieht noch hört. Dann sucht er an der letzten
   Stelle und drei Stellen drumherum.

Typische Erkennungsweiten (gemessen im Bunker mit Strom):

| Platz | stehend | geduckt, still |
|---|---|---|
| unter den Neonröhren der Schleuse | 18–19 m | etwa 10 m |
| Halbschatten an einer Notlampe | 5–9 m | 3–5 m |
| dunkle Ecke | etwa 3 m | etwa 2,2 m |

## Anzeige

Unten in der Mitte (`ui/versteck.gd`): ein Auge, das sich öffnet, je besser man zu sehen ist, vier Striche und die Stufe
(Versteckt, Im Schatten, Sichtbar, Gut sichtbar). Bemerkt ein Zombie etwas, füllt sich ein gelber Ring; jagt einer, wird
alles rot und zeigt „Entdeckt“. Gut versteckt dunkelt der Bildrand leicht ab.

## Stellschrauben

Alle Zahlen stehen als Konstanten oben in `tarnung/tarnung.gd` (Sichtweite, Nahsinn, Hörweiten, Witterung, Stufen).
Ein späterer Schalldämpfer (Werkbank) kann die Hörweite des Schusses in `Waffe.schiessen` verkleinern.
Tests: `test_logik.gd` (`teste_tarnung`: Rechnungen) und `test_ablauf.gd` (`teste_verstecken`: Licht im Bunker, Schatten
hinter einer Wand, Zombie läuft vorbei, entdeckt, verliert die Spur, Lärm, Treffer).
