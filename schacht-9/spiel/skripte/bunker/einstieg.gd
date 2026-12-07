class_name Einstieg
extends Node3D
## Stelle, an der Zombies in den Bunker kommen: Lüftungsschacht oder Rohr unten in der Wand
## (sie kriechen heraus) oder ein Bodengitter (sie steigen von unten herauf).

var bereich := 0
var art := "schacht"
var blick := Vector3.FORWARD
## Punkt auf dem Boden vor dem Einstieg; ab hier laufen die Zombies mit der Wegfindung.
var ausgang := Vector3.ZERO
## wann der Einstieg wieder frei ist (Sekunden seit Start), damit nicht zwei Zombies ineinander stecken
var frei_ab := 0.0

var _staub: GPUParticles3D


func bauen(bau: Bau, daten: Dictionary) -> void:
	bereich = daten.bereich
	art = daten.art
	position = daten.ort
	var ebene := bau.ebene
	if art == "gitter":
		blick = Vector3.FORWARD
		ausgang = position
		_gitter(bau)
	else:
		blick = daten.blick
		ausgang = position + blick * 1.4
		if art == "rohr":
			_rohr(bau)
		else:
			_schacht(bau)
	_staub = _staub_partikel(ebene)
	add_child(_staub)


## Startlage eines Zombies: im Schacht (halb in der Wand versteckt) bzw. unter dem Gitter.
func startlage() -> Transform3D:
	if art == "gitter":
		return Transform3D(Basis(Vector3.UP, randf() * TAU), position + Vector3(0, -2.0, 0))
	return Transform3D(Basis(Vector3.UP, atan2(blick.x, blick.z)), position - blick * 0.9)


## Dauer des Herauskommens in Sekunden.
func dauer() -> float:
	return 1.5 if art == "gitter" else 1.8


func aufwirbeln() -> void:
	_staub.restart()
	_staub.emitting = true
	Effekte.klang_bei(self, Klang.einstieg(art), global_position + Vector3(0, 0.5, 0), -7.0, randf_range(0.85, 1.1))


func _schacht(bau: Bau) -> void:
	var dreh := rad_to_deg(atan2(blick.x, blick.z))
	var basis := Basis(Vector3.UP, deg_to_rad(dreh))
	var rahmen := Stoffe.metall(Color(0.3, 0.31, 0.3), 0.5, 0.85)
	var w := 1.2
	var h := 0.85
	# dunkles Loch, Rahmen ringsum, verbogene Lamellen oben
	bau.block(position + basis * Vector3(0, h / 2.0, 0.01), Vector3(w, h, 0.02), Stoffe.dunkel(), false, dreh, false)
	for seite in [-1.0, 1.0]:
		bau.block(position + basis * Vector3(seite * (w / 2.0 + 0.05), h / 2.0, 0.06), Vector3(0.1, h + 0.1, 0.12), rahmen, false, dreh, false)
	bau.block(position + basis * Vector3(0, h + 0.05, 0.06), Vector3(w + 0.2, 0.1, 0.12), rahmen, false, dreh, false)
	for i in 3:
		var lamelle := bau.block(position + basis * Vector3(-0.3 + i * 0.32, h - 0.12, 0.16), Vector3(0.28, 0.03, 0.22), rahmen, false, dreh, false)
		lamelle.rotation_degrees.x = 25.0 + i * 12.0
	# abgerissenes Gitter liegt davor
	var gitter := bau.block(position + basis * Vector3(0.5, 0.03, 0.9), Vector3(1.0, 0.03, 0.7), Stoffe.gitter(), false, dreh + 20.0, false)
	gitter.rotation_degrees.z = 6.0


func _rohr(bau: Bau) -> void:
	var dreh := atan2(blick.x, blick.z)
	var basis := Basis(Vector3.UP, dreh)
	var rost := Stoffe.metall(Color(0.32, 0.24, 0.17), 0.7, 0.6)
	var r := 0.55
	var ring := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = r
	t.outer_radius = r + 0.14
	t.rings = 24
	t.ring_segments = 10
	t.material = rost
	ring.mesh = t
	ring.layers = bau.ebene
	bau.wurzel.add_child(ring)
	ring.transform = Transform3D(basis * Basis(Vector3.RIGHT, PI / 2.0), position + basis * Vector3(0, r + 0.05, 0.25))
	var mantel := bau.zylinder(position + basis * Vector3(0, r + 0.05, 0.12), r + 0.06, 0.26, rost)
	mantel.transform = Transform3D(basis * Basis(Vector3.RIGHT, PI / 2.0), mantel.position)
	var loch := bau.zylinder(position + basis * Vector3(0, r + 0.05, 0.27), r, 0.02, Stoffe.dunkel())
	loch.transform = Transform3D(basis * Basis(Vector3.RIGHT, PI / 2.0), loch.position)
	# Rinnsal aus dem Rohr
	var pfuetze := bau.block(position + basis * Vector3(0, 0.005, 0.9), Vector3(0.9, 0.01, 1.3), Stoffe.fluessigkeit(Color(0.18, 0.22, 0.08), 0.15), false, rad_to_deg(dreh), false)
	pfuetze.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _gitter(bau: Bau) -> void:
	var s := 1.3
	bau.block(position + Vector3(0, -0.45, 0), Vector3(s, 0.02, s), Stoffe.dunkel(), false, 0.0, false)
	var g := bau.block(position + Vector3(0, 0.012, 0), Vector3(s, 0.02, s), Stoffe.gitter(), false, 0.0, false)
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var rahmen := Stoffe.metall(Color(0.22, 0.22, 0.21), 0.55, 0.85)
	for seite in [-1.0, 1.0]:
		bau.block(position + Vector3(seite * (s / 2.0 + 0.04), 0.015, 0), Vector3(0.08, 0.03, s + 0.16), rahmen, false, 0.0, false)
		bau.block(position + Vector3(0, 0.015, seite * (s / 2.0 + 0.04)), Vector3(s, 0.03, 0.08), rahmen, false, 0.0, false)


func _staub_partikel(ebene: int) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = 40
	p.lifetime = 1.6
	p.one_shot = true
	p.explosiveness = 0.7
	p.emitting = false
	p.layers = ebene | 1
	p.position = Vector3(0, 0.3, 0) if art == "gitter" else blick * 0.5 + Vector3(0, 0.4, 0)
	var m := ParticleProcessMaterial.new()
	m.direction = Vector3(0, 1, 0) if art == "gitter" else blick
	m.spread = 60.0
	m.initial_velocity_min = 0.4
	m.initial_velocity_max = 1.4
	m.gravity = Vector3(0, -0.3, 0)
	m.damping_min = 1.0
	m.damping_max = 2.0
	m.scale_min = 0.6
	m.scale_max = 1.6
	m.color = Color(0.45, 0.42, 0.38, 0.35)
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.5, 0.5)
	var s := StandardMaterial3D.new()
	s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	s.vertex_color_use_as_albedo = true
	s.albedo_texture = _wolke()
	q.material = s
	p.draw_pass_1 = q
	return p


static var _wolken_textur: Texture2D


static func _wolke() -> Texture2D:
	if _wolken_textur == null:
		var g := GradientTexture2D.new()
		g.fill = GradientTexture2D.FILL_RADIAL
		g.fill_from = Vector2(0.5, 0.5)
		g.fill_to = Vector2(1.0, 0.5)
		g.gradient = Stoffe.verlauf([Color(1, 1, 1, 0.8), Color(1, 1, 1, 0)], [0.0, 1.0])
		_wolken_textur = g
	return _wolken_textur
