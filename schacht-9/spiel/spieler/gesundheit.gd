class_name Gesundheit
extends RefCounted
## Leben des Spielers: Schläge ziehen ab, nach kurzer Ruhe heilt es von selbst wieder voll.

const MAX := 100.0
const VERZOEGERUNG := 3.5   ## Sekunden ohne Treffer, bis die Heilung beginnt
const RATE := 45.0          ## Leben pro Sekunde während der Heilung

var maximum := MAX
var wert := MAX
var tot := false
var _ruhe := 0.0


## Zieht Schaden ab. Gibt true zurück, wenn dieser Schlag tötet.
func schaden(menge: float) -> bool:
	if tot or menge <= 0.0:
		return false
	wert = maxf(wert - menge, 0.0)
	_ruhe = 0.0
	if wert <= 0.0:
		tot = true
		return true
	return false


func tick(delta: float) -> void:
	if tot:
		return
	_ruhe += delta
	if _ruhe >= VERZOEGERUNG and wert < maximum:
		wert = minf(wert + RATE * delta, maximum)


## Heilt sofort (Seelenfaden der Resonanzen), höchstens bis MAX.
func heilen(menge: float) -> void:
	if tot or menge <= 0.0:
		return
	wert = minf(wert + menge, maximum)


func anteil() -> float:
	return wert / maximum
