class_name Konto
extends RefCounted
## Punktekonto einer Partie: Punkte gibt es für Treffer und Kills (Kopfschüsse mehr),
## ausgegeben werden sie für Schotte, Munition und später Waffen und Upgrades.

signal geaendert(stand: int, aenderung: int)

const START := 500
const TREFFER := 10
const KILL := 60
const KILL_KOPF := 100
const KILL_GLIED := 50

var stand := START
var verdient := 0   ## Summe aller Gutschriften (für die Statistik am Ende)


## Punkte für einen Treffer; tödliche Treffer zählen als Kill statt als Treffer.
static func wert(zone: StringName, toedlich: bool) -> int:
	if not toedlich:
		return TREFFER
	match zone:
		&"kopf":
			return KILL_KOPF
		&"glied":
			return KILL_GLIED
	return KILL


func fuer_treffer(zone: StringName, toedlich: bool) -> int:
	var menge := wert(zone, toedlich)
	gutschrift(menge)
	return menge


func gutschrift(menge: int) -> void:
	if menge <= 0:
		return
	stand += menge
	verdient += menge
	geaendert.emit(stand, menge)


## Gibt Ausgegebenes zurück (z. B. wenn die Rohrpost gestört ist); zählt nicht als verdient.
func erstatten(menge: int) -> void:
	if menge <= 0:
		return
	stand += menge
	geaendert.emit(stand, menge)


func kann(kosten: int) -> bool:
	return kosten >= 0 and stand >= kosten


## Bucht ab, wenn genug da ist. Gibt false zurück und ändert nichts, wenn nicht.
func ausgeben(kosten: int) -> bool:
	if not kann(kosten):
		return false
	if kosten > 0:
		stand -= kosten
		geaendert.emit(stand, -kosten)
	return true
