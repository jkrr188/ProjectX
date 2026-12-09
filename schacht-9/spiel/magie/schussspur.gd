class_name Schussspur
extends RefCounted
## Schussspuren der Resonanzwaffen, von der Mündung bis zum Treffpunkt, je Resonanz eigen: Singularität ein dunkler Kern
## mit violetter Spirale, Überspannung ein Zickzack-Blitz mit Ästen, Echo Nachbilder der Spur, Kristallsaat fallende
## Kristallsplitter, Seelenfaden ein schwingender roter Faden, Zeitriss goldene Wellenringe. Alles additiv, ohne Schatten
## und nur Bruchteile von Sekunden sichtbar; schnelle Waffen zeichnen nur jeden zweiten oder dritten Schuss (takt).
## Unten die Bausteine, die auch ResonanzOptik, Resonanztreffer und Resonanztod benutzen.

const FORM_WEIT := 16.0     ## bis hierher (Meter) bekommen Spiralen, Wellen und Splitter Form, dahinter nur die gerade Spur


## Jeder wievielte Schuss eine Spur bekommt: MP und Sturmgewehr nur jeder dritte, schnelle Pistolen jeder zweite.
static func takt(feuerrate: float) -> int:
	if feuerrate >= 9.0:
		return 3
	if feuerrate >= 5.0:
		return 2
	return 1


static func zeichnen(welt: Node, art: String, stufe: int, von: Vector3, nach: Vector3, farbe: Color) -> void:
	if welt == null or not welt.is_inside_tree() or von.distance_squared_to(nach) < 0.04:
		return
	var k := 0.8 + 0.2 * stufe
	match art:
		"singularitaet":
			_strudel(welt, von, nach, farbe, k, stufe)
		"ueberspannung":
			_blitz(welt, von, nach, farbe, k, stufe)
		"echo":
			_nachbilder(welt, von, nach, farbe, k, stufe)
		"kristallsaat":
			_splitter(welt, von, nach, farbe, k, stufe)
		"seelenfaden":
			_faden(welt, von, nach, farbe, k, stufe)
		"zeitriss":
			_zeitwellen(welt, von, nach, farbe, k, stufe)


## Ring, der sich an der Mündung quer zur Schussrichtung aufweitet (ab Stufe II).
static func muendungsring(welt: Node, ort: Vector3, achse: Vector3, farbe: Color, stufe: int) -> void:
	ring(welt, ort, achse, 0.03, farbe, 0.4, 2.0 + stufe * 0.4, 0.09)


