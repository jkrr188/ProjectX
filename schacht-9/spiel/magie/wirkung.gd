class_name Wirkung
extends RefCounted
## Die sichtbaren Effekte der Resonanzen: Waffe.treffer_resonanz ruft ausloesen() für jeden getroffenen Gegner auf.
## Alles leuchtet ohne Schatten (unshaded, additiv) und lebt nur kurz, damit die Bildrate hält.
## Ziele sind alle Knoten in Resonanz.GRUPPE_ZIELE mit treffer(menge, zone, punkt, richtung).

const PAUSE_META := &"resonanz_pause"     ## an der Waffe: bis wann Singularität/Zeitriss ruhen (Spielzeit in ms)
const LADUNG_META := &"resonanz_ladung"   ## am Ziel: Ladung der Überspannung
const KRISTALL_META := &"resonanz_kristall"
const ZEITLUPE_META := &"zeitlupe"        ## am Zombie: Tempo-Faktor, solange er in einem Zeitriss steht

static var immer := false                 ## Tests: Effekte mit Zufallschance lösen immer aus


static func _glueck(chance: float) -> bool:
	return immer or randf() < chance


## Nach einem Treffer der Waffe. menge = Schaden dieses Treffers, tot = der Treffer hat getötet.
static func ausloesen(waffe: Waffe, ziel: Node3D, menge: float, zone: StringName, punkt: Vector3, richtung: Vector3, tot: bool) -> void:
	var art := waffe.resonanz
	var stufe := waffe.resonanz_stufe
	if art == "" or stufe <= 0 or not waffe.is_inside_tree() or not is_instance_valid(ziel):
		return
	var welt := waffe.get_tree().current_scene
	if not is_instance_valid(welt):
		return
	var farbe := Resonanz.farbe_von(art)
	var basis := waffe.werte.schaden
	Resonanztreffer.treffer(welt, ziel, art, stufe, punkt, richtung, tot, waffe.spieler)
	match art:
		"singularitaet":
			var w := Resonanz.singularitaet(stufe)
			w.stufe = stufe
			if _glueck(float(w.chance)) and _bereit(waffe, float(w.pause)):
				singularitaet(welt, punkt, w, basis, farbe)
		"ueberspannung":
			if tot or not is_instance_valid(ziel):
				return
			var r := Resonanz.aufladen(int(ziel.get_meta(LADUNG_META, 0)), stufe)
			ziel.set_meta(LADUNG_META, r[0])
			_funken(welt, punkt, farbe, 4)
			if r[1]:
				var w := Resonanz.ueberspannung(stufe)
				w.stufe = stufe
				ueberspannung(welt, ziel, w, basis, farbe)
		"echo":
			var w := Resonanz.echo(stufe)
			if not tot:
				echo(welt, waffe, ziel, menge * float(w.anteil), zone, richtung, float(w.verzug), farbe, stufe)
		"kristallsaat":
			var w := Resonanz.kristallsaat(stufe)
			w.stufe = stufe
			if not tot and _glueck(float(w.chance)) and not ziel.has_meta(KRISTALL_META):
				kristall(welt, ziel, punkt, w, basis, farbe)
		"seelenfaden":
			var w := Resonanz.seelenfaden(stufe)
			var sp := waffe.spieler
			if tot:
				seelenfaden(welt, punkt, sp, float(w.heilung), farbe)
			elif is_instance_valid(sp) and float(w.raub) > 0.0:
				sp.gesundheit.heilen(menge * float(w.raub))
		"zeitriss":
			var w := Resonanz.zeitriss(stufe)
			if _glueck(float(w.chance)) and _bereit(waffe, float(w.pause)):
				zeitriss(welt, punkt, w, farbe)


static func _bereit(waffe: Waffe, pause: float) -> bool:
	var jetzt := int(waffe.spieler.tarnung.uhr * 1000.0) if is_instance_valid(waffe.spieler) else Time.get_ticks_msec()
	if jetzt < int(waffe.get_meta(PAUSE_META, 0)):
		return false
	waffe.set_meta(PAUSE_META, jetzt + int(pause * 1000.0))
	return true


static func ziele(baum: SceneTree) -> Array:
	return baum.get_nodes_in_group(Resonanz.GRUPPE_ZIELE).filter(func(z): return is_instance_valid(z) and not (z.has_method("ist_tot") and z.ist_tot()))


