# Schacht 9

Zombie-Survival-Shooter in der Ich-Perspektive, gebaut mit **Godot 4.7.2**. Spielt in einem unterirdischen Forschungsbunker:
Shooter-Look der frühen 2000er mit modernem Licht (globale Beleuchtung, Spiegelungen, Volumen-Nebel).

Bauplan: <https://claude.ai/artifact/3gmkCsayJ5vGaSXkmgLJeb> · Umsetzung Schritt 1: [`doku/plan-schritt-1.md`](doku/plan-schritt-1.md) ·
Schritt 2: [`doku/schritt-2-bunker.md`](doku/schritt-2-bunker.md) · Verstecken: [`doku/tarnung.md`](doku/tarnung.md)

## Stand: Schritt 2 – der Bunker, dazu Waffen und Wandkauf aus Schritt 3

Ab hier ist es ein Spiel: Man startet mit der gewählten Startwaffe und 500 Punkten in der Schachthalle, Welle um Welle
kriechen Zombies aus Lüftungsschächten, Rohren und Bodengittern.

- **Acht Waffen** in vier Arten, man trägt zwei (wechseln mit Mausrad oder 1/2, die Waffe wird dabei gezogen):
  Pistolen: Dienstpistole, Wachpistole, Schnellfeuerpistole, Revolver · Schrot: Pumpgun (lädt Patrone für Patrone,
  repetiert nach jedem Schuss), Doppelflinte · Maschinenpistole · Sturmgewehr (Holzschaft, Dauerfeuer). Schrot verteilt
  8 bis 10 Kugeln, die pro Zombie als ein Treffer zählen. Jede Art hat ihren eigenen Schussklang.
- **Startwaffe** im Hauptmenü wählen (gilt für alle Maps und wird gespeichert).
- **Wandkauf**: Jede Waffe außer der Dienstpistole hängt im Bunker als beleuchtete Tafel an einer Wand (Preis 500 bis
  1400): Wachpistole in der Schachthalle, Pumpgun und Doppelflinte im Lager, Maschinenpistole in der Kantine,
  Schnellfeuerpistole in der Werkstatt, Sturmgewehr im Labor, Revolver im Generatorraum. Mit E kaufen; sind beide Plätze voll, ersetzt die neue Waffe
  die in der Hand. Eine Waffe, die man schon trägt, bekommt an ihrer Tafel Munition zum halben Preis.
  In Zombie-Grube und Schießstand gibt es eine **Waffenwand** mit allen Waffen zum freien Nehmen.

- **Werkbank** in der Werkstatt: An einer Lochwand hängen acht Aufsätze für vier Plätze (Optik: Rotpunkt-, Holovisier,
  Zielfernrohr nur fürs Gewehr · Lauf: Schalldämpfer, langer Lauf · Unterlauf: Griff gegen Rückstoß, Laser für die Hüfte ·
  großes Magazin), 500 bis 1000 Punkte. Draufschauen und E baut den Aufsatz an die Waffe in der Hand, ohne Menü; ein neuer
  Aufsatz ersetzt den im selben Platz. Aufsätze sitzen sichtbar an der Waffe. Mit Schalldämpfer hören Zombies einen Schuss
  nur noch 6 statt 30 m weit; das Zielfernrohr vergrößert und zeigt beim Zielen den runden Blick durchs Glas.
- **Rohrpost** (Zufallsstation, 1000 Punkte): Die Kapsel schießt hoch, Waffen rattern durch die Vitrine, eine bleibt
  liegen und lässt sich 9 s lang mit E nehmen. Nach vier bis acht Zügen ist die Leitung gestört: Punkte zurück, die Kapsel
  zieht in eine andere Station in einem offenen Bereich (Lager, Labor, Reaktorhalle, Kantine). Nur hier gibt es die drei
  **Sonderwaffen** mit eigenem Schuss: Zerleger (zerlegt das Ziel in Splitter, die weitertreffen), Nietkanone (nagelt
  Zombies an die Wand) und Bohrkopf (langsamer Bohrer, der durch ganze Reihen geht). Im Menü sind sie als Startwaffe
  wählbar; Aufsätze passen nicht an sie.
- **Anzugstation** im Generatorraum: Der Schutzanzug hat vier Plätze für sechs Module (Panzerplatte 175 Leben,
  Schnelllade-Handschuh, Leisesohlen, Restlichtlinse zum Sehen im Dunkeln ohne sichtbarer zu werden, Notfallinjektor zum
  einmaligen Aufstehen, Rückenhalfter für eine dritte Waffe auf Taste 3). Eingebaute Module stehen links über den Punkten.
- **Spezialgegner** ab Welle 3 (bis ein Viertel der Zombies, angekündigt beim ersten Auftauchen): Lampenschläger macht
  Lampen kaputt, Horcher ist blind und hört doppelt so weit, die Nachtwache leuchtet mit ihrer Taschenlampe und macht
  einen so sichtbar, der Schreier alarmiert alles im Umkreis von 35 m, der Zerfaller zerfällt in drei kleine, schnelle.
