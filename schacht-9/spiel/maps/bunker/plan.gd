class_name BunkerPlan
extends RefCounted
## Grundriss des Forschungsbunkers: sieben Bereiche aus Räumen und Gängen, Schotte zwischen den Bereichen
## und die Einstiege, aus denen Zombies kriechen. Meter, Boden auf y = 0, Norden ist -z.
##
##                 [Reaktorhalle]
##                 /            \
##   [Labor] ── Schott      Schott ── [Generatorraum]
##      |         [Werkstatt]            |
##    Schott          |                Schott
##      |           Schott               |
##   [Lager] ── Schott ─ [Schachthalle] ─ Schott ── [Kantine]
##                          [Schleuse]
##
## Wer alle Schotte öffnet, kann einmal im Kreis laufen. Die Werkstatt ist ein Seitenflügel nördlich der
## Schachthalle mit Platz für Upgrade-Maschine, Werkbank und Wandwaffen.

enum { EINGANG, LAGER, KANTINE, LABOR, GENERATOR, REAKTOR, WERKSTATT }

const NAMEN := ["Schachthalle", "Lager", "Kantine und Quartiere", "Labor", "Generatorraum", "Reaktorhalle", "Werkstatt"]
const WAND := 0.4
## Start südlich des Förderkorbs, Blick nach Norden auf den Korb im Lichtschacht
const START := Vector3(0, 0.05, 11.0)
## Mitte des Förderschachts in der Schachthalle (Korb unten, Schacht durch die Decke nach oben)
const SCHACHT := Vector3(0, 0, 6.0)
const SCHACHT_GROESSE := 3.5

## Freie Plätze für das, was in späteren Schritten dazukommt: ort auf dem Boden, blick zeigt zum Spieler hin.
## Die Werkstatt hält sie frei (Sockel mit Anschlüssen bzw. Lochwand), dort wird das Gerät aufgestellt.
const PLAETZE := {
	"upgrade_maschine": {"ort": Vector3(0, 0, -12.6), "blick": Vector3(0, 0, 1)},
	"werkbank": {"ort": Vector3(-9.9, 0, -9.0), "blick": Vector3(1, 0, 0)},
}

## rechteck = (x, z, Breite, Tiefe). Gänge haben gang = true (keine Eckverlängerung der Wände).
const RAEUME := [
	{"name": "eingang", "bereich": EINGANG, "rechteck": Rect2(-7, 0, 14, 12), "hoehe": 6.0, "boden": "nass",
		"deckenloch": Rect2(SCHACHT.x - SCHACHT_GROESSE / 2.0, SCHACHT.z - SCHACHT_GROESSE / 2.0, SCHACHT_GROESSE, SCHACHT_GROESSE)},
	{"name": "schleuse", "bereich": EINGANG, "rechteck": Rect2(-3, 12, 6, 4.5), "hoehe": 3.6, "boden": "nass"},
	{"name": "gang_werkstatt", "bereich": WERKSTATT, "rechteck": Rect2(-1.5, -3, 3, 3), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "werkstatt", "bereich": WERKSTATT, "rechteck": Rect2(-11, -15, 22, 12), "hoehe": 5.5, "boden": "werk"},
	{"name": "gang_lager", "bereich": LAGER, "rechteck": Rect2(-14, 3.5, 7, 3), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "lager", "bereich": LAGER, "rechteck": Rect2(-34, -6, 20, 18), "hoehe": 6.0, "boden": "nass"},
	{"name": "gang_labor", "bereich": LABOR, "rechteck": Rect2(-26, -14, 3, 8), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "labor", "bereich": LABOR, "rechteck": Rect2(-34, -32, 18, 18), "hoehe": 4.5, "boden": "fliesen"},
	{"name": "gang_reaktor_west", "bereich": REAKTOR, "rechteck": Rect2(-16, -26, 4, 3), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "reaktor", "bereich": REAKTOR, "rechteck": Rect2(-12, -46, 24, 30), "hoehe": 10.0, "boden": "nass"},
	{"name": "gang_reaktor_ost", "bereich": REAKTOR, "rechteck": Rect2(12, -26, 4, 3), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "generator", "bereich": GENERATOR, "rechteck": Rect2(16, -32, 16, 18), "hoehe": 6.0, "boden": "nass"},
	{"name": "gang_generator", "bereich": GENERATOR, "rechteck": Rect2(23, -14, 3, 8), "hoehe": 3.2, "boden": "nass", "gang": true},
	{"name": "kantine", "bereich": KANTINE, "rechteck": Rect2(14, -6, 20, 18), "hoehe": 4.0, "boden": "fliesen"},
	{"name": "gang_kantine", "bereich": KANTINE, "rechteck": Rect2(7, 3.5, 7, 3), "hoehe": 3.2, "boden": "nass", "gang": true},
]

