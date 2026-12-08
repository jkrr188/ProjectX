class_name Effekte
extends RefCounted
## Kurzlebige Effekte: Einschläge, Funken, Hülsen, Schadenszahlen, Blut.

const MAX_LOECHER := 60
const MAX_HUELSEN := 24

static var _loecher: Array[Node] = []
static var _huelsen: Array[Node] = []
static var _loch_textur: Texture2D
static var _funken_material: StandardMaterial3D
static var _blut_material: StandardMaterial3D
static var _huelsen_material: StandardMaterial3D
static var _huelsen_mesh: CylinderMesh


## Einschussloch, Funken und Staub an einer Wand oder am Boden.
static func einschlag(welt: Node, punkt: Vector3, normale: Vector3) -> void:
	var loch := Decal.new()
	loch.texture_albedo = _loch()
	loch.size = Vector3(0.09, 0.12, 0.09)
	loch.upper_fade = 0.0
	loch.lower_fade = 0.0
	welt.add_child(loch)
	loch.global_position = punkt
	_ausrichten(loch, normale)
	loch.rotate_object_local(Vector3.UP, randf() * TAU)
	_loecher.append(loch)
	if _loecher.size() > MAX_LOECHER:
		var alt: Node = _loecher.pop_front()
		if is_instance_valid(alt):
			alt.queue_free()
	_partikel(welt, punkt, normale, _funken(), 14, 6.0, 0.25, Vector3(0.015, 0.015, 0.015))
	_partikel(welt, punkt, normale, _staub(), 8, 1.2, 0.7, Vector3(0.08, 0.08, 0.08))
	_klang(welt, Klang.einschlag(), punkt, -8.0)


## Blutspritzer bei Treffern auf Gegner.
static func blut(welt: Node, punkt: Vector3, richtung: Vector3, kopf: bool) -> void:
	var menge := 22 if kopf else 10
	_partikel(welt, punkt, richtung, _blut(), menge, 3.5 if kopf else 2.2, 0.5, Vector3(0.03, 0.03, 0.03))
	klang_bei(welt, Klang.fleisch(), punkt, -12.0, randf_range(0.9, 1.2))


## Ausgeworfene Messinghülse mit Physik.
static func huelse(welt: Node, ort: Transform3D, seitwaerts: Vector3) -> void:
	var koerper := RigidBody3D.new()
	koerper.collision_layer = 0
	koerper.collision_mask = 1
	koerper.mass = 0.01
	var form := CollisionShape3D.new()
	var kapsel := CylinderShape3D.new()
	kapsel.radius = 0.006
	kapsel.height = 0.02
	form.shape = kapsel
	koerper.add_child(form)
	var netz := MeshInstance3D.new()
	if _huelsen_mesh == null:
		_huelsen_mesh = CylinderMesh.new()
		_huelsen_mesh.top_radius = 0.0045
		_huelsen_mesh.bottom_radius = 0.0045
		_huelsen_mesh.height = 0.019
		_huelsen_mesh.radial_segments = 8
		_huelsen_mesh.rings = 1
		_huelsen_mesh.material = _messing()
	netz.mesh = _huelsen_mesh
	netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	koerper.add_child(netz)
	welt.add_child(koerper)
	koerper.global_transform = ort
	koerper.linear_velocity = seitwaerts * randf_range(1.6, 2.4) + Vector3.UP * randf_range(1.6, 2.2)
	koerper.angular_velocity = Vector3(randf_range(-20, 20), randf_range(-20, 20), randf_range(-20, 20))
	_huelsen.append(koerper)
	if _huelsen.size() > MAX_HUELSEN:
		var alt: Node = _huelsen.pop_front()
		if is_instance_valid(alt):
			alt.queue_free()
	welt.get_tree().create_timer(4.0).timeout.connect(func():
		if is_instance_valid(koerper):
			_huelsen.erase(koerper)
			koerper.queue_free())


