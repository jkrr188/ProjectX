# Schacht 9

Zombie-Survival-Shooter in der Ich-Perspektive, gebaut mit **Godot 4.7.2**. Spielt in einem unterirdischen Forschungsbunker:
Shooter-Look der frühen 2000er mit modernem Licht (globale Beleuchtung, Spiegelungen, Volumen-Nebel).

Bauplan: <https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb> · Umsetzung Schritt 1: [`doku/plan-schritt-1.md`](doku/plan-schritt-1.md) ·
Schritt 2: [`doku/schritt-2-bunker.md`](doku/schritt-2-bunker.md) · Verstecken: [`doku/tarnung.md`](doku/tarnung.md) ·
Run-Modus: [`doku/run-modus.md`](doku/run-modus.md)

## Spielstand

Ab hier ist es ein Spiel: Man startet mit der gewählten Startwaffe und 500 Punkten in der Schachthalle, Welle um Welle
kriechen Zombies aus Lüftungsschächten, Rohren und Bodengittern.

- **Acht Waffen** in vier Arten, man trägt zwei (wechseln mit Mausrad oder 1/2, die Waffe wird dabei gezogen):
  Pistolen: Dienstpistole, Wachpistole, Schnellfeuerpistole, Revolver · Schrot: Pumpgun (lädt Patrone für Patrone,
  repetiert nach jedem Schuss), Doppelflinte · Maschinenpistole · Sturmgewehr (Holzschaft, Dauerfeuer). Schrot verteilt
  8 bis 10 Kugeln, die pro Zombie als ein Treffer zählen. Jede Art hat ihren eigenen Schussklang.
- **Startwaffe** im Hauptmenü wählen (alle Waffen, gilt für alle Maps und wird gespeichert).
- **Waffeneditor** im Hauptmenü („Anpassen“): links dreht sich die Startwaffe in 3D (mit der Maus drehbar), rechts für
  jeden der sechs Plätze ein Aufsatz zum Durchblättern, dazu eine Resonanz mit Stufe I–III und die Werte im Vergleich zur
  nackten Waffe. Der Schalter oben
  rechts wählt den Spawn: **Frei** (mit Aufsätzen und Resonanz aus dem Editor) oder **Normal** (nackte Startwaffe).
- **Wandkauf**: Jede Standardwaffe außer der Dienstpistole hängt im Bunker als beleuchtete Tafel an einer Wand (Preis 500 bis
  1400): Wachpistole in der Schachthalle, Pumpgun und Doppelflinte im Lager, Maschinenpistole in der Kantine,
  Schnellfeuerpistole in der Werkstatt, Sturmgewehr im Labor, Revolver im Generatorraum. Mit E kaufen; sind beide Plätze voll, ersetzt die neue Waffe
  die in der Hand. Eine Waffe, die man schon trägt, bekommt an ihrer Tafel Munition zum halben Preis.
  In Zombie-Grube und Schießstand gibt es eine **Waffenwand** mit den Standardwaffen zum freien Nehmen.

- **Rohrpost**: Für 750 Punkte eine Kapsel ziehen und die Lieferung mit E entnehmen. Der Pool enthält Standardwaffen und mit
  18 % Chance eine Sonderwaffe. Nach drei bis fünf Zügen ist die Leitung gestört, sobald ein anderer Bereich mit Station
  offen ist: Dampf statt Waffe, die Punkte kommen zurück, und die Kapsel zieht dorthin um. Zerleger,
  Nietkanone und Bohrkopf gibt es regulär über die Rohrpost. Im Freien Modus kannst du sie auch als Startwaffe wählen
  und mit einer Resonanz ausrüsten.
- **Anzugmodule**: An der Anzugstation im Generatorraum hängt ein Schutzanzug, daneben stehen die sechs Module in Vitrinen
  (Blick auf eine Vitrine, E kauft). Ein Lämpchen zeigt grün, was eingebaut ist. Vier Module passen gleichzeitig in den Anzug.
  Das Rückenhalfter gibt einen dritten Waffenplatz (Taste 3). Der Notfallinjektor fängt einmal pro Partie einen tödlichen Treffer ab.