static func _strudel(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	var dunkel := StandardMaterial3D.new()
	dunkel.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dunkel.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dunkel.albedo_color = Color(0.02, 0.0, 0.04, 0.95)
	spur(welt, [von, nach], 0.0045 * k, dunkel, 0.14)
	var achse := (nach - von).normalized()
	var b := basis_zu(achse)
	var weit := minf(von.distance_to(nach), FORM_WEIT)
	var punkte_zahl := clampi(int(weit * 6.0), 8, 96)
	var straenge := 2 if stufe < 3 else 3
	for s in straenge:
		var punkte: Array[Vector3] = []
		for i in punkte_zahl + 1:
			var t := float(i) / punkte_zahl
			var winkel := t * weit * TAU * 1.6 + TAU * s / straenge
			var radius := 0.03 * k * (1.0 - t * 0.6) * minf(t * 12.0, 1.0)
			punkte.append(von + achse * t * weit + (b.x * cos(winkel) + b.z * sin(winkel)) * radius)
		punkte.append(nach)
		spur(welt, punkte, 0.0028 * k, Wirkung._leucht(farbe.lightened(0.1 * s), 0.9), 0.17)


static func _blitz(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	var z := RandomNumberGenerator.new()
	z.randomize()
	var laenge := von.distance_to(nach)
	var glieder := clampi(int(laenge / 0.6), 4, 32)
	var stoff := Wirkung._leucht(farbe.lightened(0.3), 1.0)
	var straenge := 2 if stufe < 3 else 3
	var wurzel := Node3D.new()
	wurzel.top_level = true
	welt.add_child(wurzel)
	wurzel.global_transform = Transform3D.IDENTITY
	var haupt: Array[Vector3] = []
	for s in straenge:
		var punkte := zickzack(von, nach, glieder, 0.06 * k * (1.0 + s * 0.4), z)
		if s == 0:
			haupt = punkte
		wurzel.add_child(_netz(rohr(punkte, (0.003 if s == 0 else 0.0016) * k, stoff)))
	for i in 1 + stufe:
		var start: Vector3 = haupt[z.randi_range(1, haupt.size() - 2)]
		var weg := Vector3(z.randf_range(-1, 1), z.randf_range(-0.6, 1), z.randf_range(-1, 1)).normalized() * z.randf_range(0.3, 0.7) * k
		wurzel.add_child(_netz(rohr(zickzack(start, start + weg, 4, 0.05 * k, z), 0.0014 * k, stoff)))
	# Flackern: an, kurz aus, wieder an, weg
	var t := wurzel.create_tween()
	t.tween_interval(0.035)
	t.tween_callback(wurzel.hide)
	t.tween_interval(0.02)
	t.tween_callback(wurzel.show)
	t.tween_interval(0.035)
	t.tween_callback(wurzel.queue_free)


static func _nachbilder(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	var b := basis_zu((nach - von).normalized())
	spur(welt, [von, nach], 0.0028 * k, Wirkung._leucht(farbe, 0.95), 0.12)
	var t := welt.create_tween()
	for i in range(1, stufe + 2):
		var versatz := (b.x if i % 2 == 1 else -b.x) * 0.02 * i * k + b.z * 0.012 * i
		var deckung := 0.75 - i * 0.15
		t.tween_interval(0.055)
		t.tween_callback(func(): spur(welt, [von + versatz * 0.3, nach + versatz], 0.0022 * k, Wirkung._leucht(farbe, deckung), 0.15))


static func _splitter(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	spur(welt, [von, nach], 0.0028 * k, Wirkung._leucht(farbe, 0.85), 0.1)
	var achse := (nach - von).normalized()
	var weit := minf(von.distance_to(nach), FORM_WEIT * 0.6)
	var menge := 4 + stufe * 3
	var orte := PackedVector3Array()
	for i in menge:
		orte.append(achse * lerpf(0.5, weit, pow(float(i) / menge, 1.4)))
	var p := teilchen(welt, von, kristall_mesh(0.01 * k, 0.04 * k, Wirkung._leucht(farbe.lightened(0.2), 0.95)), menge, 0.55)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
	p.emission_points = orte
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 0.3
	p.initial_velocity_max = 1.2
	p.gravity = Vector3(0, -7.0, 0)
	p.particle_flag_align_y = true


static func _faden(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	var achse := (nach - von).normalized()
	var b := basis_zu(achse)
	var weit := minf(von.distance_to(nach), FORM_WEIT)
	var zahl := clampi(int(weit * 5.0), 8, 80)
	var punkte: Array[Vector3] = []
	var phase := randf() * TAU
	for i in zahl + 1:
		var t := float(i) / zahl
		var w := t * weit * TAU * 0.9 + phase
		var hub := 0.045 * k * sin(minf(t * 6.0, 1.0) * PI * 0.5) * (1.0 - t * 0.5)
		punkte.append(von + achse * t * weit + b.z * sin(w) * hub + b.x * cos(w * 0.5) * hub * 0.5)
	punkte.append(nach)
	spur(welt, punkte, 0.0028 * k, Wirkung._leucht(farbe, 0.95), 0.24)
	if stufe >= 2:
		var orte := PackedVector3Array()
		for i in 3 + stufe * 2:
			orte.append(punkte[randi_range(0, punkte.size() - 2)] - von)
		var p := teilchen(welt, von, kugel_mesh(0.006 * k, Wirkung._leucht(farbe, 1.0)), orte.size(), 0.5)
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
		p.emission_points = orte
		p.gravity = Vector3(0, -6.0, 0)
		p.initial_velocity_max = 0.3


static func _zeitwellen(welt: Node, von: Vector3, nach: Vector3, farbe: Color, k: float, stufe: int) -> void:
	var achse := (nach - von).normalized()
	spur(welt, [von, nach], 0.0024 * k, Wirkung._leucht(farbe, 0.85), 0.3)
	var weit := minf(von.distance_to(nach), FORM_WEIT)
	var ringe := 2 + stufe
	for i in ringe:
		var t := (float(i) + 0.5) / ringe
		ring(welt, von + achse * lerpf(0.8, weit, t), achse, 0.05 * k, farbe, 0.4, 2.0 + stufe * 0.5, 0.45 + i * 0.04)


# --- Bausteine ------------------------------------------------------------------------------------------------------

## Basis, deren y-Achse in Richtung achse zeigt (für Ringe und Spitzen).
static func basis_zu(achse: Vector3) -> Basis:
	var y := achse.normalized() if achse.length_squared() > 0.0001 else Vector3.UP
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	return Basis(x, y, x.cross(y))


## Gezackte Linie von a nach b; die Enden bleiben fest.
static func zickzack(a: Vector3, b: Vector3, glieder: int, zacke: float, z: RandomNumberGenerator) -> Array[Vector3]:
	var punkte: Array[Vector3] = [a]
	var basis := basis_zu(b - a)
	for i in range(1, glieder):
		var t := float(i) / glieder
		punkte.append(a.lerp(b, t) + (basis.x * z.randf_range(-1, 1) + basis.z * z.randf_range(-1, 1)) * zacke)
	punkte.append(b)
	return punkte


## Ein Netz aus dünnen Zylindern entlang der Punkte (Koordinaten bleiben, wie sie sind).
static func rohr(punkte: Array, dicke: float, stoff: Material) -> ArrayMesh:
	var zylinder := Wirkung._faden_mesh(dicke, stoff)
	var netz := SurfaceTool.new()
	netz.begin(Mesh.PRIMITIVE_TRIANGLES)
	netz.set_material(stoff)
	for i in punkte.size() - 1:
		netz.append_from(zylinder, 0, Wirkung._faden_transform(punkte[i], punkte[i + 1]))
	return netz.commit()


## Spur in Weltkoordinaten, die über dauer Sekunden verblasst.
static func spur(welt: Node, punkte: Array, dicke: float, stoff: StandardMaterial3D, dauer: float) -> MeshInstance3D:
	var m := _netz(rohr(punkte, dicke, stoff))
	m.top_level = true
	welt.add_child(m)
	m.global_transform = Transform3D.IDENTITY
	var t := m.create_tween()
	t.tween_property(stoff, "albedo_color:a", 0.0, dauer).set_ease(Tween.EASE_IN)
	t.tween_callback(m.queue_free)
	return m


## Leuchtender Ring quer zur achse, der von skala_von auf skala_bis wächst und dabei verblasst.
static func ring(welt: Node, ort: Vector3, achse: Vector3, radius: float, farbe: Color, skala_von: float, skala_bis: float, dauer: float) -> MeshInstance3D:
	var stoff := Wirkung._leucht(farbe, 0.9)
	var m := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = radius * 0.86
	t.outer_radius = radius
	t.rings = 32
	t.ring_segments = 6
	t.material = stoff
	m.mesh = t
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	welt.add_child(m)
	m.global_transform = Transform3D(basis_zu(achse), ort)
	m.scale = Vector3.ONE * skala_von
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "scale", Vector3.ONE * skala_bis, dauer).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(stoff, "albedo_color:a", 0.0, dauer).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(m.queue_free)
	return m


## Einmaliger Teilchenstoß, der sich selbst wegräumt. Form, Tempo und Schwerkraft danach setzen (Start im selben Bild).
static func teilchen(welt: Node, ort: Vector3, mesh: Mesh, menge: int, dauer: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = maxi(menge, 1)
	p.lifetime = dauer
	p.mesh = mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var kurve := Curve.new()
	kurve.add_point(Vector2(0.0, 1.0))
	kurve.add_point(Vector2(0.7, 0.9))
	kurve.add_point(Vector2(1.0, 0.0))
	p.scale_amount_curve = kurve
	welt.add_child(p)
	p.global_position = ort
	p.restart.call_deferred()   # erst ausstoßen, wenn der Aufrufer Form, Tempo und Schwerkraft gesetzt hat
	var t := p.create_tween()
	t.tween_interval(dauer * 2.0 + 0.3)   # ohne Explosivität verteilt sich das Ausstoßen über eine ganze Lebensdauer
	t.tween_callback(p.queue_free)
	return p


## Sechskantige Spitze (Fuß unten, Spitze oben), Mitte im Ursprung.
static func kristall_mesh(breite: float, laenge: float, stoff: Material) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = 0.0
	c.bottom_radius = breite
	c.height = laenge
	c.radial_segments = 6
	c.rings = 1
	c.material = stoff
	return c


static func kugel_mesh(radius: float, stoff: Material) -> SphereMesh:
	var k := SphereMesh.new()
	k.radius = radius
	k.height = radius * 2.0
	k.radial_segments = 8
	k.rings = 4
	k.material = stoff
	return k


static func _netz(mesh: Mesh) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