## Aufsteigende Schadenszahl über dem Treffer.
static func schadenszahl(welt: Node, punkt: Vector3, wert: float, kopf: bool) -> void:
	var text := Label3D.new()
	text.text = str(roundi(wert))
	text.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	text.no_depth_test = true
	text.fixed_size = true
	text.pixel_size = 0.0009
	text.font_size = 44 if kopf else 32
	text.outline_size = 10
	text.modulate = Color(1.0, 0.85, 0.25) if kopf else Color(0.95, 0.95, 0.92)
	welt.add_child(text)
	text.global_position = punkt + Vector3(randf_range(-0.1, 0.1), 0.1, 0)
	var t := text.create_tween().set_parallel()
	t.tween_property(text, "global_position", text.global_position + Vector3(0, 0.6, 0), 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(text, "modulate:a", 0.0, 0.7).set_delay(0.25)
	t.chain().tween_callback(text.queue_free)


static func _klang(welt: Node, strom: AudioStream, ort: Vector3, lautstaerke: float) -> void:
	klang_bei(welt, strom, ort, lautstaerke, randf_range(0.9, 1.15))


## Einmaliges Geräusch an einem Ort im Raum (mit Hall, wenn es den Bus „Raum“ gibt).
static func klang_bei(welt: Node, strom: AudioStream, ort: Vector3, lautstaerke := 0.0, tonhoehe := 1.0) -> void:
	if strom == null or welt == null or not welt.is_inside_tree():
		return
	var spieler := AudioStreamPlayer3D.new()
	spieler.stream = strom
	spieler.volume_db = lautstaerke
	spieler.pitch_scale = tonhoehe
	spieler.max_distance = 40.0
	if AudioServer.get_bus_index(&"Raum") >= 0:
		spieler.bus = &"Raum"
	welt.add_child(spieler)
	spieler.global_position = ort
	spieler.play()
	spieler.finished.connect(spieler.queue_free)


static func _partikel(welt: Node, punkt: Vector3, normale: Vector3, material: Material, menge: int,
		tempo: float, leben: float, groesse: Vector3) -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = menge
	p.lifetime = leben
	var quad := BoxMesh.new()
	quad.size = groesse
	quad.material = material
	p.mesh = quad
	p.direction = Vector3(0, 0, -1)
	p.spread = 35.0
	p.initial_velocity_min = tempo * 0.5
	p.initial_velocity_max = tempo
	p.gravity = Vector3(0, -9.8, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.2
	welt.add_child(p)
	p.global_position = punkt + normale * 0.02
	_ausrichten(p, normale)
	p.emitting = true
	welt.get_tree().create_timer(leben + 0.3).timeout.connect(p.queue_free)


## Decal: +Y zeigt aus der Fläche (projiziert nach -Y). Partikel: -Z zeigt in Richtung `normale`.
static func _ausrichten(knoten: Node3D, normale: Vector3) -> void:
	var oben := Vector3.UP if absf(normale.dot(Vector3.UP)) < 0.98 else Vector3.FORWARD
	if knoten is Decal:
		var x := normale.cross(oben).normalized()
		knoten.global_basis = Basis(x, normale, x.cross(normale))
	else:
		knoten.global_basis = Basis.looking_at(normale, oben)


static func _loch() -> Texture2D:
	if _loch_textur == null:
		var bild := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for y in 64:
			for x in 64:
				var d := Vector2(x - 31.5, y - 31.5).length() / 32.0
				var kern := 1.0 - smoothstep(0.12, 0.22, d)
				var rand := (1.0 - smoothstep(0.2, 0.75, d)) * 0.55
				var a := clampf(kern + rand * (0.6 + 0.4 * sin(atan2(y - 31.5, x - 31.5) * 7.0)), 0.0, 1.0)
				bild.set_pixel(x, y, Color(0.03, 0.025, 0.02, a))
		_loch_textur = ImageTexture.create_from_image(bild)
	return _loch_textur


static func _funken() -> StandardMaterial3D:
	if _funken_material == null:
		_funken_material = StandardMaterial3D.new()
		_funken_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_funken_material.albedo_color = Color(1.0, 0.7, 0.3)
		_funken_material.emission_enabled = true
		_funken_material.emission = Color(1.0, 0.6, 0.2)
		_funken_material.emission_energy_multiplier = 8.0
	return _funken_material


static func _staub() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.55, 0.53, 0.5, 0.35)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	return m


static func _blut() -> StandardMaterial3D:
	if _blut_material == null:
		_blut_material = StandardMaterial3D.new()
		_blut_material.albedo_color = Color(0.35, 0.02, 0.02)
		_blut_material.roughness = 0.3
	return _blut_material


static func _messing() -> StandardMaterial3D:
	if _huelsen_material == null:
		_huelsen_material = StandardMaterial3D.new()
		_huelsen_material.albedo_color = Color(0.85, 0.62, 0.28)
		_huelsen_material.metallic = 1.0
		_huelsen_material.roughness = 0.3
	return _huelsen_material