- **Skilltree** im Hauptmenü: Kernsplitter vom Ende jeder Partie im Bunker gegen Stufen in drei Zweigen (Schütze,
  Überleben, Arkan) tauschen, z. B. mehr Leben, schneller nachladen, Startpunkte, ein fünfter Anzugplatz. Wirkt nur im
  Bunker, „Alles zurücksetzen“ gibt die Splitter zurück.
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
- **Hauptmenü** beim Start: Bunker, Zombie-Grube oder Schießstand wählen, dazu die Schwierigkeit der Wellen. Rechts steht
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
R nachladen · Mausrad oder 1/2 Waffe wechseln · E benutzen (Schott, Wandkauf, Werkbank, Munition, Hebel) · +/− Mausempfindlichkeit · F2 Grafikstufe · F3 Hauptmenü ·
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
├── waffen/               Waffe in der Hand (waffe.gd), zwei Plätze und Wechsel (arsenal.gd), Werte (waffen_daten.gd), Aufsätze (aufsaetze.gd), Schaden, Rückstoß, Magazin
│   └── daten/            eine .tres pro Waffe (Liste in Arsenal.ALLE); Sonderwaffen schießen über sonderwaffen.gd und geschoss.gd
├── gegner/               Zombie, Übungsziel, Blockmänner: Kästen und Sorten (zombie_koerper.gd), Figur (blockfigur.gd), Pixeltexturen (blockmaler.gd)
│   └── spezial/          Spezialgegner: Tabelle und Auswahl je Welle (spezialgegner.gd), eigenes Verhalten (verhalten.gd)
├── anzug/                Schutzanzug mit Modulen (anzug.gd), Anzugstation und Kauf (anzugstation.gd, modulkauf.gd)
├── skilltree/            Knoten und Wirkungen (fertigkeiten.gd), gespeicherter Stand und Kernsplitter (fortschritt.gd)
├── kaufen/               Punktekonto (konto.gd), Kaufpunkte, die man mit E benutzt (kaufpunkt.gd), Wandkauf und Waffenwand (wandkauf.gd), Werkbank (werkbank.gd, aufsatzkauf.gd), Rohrpost (rohrpost.gd, rohrpostnetz.gd)
├── modi/
│   ├── wellen/           Wellen-Modus: Regie (regie.gd) und Zahlen je Welle und Schwierigkeit (wellen.gd)
│   └── schiessbude/      Spaß-Modus der Zombie-Grube: Nachschub (schiessbude.gd) und Punkte mit Kopfschuss-Serie (wertung.gd)
├── maps/
│   ├── baukasten/        für jede Map: Bau (Blöcke, Modelle, Kollision, Navigation), Stoffe, Beleuchtung, Einstiege, Shader abgenutzt
│   ├── bunker/           bunker.tscn, bunker.gd, Grundriss (plan.gd), Einrichtung, Schotte
│   ├── grube/            grube.tscn und grube.gd: Zombie-Grube (Galerie, Steg, Kanzel, Geländer mit Sperre)
│   └── schiessstand/     schiessstand.tscn und schiessstand.gd
├── tarnung/              Verstecken im Dunkeln: Sichtbarkeit, Erkennungsweite, Lärm, Witterung (tarnung.gd), Licht am Spieler (lichtmesser.gd)
├── ui/                   Hauptmenü (menue.tscn, Startszene), Skilltree-Seite, HUD und Tarnungsanzeige (versteck.gd)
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
| Rohrpost-Station | `kaufen/rohrpost.gd`, Orte in `einrichtung.gd` (`bunker.rohrpost_station`) |
| Sonderwaffe | `.tres` mit `sonder = "<name>"`, Name in `Arsenal.ALLE` und `Arsenal.SONDER`, Schuss und Modell in `waffen/sonderwaffen.gd` |
| Anzugmodul | Zeile in `Anzug.MODULE`, Wirkung in `Spieler.ausstattung_anwenden`, Modell in `Anzugstation.modell` |
| Spezialgegner, Bosse | Zeile in `Spezialgegner.ARTEN` (`gegner/spezial/`), Aussehen als Eintrag in `ZombieKoerper.SORTEN`, Eigenes in `verhalten.gd` |
| Skilltree-Knoten | Zeile in `Fertigkeiten.KNOTEN`; neue Wirkung in `Fertigkeiten.WIRKUNGEN` und dort lesen, wo sie wirkt (`Bunker._fertigkeiten_anwenden`, `Spieler.ausstattung_anwenden`) |
| Magie | eigener Ordner `magie/` |
| Run-Modus | `modi/runs/` neben `modi/wellen/` und `modi/schiessbude/` |
| Neue Map | `maps/<name>/` mit `<name>.tscn` und `<name>.gd`, gebaut mit `maps/baukasten/`; im Hauptmenü als Eintrag in `Hauptmenue.EINTRAEGE` |
| Menüs, Anzeigen | `ui/` |
| Geräusche, auf die Zombies hören (Schalldämpfer, Fallen, Köder) | `Tarnung.laerm(...)` aufrufen; Hörweiten als Konstanten in `tarnung/tarnung.gd` |

Nach dem Umzug in diese Ordner (Dezember 2026) kennt ein alter Godot-Zwischenspeicher noch die alten Pfade. Einmal
`rm -rf schacht-9/spiel/.godot` oder `python3 schacht-9/pruefen.py` ausführen, dann baut Godot ihn neu.

Spielstände und Einstellungen landen in `~/.local/share/schacht-9/`. Die exportierte App (`build/`) kommt nicht ins Git.
