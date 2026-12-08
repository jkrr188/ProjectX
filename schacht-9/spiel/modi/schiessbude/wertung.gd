class_name Wertung
extends RefCounted
## Punkte und Statistik der Schießbude (Zombie-Grube). Reine Rechnung, ohne Szene.
## Kopfschuss-Serie: tödliche Kopfschüsse hintereinander. Ein Fehlschuss oder ein Kill ohne Kopfschuss beendet sie.
## Jeder Kopfschuss-Kill zählt so viel mal mehr, wie die Serie lang ist (höchstens MAX_FAKTOR).

signal geaendert(punkte: int, aenderung: int)
signal serie_erreicht(laenge: int)   ## bei 3, 5, 10, 15, 20 …

const TREFFER := 10
const KILL := 60
const KOPF_KILL := 100
const MAX_FAKTOR := 5

var punkte := 0
var schuesse := 0
var treffer := 0
var kills := 0
var kopfschuesse := 0
var serie := 0
var beste_serie := 0
var _getroffen_seit_schuss := false


## Ein Schuss ist gefallen (nach seinen Treffern gemeldet). Ging er daneben, ist die Serie vorbei.
func schuss() -> void:
	schuesse += 1
	if not _getroffen_seit_schuss:
		serie = 0
	_getroffen_seit_schuss = false


## Ein Treffer auf einen Zombie. Gibt die gutgeschriebenen Punkte zurück.
func treffer_melden(zone: StringName, toedlich: bool) -> int:
	treffer += 1
	_getroffen_seit_schuss = true
	var plus := TREFFER
	if toedlich:
		kills += 1
		if zone == &"kopf":
			kopfschuesse += 1
			serie += 1
			beste_serie = maxi(beste_serie, serie)
			plus += KOPF_KILL * faktor()
			if serie == 3 or (serie >= 5 and serie % 5 == 0):
				serie_erreicht.emit(serie)
		else:
			serie = 0
			plus += KILL
	punkte += plus
	geaendert.emit(punkte, plus)
	return plus


## Vervielfacher für den nächsten bzw. gerade gezählten Kopfschuss-Kill.
func faktor() -> int:
	return clampi(serie, 1, MAX_FAKTOR)


## Anteil der Schüsse, die einen Zombie getroffen haben (0 bis 1).
func quote() -> float:
	return minf(float(treffer) / schuesse, 1.0) if schuesse > 0 else 0.0
