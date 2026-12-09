class_name Spezialgegner
extends RefCounted
## Spezialgegner im Wellen-Modus: Zombies mit eigener Art zu jagen. Die Regie fragt bei jedem neuen Zombie waehlen();
## ist die Antwort nicht leer, ändert werte() Leben, Tempo und Sinne, und ausstatten() hängt das Verhalten an
## (gegner/spezial/verhalten.gd). Ein neuer Spezialgegner bekommt hier eine Zeile, ein Aussehen in
## ZombieKoerper.SORTEN und, wenn er etwas Eigenes tut, einen Zweig im Verhalten.
##
## Felder: name · ab (erste Welle) · gewicht (wie oft im Vergleich) · leben, tempo (Faktoren) ·
## sicht, hoeren (Faktoren der Sinne, Zombie.sicht_faktor/hoer_faktor) · alarm (Umkreis beim Entdecken) · groesse

const ARTEN := {
	"lampenschlaeger": {"name": "Lampenschläger", "ab": 3, "gewicht": 1.0, "leben": 1.3, "tempo": 1.0,
		"text": "schlägt Lampen kaputt"},
	"horcher": {"name": "Horcher", "ab": 4, "gewicht": 0.9, "leben": 1.4, "tempo": 0.95, "sicht": 0.0, "hoeren": 2.4,
		"text": "blind, hört aber jeden Schritt"},
	"nachtwache": {"name": "Nachtwache", "ab": 5, "gewicht": 0.8, "leben": 1.6, "tempo": 0.9, "sicht": 1.4,
		"text": "leuchtet mit der Taschenlampe"},
	"schreier": {"name": "Schreier", "ab": 6, "gewicht": 0.7, "leben": 0.6, "tempo": 1.3, "alarm": 35.0,
		"text": "schreit, wenn er dich sieht"},
	"zerfaller": {"name": "Zerfaller", "ab": 8, "gewicht": 0.6, "leben": 2.4, "tempo": 0.85, "groesse": 1.25,
		"text": "zerfällt in drei kleine"},
}
const ANTEIL_START := 0.08     ## Anteil der Spezialgegner in der ersten Welle, in der es sie gibt …
const ANTEIL_PRO_WELLE := 0.012
const ANTEIL_MAX := 0.25       ## … und höchstens
const SPLITTER := 3            ## so viele kleine kommen aus einem Zerfaller
const SPLITTER_LEBEN := 0.3    ## Anteil am Leben des Zerfallers
const SPLITTER_TEMPO := 1.6


## Anteil der Spezialgegner in einer Welle (0 vor der ersten Art).
static func anteil(welle: int) -> float:
	var erste := 99
	for art: String in ARTEN:
		erste = mini(erste, int(ARTEN[art].ab))
	if welle < erste:
		return 0.0
	return minf(ANTEIL_START + ANTEIL_PRO_WELLE * (welle - erste), ANTEIL_MAX)


## Welche Arten es in dieser Welle schon gibt.
static func verfuegbar(welle: int) -> Array[String]:
	var liste: Array[String] = []
	for art: String in ARTEN:
		if welle >= int(ARTEN[art].ab):
			liste.append(art)
	return liste


## Würfelt für einen neuen Zombie: "" = normaler Zombie, sonst die Art. faktor > 1 macht sie häufiger (Schwierigkeit).
static func waehlen(welle: int, zufall: RandomNumberGenerator, faktor := 1.0) -> String:
	if zufall.randf() >= anteil(welle) * faktor:
		return ""
	var liste := verfuegbar(welle)
	var summe := 0.0
	for art in liste:
		summe += float(ARTEN[art].gewicht)
	var wurf := zufall.randf() * summe
	for art in liste:
		wurf -= float(ARTEN[art].gewicht)
		if wurf <= 0.0:
			return art
	return liste[-1] if not liste.is_empty() else ""


static func name_von(art: String) -> String:
	var a: Dictionary = ARTEN.get(art, {})
	return a.get("name", art)


## Passt die Werte eines normalen Zombies (Zombie.einrichten) an die Art an.
static func werte(art: String, basis: Dictionary) -> Dictionary:
	var a: Dictionary = ARTEN.get(art, {})
	var w := basis.duplicate()
	if a.is_empty():
		return w
	w.spezial = art
	w.sorte = art
	var leben: float = basis.get("leben", 100.0)
	var tempo: float = basis.get("tempo", 1.2)
	w.leben = leben * float(a.get("leben", 1.0))
	w.tempo = tempo * float(a.get("tempo", 1.0))
	for feld in ["sicht", "hoeren", "alarm", "groesse"]:
		if a.has(feld):
			w[feld] = a[feld]
	return w


## Hängt das Verhalten an (vor add_child aufrufen oder danach, beides geht).
static func ausstatten(z: Zombie) -> void:
	if z.spezial == "" or not ARTEN.has(z.spezial):
		return
	var v := Spezialverhalten.new()
	v.name = "Spezial"
	z.add_child(v)


## Werte der kleinen Zombies, in die ein Zerfaller zerfällt.
static func splitter_werte(eltern: Zombie) -> Dictionary:
	return {
		"sorte": "splitter",
		"spezial": "splitter",
		"leben": maxf(eltern.max_leben * SPLITTER_LEBEN, 10.0),
		"tempo": maxf(eltern.tempo, 1.2) * SPLITTER_TEMPO,
		"gang": Wellen.Gang.RENNEN,
		"schaden": eltern.schaden * 0.5,
		"groesse": 0.65,
		"ziel": eltern.ziel,
	}
