class_name Bau
extends RefCounted
## Baukasten für die Map: Blöcke, Zylinder und Modelle mit Kollision. Merkt sich jedes feste Teil als
## Quader, damit daraus das Navigationsnetz der Zombies gebacken werden kann.

const ABGENUTZT := preload("res://maps/baukasten/abgenutzt.gdshader")

var wurzel: Node3D
## Render-Ebenen für alles, was gerade gebaut wird (eine Ebene pro Bereich, siehe Bunker.ebene_von).
## Lampen eines Bereichs beleuchten nur ihre Ebene – so scheint kein Licht durch Wände.
var ebene := 1
## feste Teile für die Wegfindung: [{xform: Transform3D, groesse: Vector3}]
var hindernisse: Array[Dictionary] = []

static var _szenen := {}
static var _stoffe := {}


func _init(ziel: Node3D) -> void:
	wurzel = ziel


func block(ort: Vector3, groesse: Vector3, stoff: Material, fest := true, drehung := 0.0, schatten := true) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	box.material = stoff
	netz.mesh = box
	netz.position = ort
	netz.rotation.y = deg_to_rad(drehung)
	if not schatten:
		netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	netz.layers = ebene
	wurzel.add_child(netz)
	if fest:
		kollision(netz.transform, groesse)
	return netz


## Unsichtbarer fester Quader (Kollision + Navigationshindernis).
func kollision(xform: Transform3D, groesse: Vector3, ebene := 1) -> StaticBody3D:
	var koerper := StaticBody3D.new()
	koerper.collision_layer = ebene
	koerper.collision_mask = 0
	var form := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = groesse
	form.shape = b
	koerper.add_child(form)
	koerper.transform = xform
	wurzel.add_child(koerper)
	hindernisse.append({"xform": xform, "groesse": groesse})
	return koerper


func zylinder(ort: Vector3, radius: float, hoehe: float, stoff: Material, achse := Vector3.UP, fest := false, seiten := 20) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = radius
	z.bottom_radius = radius
	z.height = hoehe
	z.radial_segments = seiten
	z.rings = 1
	z.material = stoff
	netz.mesh = z
	netz.position = ort
	if achse == Vector3.RIGHT:
		netz.rotation_degrees = Vector3(0, 0, 90)
	elif achse == Vector3.BACK:
		netz.rotation_degrees = Vector3(90, 0, 0)
	netz.layers = ebene
	wurzel.add_child(netz)
	if fest:
		var groesse := Vector3(radius * 1.8, hoehe, radius * 1.8)
		if achse == Vector3.RIGHT:
			groesse = Vector3(hoehe, radius * 1.8, radius * 1.8)
		elif achse == Vector3.BACK:
			groesse = Vector3(radius * 1.8, radius * 1.8, hoehe)
		kollision(Transform3D(Basis.IDENTITY, ort), groesse)
	return netz


## Lädt ein Modell (zwischengespeichert), stellt es auf und gibt ihm eine Kollisionsbox aus seinem Umriss.
## abnutzen: Bausatz-Farben über den Shader „abgenutzt“ dämpfen (Wert = Metallanteil, negativ = aus).
func modell(pfad: String, ort: Vector3, drehung := 0.0, skala := 1.0, fest := true, abnutzen := 0.25) -> Node3D:
	if not ResourceLoader.exists(pfad):
		push_warning("Modell fehlt: " + pfad)
		return null
	if not _szenen.has(pfad):
		_szenen[pfad] = load(pfad)
	var m: Node3D = (_szenen[pfad] as PackedScene).instantiate()
	m.position = ort
	m.rotation_degrees.y = drehung
	m.scale = Vector3.ONE * skala
	wurzel.add_child(m)
	for v in m.find_children("*", "VisualInstance3D", true, false):
		(v as VisualInstance3D).layers = ebene
	if abnutzen >= 0.0:
		_abnutzen(m, abnutzen)
	if fest:
		var box := umriss(m)
		if box.size != Vector3.ZERO:
			var mitte := m.transform * box.get_center()
			var groesse := box.size * skala
			kollision(Transform3D(Basis(Vector3.UP, deg_to_rad(drehung)), mitte), groesse)
	return m


## Umrissbox eines Modells in seinem eigenen Koordinatensystem (ohne Skalierung der Wurzel).
static func umriss(m: Node3D) -> AABB:
	var box := AABB()
	var erst := true
	for netz in m.find_children("*", "MeshInstance3D", true, false):
		var mi := netz as MeshInstance3D
		var t := Transform3D.IDENTITY
		var k: Node = mi
		while k != m and k is Node3D:
			t = (k as Node3D).transform * t
			k = k.get_parent()
		var b := t * mi.get_aabb()
		box = b if erst else box.merge(b)
		erst = false
	return box


func _abnutzen(m: Node, metallisch: float) -> void:
	for netz in m.find_children("*", "MeshInstance3D", true, false):
		var mi := netz as MeshInstance3D
		for i in mi.mesh.get_surface_count():
			var alt := mi.mesh.surface_get_material(i)
			if not (alt is StandardMaterial3D) or (alt as StandardMaterial3D).albedo_texture == null:
				continue
			var schluessel := "%s|%s" % [alt.get_rid(), metallisch]
			if not _stoffe.has(schluessel):
				var neu := ShaderMaterial.new()
				neu.shader = ABGENUTZT
				neu.set_shader_parameter("textur", (alt as StandardMaterial3D).albedo_texture)
				neu.set_shader_parameter("metallisch", metallisch)
				_stoffe[schluessel] = neu
			mi.set_surface_override_material(i, _stoffe[schluessel])


## Licht mit Abstandsausblendung (spart Leistung bei vielen Lampen in der ganzen Map).
static func ausblenden(licht: Light3D, ab := 26.0) -> void:
	licht.distance_fade_enabled = true
	licht.distance_fade_begin = ab
	licht.distance_fade_length = 8.0
	licht.distance_fade_shadow = minf(ab - 4.0, 20.0)


## Flächen eines Quaders (für das Backen des Navigationsnetzes aus den festen Teilen).
static func quader_flaechen(g: Vector3) -> PackedVector3Array:
	var h := g / 2.0
	var p := [Vector3(-h.x, -h.y, -h.z), Vector3(h.x, -h.y, -h.z), Vector3(h.x, h.y, -h.z), Vector3(-h.x, h.y, -h.z),
		Vector3(-h.x, -h.y, h.z), Vector3(h.x, -h.y, h.z), Vector3(h.x, h.y, h.z), Vector3(-h.x, h.y, h.z)]
	var seiten := [[0, 1, 2, 3], [5, 4, 7, 6], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7], [4, 5, 1, 0]]
	var flaechen := PackedVector3Array()
	for s in seiten:
		flaechen.append_array([p[s[0]], p[s[1]], p[s[2]], p[s[0]], p[s[2]], p[s[3]]])
	return flaechen
