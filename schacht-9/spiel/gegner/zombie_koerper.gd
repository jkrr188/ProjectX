class_name ZombieKoerper
extends RefCounted
## Gemeinsame Teile aller Zombies: Modell laden, Farben dämpfen, Trefferzonen an die Knochen hängen.
## Trefferzonen sind Area3D auf Ebene 4 mit den Metadaten „zone“ (kopf/koerper/glied) und „besitzer“.

const SKALA := 1.35
const VERWITTERT := preload("res://gegner/verwittert.gdshader")
const MODELLE := ["res://assets/gegner/zombie_basic.gltf", "res://assets/gegner/zombie_chubby.gltf",
	"res://assets/gegner/zombie_ribcage.gltf", "res://assets/gegner/zombie_arm.gltf"]
const SCHLEIFEN := ["Idle", "Walk", "Run", "Run_Arms", "Crawl"]

static var _szenen := {}
static var _stoffe := {}


static func laden(eltern: Node3D, pfad: String) -> Node3D:
	if not _szenen.has(pfad):
		_szenen[pfad] = load(pfad)
	var figur: Node3D = (_szenen[pfad] as PackedScene).instantiate()
	figur.scale = Vector3.ONE * SKALA
	eltern.add_child(figur)
	verwittern(figur)
	var anim: AnimationPlayer = figur.find_child("AnimationPlayer", true, false)
	if anim:
		for name in SCHLEIFEN:
			if anim.has_animation(name):
				anim.get_animation(name).loop_mode = Animation.LOOP_LINEAR
	return figur


## Dämpft die knalligen Comicfarben: fahler, dunkler, matter – passend zum Bunker.
static func verwittern(figur: Node) -> void:
	for netz in figur.find_children("*", "MeshInstance3D", true, false):
		var m := netz as MeshInstance3D
		for i in m.mesh.get_surface_count():
			var alt := m.mesh.surface_get_material(i)
			if alt is StandardMaterial3D and (alt as StandardMaterial3D).albedo_texture:
				var schluessel := alt.get_rid()
				if not _stoffe.has(schluessel):
					var neu := ShaderMaterial.new()
					neu.shader = VERWITTERT
					neu.set_shader_parameter("textur", (alt as StandardMaterial3D).albedo_texture)
					_stoffe[schluessel] = neu
				m.set_surface_override_material(i, _stoffe[schluessel])


static func zonen(figur: Node3D, besitzer: Object) -> Array[Area3D]:
	var liste: Array[Area3D] = []
	var skelett: Skeleton3D = figur.find_child("Skeleton3D", true, false)
	if skelett == null:
		return liste
	_zone(liste, skelett, besitzer, "Head", &"kopf", _kugel(0.24), Vector3(0, 0.2, 0.02))
	_zone(liste, skelett, besitzer, "Torso", &"koerper", _kapsel(0.3, 0.75), Vector3(0, 0.15, 0))
	_zone(liste, skelett, besitzer, "Hips", &"koerper", _kapsel(0.28, 0.5), Vector3.ZERO)
	for seite in [".L", ".R"]:
		_zone(liste, skelett, besitzer, "UpperArm" + seite, &"glied", _kapsel(0.09, 0.45), Vector3(0, 0.15, 0))
		_zone(liste, skelett, besitzer, "LowerArm" + seite, &"glied", _kapsel(0.08, 0.45), Vector3(0, 0.15, 0))
		_zone(liste, skelett, besitzer, "UpperLeg" + seite, &"glied", _kapsel(0.12, 0.5), Vector3(0, 0.2, 0))
		_zone(liste, skelett, besitzer, "LowerLeg" + seite, &"glied", _kapsel(0.1, 0.5), Vector3(0, 0.2, 0))
	return liste


static func zonen_schalten(liste: Array[Area3D], an: bool) -> void:
	for z in liste:
		z.set_deferred("monitorable", an)
		z.set_deferred("collision_layer", 4 if an else 0)


static func _zone(liste: Array[Area3D], skelett: Skeleton3D, besitzer: Object, knochen: String, zone: StringName,
		form: Shape3D, versatz: Vector3) -> void:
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
	flaeche.set_meta("besitzer", besitzer)
	var huelle := CollisionShape3D.new()
	huelle.shape = form
	huelle.position = versatz
	flaeche.add_child(huelle)
	halter.add_child(flaeche)
	liste.append(flaeche)


static func _kugel(r: float) -> SphereShape3D:
	var s := SphereShape3D.new()
	s.radius = r
	return s


static func _kapsel(r: float, h: float) -> CapsuleShape3D:
	var s := CapsuleShape3D.new()
	s.radius = r
	s.height = maxf(h, r * 2.0)
	return s
