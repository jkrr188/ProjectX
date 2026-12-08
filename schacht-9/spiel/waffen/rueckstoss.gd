class_name Rueckstoss
extends RefCounted
## Rückstoß als Winkelversatz (x = seitlich, y = hoch), in Grad.

var zufall := RandomNumberGenerator.new()


func schuss(daten: WaffenDaten) -> Vector2:
	var seite := zufall.randf_range(-daten.rueckstoss_seite, daten.rueckstoss_seite)
	var hoch := daten.rueckstoss_hoch * zufall.randf_range(0.85, 1.15)
	return Vector2(seite, hoch)


## Führt den Versatz bildratenunabhängig zurück zu null, ohne überzuschießen.
static func erholen(aktuell: Vector2, delta: float, tempo: float) -> Vector2:
	return aktuell * exp(-tempo * delta)