- **Skilltree**: Im Hauptmenü, drei Zweige (Schütze, Überleben, Arkan) mit acht Knoten und bis zu drei Stufen. Bezahlt wird
  mit Kernsplittern, die es am Ende jeder Partie im Bunker gibt (drei je überstandene Welle, einer je acht Kills).
  Wirkt im Bunker: Kopfschuss-Schaden, Nachladen, Startpunkte, Leben, Sprint, fünfter Anzugplatz, mehr Splitter,
  öfter Sonderwaffen aus der Rohrpost. Neue Knoten sind eine Zeile in `skilltree/skilltree.gd`.
- **Werkbank** in der Werkstatt: An einer Lochwand hängen in zwei Reihen 18 Aufsätze für sechs Plätze (Optik: Rotpunkt-,
  Holovisier, Zielfernrohr für Gewehr und Revolver · Lauf: Schalldämpfer, langer, kurzer, Präzisions- und schwerer Lauf ·
  Unterlauf: Griff, Laser mit sichtbarem Strahl · Magazin: groß, Trommel, Schnellwechsel, Gurt · Schaft: Klapp- und
  Präzisionsschaft · Abzug: Schnell- und Feinabzug), 500 bis 2000 Punkte. Damit lässt sich umbauen: die MP mit schwerem
  Lauf, Präzisionsschaft und Feinabzug zum Gewehr, das Sturmgewehr mit Kurzlauf, Klappschaft und Schnellabzug fast zur MP. Draufschauen und E baut den Aufsatz an die Waffe in der Hand, ohne Menü; ein neuer
  Aufsatz ersetzt den im selben Platz. Aufsätze sitzen sichtbar an der Waffe. Mit Schalldämpfer hören Zombies einen Schuss
  nur noch 6 statt 30 m weit; das Zielfernrohr vergrößert und zeigt beim Zielen den runden Blick durchs Glas.
- **Resonanzkammer** neben der Schachthalle (braucht Strom): Waffe in der Hand mit einer von sechs Resonanzen aufladen,
  Stufe I/II/III für 5000/15000/30000 Punkte. Mehr Schaden und Munition, die Waffe leuchtet in ihrer Farbe, dazu ein Effekt:
  Singularität (violett, schwarzes Loch saugt an), Überspannung (cyan, Energiebogen springt über), Echo (Geisterschuss),
  Kristallsaat (grün, Kristalle platzen), Seelenfaden (rot, Kills heilen), Zeitriss (gold, Zeitlupe-Blase).
  Jede Resonanz hat ein eigenes Bauteil an der Waffe (Kern in Ringen, Spulen mit Funkenbögen, Geisterbild, Kristalle, Adern
  mit Herz, tickende Uhrringe; Stufe III mit Lichtschein und Teilchen), eine eigene Schussspur und Klangschicht (MP und
  Sturmgewehr nur jeder dritte Schuss), Treffer lassen den Zombie in ihrer Farbe aufleuchten, und Kills sterben eigen:
  eingesaugt, verkohlt, Nachbilder, Kristall zerspringt, Seele fliegt zum Spieler, Gold rieselt weg.
- **Map** mit sieben Bereichen, geräumig gebaut (Grundriss um 1,4 gestreckt, Deckenträger in den Hallen): Schachthalle (Start), Lager, Kantine und Quartiere, Labor, Generatorraum, Reaktorhalle im Kreis,
  dazu die Werkstatt als Seitenflügel nördlich der Schachthalle
- **Schachthalle**: In der Mitte steckt ein Förderkorb im Schacht fest, oben im Schacht hängt ein Arbeitslicht (Lichtsäule im
  Nebel). Durch das Gitter des Korbs schießt man hindurch, hinein kommt man nicht; man umkreist ihn. Deckung: Betonleitwände,
  Kabeltrommel, Kisten und Spinde mit dunklen Ecken dahinter. Im Süden die fast dunkle Schleusenkammer vor dem verriegelten
  Außentor (Versteck mit nur einem Ausweg).
- **Werkstatt** (Schott 1000): Versuchsstand an der Nordwand als Platz für die Upgrade-Maschine, Lochwand im Westen als Platz
  für die Werkbank (`BunkerPlan.PLAETZE`), zwei Pfeiler zum Umkreisen, Wandwaffe an der Ostwand mit Platz für weitere Tafeln
