class_name Ausruestung
extends RefCounted
## Ausrüstung aus dem Waffeneditor im Hauptmenü: Aufsätze und Resonanz je Waffe.
## Ein Eintrag sieht so aus: {"aufsaetze": ["rotpunkt", "gurt"], "resonanz": "echo", "stufe": 2}.
## Im freien Modus (Steuerung.frei) bekommt die Startwaffe beim Spawn ihre Ausrüstung, im normalen Modus bleibt sie nackt.

const LEER := {"aufsaetze": [], "resonanz": "", "stufe": 0}


## Nur gültige Teile behalten: bekannte Aufsätze, die an die Waffe passen (einer pro Platz), und eine bekannte Resonanz.
static func bereinigen(kennung: String, eintrag: Variant) -> Dictionary:
	var d := Arsenal.daten(kennung)
	var aus := {"aufsaetze": [] as Array[String], "resonanz": "", "stufe": 0}
	if not eintrag is Dictionary:
		return aus
	var e: Dictionary = eintrag
	var liste: Array[String] = []
	var roh: Variant = e.get("aufsaetze", [])
	if roh is Array:
		for id: Variant in roh:
			if id is String and Aufsaetze.ALLE.has(id) and Aufsaetze.passt(id, d) == "":
				liste = Aufsaetze.einsetzen(liste, id)
	aus.aufsaetze = liste
	var art := str(e.get("resonanz", ""))
	var stufe := clampi(int(e.get("stufe", 0)), 0, Resonanz.STUFEN)
	if Resonanz.ARTEN.has(art) and stufe > 0:
		aus.resonanz = art
		aus.stufe = stufe
	return aus


## Aufsätze, die an diesem Platz an die Waffe passen (für die Reihen im Editor), in der Reihenfolge von Aufsaetze.ALLE.
static func auswahl(platz: String, d: WaffenDaten) -> Array[String]:
	var ids: Array[String] = []
	for id: String in Aufsaetze.ALLE:
		if Aufsaetze.platz_von(id) == platz and Aufsaetze.passt(id, d) == "":
			ids.append(id)
	return ids


## Welcher Aufsatz sitzt am Platz? "" = keiner.
static func am_platz(liste: Array, platz: String) -> String:
	for id: String in liste:
		if Aufsaetze.platz_von(id) == platz:
			return id
	return ""


## Liste mit diesem Platz neu belegt (id = "" nimmt den Aufsatz ab).
static func belegen(liste: Array, platz: String, id: String) -> Array[String]:
	var neu: Array[String] = []
	for a: String in liste:
		if Aufsaetze.platz_von(a) != platz:
			neu.append(a)
	if id != "":
		neu = Aufsaetze.einsetzen(neu, id)
	return neu


## Ein Schritt weiter in einer Auswahl mit „nichts“ vorn: "" → erste Möglichkeit → … → letzte → "".
static func blaettern(moeglich: Array, jetzt: String, schritt: int) -> String:
	var reihe: Array = [""] + moeglich
	var i := maxi(reihe.find(jetzt), 0)
	return reihe[posmod(i + schritt, reihe.size())]


## Setzt Aufsätze und Resonanz an eine Waffe (Spawn und Vorschau im Editor).
static func anwenden(w: Waffe, eintrag: Dictionary) -> void:
	var e := bereinigen(Arsenal.kennung(w.daten), eintrag)
	w.aufsaetze_setzen(e.aufsaetze)
	var art: String = e.resonanz
	var stufe: int = e.stufe
	if art != w.resonanz or stufe != w.resonanz_stufe:
		w.resonanz_setzen(art, stufe)


## Kurzfassung fürs Menü, z. B. „Rotpunkt, Gurt · Echo II“.
static func zusammenfassung(eintrag: Dictionary) -> String:
	var teile: Array[String] = []
	for id: String in eintrag.get("aufsaetze", []):
		teile.append(Aufsaetze.name_von(id))
	var text := ", ".join(teile) if not teile.is_empty() else "ohne Aufsätze"
	var art: String = eintrag.get("resonanz", "")
	if art != "":
		text += " · %s %s" % [Resonanz.name_von(art), Resonanz.ROEMISCH[int(eintrag.get("stufe", 1))]]
	return text
