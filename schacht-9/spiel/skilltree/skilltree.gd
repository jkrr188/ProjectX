class_name Skilltree
extends RefCounted

const KNOTEN := {
	"ausdauer": {"name": "Kondition", "text": "Bunker: +10 maximales Leben", "kosten": 1, "braucht": ""},
	"montage": {"name": "Routine", "text": "Bunker: 10 % schneller nachladen", "kosten": 2, "braucht": "ausdauer"},
	"vorrat": {"name": "Vorrat", "text": "Bunker: +100 Startpunkte", "kosten": 1, "braucht": ""},
}

var punkte := 0
var freigeschaltet: Array[String] = []
var beste_welle := 0


func wellen_abschluss(welle: int) -> void:
	if welle > beste_welle:
		punkte += welle - beste_welle
		beste_welle = welle


func hindernis(id: String) -> String:
	if not KNOTEN.has(id):
		return "Unbekannte Fähigkeit"
	if id in freigeschaltet:
		return "Freigeschaltet"
	var k: Dictionary = KNOTEN[id]
	if k.braucht != "" and k.braucht not in freigeschaltet:
		return "Benötigt %s" % KNOTEN[k.braucht].name
	if punkte < k.kosten:
		return "Zu wenig Punkte"
	return ""


func lernen(id: String) -> bool:
	if hindernis(id) != "":
		return false
	punkte -= int(KNOTEN[id].kosten)
	freigeschaltet.append(id)
	return true


func laden(cfg: ConfigFile) -> void:
	freigeschaltet.clear()
	punkte = maxi(0, int(cfg.get_value("skilltree", "punkte", 0)))
	beste_welle = maxi(0, int(cfg.get_value("skilltree", "beste_welle", 0)))
	var ids: Variant = cfg.get_value("skilltree", "freigeschaltet", [])
	if ids is Array:
		for id: Variant in ids:
			if id is String and KNOTEN.has(id) and id not in freigeschaltet:
				freigeschaltet.append(id)


func speichern(cfg: ConfigFile) -> void:
	cfg.set_value("skilltree", "punkte", punkte)
	cfg.set_value("skilltree", "beste_welle", beste_welle)
	cfg.set_value("skilltree", "freigeschaltet", freigeschaltet)
