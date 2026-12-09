class_name Fertigkeiten
extends RefCounted
## Dauerhafter Skilltree: Knoten in drei Zweigen, bezahlt mit Kernsplittern, die man am Ende jeder Partie im Bunker
## bekommt. Was gelernt ist, steht in Fortschritt (user://fortschritt.cfg) und wirkt nur im Bunker (Wellen-Modus).
##
## Einen Knoten ergänzen: eine Zeile in KNOTEN. wirkung nennt je Stufe, was dazukommt (Schlüssel siehe WIRKUNGEN);
## braucht = Knoten, der vorher mindestens auf Stufe braucht_stufe gelernt sein muss. Ein neuer Schlüssel in WIRKUNGEN
## braucht eine Stelle im Spiel, die ihn liest (bisher Bunker._fertigkeiten_anwenden und Spieler.ausstattung_anwenden).

const ZWEIGE := ["schuetze", "ueberleben", "arkan"]
const ZWEIG_NAMEN := {"schuetze": "Schütze", "ueberleben": "Überleben", "arkan": "Arkan"}
## Was ein Knoten bewirken kann und wie es im Spiel heißt (für die Zusammenfassung auf der Skilltree-Seite).
const WIRKUNGEN := {
	"startpunkte": "Punkte zum Start",
	"kopfschuss": "Kopfschuss-Schaden",
	"nachladen": "schneller nachladen",
	"leben": "Leben",
	"sprint": "schneller sprinten",
	"anzug_plaetze": "Anzugplatz",
	"glueck": "Sonderwaffen aus der Rohrpost",
	"splitter": "Kernsplitter",
}
const KNOTEN := {
	# Schütze
	"ruhige_hand": {"zweig": "schuetze", "name": "Ruhige Hand", "stufen": 3, "kosten": [3, 5, 8],
		"wirkung": {"kopfschuss": 0.1}, "text": "+10 % Kopfschuss-Schaden je Stufe"},
	"schnellgriff": {"zweig": "schuetze", "name": "Schnellgriff", "stufen": 3, "kosten": [4, 6, 9],
		"wirkung": {"nachladen": 0.08}, "text": "Nachladen 8 % schneller je Stufe", "braucht": "ruhige_hand", "braucht_stufe": 1},
	"kriegskasse": {"zweig": "schuetze", "name": "Kriegskasse", "stufen": 2, "kosten": [6, 10],
		"wirkung": {"startpunkte": 250}, "text": "+250 Punkte zum Start je Stufe", "braucht": "schnellgriff", "braucht_stufe": 1},
	# Überleben
	"zaeh": {"zweig": "ueberleben", "name": "Zäh", "stufen": 3, "kosten": [3, 5, 8],
		"wirkung": {"leben": 15.0}, "text": "+15 Leben je Stufe"},
	"lange_beine": {"zweig": "ueberleben", "name": "Lange Beine", "stufen": 2, "kosten": [4, 7],
		"wirkung": {"sprint": 0.06}, "text": "Sprint 6 % schneller je Stufe", "braucht": "zaeh", "braucht_stufe": 1},
	"anzugtasche": {"zweig": "ueberleben", "name": "Anzugtasche", "stufen": 1, "kosten": [14],
		"wirkung": {"anzug_plaetze": 1}, "text": "ein fünfter Platz im Anzug", "braucht": "zaeh", "braucht_stufe": 2},
	# Arkan (später auch Magie)
	"kernsinn": {"zweig": "arkan", "name": "Kernsinn", "stufen": 3, "kosten": [3, 6, 9],
		"wirkung": {"splitter": 0.1}, "text": "+10 % Kernsplitter je Stufe"},
	"glueckskapsel": {"zweig": "arkan", "name": "Glückskapsel", "stufen": 2, "kosten": [5, 9],
		"wirkung": {"glueck": 0.35}, "text": "öfter Sonderwaffen aus der Rohrpost", "braucht": "kernsinn", "braucht_stufe": 1},
}


static func knoten_im_zweig(zweig: String) -> Array[String]:
	var liste: Array[String] = []
	for id: String in KNOTEN:
		if KNOTEN[id].zweig == zweig:
			liste.append(id)
	return liste


static func max_stufe(id: String) -> int:
	var k: Dictionary = KNOTEN.get(id, {})
	return k.get("stufen", 0)


## Kosten der nächsten Stufe (stufe = schon gelernte Stufen); -1 = ausgereizt.
static func kosten(id: String, stufe: int) -> int:
	var k: Dictionary = KNOTEN.get(id, {})
	var liste: Array = k.get("kosten", [])
	return int(liste[stufe]) if stufe >= 0 and stufe < liste.size() else -1


## Grund, warum die nächste Stufe nicht geht ("" = geht). stufen = gelernte Stufen je Knoten.
static func hindernis(id: String, stufen: Dictionary, splitter: int) -> String:
	if not KNOTEN.has(id):
		return "Unbekannt"
	var k: Dictionary = KNOTEN[id]
	var hat: int = stufen.get(id, 0)
	if hat >= int(k.stufen):
		return "Ausgereizt"
	var vorher: String = k.get("braucht", "")
	if vorher != "" and int(stufen.get(vorher, 0)) < int(k.get("braucht_stufe", 1)):
		return "Erst %s Stufe %d" % [KNOTEN[vorher].name, int(k.get("braucht_stufe", 1))]
	if splitter < kosten(id, hat):
		return "Zu wenig Kernsplitter"
	return ""


## Summe aller Wirkungen der gelernten Stufen, z. B. {"leben": 30.0, "startpunkte": 250}. Fehlende Schlüssel = 0.
static func wirkung(stufen: Dictionary) -> Dictionary:
	var summe := {}
	for id: String in stufen:
		if not KNOTEN.has(id):
			continue
		var n := mini(int(stufen[id]), max_stufe(id))
		var w: Dictionary = KNOTEN[id].wirkung
		for schluessel: String in w:
			summe[schluessel] = summe.get(schluessel, 0) + w[schluessel] * n
	return summe


## Kernsplitter für eine Partie: je überstandene Welle drei, dazu einer je acht Kills, mit Bonus aus dem Skilltree.
static func splitter_fuer(statistik: Dictionary, bonus := 0.0) -> int:
	var welle: int = statistik.get("welle", 0)
	var kills: int = statistik.get("kills", 0)
	var roh := maxi(welle - 1, 0) * 3 + kills / 8
	return int(round(roh * (1.0 + bonus)))