const SCHOTTE := [
	{"von": EINGANG, "nach": LAGER, "kosten": 750},
	{"von": EINGANG, "nach": KANTINE, "kosten": 750},
	{"von": EINGANG, "nach": WERKSTATT, "kosten": 1000},
	{"von": LAGER, "nach": LABOR, "kosten": 1000},
	{"von": KANTINE, "nach": GENERATOR, "kosten": 1000},
	{"von": LABOR, "nach": REAKTOR, "kosten": 1250},
	{"von": GENERATOR, "nach": REAKTOR, "kosten": 1250},
]

## art: schacht = Lüftungsschacht unten in der Wand, rohr = großes Rohr, gitter = Bodengitter.
## ort liegt auf der Wandlinie (bzw. im Boden), blick zeigt in den Raum.
const EINSTIEGE := [
	{"bereich": EINGANG, "art": "schacht", "ort": Vector3(-3.3, 0, 0), "blick": Vector3(0, 0, 1)},
	{"bereich": EINGANG, "art": "rohr", "ort": Vector3(7, 0, 1.6), "blick": Vector3(-1, 0, 0)},
	{"bereich": EINGANG, "art": "gitter", "ort": Vector3(-4.2, 0, 9.4)},
	{"bereich": WERKSTATT, "art": "schacht", "ort": Vector3(-11, 0, -13.2), "blick": Vector3(1, 0, 0)},
	{"bereich": WERKSTATT, "art": "rohr", "ort": Vector3(7.5, 0, -15), "blick": Vector3(0, 0, 1)},
	{"bereich": WERKSTATT, "art": "gitter", "ort": Vector3(6.5, 0, -6.0)},
	{"bereich": LAGER, "art": "schacht", "ort": Vector3(-34, 0, 2), "blick": Vector3(1, 0, 0)},
	{"bereich": LAGER, "art": "schacht", "ort": Vector3(-30, 0, 12), "blick": Vector3(0, 0, -1)},
	{"bereich": LAGER, "art": "rohr", "ort": Vector3(-18, 0, -6), "blick": Vector3(0, 0, 1)},
	{"bereich": LAGER, "art": "gitter", "ort": Vector3(-20, 0, 8)},
	{"bereich": KANTINE, "art": "schacht", "ort": Vector3(34, 0, 2), "blick": Vector3(-1, 0, 0)},
	{"bereich": KANTINE, "art": "schacht", "ort": Vector3(30, 0, 12), "blick": Vector3(0, 0, -1)},
	{"bereich": KANTINE, "art": "rohr", "ort": Vector3(17, 0, -6), "blick": Vector3(0, 0, 1)},
	{"bereich": KANTINE, "art": "gitter", "ort": Vector3(21, 0, -1)},
	{"bereich": LABOR, "art": "schacht", "ort": Vector3(-34, 0, -20), "blick": Vector3(1, 0, 0)},
	{"bereich": LABOR, "art": "rohr", "ort": Vector3(-22, 0, -32), "blick": Vector3(0, 0, 1)},
	{"bereich": LABOR, "art": "gitter", "ort": Vector3(-19, 0, -22)},
	{"bereich": GENERATOR, "art": "schacht", "ort": Vector3(32, 0, -20), "blick": Vector3(-1, 0, 0)},
	{"bereich": GENERATOR, "art": "rohr", "ort": Vector3(29, 0, -32), "blick": Vector3(0, 0, 1)},
	{"bereich": GENERATOR, "art": "gitter", "ort": Vector3(19, 0, -18)},
	{"bereich": REAKTOR, "art": "schacht", "ort": Vector3(-12, 0, -38), "blick": Vector3(1, 0, 0)},
	{"bereich": REAKTOR, "art": "schacht", "ort": Vector3(12, 0, -38), "blick": Vector3(-1, 0, 0)},
	{"bereich": REAKTOR, "art": "rohr", "ort": Vector3(-6, 0, -46), "blick": Vector3(0, 0, 1)},
	{"bereich": REAKTOR, "art": "rohr", "ort": Vector3(6, 0, -46), "blick": Vector3(0, 0, 1)},
	{"bereich": REAKTOR, "art": "gitter", "ort": Vector3(-7, 0, -20)},
	{"bereich": REAKTOR, "art": "gitter", "ort": Vector3(7, 0, -20)},
]


