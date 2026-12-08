class_name Magazin
extends RefCounted
## Munition einer Waffe: Inhalt im Magazin plus Reserve.

var groesse: int
var inhalt: int
var reserve: int


func _init(daten: WaffenDaten) -> void:
	groesse = daten.magazin
	inhalt = daten.magazin
	reserve = daten.reserve


func kann_schiessen() -> bool:
	return inhalt > 0


func schiessen() -> bool:
	if inhalt <= 0:
		return false
	inhalt -= 1
	return true


func kann_nachladen() -> bool:
	return inhalt < groesse and reserve > 0


func nachladen() -> void:
	var noetig := mini(groesse - inhalt, reserve)
	inhalt += noetig
	reserve -= noetig


## Eine Patrone aus der Reserve ins Magazin (Pumpgun). Gibt false zurück, wenn es nichts zu laden gibt.
func nachladen_eine() -> bool:
	if not kann_nachladen():
		return false
	inhalt += 1
	reserve -= 1
	return true
