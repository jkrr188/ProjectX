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
	if art == "" or stufe <= 0 or not waffe.is_inside_tree():
		return
	var welt := waffe.get_tree().current_scene
	var farbe := Resonanz.farbe_von(art)
	var basis := waffe.werte.schaden
	match art:
		"singularitaet":
			var w := Resonanz.singularitaet(stufe)
			if _glueck(float(w.chance)) and _bereit(waffe, float(w.pause)):
				singularitaet(welt, punkt, w, basis, farbe)
		"ueberspannung":
			if tot or not is_instance_valid(ziel):
				return
			var r := Resonanz.aufladen(int(ziel.get_meta(LADUNG_META, 0)), stufe)
			ziel.set_meta(LADUNG_META, r[0])
			_funken(welt, punkt, farbe, 4)
			if r[1]:
				ueberspannung(welt, ziel, Resonanz.ueberspannung(stufe), basis, farbe)
		"echo":
			var w := Resonanz.echo(stufe)
			if not tot:
				echo(welt, waffe, ziel, menge * float(w.anteil), zone, richtung, float(w.verzug), farbe)
		"kristallsaat":
			var w := Resonanz.kristallsaat(stufe)
			if not tot and _glueck(float(w.chance)) and not ziel.has_meta(KRISTALL_META):
				kristall(welt, ziel, punkt, w, basis, farbe)
		"seelenfaden":
			var w := Resonanz.seelenfaden(stufe)
			var sp := waffe.spieler
			if tot:
				seelenfaden(welt, punkt, sp, float(w.heilung), farbe)
			elif float(w.raub) > 0.0:
				sp.gesundheit.heilen(menge * float(w.raub))
		"zeitriss":
			var w := Resonanz.zeitriss(stufe)
			if _glueck(float(w.chance)) and _bereit(waffe, float(w.pause)):
				zeitriss(welt, punkt, w, farbe)


static func _bereit(waffe: Waffe, pause: float) -> bool:
	var jetzt := Time.get_ticks_msec()
	if jetzt < int(waffe.get_meta(PAUSE_META, 0)):
		return false
	waffe.set_meta(PAUSE_META, jetzt + int(pause * 1000.0))
	return true


static func ziele(baum: SceneTree) -> Array:
	return baum.get_nodes_in_group(Resonanz.GRUPPE_ZIELE).filter(func(z): return is_instance_valid(z) and not (z.has_method("ist_tot") and z.ist_tot()))


static func _schaden(ziel: Node, menge: float, punkt: Vector3, richtung: Vector3, welt: Node, farbe: Color) -> void:
	if not is_instance_valid(ziel) or (ziel.has_method("ist_tot") and ziel.ist_tot()):
		return
	ziel.treffer(menge, &"koerper", punkt, richtung)
	Effekte.schadenszahl(welt, punkt, menge, false)


# --- Singularität: schwarzes Loch, das ansaugt und im Kern zerquetscht -----------------------------------

static func singularitaet(welt: Node, ort: Vector3, w: Dictionary, basis: float, farbe: Color) -> void:
	var loch := Node3D.new()
	welt.add_child(loch)
	loch.global_position = ort + Vector3(0, 0.3, 0)
	var kern := _kugel(0.3, Color.BLACK, false)
	loch.add_child(kern)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.42
	torus.outer_radius = 0.58
	torus.material = _leucht(farbe, 0.9)
	ring.mesh = torus
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	loch.add_child(ring)
	var hof := _kugel(0.75, farbe * Color(1, 1, 1, 0.18), true)
	loch.add_child(hof)
	var l := _licht(loch, farbe, 3.0, float(w.radius) + 1.0)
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
	for i in takte:
		welt.get_tree().create_timer(0.1 * (i + 1), false).timeout.connect(func():
			if not is_instance_valid(loch):
				return
			l.light_energy = 3.0 + sin(i * 0.9) * 1.2
			for z in ziele(welt.get_tree()):
				var weg: Vector3 = loch.global_position - (z as Node3D).global_position
				weg.y = 0.0
				var d := weg.length()
				if d > radius:
					continue
				if z is CharacterBody3D and d > 0.6:
					(z as CharacterBody3D).move_and_collide(weg.normalized() * minf(0.5, d - 0.5) * lerpf(1.0, 0.35, d / radius))
				if d < 1.4 and i % 3 == 0:
					_schaden(z, schaden, (z as Node3D).global_position + Vector3(0, 1.0, 0), weg.normalized(), welt, farbe))