## art und stufe: tötet der Effekt, stirbt das Ziel den Tod dieser Resonanz (Resonanztod).
static func _schaden(ziel: Node, menge: float, punkt: Vector3, richtung: Vector3, welt: Node, farbe: Color, art := "", stufe := 1) -> void:
	if not is_instance_valid(ziel) or (ziel.has_method("ist_tot") and ziel.ist_tot()):
		return
	var tot: bool = ziel.treffer(menge, &"koerper", punkt, richtung)
	Effekte.schadenszahl(welt, punkt, menge, false)
	if tot and art != "":
		Resonanztod.ausloesen(welt, ziel, art, stufe, richtung)
	elif not tot and art != "":
		Resonanztreffer.aufleuchten(ziel, farbe, 0.9)


# --- Singularität: schwarzes Loch, das ansaugt und im Kern zerquetscht -----------------------------------

static func singularitaet(welt: Node, ort: Vector3, w: Dictionary, basis: float, farbe: Color) -> void:
	var loch := Node3D.new()
	welt.add_child(loch)
	loch.global_position = ort + Vector3(0, 0.3, 0)
	var kern := _kugel(0.3, Color.BLACK, false)
	loch.add_child(kern)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.rings = 24
	torus.ring_segments = 8
	torus.inner_radius = 0.42
	torus.outer_radius = 0.58
	torus.material = _leucht(farbe, 0.9)
	ring.mesh = torus
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	loch.add_child(ring)
	var innenring := MeshInstance3D.new()
	var innen := TorusMesh.new()
	innen.inner_radius = 0.34
	innen.outer_radius = 0.39
	innen.rings = 20
	innen.ring_segments = 8
	innen.material = _leucht(farbe.lightened(0.4), 0.9)
	innenring.mesh = innen
	innenring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	innenring.rotation.x = PI * 0.34
	loch.add_child(innenring)

	loch.scale = Vector3.ONE * 0.05
	var dauer: float = w.dauer
	var t := loch.create_tween()
	t.tween_property(loch, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_interval(dauer - 0.5)
	t.tween_property(loch, "scale", Vector3.ONE * 0.01, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_callback(loch.queue_free)
	var dreh := loch.create_tween().set_loops()
	dreh.tween_property(ring, "rotation", Vector3(0.6, TAU, 0.3), 0.6).from(Vector3(0.6, 0, 0.3))
	Effekte.klang_bei(welt, Klang.resonanz_klang("sog"), ort, -2.0)
	# Sog: zehn Takte pro Sekunde ziehen Ziele zum Kern, im Kern gibt es Schaden
	var takte := int(dauer * 10.0)
	var radius: float = w.radius
	var schaden: float = basis * float(w.schaden)
	var rhythmus := loch.create_tween()
	rhythmus.set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	for i in takte:
		rhythmus.tween_interval(0.1)
		rhythmus.tween_callback(func():
			for z in ziele(welt.get_tree()):
				var weg: Vector3 = loch.global_position - (z as Node3D).global_position
				weg.y = 0.0
				var d := weg.length()
				if d > radius:
					continue
				if z is CharacterBody3D and d > 0.6:
					(z as CharacterBody3D).move_and_collide(weg.normalized() * minf(0.5, d - 0.5) * lerpf(1.0, 0.35, d / radius))
				if d < 1.4 and i % 3 == 0:
					_schaden(z, schaden, (z as Node3D).global_position + Vector3(0, 1.0, 0), weg.normalized(), welt, farbe, "singularitaet", int(w.get("stufe", 1))))


# --- Überspannung: Energiebogen auf die Nächsten --------------------------------------------------------

static func ueberspannung(welt: Node, quelle: Node3D, w: Dictionary, basis: float, farbe: Color) -> void:
	var von := quelle.global_position + Vector3(0, 1.1, 0)
	var nahe: Array = []
	var radius := float(w.radius)
	for z in ziele(welt.get_tree()):
		if z == quelle:
			continue
		var d := (z as Node3D).global_position.distance_squared_to(quelle.global_position)
		if d <= radius * radius:
			nahe.append([d, z])
	nahe.sort_custom(func(a, b): return a[0] < b[0])
	var schaden: float = basis * float(w.schaden)
	var stufe := int(w.get("stufe", 1))
	_schaden(quelle, schaden, von, Vector3.ZERO, welt, farbe, "ueberspannung", stufe)
	var letzter := von
	var anzahl := 0
	var raum := (welt as Node3D).get_world_3d().direct_space_state
	for eintrag: Array in nahe:
		var z: Node3D = eintrag[1]
		var nach := z.global_position + Vector3(0, 1.1, 0)
		if not raum.intersect_ray(PhysicsRayQueryParameters3D.create(letzter, nach, 1)).is_empty():
			continue
		blitz(welt, letzter, nach, farbe, 0.22)
		_schaden(z, schaden * 0.75, nach, (nach - letzter).normalized(), welt, farbe, "ueberspannung", stufe)
		letzter = nach
		anzahl += 1
		if anzahl >= int(w.ziele):
			break
	_funken(welt, von, farbe, 7)


## Gezackter, leuchtender Strahl von a nach b, der nach dauer verschwindet.
static func blitz(welt: Node, a: Vector3, b: Vector3, farbe: Color, dauer: float) -> void:
	var wurzel := Node3D.new()
	welt.add_child(wurzel)
	var stoff := _leucht(farbe, 1.0)
	var punkte: Array[Vector3] = [a]
	var schritte := 7
	var quer := (b - a).cross(Vector3.UP).normalized()
	for i in range(1, schritte):
		var t := float(i) / schritte
		var zacke := quer * randf_range(-0.25, 0.25) + Vector3.UP * randf_range(-0.2, 0.2)
		punkte.append(a.lerp(b, t) + zacke)
	punkte.append(b)
	_bogen(wurzel, punkte, 0.018, stoff)
	var t2 := wurzel.create_tween()
	t2.tween_interval(dauer)
	t2.tween_callback(wurzel.queue_free)


# --- Echo: Geisterschuss kommt zurück --------------------------------------------------------------------

static func echo(welt: Node, waffe: Waffe, ziel: Node3D, menge: float, zone: StringName, richtung: Vector3, verzug: float, farbe: Color, stufe := 1) -> void:
	if not is_instance_valid(waffe.kamera):
		return
	var von := waffe._muendung.global_position
	var warten := welt.create_tween()
	warten.tween_interval(verzug)
	warten.tween_callback(func():
		if not is_instance_valid(ziel) or ziel.ist_tot():
			return
		var nach := ziel.global_position + Vector3(0, 1.3 if zone == &"kopf" else 1.0, 0)
		var spur := _faden(von, nach, 0.008, _leucht(farbe * Color(1, 1, 1, 0.55), 0.55))
		welt.add_child(spur)
		var t := spur.create_tween()
		t.tween_property(spur, "scale", Vector3(0.1, 1.0, 0.1), 0.18)
		t.tween_callback(spur.queue_free)
		if ziel.treffer(menge, zone, nach, richtung):
			Resonanztod.ausloesen(welt, ziel, "echo", stufe, richtung)
		else:
			Resonanztreffer.aufleuchten(ziel, farbe, 1.0)
		Effekte.schadenszahl(welt, nach, menge, zone == &"kopf")
		_funken(welt, nach, farbe, 6)
		Effekte.klang_bei(welt, Klang.resonanz_klang("echo"), nach, -6.0, randf_range(0.95, 1.1)))


# --- Kristallsaat: Kristalle wachsen aus der Wunde und platzen ---------------------------------------------

static func kristall(welt: Node, ziel: Node3D, punkt: Vector3, w: Dictionary, basis: float, farbe: Color) -> void:
	ziel.set_meta(KRISTALL_META, true)
	var buschel := Node3D.new()
	ziel.add_child(buschel)
	buschel.global_position = punkt
	var stoff := _leucht(farbe, 0.85)
	for i in 5:
		var spitze := MeshInstance3D.new()
		var prisma := PrismMesh.new()
		prisma.size = Vector3(0.08, randf_range(0.25, 0.45), 0.08)
		prisma.material = stoff
		spitze.mesh = prisma
		spitze.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spitze.rotation = Vector3(randf_range(-1.1, 1.1), randf() * TAU, randf_range(-1.1, 1.1))
		buschel.add_child(spitze)
	buschel.scale = Vector3.ONE * 0.1
	var zeit: float = w.zeit
	var t := buschel.create_tween()
	t.tween_property(buschel, "scale", Vector3.ONE, zeit).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_callback(func():
		var mitte := buschel.global_position
		_funken(welt, mitte, farbe, 24)
		Effekte.klang_bei(welt, Klang.resonanz_klang("splitter"), mitte, -1.0)
		for z in ziele(welt.get_tree()):
			var d := (z as Node3D).global_position.distance_to(mitte)
			if d <= float(w.radius):
				_schaden(z, basis * float(w.schaden) * (1.0 if d < 1.5 else 0.6), (z as Node3D).global_position + Vector3(0, 1.0, 0),
					((z as Node3D).global_position - mitte).normalized(), welt, farbe, "kristallsaat", int(w.get("stufe", 1)))
		if is_instance_valid(ziel):
			ziel.remove_meta(KRISTALL_META)
		buschel.queue_free())


# --- Seelenfaden: Kill zieht einen roten Faden zum Spieler und heilt --------------------------------------

static func seelenfaden(welt: Node, ort: Vector3, sp: Spieler, heilung: float, farbe: Color) -> void:
	if sp == null or not is_instance_valid(sp):
		return
	var brust := sp.global_position + Vector3(0, 1.1, 0)
	var stoff := _leucht(farbe, 0.8)
	var wurzel := Node3D.new()
	welt.add_child(wurzel)
	# Bogen aus Abschnitten, leicht nach oben gewölbt
	var punkte: Array[Vector3] = [ort]
	for i in range(1, 9):
		var t := i / 8.0
		punkte.append(ort.lerp(brust, t) + Vector3(0, sin(t * PI) * 0.8, 0))
	_bogen(wurzel, punkte, 0.012, stoff)
	var tw := wurzel.create_tween()
	tw.tween_interval(0.25)
	tw.tween_property(stoff, "albedo_color:a", 0.0, 0.35)
	tw.tween_callback(wurzel.queue_free)
	sp.gesundheit.heilen(heilung)
	Effekte.klang_bei(welt, Klang.resonanz_klang("seele"), ort, -4.0)


# --- Zeitriss: goldene Blase, darin Zeitlupe ---------------------------------------------------------------

static func zeitriss(welt: Node, ort: Vector3, w: Dictionary, farbe: Color) -> void:
	var feld := Zeitfeld.new()
	feld.dauer = w.dauer
	feld.faktor = w.faktor
	feld.radius = w.radius
	welt.add_child(feld)
	feld.global_position = ort
	# Dünne Ringe zeigen den Wirkungsbereich ohne die ganze Sicht einzufärben.
	var sicht := Node3D.new()
	feld.add_child(sicht)
	for i in 2:
		var netz := MeshInstance3D.new()
		var ring := TorusMesh.new()
		ring.outer_radius = feld.radius * (1.0 - i * 0.075)
		ring.inner_radius = ring.outer_radius - 0.035
		ring.rings = 32
		ring.ring_segments = 6
		ring.material = _leucht(farbe, 0.84 - i * 0.4)
		netz.mesh = ring
		netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		netz.position.y = -0.5 + i * 0.12
		netz.rotation.x = i * 0.065
		sicht.add_child(netz)
	sicht.scale = Vector3.ONE * 0.05
	var t := feld.create_tween()
	t.tween_property(sicht, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_interval(feld.dauer - 0.55)
	t.tween_property(sicht, "scale", Vector3.ONE * 0.04, 0.3)
	Effekte.klang_bei(welt, Klang.resonanz_klang("zeit"), ort, -2.0)


static func niete(welt: Node3D, von: Vector3, wand: Vector3) -> void:
	var spur := _faden(von, wand, 0.018, _leucht(Sondermodell.FARBEN.nietkanone, 0.95))
	welt.add_child(spur)
	_funken(welt, wand, Sondermodell.FARBEN.nietkanone, 7)
	var t := spur.create_tween()
	t.tween_interval(1.7)
	t.tween_callback(spur.queue_free)


static func zerlegen(welt: Node3D, ursprung: Node3D, punkt: Vector3, menge: float) -> void:
	var farbe: Color = Sondermodell.FARBEN.zerleger
	if ursprung is Zombie:
		ursprung.zerfallen()
	var mitte := ursprung.global_position + Vector3.UP
	var stoff := _leucht(farbe.darkened(0.2), 0.92)
	for i in 8:
		var splitter := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(0.1, 0.14, 0.1) * randf_range(0.65, 1.7)
		box.material = stoff
		splitter.mesh = box
		splitter.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		welt.add_child(splitter)
		splitter.global_position = mitte + Vector3.UP * randf_range(-0.45, 0.45)
		var winkel := TAU * i / 8.0
		var weg := Vector3(cos(winkel), randf_range(0.02, 0.75), sin(winkel)) * randf_range(0.6, 1.35)
		var flug := splitter.create_tween().set_parallel()
		flug.tween_property(splitter, "global_position", splitter.global_position + weg, 0.36).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		flug.tween_property(splitter, "rotation", weg * PI, 0.36)
		flug.tween_property(splitter, "scale", Vector3.ONE * 0.05, 0.2).set_delay(0.16)
		flug.chain().tween_callback(splitter.queue_free)
	var nahe: Array = []
	for z: Node3D in ziele(welt.get_tree()):
		var d := z.global_position.distance_squared_to(ursprung.global_position)
		if d < 16.0:
			nahe.append([d, z])
	nahe.sort_custom(func(a, b): return a[0] < b[0])
	var getroffen := 0
	var raum := welt.get_world_3d().direct_space_state
	for eintrag: Array in nahe:
		var ziel: Node3D = eintrag[1]
		var nach := ziel.global_position + Vector3.UP
		if not raum.intersect_ray(PhysicsRayQueryParameters3D.create(punkt, nach, 1)).is_empty():
			continue
		var spur := _faden(punkt, nach, 0.026, _leucht(farbe, 0.8))
		welt.add_child(spur)
		var t := spur.create_tween()
		t.tween_interval(0.12)
		t.tween_callback(spur.queue_free)
		_schaden(ziel, menge * 0.32, nach, (nach - punkt).normalized(), welt, farbe)
		getroffen += 1
		if getroffen >= 3:
			break


# --- Bausteine ---------------------------------------------------------------------------------------------

static func _leucht(farbe: Color, deckung: float) -> StandardMaterial3D:
	var s := StandardMaterial3D.new()
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	s.albedo_color = Color(farbe.r * 1.6, farbe.g * 1.6, farbe.b * 1.6, deckung)
	s.cull_mode = BaseMaterial3D.CULL_DISABLED
	return s


static func _kugel(radius: float, farbe: Color, leuchtend: bool) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var k := SphereMesh.new()
	k.radius = radius
	k.height = radius * 2.0
	k.radial_segments = 24
	k.rings = 12
	var s := StandardMaterial3D.new()
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.albedo_color = farbe
	if leuchtend:
		s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		s.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		s.cull_mode = BaseMaterial3D.CULL_DISABLED
	k.material = s
	m.mesh = k
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m




## Ein Mesh pro Blitz bzw. Bogen, mit Weltkoordinaten als Eckpunkte.
static func _bogen(wurzel: Node3D, punkte: Array, dicke: float, stoff: Material) -> void:
	var zylinder := _faden_mesh(dicke, stoff)
	var netz := SurfaceTool.new()
	netz.begin(Mesh.PRIMITIVE_TRIANGLES)
	netz.set_material(stoff)
	for i in punkte.size() - 1:
		netz.append_from(zylinder, 0, _faden_transform(punkte[i], punkte[i + 1]))
	var spur := MeshInstance3D.new()
	spur.mesh = netz.commit()
	spur.top_level = true
	spur.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wurzel.add_child(spur)


static func _faden_mesh(dicke: float, stoff: Material) -> CylinderMesh:
	var z := CylinderMesh.new()
	z.top_radius = dicke
	z.bottom_radius = dicke
	z.height = 1.0
	z.radial_segments = 5
	z.rings = 1
	z.material = stoff
	return z


static func _faden_transform(a: Vector3, b: Vector3) -> Transform3D:
	var weg := b - a
	var laenge := maxf(weg.length(), 0.001)
	var y := weg.normalized() if weg.length_squared() > 0.0 else Vector3.UP
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	return Transform3D(Basis(x, y * laenge, y.cross(x)), a + weg / 2.0)


## Dünner Zylinder von a nach b (Weltkoordinaten), top_level.
static func _faden(a: Vector3, b: Vector3, dicke: float, stoff: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = _faden_mesh(dicke, stoff)
	m.top_level = true
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.transform = _faden_transform(a, b)
	return m


static func _funken(welt: Node, ort: Vector3, farbe: Color, menge: int) -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = menge
	p.lifetime = 0.5
	var box := BoxMesh.new()
	box.size = Vector3(0.03, 0.03, 0.03)
	box.material = _leucht(farbe, 1.0)
	p.mesh = box
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 1.5
	p.initial_velocity_max = 4.0
	p.gravity = Vector3(0, -6.0, 0)
	welt.add_child(p)
	p.global_position = ort
	p.emitting = true
	welt.get_tree().create_timer(0.9).timeout.connect(p.queue_free)
