class_name Bohrgeschoss
extends Node3D

const TEMPO := 22.0
const REICHWEITE := 39.0
const MAX_TREFFER := 6

var _richtung: Vector3
var _schaden: float
var _rest := REICHWEITE
var _modell: Node3D
var _ignorieren: Array[RID] = []
var _getroffene: Dictionary = {}
var _waffe: WeakRef
var _farbe: Color


func starten(w: Waffe, ort: Vector3, richtung: Vector3) -> void:
	_waffe = weakref(w)
	_richtung = richtung
	_schaden = w.werte.schaden
	_ignorieren.append(w.spieler.get_rid())
	_farbe = Resonanz.farbe_von(w.resonanz) if w.resonanz != "" else Sondermodell.FARBEN.bohrkopf
	global_position = ort
	var traeger := Node3D.new()
	add_child(traeger)
	traeger.look_at(ort + richtung, Vector3.UP if absf(richtung.y) < 0.95 else Vector3.RIGHT)
	_modell = Node3D.new()
	traeger.add_child(_modell)
	var bohrer := Sondermodell.bohrer(Wirkung._leucht(_farbe, 0.93))
	bohrer.rotation.y = PI / 2.0
	_modell.add_child(bohrer)
	_modell.scale *= 0.32


func _physics_process(delta: float) -> void:
	var weg := minf(_rest, TEMPO * delta)
	var ende := global_position + _richtung * weg
	var raum := get_world_3d().direct_space_state
	_modell.rotate_z(delta * 38.0)
	var strahl := PhysicsRayQueryParameters3D.create(global_position, ende, Waffe.MASKE_SCHUSS)
	strahl.collide_with_areas = true
	# Auch bei langen Physikframes alle hitboxes entlang des Segments einzeln abfragen.
	while true:
		strahl.exclude = _ignorieren
		var treffer := raum.intersect_ray(strahl)
		if treffer.is_empty():
			break
		var zone := treffer.collider as Area3D
		if not zone or not zone.has_meta("besitzer"):
			Effekte.einschlag(get_parent(), treffer.position, treffer.normal)
			queue_free()
			return
		_ignorieren.append(treffer.rid)
		var ziel: Node3D = zone.get_meta("besitzer")
		if not is_instance_valid(ziel) or _getroffene.has(ziel.get_instance_id()):
			continue
		_getroffene[ziel.get_instance_id()] = true
		var menge := _schaden * pow(0.82, _getroffene.size() - 1)
		var zone_name: StringName = zone.get_meta("zone")
		var tot: bool = ziel.treffer(menge, zone_name, treffer.position, _richtung)
		var w := _waffe.get_ref() as Waffe
		if is_instance_valid(w):
			Wirkung.ausloesen(w, ziel, menge, zone_name, treffer.position, _richtung, tot)
			w.getroffen.emit(Waffe.KILL if tot else (Waffe.KOPF if zone_name == &"kopf" else Waffe.TREFFER))
		Wirkung._funken(get_parent(), treffer.position, _farbe, 5)
		Effekte.schadenszahl(get_parent(), treffer.position, menge, zone_name == &"kopf")
		if _getroffene.size() >= MAX_TREFFER:
			queue_free()
			return
	global_position = ende
	_rest -= weg
	if _rest <= 0.0:
		queue_free()