# --- Überspannung: Energiebogen auf die Nächsten --------------------------------------------------------

static func ueberspannung(welt: Node, quelle: Node3D, w: Dictionary, basis: float, farbe: Color) -> void:
	var von := quelle.global_position + Vector3(0, 1.1, 0)
	var nahe: Array = []
	for z in ziele(welt.get_tree()):
		var d := (z as Node3D).global_position.distance_to(quelle.global_position)
		if d <= float(w.radius):
			nahe.append([d, z])
	nahe.sort_custom(func(a, b): return a[0] < b[0])
	var schaden: float = basis * float(w.schaden)
	var letzter := von
	for i in mini(nahe.size(), int(w.ziele)):
		var z: Node3D = nahe[i][1]
		var nach := z.global_position + Vector3(0, 1.1, 0)
		blitz(welt, letzter, nach, farbe, 0.22)
		_schaden(z, schaden * (1.0 if i == 0 else 0.75), nach, (nach - letzter).normalized(), welt, farbe)
		letzter = nach
	var lichtpunkt := Node3D.new()
	welt.add_child(lichtpunkt)
	lichtpunkt.global_position = von
	var l := _licht(lichtpunkt, farbe, 6.0, float(w.radius))
	var t := lichtpunkt.create_tween()
	t.tween_property(l, "light_energy", 0.0, 0.25)
	t.tween_callback(lichtpunkt.queue_free)
	Effekte.klang_bei(welt, Klang.resonanz_klang("blitz"), von, 0.0)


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
	for i in punkte.size() - 1:
		wurzel.add_child(_faden(punkte[i], punkte[i + 1], 0.018, stoff))
	var t2 := wurzel.create_tween()
	t2.tween_interval(dauer)
	t2.tween_callback(wurzel.queue_free)


# --- Echo: Geisterschuss kommt zurück --------------------------------------------------------------------

