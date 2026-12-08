class_name Rohrpostnetz
extends Node
## Die Rohrpost als Zufallskiste: Die Kapsel liegt an einer Station im Bunker. Für PREIS Punkte rattern Waffen durchs
## Glasrohr, eine bleibt stehen und kann ANGEBOT Sekunden lang genommen werden. Nach ein paar Zügen ist die Leitung
## gestört: Die Kapsel faucht davon (die Punkte gibt es zurück) und taucht an einer Station in einem anderen offenen
## Bereich wieder auf. Sonderwaffen (Arsenal.SONDER) gibt es im Bunker nur hier.
## Die Auswahl (ziehen, zieht_um) ist reine Rechenlogik und headless getestet.

signal umgezogen(station: Rohrpost)

const PREIS := 1000
const ANGEBOT := 9.0              ## so lange liegt die gezogene Waffe zum Nehmen bereit
const LAUF := 3.6                 ## so lange rattern die Waffen durchs Rohr
const ZUEGE := Vector2i(4, 8)     ## nach so vielen Zügen zieht die Kapsel um (zufällig dazwischen)
const GEWICHT_NORMAL := 1.0
const GEWICHT_SONDER := 0.55      ## jede Sonderwaffe
const GEWICHT_START := 0.4        ## die Dienstpistole kommt selten

var stationen: Array[Rohrpost] = []
var aktiv: Rohrpost
var zuege := 0
var grenze := 6
var glueck := 0.0                 ## Skilltree: Sonderwaffen kommen häufiger (0 = normal, 1 = doppelt so oft)
## Ist ein Bereich offen? (bereich -> bool); ohne: alle offen
var offen: Callable
var _zufall := RandomNumberGenerator.new()


func _init() -> void:
	_zufall.randomize()


## Gewicht einer Waffe in der Auslosung.
static func gewicht(kennung: String, mehr_sonder := 0.0) -> float:
	if kennung in Arsenal.SONDER:
		return GEWICHT_SONDER * (1.0 + mehr_sonder)
	if kennung == Arsenal.START:
		return GEWICHT_START
	return GEWICHT_NORMAL


## Lost eine Waffe aus, die der Spieler gerade nicht trägt.
static func ziehen(zufall: RandomNumberGenerator, getragen: Array, mehr_sonder := 0.0) -> String:
	var auswahl: Array[String] = []
	var summe := 0.0
	for k: String in Arsenal.ALLE:
		if not getragen.has(k):
			auswahl.append(k)
			summe += gewicht(k, mehr_sonder)
	if auswahl.is_empty():
		return Arsenal.START
	var wurf := zufall.randf() * summe
	for k in auswahl:
		wurf -= gewicht(k, mehr_sonder)
		if wurf <= 0.0:
			return k
	return auswahl[-1]


static func zieht_um(zuege_bisher: int, grenze_jetzt: int) -> bool:
	return zuege_bisher >= grenze_jetzt


func anmelden(station: Rohrpost) -> void:
	station.netz = self
	stationen.append(station)


## Die Kapsel liegt zuerst an dieser Station (laut Bauplan im Lager).
func starten(erste: Rohrpost) -> void:
	aktiv = erste
	zuege = 0
	grenze = _zufall.randi_range(ZUEGE.x, ZUEGE.y)
	for s in stationen:
		s.kapsel_setzen(s == aktiv, false)


func waffe_ziehen(getragen: Array) -> String:
	return ziehen(_zufall, getragen, glueck)


## Nach jedem Zug: true, wenn die Leitung jetzt gestört ist und die Kapsel umzieht (statt eine Waffe zu liefern).
func zug_zaehlen() -> bool:
	zuege += 1
	return zieht_um(zuege, grenze) and not _ziele().is_empty()


## Stationen in offenen Bereichen außer der aktiven.
func _ziele() -> Array[Rohrpost]:
	var liste: Array[Rohrpost] = []
	for s in stationen:
		if s != aktiv and (not offen.is_valid() or offen.call(s.bereich)):
			liste.append(s)
	return liste


## Die Kapsel verschwindet von der aktiven Station und kommt kurz darauf an einer anderen an.
func umziehen() -> void:
	var ziele := _ziele()
	if ziele.is_empty():
		return
	aktiv = ziele[_zufall.randi() % ziele.size()]
	zuege = 0
	grenze = _zufall.randi_range(ZUEGE.x, ZUEGE.y)
	var t := create_tween()
	t.tween_interval(2.5)
	t.tween_callback(func():
		aktiv.kapsel_setzen(true, true)
		umgezogen.emit(aktiv))
