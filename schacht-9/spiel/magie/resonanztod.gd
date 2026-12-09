class_name Resonanztod
extends RefCounted
## Tode durch Resonanzwaffen: Jede Resonanz lässt den Blockmann anders sterben.
##   Singularität  – er wird schwarz, in einen Punkt gesaugt und verpufft mit Druckwelle
##   Überspannung  – Blitze kriechen über ihn, er zuckt und verkohlt mit glühenden Rissen
##   Echo          – Nachbilder lösen sich von ihm und weichen in Schussrichtung zurück
##   Kristallsaat  – er erstarrt zu Kristall, Spitzen wachsen heraus, dann zerspringt er
##   Seelenfaden   – er wird grau, seine Seele steigt rot auf und fliegt zum Spieler
##   Zeitriss      – er erstarrt in Gold unter tickenden Uhrringen und rieselt als Goldsand weg
## Stufe III legt Lichtblitz, mehr Teilchen und eine zweite Welle drauf. Statuen und Geister sind gebackene Abbilder der
## Pose (bake_mesh_from_current_skeleton_pose); der echte Zombie verschwindet dann über Zombie.zerfallen().
## Höchstens MAX_GLEICHZEITIG laufen zugleich, darüber leuchtet der Zombie nur auf (Bildrate).

const MAX_GLEICHZEITIG := 8
const TOD_META := &"resonanz_tod"
const VERWANDLUNG := preload("res://magie/verwandlung.gdshader")
const GEIST := preload("res://magie/geist.gdshader")

static var _enden: Array[float] = []   ## Spielzeit (s), zu der die laufenden Tode fertig sind


static func ausloesen(welt: Node, ziel: Node3D, art: String, stufe: int, richtung: Vector3, spieler: Node3D = null) -> void:
	if not (ziel is Zombie) or welt == null or not welt.is_inside_tree():
		return
	var z := ziel as Zombie
	if z.has_meta(TOD_META) or not is_instance_valid(z._figur):
		return
	var farbe := Resonanz.farbe_von(art)
	var jetzt := Time.get_ticks_msec() / 1000.0
	_enden = _enden.filter(func(e: float) -> bool: return e > jetzt)
	if _enden.size() >= MAX_GLEICHZEITIG:
		Resonanztreffer.aufleuchten(z, farbe, 1.5)
		return
	z.set_meta(TOD_META, true)
	stufe = clampi(stufe, 1, Resonanz.STUFEN)
	var dauer := 1.0
	match art:
		"singularitaet":
			dauer = _singularitaet(welt, z, stufe, farbe)
		"ueberspannung":
			dauer = _ueberspannung(welt, z, stufe, farbe)
		"echo":
			dauer = _echo(welt, z, stufe, richtung, farbe)
		"kristallsaat":
			dauer = _kristall(welt, z, stufe, farbe)
		"seelenfaden":
			dauer = _seele(welt, z, stufe, farbe, spieler)
		"zeitriss":
			dauer = _gold(welt, z, stufe, farbe)
	_enden.append(jetzt + dauer)


static func laufende() -> int:
	var jetzt := Time.get_ticks_msec() / 1000.0
	return _enden.filter(func(e: float) -> bool: return e > jetzt).size()


# --- Singularität ---------------------------------------------------------------------------------------------------