static func echo(welt: Node, waffe: Waffe, ziel: Node3D, menge: float, zone: StringName, richtung: Vector3, verzug: float, farbe: Color) -> void:
	welt.get_tree().create_timer(verzug, false).timeout.connect(func():
		if not is_instance_valid(ziel) or not is_instance_valid(waffe) or (ziel.has_method("ist_tot") and ziel.ist_tot()):
			return
		var nach := ziel.global_position + Vector3(0, 1.3 if zone == &"kopf" else 1.0, 0)
		var von := waffe.kamera.global_position + waffe.kamera.global_basis * Vector3(0.15, -0.12, -0.6)
		var spur := _faden(von, nach, 0.008, _leucht(farbe * Color(1, 1, 1, 0.55), 0.55))
		welt.add_child(spur)
		var t := spur.create_tween()
		t.tween_property(spur, "scale", Vector3(0.1, 1.0, 0.1), 0.18)
		t.tween_callback(spur.queue_free)
		ziel.treffer(menge, zone, nach, richtung)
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
	var l := _licht(buschel, farbe, 1.5, 3.0)
	buschel.scale = Vector3.ONE * 0.1
	var zeit: float = w.zeit
	var t := buschel.create_tween()
	t.tween_property(buschel, "scale", Vector3.ONE, zeit).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.parallel().tween_property(l, "light_energy", 4.0, zeit)
	t.tween_callback(func():
		var mitte := buschel.global_position
		_funken(welt, mitte, farbe, 24)
		Effekte.klang_bei(welt, Klang.resonanz_klang("splitter"), mitte, -1.0)
		for z in ziele(welt.get_tree()):
			var d := (z as Node3D).global_position.distance_to(mitte)
			if d <= float(w.radius):
				_schaden(z, basis * float(w.schaden) * (1.0 if d < 1.5 else 0.6), (z as Node3D).global_position + Vector3(0, 1.0, 0),
					((z as Node3D).global_position - mitte).normalized(), welt, farbe)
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
	var vorher := ort
	for i in range(1, 9):
		var t := i / 8.0
		var p := ort.lerp(brust, t) + Vector3(0, sin(t * PI) * 0.8, 0)
		wurzel.add_child(_faden(vorher, p, 0.012, stoff))
		vorher = p
	var tw := wurzel.create_tween()
	tw.tween_interval(0.25)
	tw.tween_property(stoff, "albedo_color:a", 0.0, 0.35)
	tw.tween_callback(wurzel.queue_free)
	sp.gesundheit.heilen(heilung)
	Effekte.klang_bei(welt, Klang.resonanz_klang("seele"), ort, -4.0)


# --- Zeitriss: goldene Blase, darin Zeitlupe ---------------------------------------------------------------

static func zeitriss(welt: Node, ort: Vector3, w: Dictionary, farbe: Color) -> void:
	var blase := Node3D.new()
	welt.add_child(blase)
	blase.global_position = Vector3(ort.x, ort.y - 0.6, ort.z)
	var radius: float = w.radius
	var huelle := _kugel(radius, farbe * Color(1, 1, 1, 0.08), true)
	blase.add_child(huelle)
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = radius - 0.05
	torus.outer_radius = radius
	torus.material = _leucht(farbe, 0.6)
	ring.mesh = torus
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	blase.add_child(ring)
	_licht(blase, farbe, 1.5, radius + 1.0)
	blase.scale = Vector3.ONE * 0.05
	var dauer: float = w.dauer
	var faktor: float = w.faktor
	var t := blase.create_tween()
	t.tween_property(blase, "scale", Vector3.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_interval(dauer - 0.6)
	t.tween_property(blase, "scale", Vector3.ONE * 0.01, 0.3)
	t.tween_callback(blase.queue_free)
	Effekte.klang_bei(welt, Klang.resonanz_klang("zeit"), ort, -2.0)
	# Wer drin steht, läuft langsam; beim Verlassen oder Ende wieder normal
	var takte := int(dauer * 5.0)
	for i in takte + 1:
		welt.get_tree().create_timer(0.2 * i, false).timeout.connect(func():
			var ende := i == takte or not is_instance_valid(blase)
			for z in ziele(welt.get_tree()):
				if not z is Zombie:
					continue
				var drin := not ende and (z as Node3D).global_position.distance_to(blase.global_position) <= radius
				if drin:
					z.set_meta(ZEITLUPE_META, faktor)
				elif z.has_meta(ZEITLUPE_META):
					z.remove_meta(ZEITLUPE_META))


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


static func _licht(an: Node3D, farbe: Color, energie: float, weite: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = farbe
	l.light_energy = energie
	l.omni_range = weite
	l.shadow_enabled = false
	l.light_volumetric_fog_energy = 1.5
	an.add_child(l)
	return l


## Dünner Zylinder von a nach b (Weltkoordinaten), top_level.
static func _faden(a: Vector3, b: Vector3, dicke: float, stoff: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = dicke
	z.bottom_radius = dicke
	z.height = 1.0
	z.radial_segments = 5
	z.rings = 1
	z.material = stoff
	m.mesh = z
	m.top_level = true
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var weg := b - a
	var laenge := maxf(weg.length(), 0.001)
	var y := weg / laenge
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	m.transform = Transform3D(Basis(x, y * laenge, y.cross(x)), a + weg / 2.0)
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
