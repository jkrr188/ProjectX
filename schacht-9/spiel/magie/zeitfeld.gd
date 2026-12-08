class_name Zeitfeld
extends Node3D
## Felder sammeln ihre eigenen Ziele. Überlappungen wirken mit der stärksten Verlangsamung.

var dauer: float
var radius: float
var faktor: float
var _takt := 0.0
var _betroffene: Dictionary = {}


func _physics_process(delta: float) -> void:
	dauer -= delta
	if dauer <= 0.0:
		queue_free()
		return
	_takt -= delta
	if _takt > 0.0:
		return
	_takt = 0.15
	var aktuelle := {}
	var r2 := radius * radius
	for ziel in get_tree().get_nodes_in_group(Resonanz.GRUPPE_ZIELE):
		var z := ziel as Zombie
		if z and not z.ist_tot() and z.global_position.distance_squared_to(global_position) <= r2:
			var id := z.get_instance_id()
			aktuelle[id] = weakref(z)
			if not _betroffene.has(id):
				z.zeitfeld_setzen(get_instance_id(), faktor)
	for id: int in _betroffene:
		if not aktuelle.has(id):
			_entfernen(_betroffene[id])
	_betroffene = aktuelle


func _exit_tree() -> void:
	for referenz in _betroffene.values():
		_entfernen(referenz)


func _entfernen(referenz: WeakRef) -> void:
	var z := referenz.get_ref() as Zombie
	if is_instance_valid(z):
		z.zeitfeld_setzen(get_instance_id(), 1.0)