static func _singularitaet(welt: Node, z: Zombie, stufe: int, farbe: Color) -> float:
	var mitte := z.global_position + Vector3.UP * 1.0
	var stoff := _stoff(z, {"farbe": farbe.darkened(0.5), "leucht": farbe, "mischung": 1.0, "hell": 0.1, "glanz": 2.4, "risse": 0.9})
	var dreh := _drehpunkt(welt, _abbild(welt, z, stoff), mitte)
	z.zerfallen()
	var loch := Node3D.new()
	welt.add_child(loch)
	loch.global_position = mitte
	loch.add_child(Wirkung._kugel(0.2, Color(0.0, 0.0, 0.01), false))
	for i in stufe:
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = 0.3 + i * 0.07
		torus.outer_radius = 0.36 + i * 0.07
		torus.rings = 28
		torus.ring_segments = 6
		torus.material = Wirkung._leucht(farbe.lightened(0.15 * i), 0.95)
		ring.mesh = torus
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		ring.rotation = Vector3(0.5 + i * 0.6, 0, 0.3 * i)
		loch.add_child(ring)
	loch.scale = Vector3.ONE * 0.05
	var t := loch.create_tween()
	t.tween_property(loch, "scale", Vector3.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(loch, "rotation:y", TAU * 1.5, 0.55).as_relative()
	t.tween_interval(0.2)
	t.tween_property(loch, "scale", Vector3.ONE * 0.01, 0.12).set_ease(Tween.EASE_IN)
	t.tween_callback(loch.queue_free)
	var s := dreh.create_tween()
	s.tween_property(dreh, "scale", Vector3(0.55, 1.3, 0.55), 0.12).set_ease(Tween.EASE_OUT)
	s.parallel().tween_property(dreh, "rotation:y", TAU * 2.5, 0.44).as_relative().set_ease(Tween.EASE_IN)
	s.tween_property(dreh, "scale", Vector3.ONE * 0.02, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	s.tween_callback(func(): _knall(welt, mitte, farbe, stufe, 1.0))
	s.tween_callback(dreh.queue_free)
	if stufe >= 2:
		var sog := Schussspur.teilchen(welt, mitte, Schussspur.kugel_mesh(0.02, Wirkung._leucht(farbe.lightened(0.3), 1.0)), 10 + stufe * 8, 0.5)
		sog.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
		sog.emission_sphere_radius = 1.3
		sog.radial_accel_min = -14.0
		sog.radial_accel_max = -9.0
		sog.tangential_accel_min = 4.0
		sog.tangential_accel_max = 7.0
		sog.gravity = Vector3.ZERO
	Effekte.klang_bei(welt, Klang.resonanz_klang("implosion"), mitte, 1.0)
	return 0.9


# --- Überspannung ---------------------------------------------------------------------------------------------------

static func _ueberspannung(welt: Node, z: Zombie, stufe: int, farbe: Color) -> float:
	var brust := z.global_position + Vector3.UP * 1.1
	var stoff := _stoff(z, {"farbe": Color(0.14, 0.15, 0.17), "leucht": farbe, "mischung": 0.0, "hell": 1.0, "glanz": 2.2, "risse": 1.2, "flackern": 1.0})
	for n in Resonanztreffer.huellen_netze(z):
		n.material_override = stoff
	Resonanztreffer.aufleuchten(z, farbe, 2.0, 0.0, true)
	var t := z.create_tween()
	t.tween_property(stoff, "shader_parameter/mischung", 0.95, 0.45)
	t.parallel().tween_property(stoff, "shader_parameter/hell", 0.12, 0.6)
	var zuckungen := 6 + stufe * 2
	for i in zuckungen:
		t.parallel().tween_callback(func(): _zucken(welt, z, farbe, stufe)).set_delay(i * 0.08)
	t.tween_callback(func(): _zucken_ende(z))
	t.tween_property(stoff, "shader_parameter/flackern", 0.0, 0.3)
	t.parallel().tween_property(stoff, "shader_parameter/leucht", Color(1.0, 0.45, 0.15), 0.6)   # Glut statt Strom
	t.parallel().tween_property(stoff, "shader_parameter/glanz", 0.25, 1.2)
	t.parallel().tween_property(stoff, "shader_parameter/risse", 0.35, 1.2)
	if stufe >= 3:
		for i in 4:
			var winkel := TAU * i / 4.0 + randf() * 0.6
			var boden := z.global_position + Vector3(cos(winkel), 0.02, sin(winkel)) * randf_range(1.0, 1.7)
			Wirkung.blitz(welt, brust, boden, farbe.lightened(0.3), 0.14)
		_lichtblitz(welt, brust, farbe, 4.0)
	var rauch := StandardMaterial3D.new()
	rauch.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rauch.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rauch.albedo_color = Color(0.08, 0.08, 0.09, 0.55)
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.09
	box.material = rauch
	var qualm := Schussspur.teilchen(welt, brust, box, 8 + stufe * 4, 1.4)
	qualm.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	qualm.emission_box_extents = Vector3(0.2, 0.5, 0.2)
	qualm.explosiveness = 0.6
	qualm.direction = Vector3.UP
	qualm.spread = 25.0
	qualm.initial_velocity_min = 0.4
	qualm.initial_velocity_max = 0.9
	qualm.gravity = Vector3(0, 0.3, 0)
	Effekte.klang_bei(welt, Klang.resonanz_klang("blitz"), brust, 2.0, 0.85)
	return 1.3


static func _zucken_ende(z: Zombie) -> void:
	if z._anim:
		z._anim.speed_scale = 1.0


static func _zucken(welt: Node, z: Zombie, farbe: Color, stufe: int) -> void:
	if z._anim:
		z._anim.speed_scale = randf_range(0.0, 2.6)
	var fuss := z.global_position
	for i in 1 + int(stufe >= 2):
		var a := fuss + Vector3(randf_range(-0.3, 0.3), randf_range(0.2, 1.7), randf_range(-0.3, 0.3))
		var b := fuss + Vector3(randf_range(-0.3, 0.3), randf_range(0.2, 1.7), randf_range(-0.3, 0.3))
		Wirkung.blitz(welt, a, b, farbe.lightened(0.35), 0.07)


# --- Echo -----------------------------------------------------------------------------------------------------------

static func _echo(welt: Node, z: Zombie, stufe: int, richtung: Vector3, farbe: Color) -> float:
	var flach := Vector3(richtung.x, 0.0, richtung.z)
	if flach.length_squared() < 0.0001:
		flach = z.global_basis.z
	flach = flach.normalized()
	var brust := z.global_position + Vector3.UP * 1.1
	var seite := flach.cross(Vector3.UP)
	Resonanztreffer.aufleuchten(z, farbe, 1.1)
	for i in 1 + stufe:
		var stoff := _geist_stoff(farbe, 0.75 - i * 0.1, 0.12)
		stoff.set_shader_parameter("streifen", 1.0)
		var bild := _abbild(welt, z, stoff)
		# Nachbilder fächern abwechselnd nach links und rechts auf und weichen dabei zurück
		var ziel := bild.global_position + seite * (0.4 + i * 0.28) * (1.0 if i % 2 == 0 else -1.0) + flach * (0.3 + i * 0.3) + Vector3.UP * 0.05 * i
		var t := bild.create_tween()
		t.tween_interval(i * 0.07)
		t.tween_property(bild, "global_position", ziel, 0.5).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		t.parallel().tween_property(stoff, "shader_parameter/staerke", 0.0, 0.55).set_ease(Tween.EASE_IN)
		t.tween_callback(bild.queue_free)
	Schussspur.ring(welt, brust, flach, 0.3, farbe, 0.5, 4.0, 0.45)
	if stufe >= 3:
		var w := welt.create_tween()
		w.tween_interval(0.12)
		w.tween_callback(func(): Schussspur.ring(welt, brust, flach, 0.3, farbe, 0.5, 5.5, 0.5))
		_lichtblitz(welt, brust, farbe, 3.0)
	Effekte.klang_bei(welt, Klang.resonanz_klang("echo"), brust, 0.0, 0.7)
	return 0.9


# --- Kristallsaat ---------------------------------------------------------------------------------------------------

static func _kristall(welt: Node, z: Zombie, stufe: int, farbe: Color) -> float:
	var stoff := _stoff(z, {"farbe": farbe, "leucht": farbe.lightened(0.3), "mischung": 0.88, "hell": 1.0, "glanz": 1.8,
		"risse": 1.0, "metall": 0.3, "rauheit": 0.08})
	var statue := _abbild(welt, z, stoff)
	z.zerfallen()
	var fuss := statue.global_position
	var mitte := fuss + Vector3.UP * 1.0
	var glas := StandardMaterial3D.new()
	glas.albedo_color = Color(farbe.r * 0.35, farbe.g * 0.6, farbe.b * 0.4, 0.85)
	glas.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glas.roughness = 0.05
	glas.metallic = 0.3
	glas.emission_enabled = true
	glas.emission = farbe
	glas.emission_energy_multiplier = 2.2
	glas.rim_enabled = true
	for i in 6 + stufe * 3:
		var winkel := randf() * TAU
		var raus := Vector3(cos(winkel), randf_range(-0.3, 0.9), sin(winkel)).normalized()
		var ort := fuss + Vector3(0, randf_range(0.35, 1.7), 0) + Vector3(raus.x, 0, raus.z) * 0.12
		var laenge := randf_range(0.3, 0.6)
		var spitze := Node3D.new()
		statue.add_child(spitze)
		spitze.global_transform = Transform3D(Schussspur.basis_zu(raus), ort)
		var netz := MeshInstance3D.new()
		netz.mesh = Schussspur.kristall_mesh(laenge * 0.16, laenge, glas)
		netz.position.y = laenge * 0.5
		netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spitze.add_child(netz)
		spitze.scale = Vector3.ONE * 0.05
		spitze.create_tween().tween_property(spitze, "scale", Vector3.ONE, 0.25).set_delay(i * 0.02).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var t := statue.create_tween()
	t.tween_interval(0.5 + 0.05 * stufe)
	t.tween_callback(func(): _zerspringen(welt, mitte, stoff, glas, farbe, stufe))
	t.tween_callback(statue.queue_free)
	Effekte.klang_bei(welt, Klang.resonanz_klang("splitter"), mitte, -4.0, 1.4)
	return 1.4


static func _zerspringen(welt: Node, mitte: Vector3, stoff: Material, glas: Material, farbe: Color, stufe: int) -> void:
	var splitter := Schussspur.teilchen(welt, mitte, Schussspur.kristall_mesh(0.035, 0.13, glas), 14 + stufe * 6, 1.0)
	splitter.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	splitter.emission_box_extents = Vector3(0.25, 0.8, 0.2)
	splitter.direction = Vector3.UP
	splitter.spread = 180.0
	splitter.initial_velocity_min = 2.5
	splitter.initial_velocity_max = 5.5
	splitter.gravity = Vector3(0, -12.0, 0)
	splitter.particle_flag_align_y = true
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.12
	box.material = stoff
	var brocken := Schussspur.teilchen(welt, mitte, box, 8 + stufe * 4, 1.2)
	brocken.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	brocken.emission_box_extents = Vector3(0.22, 0.75, 0.18)
	brocken.direction = Vector3.UP
	brocken.spread = 180.0
	brocken.initial_velocity_min = 1.5
	brocken.initial_velocity_max = 4.0
	brocken.gravity = Vector3(0, -12.0, 0)
	_knall(welt, mitte, farbe, stufe, 0.8)
	Effekte.klang_bei(welt, Klang.resonanz_klang("splitter"), mitte, 2.0, 0.8)


# --- Seelenfaden ----------------------------------------------------------------------------------------------------

static func _seele(welt: Node, z: Zombie, stufe: int, farbe: Color, spieler: Node3D) -> float:
	var brust := z.global_position + Vector3.UP * 1.0
	var leer := _stoff(z, {"farbe": Color(0.45, 0.43, 0.45), "leucht": farbe, "mischung": 0.0, "hell": 1.0, "glanz": 1.6})
	for n in Resonanztreffer.huellen_netze(z):
		n.material_override = leer
	var t := z.create_tween()
	t.tween_property(leer, "shader_parameter/mischung", 0.85, 0.4)
	t.parallel().tween_property(leer, "shader_parameter/hell", 0.55, 0.6)
	t.parallel().tween_property(leer, "shader_parameter/glanz", 0.1, 0.9)
	var stoff := _geist_stoff(farbe, 1.3, 0.5)
	var dreh := _drehpunkt(welt, _abbild(welt, z, stoff), brust)
	var spur := CPUParticles3D.new()
	spur.amount = 12 + stufe * 6
	spur.lifetime = 0.4
	spur.local_coords = false
	spur.mesh = Schussspur.kugel_mesh(0.02, Wirkung._leucht(farbe, 0.9))
	spur.gravity = Vector3.ZERO
	spur.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	spur.emission_box_extents = Vector3(0.2, 0.6, 0.2)
	spur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dreh.add_child(spur)
	var oben := brust + Vector3.UP * 0.8
	var s := dreh.create_tween()
	s.tween_property(dreh, "global_position", oben, 0.4).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	s.parallel().tween_property(dreh, "scale", Vector3.ONE * 0.85, 0.4)
	var ziel: WeakRef = weakref(spieler) if spieler != null else null
	if ziel != null:
		s.tween_method(func(x: float):
			var sp: Node3D = ziel.get_ref()
			var bis := sp.global_position + Vector3.UP * 1.2 if is_instance_valid(sp) else oben + Vector3.UP
			dreh.global_position = oben.lerp(bis, x * x) + Vector3.UP * sin(x * PI) * 0.6, 0.0, 1.0, 0.5)
		s.parallel().tween_property(dreh, "scale", Vector3.ONE * 0.1, 0.5).set_ease(Tween.EASE_IN)
	else:
		s.tween_property(dreh, "global_position", oben + Vector3.UP * 1.5, 0.6)
		s.parallel().tween_property(stoff, "shader_parameter/staerke", 0.0, 0.6)
	s.tween_callback(dreh.queue_free)
	if stufe >= 3:
		_lichtblitz(welt, brust, farbe, 3.0)
	Effekte.klang_bei(welt, Klang.resonanz_klang("seele"), brust, 2.0, 0.8)
	return 1.1


# --- Zeitriss -------------------------------------------------------------------------------------------------------

static func _gold(welt: Node, z: Zombie, stufe: int, farbe: Color) -> float:
	var fuss := z.global_position
	var stoff := _stoff(z, {"farbe": farbe, "leucht": farbe.lightened(0.25), "mischung": 0.95, "hell": 1.1, "glanz": 0.9,
		"risse": 0.35, "metall": 1.0, "rauheit": 0.25, "boden": fuss.y, "hoehe": 1.9, "zerfall": 0.0})
	var statue := _abbild(welt, z, stoff)
	z.zerfallen()
	var gold := Wirkung._leucht(farbe, 0.95)
	for i in 1 + int(stufe >= 3):
		var uhr := Node3D.new()
		statue.add_child(uhr)
		uhr.position = Vector3(0, 0.75 + i * 0.6, 0)
		uhr.rotation.x = 0.12 * (1 - 2 * i)
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = 0.56 - i * 0.08
		torus.outer_radius = 0.59 - i * 0.08
		torus.rings = 40
		torus.ring_segments = 5
		torus.material = gold
		ring.mesh = torus
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		uhr.add_child(ring)
		for k in 12:
			var winkel := TAU * k / 12.0
			var marke := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(0.018, 0.018, 0.09 if k % 3 == 0 else 0.05)
			box.material = gold
			marke.mesh = box
			marke.position = Vector3(cos(winkel), 0, sin(winkel)) * (torus.outer_radius + 0.05)
			marke.rotation.y = PI / 2 - winkel
			marke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			uhr.add_child(marke)
		var tick := uhr.create_tween().set_loops(8)
		tick.tween_property(uhr, "rotation:y", TAU / 12.0 * (1 - 2 * i), 0.06).as_relative().set_ease(Tween.EASE_OUT)
		tick.tween_interval(0.16)
	var t := statue.create_tween()
	t.tween_interval(0.35)
	t.tween_callback(func(): _sand(welt, fuss, farbe, stufe))
	t.tween_property(stoff, "shader_parameter/zerfall", 1.0, 1.3).set_ease(Tween.EASE_IN_OUT)
	t.parallel().tween_property(gold, "albedo_color:a", 0.0, 1.3).set_ease(Tween.EASE_IN)
	t.tween_callback(statue.queue_free)
	if stufe >= 3:
		_lichtblitz(welt, fuss + Vector3.UP, farbe, 3.0)
	Effekte.klang_bei(welt, Klang.resonanz_klang("zeit"), fuss + Vector3.UP, 1.0, 0.7)
	return 1.8


static func _sand(welt: Node, fuss: Vector3, farbe: Color, stufe: int) -> void:
	var box := BoxMesh.new()
	box.size = Vector3.ONE * 0.03
	box.material = Wirkung._leucht(farbe, 0.9)
	var sand := Schussspur.teilchen(welt, fuss + Vector3.UP * 1.8, box, 40 + stufe * 20, 1.3)
	sand.explosiveness = 0.0
	sand.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	sand.emission_box_extents = Vector3(0.28, 0.06, 0.22)
	sand.direction = Vector3.UP
	sand.spread = 180.0
	sand.initial_velocity_min = 0.1
	sand.initial_velocity_max = 0.6
	sand.gravity = Vector3(0, -5.0, 0)
	sand.create_tween().tween_property(sand, "global_position:y", fuss.y + 0.1, 1.3).set_ease(Tween.EASE_IN_OUT)


# --- Bausteine ------------------------------------------------------------------------------------------------------

## Gebackene Abbilder von Körper und Kopf in ihrer jetzigen Pose, mit eigenem Stoff, in der Welt.
static func _abbild(welt: Node, z: Zombie, stoff: Material) -> Node3D:
	var figur := z._figur
	var wurzel := Node3D.new()
	welt.add_child(wurzel)
	wurzel.global_position = z.global_position
	for netz: MeshInstance3D in [figur.koerper, figur.kopf]:
		if not netz.visible:
			continue
		var m := MeshInstance3D.new()
		# ohne Bildschirm (Tests) ist die Haut nicht beim Renderer angemeldet: dann das Netz in Grundhaltung
		m.mesh = netz.mesh if DisplayServer.get_name() == "headless" else netz.bake_mesh_from_current_skeleton_pose()
		m.material_override = stoff
		m.layers = netz.layers
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		wurzel.add_child(m)
		m.global_transform = netz.global_transform
	return wurzel


## Hängt ein Abbild an einen Drehpunkt (z. B. die Brust), damit es um diesen schrumpft und kreist.
static func _drehpunkt(welt: Node, bild: Node3D, ort: Vector3) -> Node3D:
	var dreh := Node3D.new()
	welt.add_child(dreh)
	dreh.global_position = ort
	bild.reparent(dreh)
	return dreh


## Verwandlungs-Stoff mit der Pixeltextur des Zombies.
static func _stoff(z: Zombie, werte: Dictionary) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	s.shader = VERWANDLUNG
	var vorlage := z._figur.koerper.mesh.surface_get_material(0) as ShaderMaterial
	if vorlage:
		s.set_shader_parameter("atlas", vorlage.get_shader_parameter("atlas"))
	for k: String in werte:
		s.set_shader_parameter(k, werte[k])
	return s


static func _geist_stoff(farbe: Color, staerke: float, kern: float) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	s.shader = GEIST
	s.set_shader_parameter("farbe", farbe)
	s.set_shader_parameter("staerke", staerke)
	s.set_shader_parameter("kern", kern)
	return s


## Heller Blitz, Druckwelle am Boden und Funken (Ende von Singularität und Kristall).
static func _knall(welt: Node, ort: Vector3, farbe: Color, stufe: int, groesse: float) -> void:
	if not welt.is_inside_tree():
		return
	var kugel := Wirkung._kugel(0.25 * groesse, farbe.lightened(0.4), true)
	var stoff := (kugel.mesh as SphereMesh).material as StandardMaterial3D
	welt.add_child(kugel)
	kugel.global_position = ort
	kugel.scale = Vector3.ONE * 0.3
	var t := kugel.create_tween().set_parallel()
	t.tween_property(kugel, "scale", Vector3.ONE * 2.2, 0.18).set_ease(Tween.EASE_OUT)
	t.tween_property(stoff, "albedo_color:a", 0.0, 0.18).set_ease(Tween.EASE_IN)
	t.chain().tween_callback(kugel.queue_free)
	Schussspur.ring(welt, Vector3(ort.x, ort.y - 0.85, ort.z), Vector3.UP, 0.4 * groesse, farbe, 0.4, 4.0 + stufe, 0.4)
	Wirkung._funken(welt, ort, farbe, 10 + stufe * 6)
	if stufe >= 3:
		_lichtblitz(welt, ort, farbe, 5.0)


## Kurzer farbiger Lichtschein (nur Stufe III, damit nicht zu viele Lichter gleichzeitig brennen).
static func _lichtblitz(welt: Node, ort: Vector3, farbe: Color, staerke: float) -> void:
	var licht := OmniLight3D.new()
	licht.light_color = farbe
	licht.omni_range = 4.5
	licht.light_energy = staerke
	licht.shadow_enabled = false
	welt.add_child(licht)
	licht.global_position = ort
	var t := licht.create_tween()
	t.tween_property(licht, "light_energy", 0.0, 0.35).set_ease(Tween.EASE_IN)
	t.tween_callback(licht.queue_free)
