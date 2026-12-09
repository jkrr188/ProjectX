class_name Skilltree
extends RefCounted
## Dauerhafter Skilltree: Knoten in drei Zweigen mit mehreren Stufen, bezahlt mit Kernsplittern. Splitter gibt es am Ende
## jeder Partie im Bunker (partie_abrechnen) und jedem Run (run_abrechnen). Der Stand liegt in Steuerung.skilltree und
## wird mit den Einstellungen gespeichert (Abschnitt „skilltree“). Er wirkt im Bunker (Wellen-Modus und Run).
##
## Einen Knoten ergänzen: eine Zeile in KNOTEN. wirkung nennt je Stufe, was dazukommt (Schlüssel siehe WIRKUNGEN);
## braucht = Knoten, der vorher mindestens auf Stufe braucht_stufe gelernt sein muss. Ein neuer Schlüssel in WIRKUNGEN
## braucht eine Stelle im Spiel, die ihn liest (bisher Bunker._skilltree_anwenden).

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
		"wirkung": {"glueck": 0.35}, "text": "Rohrpost: öfter Sonderwaffen", "braucht": "kernsinn", "braucht_stufe": 1},
}
## Kosten der Knoten aus dem ersten Skilltree (vor den Kernsplittern); gelernte gibt es beim Laden als Splitter zurück.
const ALTE_KNOTEN := {"ausdauer": 1, "montage": 2, "vorrat": 1}
const SPLITTER_JE_ALTEM_PUNKT := 3

var splitter := 0
var stufen := {}          ## Knoten → gelernte Stufen
var beste_welle := 0


static func knoten_im_zweig(zweig: String) -> Array[String]:
	var liste: Array[String] = []
	for id: String in KNOTEN:
		if KNOTEN[id].zweig == zweig:
			liste.append(id)
	return liste


static func max_stufe(id: String) -> int:
	var k: Dictionary = KNOTEN.get(id, {})
	return k.get("stufen", 0)


## Kosten der nächsten Stufe (stufe_jetzt = schon gelernte Stufen); -1 = ausgereizt.
static func kosten(id: String, stufe_jetzt: int) -> int:
	var k: Dictionary = KNOTEN.get(id, {})
	var liste: Array = k.get("kosten", [])
	return int(liste[stufe_jetzt]) if stufe_jetzt >= 0 and stufe_jetzt < liste.size() else -1


## Kernsplitter für eine Partie: je überstandene Welle drei, dazu einer je acht Kills, mit Bonus aus dem Skilltree.
static func splitter_fuer(welle: int, kills: int, bonus := 0.0) -> int:
	var roh := maxi(welle - 1, 0) * 3 + maxi(kills, 0) / 8
	return int(round(roh * (1.0 + bonus)))


func stufe(id: String) -> int:
	return stufen.get(id, 0)


## Grund, warum die nächste Stufe nicht geht ("" = geht).
func hindernis(id: String) -> String:
	if not KNOTEN.has(id):
		return "Unbekannt"
	var k: Dictionary = KNOTEN[id]
	if stufe(id) >= int(k.stufen):
		return "Ausgereizt"
	var vorher: String = k.get("braucht", "")
	var noetig: int = k.get("braucht_stufe", 1)
	if vorher != "" and stufe(vorher) < noetig:
		return "Erst %s Stufe %d" % [KNOTEN[vorher].name, noetig]
	if splitter < kosten(id, stufe(id)):
		return "Zu wenig Kernsplitter"
	return ""


## Lernt die nächste Stufe. Gibt false zurück, wenn es nicht geht. Speichern macht der Aufrufer (Steuerung._speichern).
func lernen(id: String) -> bool:
	if hindernis(id) != "":
		return false
	splitter -= kosten(id, stufe(id))
	stufen[id] = stufe(id) + 1
	return true


## Splitter einer Partie gutschreiben und die beste Welle merken; gibt die Menge zurück.
func partie_abrechnen(welle: int, kills: int) -> int:
	var menge := splitter_fuer(welle, kills, float(wirkung().get("splitter", 0.0)))
	splitter += menge
	beste_welle = maxi(beste_welle, welle)
	return menge


## Splitter eines Runs gutschreiben (die Menge rechnet Run.splitter_roh), mit Bonus aus Kernsinn; gibt die Menge zurück.
func run_abrechnen(roh: int) -> int:
	var menge := roundi(maxi(roh, 0) * (1.0 + float(wirkung().get("splitter", 0.0))))
	splitter += menge
	return menge


## Alles verlernen, die Kernsplitter kommen vollständig zurück.
func zuruecksetzen() -> void:
	for id: String in stufen:
		for s in int(stufen[id]):
			splitter += kosten(id, s)
	stufen = {}


## Summe aller Wirkungen der gelernten Stufen, z. B. {"leben": 30.0, "startpunkte": 250}. Fehlende Schlüssel = 0.
func wirkung() -> Dictionary:
	var summe := {}
	for id: String in stufen:
		if not KNOTEN.has(id):
			continue
		var n := mini(int(stufen[id]), max_stufe(id))
		var w: Dictionary = KNOTEN[id].wirkung
		for schluessel: String in w:
			summe[schluessel] = summe.get(schluessel, 0) + w[schluessel] * n
	return summe


func laden(cfg: ConfigFile) -> void:
	stufen = {}
	splitter = maxi(0, int(cfg.get_value("skilltree", "splitter", 0)))
	beste_welle = maxi(0, int(cfg.get_value("skilltree", "beste_welle", 0)))
	var gespeichert: Variant = cfg.get_value("skilltree", "stufen", {})
	if gespeichert is Dictionary:
		for id: Variant in gespeichert:
			if id is String and KNOTEN.has(id):
				stufen[id] = clampi(int(gespeichert[id]), 0, max_stufe(id))
	# erster Skilltree: übrige Punkte und gelernte Knoten werden zu Kernsplittern
	var alt := maxi(0, int(cfg.get_value("skilltree", "punkte", 0)))
	var ids: Variant = cfg.get_value("skilltree", "freigeschaltet", [])
	if ids is Array:
		for id: Variant in ids:
			if id is String and ALTE_KNOTEN.has(id):
				alt += int(ALTE_KNOTEN[id])
	splitter += alt * SPLITTER_JE_ALTEM_PUNKT


func speichern(cfg: ConfigFile) -> void:
	cfg.set_value("skilltree", "splitter", splitter)
	cfg.set_value("skilltree", "stufen", stufen)
	cfg.set_value("skilltree", "beste_welle", beste_welle)
	for alt in ["punkte", "freigeschaltet"]:
		if cfg.has_section_key("skilltree", alt):
			cfg.erase_section_key("skilltree", alt)
