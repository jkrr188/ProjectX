class_name Runkarten
extends RefCounted
## Karten des Run-Modus: Nach jedem geschafften Abschnitt zieht der Run drei, eine nimmt man (ui/kartenwahl.gd). Alles
## gilt nur für diesen Run. Kräfte gibt es je Run nur einmal; die übrigen Karten greifen auf das zurück, was es im Bunker
## schon gibt: ein Aufsatz für die Waffe in der Hand, ein Anzugmodul, eine Resonanzstufe, Punkte.
##
## Eine Karte ergänzen: eine Zeile in KARTEN, wenn nötig ein Zweig in _ausfuellen (was genau sie bringt) und einer in
## RunRegie.karte_anwenden (was sie im Spiel tut). Kräfte, die bei Treffern oder Kills wirken, liest die RunRegie
## über RunRegie.kraefte.
##
## Felder: art (kraft, aufsatz, modul, resonanz, punkte) · name · text (bei Kräften fest, sonst aus _ausfuellen) ·
## gewicht (wie oft im Vergleich) · selten (höchstens eine seltene Karte pro Zug)

const KARTEN := {
	"kopfjaeger": {"art": "kraft", "name": "Kopfjäger", "text": "+25 % Kopfschussschaden", "gewicht": 1.0},
	"blutdurst": {"art": "kraft", "name": "Blutdurst", "text": "Jeder Kill heilt 8 Leben", "gewicht": 1.0},
	"flinke_haende": {"art": "kraft", "name": "Flinke Hände", "text": "20 % schneller nachladen", "gewicht": 1.0},
	"dickes_fell": {"art": "kraft", "name": "Dickes Fell", "text": "+25 maximales Leben", "gewicht": 1.0},
	"kopfgeld": {"art": "kraft", "name": "Kopfgeld", "text": "+50 % Punkte für Treffer und Kills", "gewicht": 1.0},
	"leichtfuss": {"art": "kraft", "name": "Leichtfuß", "text": "10 % schneller sprinten", "gewicht": 0.8},
	"kettenreaktion": {"art": "kraft", "name": "Kettenreaktion", "text": "Getötete Zombies platzen und reißen Nachbarn mit",
		"gewicht": 0.45, "selten": true},
	"aufsatz": {"art": "aufsatz", "name": "Werkbank-Paket", "gewicht": 1.3},
	"modul": {"art": "modul", "name": "Anzugmodul", "gewicht": 1.0},
	"resonanz": {"art": "resonanz", "name": "Resonanzfunke", "gewicht": 0.5, "selten": true},
	"kriegskasse": {"art": "punkte", "name": "Kriegskasse", "gewicht": 0.8},
}
const ART_NAMEN := {"kraft": "Kraft", "aufsatz": "Aufsatz", "modul": "Anzug", "resonanz": "Resonanz", "punkte": "Punkte"}
const KETTE_WEITE := 3.5          ## Kettenreaktion: Umkreis …
const KETTE_ANTEIL := 0.6         ## … und Schaden als Anteil am vollen Leben des Geplatzten
const BLUTDURST := 8.0
const KOPFGELD := 0.5
const KRIEGSKASSE := [1000, 1500, 2000]   ## Punkte nach Abschnitt 1, 2, 3


## Zieht bis zu „anzahl“ verschiedene Karten, die gerade etwas bringen. lage beschreibt den Spieler:
## waffe (WaffenDaten in der Hand oder null), aufsaetze, resonanz, resonanz_stufe, module, plaetze, abschnitt.
## genommen: Kennungen der Kräfte, die es in diesem Run schon gab.
static func ziehen(zufall: RandomNumberGenerator, lage: Dictionary, genommen: Array, anzahl := 3) -> Array[Dictionary]:
	var moeglich: Array[Dictionary] = []
	for id: String in KARTEN:
		var k := _ausfuellen(id, lage, zufall)
		if not k.is_empty() and id not in genommen:
			moeglich.append(k)
	var gezogen: Array[Dictionary] = []
	while gezogen.size() < anzahl and not moeglich.is_empty():
		var summe := 0.0
		for k in moeglich:
			summe += float(k.gewicht)
		var wurf := zufall.randf() * summe
		var wahl: Dictionary = moeglich[-1]
		for k in moeglich:
			wurf -= float(k.gewicht)
			if wurf <= 0.0:
				wahl = k
				break
		gezogen.append(wahl)
		moeglich.erase(wahl)
		if wahl.selten:
			for k in moeglich.duplicate():
				if k.selten:
					moeglich.erase(k)
	return gezogen


## Die fertige Karte für den Spieler (Kennung, Name, Text, Wert), oder {} wenn sie gerade nichts bringt.
static func _ausfuellen(id: String, lage: Dictionary, zufall: RandomNumberGenerator) -> Dictionary:
	var vorlage: Dictionary = KARTEN[id]
	var k := {"id": id, "art": vorlage.art, "name": vorlage.name, "text": vorlage.get("text", ""),
		"gewicht": float(vorlage.gewicht), "selten": bool(vorlage.get("selten", false)), "wert": null}
	var waffe: WaffenDaten = lage.get("waffe")
	match String(vorlage.art):
		"aufsatz":
			var frei: Array[String] = []    # Aufsätze für Plätze, die noch leer sind
			var tausch: Array[String] = []  # oder ein anderer für einen belegten Platz
			var drauf: Array = lage.get("aufsaetze", [])
			var belegt := {}
			for a: String in drauf:
				belegt[Aufsaetze.platz_von(a)] = true
			for a: String in Aufsaetze.ALLE:
				if waffe == null or a in drauf or Aufsaetze.passt(a, waffe) != "":
					continue
				if belegt.has(Aufsaetze.platz_von(a)):
					tausch.append(a)
				else:
					frei.append(a)
			var liste := frei if not frei.is_empty() else tausch
			if liste.is_empty():
				return {}
			var a := liste[zufall.randi() % liste.size()]
			k.wert = a
			k.text = "%s an %s: %s" % [Aufsaetze.name_von(a), waffe.name, Aufsaetze.ALLE[a].info]
		"modul":
			var module: Array = lage.get("module", [])
			if module.size() >= int(lage.get("plaetze", Anzug.PLAETZE)):
				return {}
			var liste: Array[String] = []
			for m: String in Anzug.MODULE:
				if m not in module:
					liste.append(m)
			if liste.is_empty():
				return {}
			var m := liste[zufall.randi() % liste.size()]
			k.wert = m
			k.text = "%s: %s" % [Anzug.MODULE[m][0], Anzug.MODULE[m][2]]
		"resonanz":
			var stufe: int = lage.get("resonanz_stufe", 0)
			if waffe == null or stufe >= Resonanz.STUFEN:
				return {}
			var art: String = lage.get("resonanz", "")
			if art == "" or stufe <= 0:
				var arten := Resonanz.ARTEN.keys()
				art = arten[zufall.randi() % arten.size()]
				stufe = 0
			k.wert = [art, stufe + 1]
			k.text = "%s: %s" % [Resonanz.waffen_name(waffe.name, art, stufe + 1), Resonanz.ARTEN[art].info]
		"punkte":
			var menge: int = KRIEGSKASSE[clampi(int(lage.get("abschnitt", 0)), 0, KRIEGSKASSE.size() - 1)]
			k.wert = menge
			k.text = "+%d Punkte" % menge
	return k
