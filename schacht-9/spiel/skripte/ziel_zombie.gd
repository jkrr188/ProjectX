class_name ZielZombie
extends Node3D
## Zombie als Übungsziel: steht still, zuckt bei Treffern, fällt um und steht nach kurzer Zeit wieder auf.
## Trefferzonen sind Area3D auf Ebene 4, die an den Knochen hängen und den Animationen folgen.

signal getoetet

const SKALA := 1.35
const AUFSTEHEN_NACH := 3.0
const VERWITTERT := preload("res://shader/verwittert.gdshader")

@export var modell: String = "res://assets/gegner/zombie_basic.gltf"
@export var max_leben := 100.0

var leben := 100.0
var tot := false
var _animation: AnimationPlayer
var _zonen: Array[Area3D] = []


func _ready() -> void:
	leben = max_leben
	if modell == "" or not ResourceLoader.exists(modell):
		return
	var figur: Node3D = (load(modell) as PackedScene).instantiate()
	figur.scale = Vector3.ONE * SKALA
	add_child(figur)
	_verwittern(figur)
	_animation = figur.find_child("AnimationPlayer", true, false)
	if _animation:
		for name in ["Idle", "Walk", "Run"]:
			if _animation.has_animation(name):
				_animation.get_animation(name).loop_mode = Animation.LOOP_LINEAR
		_animation.animation_finished.connect(_animation_fertig)
		_spiele("Idle", randf() * 2.0)
	var skelett: Skeleton3D = figur.find_child("Skeleton3D", true, false)
	if skelett:
		_zone(skelett, "Head", &"kopf", _kugel(0.24), Vector3(0, 0.2, 0.02))
		_zone(skelett, "Torso", &"koerper", _kapsel(0.3, 0.75), Vector3(0, 0.15, 0))
		_zone(skelett, "Hips", &"koerper", _kapsel(0.28, 0.5), Vector3.ZERO)
		for seite in [".L", ".R"]:
			_zone(skelett, "UpperArm" + seite, &"glied", _kapsel(0.09, 0.45), Vector3(0, 0.15, 0))
			_zone(skelett, "LowerArm" + seite, &"glied", _kapsel(0.08, 0.45), Vector3(0, 0.15, 0))
			_zone(skelett, "UpperLeg" + seite, &"glied", _kapsel(0.12, 0.5), Vector3(0, 0.2, 0))
			_zone(skelett, "LowerLeg" + seite, &"glied", _kapsel(0.1, 0.5), Vector3(0, 0.2, 0))
	# fester Körper, damit man nicht hindurchläuft (Ebene 1 = Welt; Schüsse treffen vorher die Zonen)
	var koerper := StaticBody3D.new()
	koerper.collision_layer = 8
	koerper.collision_mask = 0
	var form := CollisionShape3D.new()
	form.shape = _kapsel(0.35, 1.8)
	form.position.y = 0.9
	koerper.add_child(form)
	add_child(koerper)


## Dämpft die knalligen Comicfarben: fahler, dunkler, matter – passend zum Bunker.
func _verwittern(figur: Node) -> void:
	for netz in figur.find_children("*", "MeshInstance3D", true, false):
		var m := netz as MeshInstance3D
		for i in m.mesh.get_surface_count():
			var alt := m.mesh.surface_get_material(i)
			if alt is StandardMaterial3D and (alt as StandardMaterial3D).albedo_texture:
				var neu := ShaderMaterial.new()
				neu.shader = VERWITTERT
				neu.set_shader_parameter("textur", (alt as StandardMaterial3D).albedo_texture)
				m.set_surface_override_material(i, neu)


## Zieht Leben ab. Gibt true zurück, wenn dieser Treffer tötet. Treffer auf Tote zählen nicht.
func nimm_schaden(menge: float, _zone: StringName = &"koerper") -> bool:
	if tot:
		return false
	leben -= menge
	if leben <= 0.0:
		leben = 0.0
		tot = true
		getoetet.emit()
		return true
	return false


## Von der Waffe aufgerufen.
func treffer(menge: float, zone: StringName, _punkt: Vector3, _richtung: Vector3) -> bool:
	var toedlich := nimm_schaden(menge, zone)
	if toedlich:
		for z in _zonen:
			z.set_deferred("monitorable", false)
			z.set_deferred("collision_layer", 0)
		_spiele("Death")
		get_tree().create_timer(AUFSTEHEN_NACH).timeout.connect(aufstehen)
	elif not tot:
		_spiele("HitReact")
	return toedlich


func aufstehen() -> void:
	leben = max_leben
	tot = false
	for z in _zonen:
		z.collision_layer = 4
		z.monitorable = true
	_spiele("Idle")


func _spiele(name: String, start := 0.0) -> void:
	if _animation and _animation.has_animation(name):
		_animation.play(name, 0.12)
		if start > 0.0:
			_animation.seek(start, true)


func _animation_fertig(name: StringName) -> void:
	if name == &"HitReact" and not tot:
		_spiele("Idle")


func _zone(skelett: Skeleton3D, knochen: String, zone: StringName, form: Shape3D, versatz: Vector3) -> void:
	if skelett.find_bone(knochen) < 0:
		return
	var halter := BoneAttachment3D.new()
	halter.bone_name = knochen
	skelett.add_child(halter)
	var flaeche := Area3D.new()
	flaeche.collision_layer = 4
	flaeche.collision_mask = 0
	flaeche.monitoring = false
	flaeche.set_meta("zone", zone)
	flaeche.set_meta("besitzer", self)
	var huelle := CollisionShape3D.new()
	huelle.shape = form
	huelle.position = versatz
	flaeche.add_child(huelle)
	halter.add_child(flaeche)
	_zonen.append(flaeche)


static func _kugel(r: float) -> SphereShape3D:
	var s := SphereShape3D.new()
	s.radius = r
	return s


static func _kapsel(r: float, h: float) -> CapsuleShape3D:
	var s := CapsuleShape3D.new()
	s.radius = r
	s.height = maxf(h, r * 2.0)
	return s
