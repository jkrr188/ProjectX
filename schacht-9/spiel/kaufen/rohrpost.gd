class_name Rohrpost
extends Node3D
## Teilt eine Kapsel zwischen den erreichbaren Stationen eines Bunkers.

const PREIS := 750
const SONDER_CHANCE := 0.18

var bunker: Bunker
var stationen: Array[RohrpostStation] = []
var aktiv := 0
var zuege := 0
var bleibt := 4
var angebot := ""
var _lauf: Tween
var _zufall := RandomNumberGenerator.new()


func aufstellen(b: Bunker) -> void:
	bunker = b
	_zufall.randomize()
	bleibt = _zufall.randi_range(3, 5)
	for eintrag: Array in [
		[BunkerPlan.EINGANG, Vector3(6.7, 0, 9.0), Vector3.LEFT],
		[BunkerPlan.LAGER, Vector3(-32.8, 0, -5.7), Vector3.BACK],
		[BunkerPlan.LABOR, Vector3(-32.8, 0, -31.7), Vector3.BACK],
		[BunkerPlan.GENERATOR, Vector3(30.8, 0, -31.7), Vector3.BACK],
		[BunkerPlan.WERKSTATT, Vector3(10.7, 0, -4.7), Vector3.LEFT],
	]:
		var station := RohrpostStation.new()
		station.position = BunkerPlan.strecken(eintrag[1])
		add_child(station)
		station.aufstellen(self, eintrag[0], eintrag[2])
		stationen.append(station)
	_anzeigen()


static func ziehen(chance: float, index: int) -> String:
	var pool := Arsenal.SONDER if chance < SONDER_CHANCE else Arsenal.ALLE
	return pool[posmod(index, pool.size())]


func ordern() -> void:
	var station := stationen[aktiv]
	var wahl := ziehen(_zufall.randf(), _zufall.randi())
	zuege += 1
	_lauf = create_tween()
	for i in 7:
		var vorschau := Arsenal.daten(ziehen(_zufall.randf(), _zufall.randi()))
		_lauf.tween_callback(station.vorschau.bind(vorschau))
		_lauf.tween_interval(0.06 + i * 0.023)
	_lauf.tween_callback(func():
		angebot = wahl
		_anzeigen()
		station.lieferung_zeigen(Arsenal.daten(wahl)))
	_lauf.tween_interval(10.0)
	_lauf.tween_callback(_abschliessen)


func nehmen(sp: Spieler) -> void:
	if angebot == "":
		return
	var daten := Arsenal.daten(angebot)
	_lauf.kill()
	sp.arsenal.geben(daten)
	Steuerung.melden("Rohrpost · %s" % daten.name)
	_abschliessen()


func _abschliessen() -> void:
	angebot = ""
	_lauf = null
	if zuege >= bleibt:
		var moeglich: Array[int] = []
		for i in stationen.size():
			if i != aktiv and bunker.offen.get(stationen[i].bereich, false):
				moeglich.append(i)
		if not moeglich.is_empty():
			var alte := stationen[aktiv]
			Effekte.klang_bei(self, Klang.einstieg("rohr"), alte.global_position, -9.0)
			aktiv = moeglich[_zufall.randi_range(0, moeglich.size() - 1)]
			zuege = 0
			bleibt = _zufall.randi_range(3, 5)
			Steuerung.melden("Rohrpost verlegt: %s" % BunkerPlan.NAMEN[stationen[aktiv].bereich])
	_anzeigen()


func _anzeigen() -> void:
	for i in stationen.size():
		var status := "AUSSER BETRIEB"
		if i == aktiv:
			status = "BEREIT" if angebot == "" else Arsenal.daten(angebot).name.to_upper()
		stationen[i].status_anzeigen(status, i == aktiv)