- **Schotte** zwischen den Bereichen kosten Punkte (750 bis 1250) und fahren rumpelnd hoch; Zombies kommen nur aus offenen Bereichen
- **Wellen**: jede bringt mehr, zähere und schnellere Zombies; Punkte für Treffer (10) und Kills (60, Kopfschuss 100)
- **Spezialgegner** ab Welle 3 (bis ein Viertel der Zombies, auf Schwer häufiger, angekündigt beim ersten Auftauchen):
  Lampenschläger macht Lampen kaputt, solange er einen nicht jagt; Horcher ist blind und hört 2,4-mal so weit; die
  Nachtwache leuchtet mit einer Taschenlampe, deren Licht einen sichtbar macht; der Schreier alarmiert alles im Umkreis
  von 35 m; der Zerfaller zerfällt beim Tod in drei kleine, schnelle Zombies.
- **Blockmänner**: Die Zombies sind kantige Figuren aus Kästen mit Pixeltexturen und glühenden Augen, in fünf Sorten aus
  dem Bunker: Laborant (Kittel, Brille), Arbeiter (Overall, Helm), Wachmann (Weste, Mütze), Techniker und der seltene,
  breite Koloss. Trefferzonen sind genau die Kästen; ein tödlicher Kopfschuss lässt den Kopf als Klotz davonfliegen.
- **Strom**: Bis der Hebel im Generatorraum umgelegt ist, brennen nur Notlicht und Akku-Scheinwerfer. Danach springen
  die Lampen vom Generator aus nacheinander an, der Reaktor leuchtet.
- **Munitionsschrank** in der Schachthalle (250 Punkte, nur für Pistolen), Benutzen mit E
- **Verstecken im Dunkeln**: Zombies jagen nur, wen sie bemerkt haben. Wie weit sie einen sehen, hängt vom Licht am
  eigenen Platz, vom Ducken und vom Tempo ab: unter hellen Lampen rund 18 m, geduckt in einer dunklen Ecke knapp 2 m,
  direkt daneben immer, durch Wände nie. Schüsse hört man 30 m weit, Schritte 5 bis 10 m, geduckt gar nicht. Wer den
  Spieler aus den Augen verliert, sucht an der letzten Stelle; wer keine Spur hat, streift im weiten Umkreis herum und
  kommt erst nach gut zwei Minuten näher. Unten in der Mitte zeigt ein Auge, wie gut man versteckt ist, ein gelber Ring,
  dass ein Zombie etwas bemerkt, Gelb „Gehört“ oder „Gesucht“, was sie gerade tun, Rot heißt „Entdeckt“.
- **HUD**: Punkte, Welle, Munition, Kaufhinweis, roter Rand und Richtungsanzeige bei Schlägen; das Leben heilt nach
  kurzer Ruhe von selbst. Nach dem Tod: Statistik, Schwierigkeit mit 1/2/3 wählen, Enter startet neu.
- **Run** (im Hauptmenü): fester Weg durch den Bunker in drei Abschnitten, etwa 25 bis 35 Minuten. Im Lager vier Wellen
  halten, im Labor fünf Proben aus Kühlschränken bergen (jede löst Alarm aus), in der Reaktorhalle das **Reaktorwesen**
  besiegen: ein riesiger Blockmann mit glühendem Kern, der anstürmt, aufstampft und Helfer ruft. Nach Lager und Labor
  wählt man eine von drei Karten (Kräfte wie Kopfjäger, Blutdurst oder Kettenreaktion, dazu Aufsatz, Anzugmodul,
  Resonanz oder Punkte), danach sind alle Waffen voll. Die Schotte auf dem Weg öffnet nur der Run. Kernsplitter gibt
  es je geschafftem Abschnitt, ein ganzer Run bringt deutlich mehr als der Wellen-Modus.
- **Hauptmenü** beim Start: Bunker, Run, Zombie-Grube oder Schießstand wählen, dazu die Schwierigkeit der Wellen. Rechts steht
  ein Blockmann und zeigt, was einen erwartet. F3 führt aus jeder Map zurück ins Menü.
