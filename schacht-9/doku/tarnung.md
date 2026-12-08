# Schacht 9 – Verstecken im Dunkeln (Tarnung)

Zombies jagen nur, wen sie bemerkt haben. Wer sich geduckt in eine dunkle Ecke drückt und still hält, an dem laufen sie
vorbei. Wer direkt neben einem Zombie steht, im Licht herumläuft oder schießt, wird entdeckt. Grundsatz: Ein Zombie weiß
nur, was er selbst sieht oder hört. Durch Wände sieht er nichts, und ohne Sicht und Geräusch verliert er die Spur. Gilt im Wellen-Modus des
Bunkers; die harmlosen Zombies der Grube und die Ziele im Schießstand bleiben, wie sie sind.

## Ablauf

1. **Licht messen** (`tarnung/lichtmesser.gd`, zehnmal pro Sekunde): Helligkeit an Hüfte und Kopf des Spielers aus allen
   Lampen der Map. Abklingen und Lichtkegel rechnet er wie Godots Beleuchtung; für die sechs hellsten Lampen prüft je ein
   Strahl, ob eine Wand, ein Regal oder eine Kiste dazwischen steht (dann zählt nur Streulicht). Im Bunker zählen nur Lampen,
   die den Bereich beleuchten, in dem der Spieler steht (`Bunker.ebene_bei`). Kostet etwa 0,06 ms pro Messung, keine Grafikkarte.
2. **Sichtbarkeit** (`tarnung/tarnung.gd`, `Tarnung.berechne`): Licht als Anteil `L / (L + 0,3)`, nie unter 0,06 (Zombies
   sehen ein wenig im Dunkeln), mal 0,5 beim Ducken, mal 0,75 bis 1,15 je nach Tempo.
3. **Sehen** (`Zombie._wahrnehmung`, fünfmal pro Sekunde): Erkennungsweite = 1,2 m + 26 m × Sichtbarkeit. Der Spieler muss
   im Blickfeld (etwa ±66°) und frei sichtbar sein (Strahl auf Kopf oder Brust). Dann wächst die Aufmerksamkeit, am Rand
   der Weite langsam, nah schnell. Bei 1 jagt der Zombie und knurrt; Zombies im Umkreis von 8 m hören das und kommen
   nachsehen, jagen aber erst, wenn sie den Spieler selbst sehen. Unter 1,2 m bemerkt er den Spieler immer, auch von
   hinten und im Dunkeln, aber nie durch eine Wand.
4. **Hören** (`Tarnung.laerm`): Schuss 30 m, Sprinten 10 m, Gehen 5 m, Landung nach Sprung 7 m, geduckt nichts. Wer im
   ersten Drittel der Hörweite ist, weiß genau, wo der Spieler steht, und jagt. Die anderen laufen zur Stelle (mit etwas
   Ungenauigkeit) und suchen dort. Ein Treffer verrät den Schützen immer.
5. **Streifen**: Ohne Spur streift ein Zombie der **Witterung** nach, zu Punkten auf einem Ring 8 bis 14 m um den
   Spieler: vorbei, nicht auf ihn zu. Je länger der Spieler unentdeckt bleibt, desto enger wird der Ring, erst gegen Ende
   spürbar (nach 1 Minute noch über 11 m, nach 2½ Minuten 1,5 bis 2,5 m). So endet auch eine Welle, in der man sich
   versteckt. Jede neue Welle beginnt wieder weit. An jeder Stelle bleibt der Zombie kurz stehen und sieht sich um.
6. **Verfolgen und Verlieren**: Wer jagt, behält den Spieler bis 1,4 × Erkennungsweite + 1 m im Auge, aber nur mit freier
   Sicht (versteckt also nur bis etwa 3,5 m). Schritte und Schüsse hört er weiter. Sieht und hört er 2,5 s lang nichts,
   verliert er die Spur und sucht an der letzten Stelle und drei Stellen drumherum.

Typische Erkennungsweiten (gemessen im Bunker mit Strom):

| Platz | stehend | geduckt, still |
|---|---|---|
| unter den Neonröhren der Schleuse | 18–19 m | etwa 10 m |
| Halbschatten an einer Notlampe | 5–9 m | 3–5 m |
| dunkle Ecke | etwa 2,5 m | etwa 1,8 m |

## Anzeige

Unten in der Mitte (`ui/versteck.gd`): ein Auge, das sich öffnet, je besser man zu sehen ist, vier Striche und die Stufe
(Versteckt, Im Schatten, Sichtbar, Gut sichtbar). Bemerkt ein Zombie etwas, füllt sich ein gelber Ring. Was die Zombies
tun, steht vor der Stufe (`Tarnung.anzeige`): rot „Entdeckt“, wenn einer jagt; gelb „Gehört“, wenn einer einem Geräusch
oder Knurren nachgeht; gelb „Gesucht“, wenn einer dort sucht, wo er den Spieler verloren hat. Zombies, die nur der
Witterung nach herumstreifen, zeigt die Anzeige nicht: dann weiß auch keiner, wo man ist. Gut versteckt dunkelt der
Bildrand leicht ab.

## Stellschrauben

Alle Zahlen stehen als Konstanten oben in `tarnung/tarnung.gd` (Sichtweite, Nahsinn, Hörweiten, Witterung, Stufen).
Ein späterer Schalldämpfer (Werkbank) kann die Hörweite des Schusses in `Waffe.schiessen` verkleinern.
Tests: `test_logik.gd` (`teste_tarnung`: Rechnungen, Anzeige, Witterung) und `test_ablauf.gd`: im Bunker Licht und Schatten
(`teste_verstecken`), das Verhalten in einem eigenen Testraum mit Mauer (`teste_tarnung_im_testraum`, unabhängig von
Umbauten der Map): Witterung führt vorbei, Zombie läuft am Versteck vorbei, entdeckt den sichtbaren Spieler, verliert ihn
versteckt und hinter der Mauer, direkt daneben entdeckt, durch die Mauer nicht, Knurren, Schuss, Treffer.