## Die vier Seiten eines Raums: Linie, Verlauf und Außennormale.
## Rückgabe je Seite: {seite, fest (x oder z der Linie), von, bis, normale}
static func seiten(r: Rect2) -> Array[Dictionary]:
	return [
		{"seite": "n", "fest": r.position.y, "von": r.position.x, "bis": r.end.x, "normale": Vector3(0, 0, -1)},
		{"seite": "s", "fest": r.end.y, "von": r.position.x, "bis": r.end.x, "normale": Vector3(0, 0, 1)},
		{"seite": "w", "fest": r.position.x, "von": r.position.y, "bis": r.end.y, "normale": Vector3(-1, 0, 0)},
		{"seite": "o", "fest": r.end.x, "von": r.position.y, "bis": r.end.y, "normale": Vector3(1, 0, 0)},
	]


const GEGENUEBER := {"n": "s", "s": "n", "w": "o", "o": "w"}


## Durchgänge auf einer Seite von Raum i: Stellen, an denen ein Nachbarraum direkt anliegt.
## Rückgabe: [{von, bis, hoehe, nachbar (Index)}], nach „von“ sortiert.
static func durchgaenge(i: int, seite: Dictionary) -> Array[Dictionary]:
	var ergebnis: Array[Dictionary] = []
	var raum: Dictionary = RAEUME[i]
	for j in RAEUME.size():
		if j == i:
			continue
		var anderer: Dictionary = RAEUME[j]
		for s in seiten(anderer.rechteck):
			if s.seite != GEGENUEBER[seite.seite] or absf(s.fest - seite.fest) > 0.01:
				continue
			var von := maxf(seite.von, s.von)
			var bis := minf(seite.bis, s.bis)
			if bis - von > 0.1:
				ergebnis.append({"von": von, "bis": bis, "hoehe": minf(raum.hoehe, anderer.hoehe), "nachbar": j})
	ergebnis.sort_custom(func(a, b): return a.von < b.von)
	return ergebnis


## Punkt auf einer Seite (Verlaufswert t, Höhe y) in Weltkoordinaten.
static func punkt(seite: Dictionary, t: float, y := 0.0) -> Vector3:
	if seite.seite in ["n", "s"]:
		return Vector3(t, y, seite.fest)
	return Vector3(seite.fest, y, t)


## Wo das Schott zwischen zwei Bereichen sitzt: Mitte des Durchgangs auf der Linie, Breite, Höhe,
## Normale (zeigt aus dem Raum, in dessen Wand das Schott steckt, heraus) und welche Räume es trennt.
static func schott_lage(von: int, nach: int) -> Dictionary:
	for i in RAEUME.size():
		var raum: Dictionary = RAEUME[i]
		if raum.bereich != von and raum.bereich != nach:
			continue
		for seite in seiten(raum.rechteck):
			for d in durchgaenge(i, seite):
				var nachbar: Dictionary = RAEUME[d.nachbar]
				var paar := [raum.bereich, nachbar.bereich]
				if not (von in paar and nach in paar) or raum.bereich == nachbar.bereich:
					continue
				# Das Schott steckt in der Wand des Raums, der kein Gang ist.
				if raum.get("gang", false):
					continue
				var mitte: Vector3 = punkt(seite, (d.von + d.bis) / 2.0) + seite.normale * (WAND / 2.0)
				return {"mitte": mitte, "breite": d.bis - d.von, "hoehe": d.hoehe, "normale": seite.normale,
					"raum": i, "gang": d.nachbar}
	return {}


static func bereich_von(ort: Vector3) -> int:
	for raum in RAEUME:
		var r: Rect2 = raum.rechteck
		if r.grow(0.05).has_point(Vector2(ort.x, ort.z)):
			return raum.bereich
	return -1


## Punkt auf der Wand hinter ort (entgegen blick) im Raum, der ort enthält; für Dinge, die an der Wand stehen (Werkbank).
static func wand_hinter(ort: Vector3, blick: Vector3) -> Vector3:
	for raum: Dictionary in RAEUME:
		var r: Rect2 = raum.rechteck
		if raum.get("gang", false) or not r.has_point(Vector2(ort.x, ort.z)):
			continue
		if blick.x > 0.5:
			return Vector3(r.position.x, 0, ort.z)
		if blick.x < -0.5:
			return Vector3(r.end.x, 0, ort.z)
		if blick.z > 0.5:
			return Vector3(ort.x, 0, r.position.y)
		return Vector3(ort.x, 0, r.end.y)
	return ort