- **Zombie-Grube** zum Spaß, ohne Körperkontakt: Man steht auf einer Galerie und einem Steg mit Kanzel über einer vier Meter
  tiefen Grube. Unten kommen ohne Ende harmlose Zombies aus Rohren und Gittern, bleiben ein paar Meter vor einem stehen
  und greifen ins Leere. Munition geht nie aus; Punkte, Kills, Trefferquote und eine Kopfschuss-Serie (bis ×5) zählen mit.
  Gelbe Geländer halten den Spieler über eine unsichtbare Sperre, Schüsse gehen durch.
- Der **Schießstand** aus Schritt 1 ist geblieben: stehende Ziele zum Üben.
- Bewegung und Schießen wie in Schritt 1 (Zielen, Rückstoß, Trefferanzeige, Schadenszahlen)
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
R nachladen · Mausrad oder 1–3 Waffe wechseln · E benutzen (Schott, Wandkauf, Werkbank, Munition, Hebel) · +/− Mausempfindlichkeit · F2 Grafikstufe · F3 Hauptmenü ·
Esc Pause · F11 Vollbild

## Entwickeln

```bash
export GODOT=/pfad/zu/Godot_v4.7.2-stable_linux.x86_64           # optional; sonst sucht/lädt bauen.py Godot selbst
$GODOT --path schacht-9/spiel                                      # im Editor öffnen bzw. starten
python3 schacht-9/pruefen.py                                       # alle Tests, streng: jeder Skriptfehler zählt als rot
python3 schacht-9/bauen.py                                         # App exportieren → build/schacht-9.zip
```

### Aufbau von `spiel/`

Ein Ordner pro Bereich des Spiels. Was zu einer Sache gehört (Skript, Szene, Werte, Shader), liegt zusammen; nur fremde Dateien
mit Lizenz (Modelle, Texturen, Klänge) bleiben gesammelt in `assets/`.

```
spiel/
├── project.godot · icon.svg · CREDITS.md · export_presets.cfg
├── kern/                 was überall gilt: Steuerung (Autoload „Eingabe“, eingabe.gd), Grafikstufen (grafik.gd)
├── spieler/              Spieler: Laufen, Springen, Ducken, Kamera, Benutzen (spieler.gd), Leben (gesundheit.gd)
├── waffen/               Waffe in der Hand (waffe.gd), zwei Plätze und Wechsel (arsenal.gd), Werte (waffen_daten.gd), Aufsätze (aufsaetze.gd), Ausrüstung aus dem Editor (ausruestung.gd), Schaden, Rückstoß, Magazin
│   └── daten/            eine .tres pro Waffe (Liste in Arsenal.ALLE)
├── gegner/               Zombie, Übungsziel, Blockmänner: Kästen und Sorten (zombie_koerper.gd), Figur (blockfigur.gd), Pixeltexturen (blockmaler.gd)
│   ├── spezial/          Spezialgegner: Tabelle und Auswahl je Welle (spezialgegner.gd), eigenes Verhalten (verhalten.gd)
│   └── boss/             Endboss des Runs: Reaktorwesen (reaktorwesen.gd: Ansturm, Stampfer, Helfer)
├── kaufen/               Punktekonto (konto.gd), Kaufpunkte, die man mit E benutzt (kaufpunkt.gd), Wandkauf und Waffenwand (wandkauf.gd), Werkbank (werkbank.gd, aufsatzkauf.gd), Resonanzkammer (resonanzkammer.gd, resonanzwahl.gd)
├── modi/
│   ├── wellen/           Wellen-Modus: Regie (regie.gd) und Zahlen je Welle und Schwierigkeit (wellen.gd)
│   ├── runs/             Run-Modus: Abschnitte und Splitter (run.gd), Regie (runregie.gd), Karten (karten.gd), Kühlschrank mit Probe
│   └── schiessbude/      Spaß-Modus der Zombie-Grube: Nachschub (schiessbude.gd) und Punkte mit Kopfschuss-Serie (wertung.gd)
├── maps/
│   ├── baukasten/        für jede Map: Bau (Blöcke, Modelle, Kollision, Navigation), Stoffe, Beleuchtung, Einstiege, Shader abgenutzt
│   ├── bunker/           bunker.tscn, bunker.gd, Grundriss (plan.gd), Einrichtung, Schotte
│   ├── grube/            grube.tscn und grube.gd: Zombie-Grube (Galerie, Steg, Kanzel, Geländer mit Sperre)
│   └── schiessstand/     schiessstand.tscn und schiessstand.gd
├── magie/                Resonanzen: Werte je Stufe (resonanz.gd), Effekte in der Welt (wirkung.gd), Bauteil an der Waffe (resonanzoptik.gd), Schussspuren (schussspur.gd), Treffer und Tode (resonanztreffer.gd, resonanztod.gd)
├── tarnung/              Verstecken im Dunkeln: Sichtbarkeit, Erkennungsweite, Lärm, Witterung (tarnung.gd), Licht am Spieler (lichtmesser.gd)
├── ui/                   Hauptmenü (menue.tscn, Startszene), Waffeneditor (waffeneditor.gd), HUD und Tarnungsanzeige (versteck.gd), Kartenwahl und Anzeige des Runs
├── effekte/              Einschläge, Funken, Hülsen, Schadenszahlen, Blut
├── klang/                Klänge (prozedural und aus assets/klang/)
├── assets/               fremde Modelle und Klänge (CC0) nach Verwendung: waffen, gegner, klang, fabrik, station, props
└── tests/                test_logik.gd, test_ablauf.gd (Partie im Bunker, Hauptmenü, Zombie-Grube), foto.gd (Bildschirmfotos), masse.gd
```

Rechenlogik ohne Szene (Schaden, Rückstoß, Magazin, Wellen, Punktekonto, Wertung der Grube, Gesundheit, Tarnung, Kästen und Atlas der Blockmänner) liegt im
Ordner ihres Bereichs und wird in `tests/test_logik.gd` headless geprüft. Skripte finden sich über `class_name`, daher braucht ein neues Skript keine Pfade.

**Physik** rechnet Godot selbst (120 Takte pro Sekunde, `project.godot`). Die Bewegung des Spielers steht in `spieler/spieler.gd`,
alles Feste der Map entsteht über `maps/baukasten/bau.gd` (Kollision und Navigationsnetz der Zombies).
Kollisionsebenen: 1 Welt, 2 Spieler, 4 Trefferzonen der Zombies, 8 Zombie-Körper, 16 Sperren nur für den Spieler
(`Spieler.EBENE_SPERRE`, z. B. über den Geländern der Grube: Schüsse und Zombies gehen hindurch).

### Was kommt wohin

| Neu | Ordner |
|---|---|
| Waffe | Werte als `waffen/daten/<name>.tres` und Name in `Arsenal.ALLE`, Modell nach `assets/waffen/` (Quelle in `CREDITS.md`), im Bunker eine Tafel in `einrichtung.gd` |
| Aufsätze, Werkbank, Upgrade-Maschine | Werte und Logik in `waffen/`, die Maschine zum Benutzen in `kaufen/` |
| Zufallskiste | `kaufen/` (auf `kaufpunkt.gd` aufbauen, wie `wandkauf.gd`) |
| Spezialgegner, Bosse | Zeile in `Spezialgegner.ARTEN` (`gegner/spezial/`), Aussehen als Eintrag in `ZombieKoerper.SORTEN` (Maße, Farben, Kleidung, Muster in `blockmaler.gd`), Eigenes in `gegner/spezial/verhalten.gd` |
| Magie, Skilltree | je ein eigener Ordner `magie/` und `skilltree/` |
| Run-Modus | `modi/runs/` neben `modi/wellen/` und `modi/schiessbude/` |
| Neue Map | `maps/<name>/` mit `<name>.tscn` und `<name>.gd`, gebaut mit `maps/baukasten/`; im Hauptmenü als Eintrag in `Hauptmenue.EINTRAEGE` |
| Menüs, Anzeigen | `ui/` |
| Geräusche, auf die Zombies hören (Schalldämpfer, Fallen, Köder) | `Tarnung.laerm(...)` aufrufen; Hörweiten als Konstanten in `tarnung/tarnung.gd` |

Nach dem Umzug in diese Ordner (Dezember 2026) kennt ein alter Godot-Zwischenspeicher noch die alten Pfade. Einmal
`rm -rf schacht-9/spiel/.godot` oder `python3 schacht-9/pruefen.py` ausführen, dann baut Godot ihn neu.

Spielstände und Einstellungen landen in `~/.local/share/schacht-9/`. Die exportierte App (`build/`) kommt nicht ins Git.
