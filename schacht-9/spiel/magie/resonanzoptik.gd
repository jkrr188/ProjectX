class_name ResonanzOptik
extends Node3D
## Aussehen einer Resonanzwaffe in der Hand und in der Vorschau des Waffeneditors. Jede Resonanz hat ihr eigenes Bauteil
## an der linken Seite (die man in der Hand sieht) oder um den Lauf: Singularität einen schwarzen Kern in Ringen,
## Überspannung zwei Spulen mit Funkenbögen, Echo nachziehende Geisterbilder der Waffe, Kristallsaat Kristalle aus dem Lauf,
## Seelenfaden pochende Adern und ein Herz, Zeitriss tickende Uhrringe. Stufe I klein, II voll, III dazu Lichtschein und
## Teilchen. Beim Schuss: Mündungsring, Schussspur (Schussspur) und eine eigene Klangschicht.
## Waffe._resonanz_zeigen baut es (Kind von _resonanzbahn), Waffe._schuss_strahlen ruft schuss() mit dem Treffpunkt.

var art := ""
var stufe := 0
var farbe := Color.WHITE
var _waffe: Waffe
var _zeit := 0.0
var _stoss := 0.0                       ## nach einem Schuss kurz 1: Bauteil und Licht flackern auf
var _schuesse := 0
var _klang: AudioStreamPlayer
var _licht: OmniLight3D
var _licht_kraft := 0.0
var _drehen: Array[Dictionary] = []     ## {knoten, achse, tempo}: drehen sich gleichmäßig
var _ticken: Array[Dictionary] = []     ## Zeitriss: {knoten, tempo, schritt} drehen sich ruckweise wie ein Zeiger
var _boegen: Array[Node3D] = []         ## Überspannung: Funkenbögen, die zufällig aufblitzen
var _geister: Array[Dictionary] = []    ## Echo: {knoten, nachzug, versatz}
var _wellen: Array[Dictionary] = []     ## Echo: Ringe, die von der Mündung weglaufen {knoten, stoff, phase}
var _puls: Array[BaseMaterial3D] = []   ## Kristall und Seelenfaden: Stoffe, deren Leuchten pulsiert
var _herz: Node3D
var _geister_bereit := false


## w: die Waffe, quer: halbe Breite des Modells (Meter, im Halter).
func einrichten(w: Waffe, quer: float) -> void:
	_waffe = w
	art = w.resonanz
	stufe = clampi(w.resonanz_stufe, 1, Resonanz.STUFEN)
	farbe = Resonanz.farbe_von(art)
	var g: float = [0.75, 1.0, 1.25][stufe - 1] * clampf(0.75 + w._vorn, 0.9, 1.2)
	var z := RandomNumberGenerator.new()
	z.seed = hash(w.daten.name + art)     # jede Waffe sieht mit derselben Resonanz immer gleich aus
	var mitte := Vector3(-(quer + 0.02 * g), w._muendung_y, -w._vorn * 0.55)
	match art:
		"singularitaet":
			mitte = _kern(w, quer, g)
		"ueberspannung":
			mitte = _spulen(w, quer, g, z)
		"echo":
			mitte = _echo(w, g)
		"kristallsaat":
			mitte = _kristalle(w, quer, g, z)
		"seelenfaden":
			mitte = _adern(w, quer, g, z)
		"zeitriss":
			mitte = _uhrringe(w, quer, g)
	if stufe >= 3:
		_licht = OmniLight3D.new()
		_licht.light_color = farbe
		_licht.omni_range = 0.32
		_licht_kraft = 0.7
		_licht.light_energy = _licht_kraft
		_licht.shadow_enabled = false
		_licht.position = mitte + Vector3(-0.03, 0.02, 0)
		add_child(_licht)
	_klang = AudioStreamPlayer.new()
	_klang.stream = Klang.resonanz_klang("schuss_" + art)
	add_child(_klang)
	for n in find_children("*", "GeometryInstance3D", true, false):
		(n as GeometryInstance3D).layers = Waffe.EBENE_WAFFE
		(n as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _process(delta: float) -> void:
	_zeit += delta
	_stoss = move_toward(_stoss, 0.0, delta * 5.0)
	var schub := 1.0 + _stoss * 2.5
	for d: Dictionary in _drehen:
		(d.knoten as Node3D).rotate_object_local(d.achse, float(d.tempo) * schub * delta)
	for d: Dictionary in _ticken:
		var t := _zeit * float(d.tempo)
		(d.knoten as Node3D).rotation.y = (floor(t) + ease(fposmod(t, 1.0), 0.15)) * float(d.schritt)
	if not _boegen.is_empty():
		var chance: float = [0.06, 0.12, 0.22][stufe - 1] + _stoss * 0.6
		for b in _boegen:
			b.visible = randf() < chance
	if not _geister.is_empty():
		_geister_folgen(delta)
	for d: Dictionary in _wellen:
		var p := fposmod(_zeit * 0.9 + float(d.phase), 1.0)
		(d.knoten as Node3D).scale = Vector3.ONE * (0.6 + p * 1.6)
		(d.stoff as StandardMaterial3D).albedo_color.a = (1.0 - p) * 0.8
	if not _puls.is_empty():
		var p: float = _herzschlag(_zeit) if art == "seelenfaden" else 0.5 + 0.5 * sin(_zeit * 3.2)
		for s in _puls:
			if s.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA and s.blend_mode == BaseMaterial3D.BLEND_MODE_ADD:
				s.albedo_color.a = clampf(0.35 + p * 0.65 + _stoss * 0.4, 0.0, 1.0)
			else:
				s.emission_energy_multiplier = 0.8 + p * 1.6 + _stoss * 2.0
		if _herz:
			_herz.scale = Vector3.ONE * (1.0 + p * 0.28)
	if _licht:
		var flackern := randf_range(0.6, 1.3) if art == "ueberspannung" else 1.0
		if art == "seelenfaden":
			flackern = 0.5 + _herzschlag(_zeit)
		_licht.light_energy = _licht_kraft * flackern * (1.0 + _stoss * 3.0)


## Nach jedem Schuss mit dem Treffpunkt (oder dem Ende der Schusslinie). Schnelle Waffen zeichnen nicht jeden Schuss.
func schuss(ende: Vector3) -> void:
	_schuesse += 1
	_stoss = 1.0
	if (_schuesse - 1) % Schussspur.takt(_waffe.werte.feuerrate) != 0 or not is_inside_tree():
		return
	var welt := get_tree().current_scene
	var von := _waffe._muendung.global_position
	Schussspur.zeichnen(welt, art, stufe, von, ende, farbe)
	if stufe >= 2:
		Schussspur.muendungsring(welt, von, (ende - von).normalized(), farbe, stufe)
	_klang.pitch_scale = randf_range(0.94, 1.06)
	_klang.volume_db = [-15.0, -12.0, -9.0][stufe - 1] + (-4.0 if _waffe.gedaempft() else 0.0)
	_klang.play()


# --- Singularität: schwarzer Kern in Ringen, Stufe II mit Scheibe, Stufe III mit Sog-Teilchen ---------------------

func _kern(w: Waffe, quer: float, g: float) -> Vector3:
	var halter := Node3D.new()
	halter.position = Vector3(-(quer + 0.026 * g), w._muendung_y + 0.006, -w._vorn * 0.55)
	add_child(halter)
	halter.add_child(Wirkung._kugel(0.0105 * g, Color(0.0, 0.0, 0.0), false))
	var hof := Wirkung._kugel(0.016 * g, farbe, true)
	var hof_stoff := ShaderMaterial.new()        # Hof nur am Rand, damit der Kern schwarz bleibt
	hof_stoff.shader = preload("res://magie/geist.gdshader")
	hof_stoff.set_shader_parameter("farbe", farbe)
	hof_stoff.set_shader_parameter("kern", 0.0)
	hof_stoff.set_shader_parameter("staerke", 0.9)
	(hof.mesh as SphereMesh).material = hof_stoff
	halter.add_child(hof)
	var ringe := stufe + 1
	for i in ringe:
		var ring := _torus(0.019 * g + i * 0.003, 0.0012 * g, Wirkung._leucht(farbe.lightened(0.15 * i), 0.9))
		ring.rotation = Vector3(0.9 * i + 0.4, 0.7 * i, 0.3)
		halter.add_child(ring)
		_drehen.append({"knoten": ring, "achse": Vector3(0.2 * i, 1.0, 0.1).normalized(), "tempo": 6.0 - i * 1.6})
	if stufe >= 2:
		var scheibe := _torus(0.016 * g, 0.006 * g, Wirkung._leucht(farbe.darkened(0.2), 0.4))
		scheibe.scale = Vector3(1.0, 0.12, 1.0)
		scheibe.rotation.x = 0.35
		halter.add_child(scheibe)
	if stufe >= 3:
		var sog := _teilchen(24, 0.45, 0.0016 * g, Wirkung._leucht(farbe.lightened(0.3), 1.0))
		sog.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
		sog.emission_sphere_radius = 0.045 * g
		sog.radial_accel_min = -0.32
		sog.radial_accel_max = -0.22
		sog.tangential_accel_min = 0.12
		sog.tangential_accel_max = 0.2
		halter.add_child(sog)
	return halter.position


# --- Überspannung: zwei Spulen an den Seiten, Funkenbögen zur Mündung -----------------------------------------------

func _spulen(w: Waffe, quer: float, g: float, z: RandomNumberGenerator) -> Vector3:
	var laenge := clampf(w._vorn * 0.34, 0.045, 0.11)
	var hinten := -w._vorn * 0.42
	var metall := StandardMaterial3D.new()
	metall.albedo_color = Color(0.12, 0.13, 0.15)
	metall.metallic = 0.9
	metall.roughness = 0.3
	var wicklung := Wirkung._leucht(farbe, 0.95)
	var spitzen: Array[Vector3] = []
	for seite in [-1.0, 1.0]:
		var spule := Node3D.new()
		spule.position = Vector3(seite * (quer + 0.0075 * g), w._muendung_y - 0.002, hinten - laenge * 0.5)
		add_child(spule)
		var kern := MeshInstance3D.new()
		var zylinder := CylinderMesh.new()
		zylinder.top_radius = 0.0034 * g
		zylinder.bottom_radius = 0.0034 * g
		zylinder.height = laenge
		zylinder.radial_segments = 8
		zylinder.material = metall
		kern.mesh = zylinder
		kern.rotation.x = PI / 2
		spule.add_child(kern)
		var windungen := 3 + stufe * 2
		for i in windungen:
			var ring := _torus(0.0052 * g, 0.0012 * g, wicklung)
			ring.rotation.x = PI / 2
			ring.position.z = lerpf(-laenge * 0.42, laenge * 0.42, float(i) / maxf(windungen - 1, 1))
			spule.add_child(ring)
		var spitze := Wirkung._kugel(0.0032 * g, farbe.lightened(0.5), true)
		spitze.position.z = -laenge * 0.5 - 0.002
		spule.add_child(spitze)
		spitzen.append(spule.position + Vector3(0, 0, -laenge * 0.5 - 0.002))
		if stufe >= 3:
			var funken := _teilchen(6, 0.3, 0.0012, Wirkung._leucht(farbe.lightened(0.4), 1.0))
			funken.position = spitze.position
			funken.local_coords = false
			funken.direction = Vector3.UP
			funken.spread = 70.0
			funken.initial_velocity_min = 0.15
			funken.initial_velocity_max = 0.4
			funken.gravity = Vector3(0, -1.2, 0)
			spule.add_child(funken)
	var muendung := w._muendung.position + Vector3(0, 0, 0.01)
	var paare := [[spitzen[0], muendung], [spitzen[1], muendung], [spitzen[0], spitzen[1]]]
	var stoff := Wirkung._leucht(farbe.lightened(0.35), 1.0)
	for i in 2 + stufe * 2:
		var paar: Array = paare[i % paare.size()]
		var a: Vector3 = paar[0]
		var b: Vector3 = paar[1]
		if i % paare.size() == 2:
			b = (a + b) * 0.5 + Vector3(0, -0.012 * g, 0)   # unter dem Lauf durch
		var punkte := Schussspur.zickzack(a, b, 5, 0.0035 * g, z)
		var bogen := MeshInstance3D.new()
		bogen.mesh = Schussspur.rohr(punkte, 0.0006 * g, stoff)
		bogen.visible = false
		add_child(bogen)
		_boegen.append(bogen)
	return (spitzen[0] + spitzen[1]) * 0.5


# --- Echo: Geisterbilder der Waffe, die jeder Bewegung nachziehen, dazu Schallringe an der Mündung --------------------

func _echo(w: Waffe, g: float) -> Vector3:
	var anzahl := 1 if stufe < 3 else 2
	for i in anzahl:
		var bild: Node3D = w._modell.duplicate()
		var stoff := ShaderMaterial.new()
		stoff.shader = preload("res://magie/geist.gdshader")
		stoff.set_shader_parameter("farbe", farbe)
		stoff.set_shader_parameter("staerke", [0.1, 0.14, 0.17][stufe - 1] - i * 0.04)
		stoff.set_shader_parameter("kern", 0.0)
		stoff.set_shader_parameter("streifen", 1.0)
		for netz in bild.find_children("*", "MeshInstance3D", true, false):
			(netz as MeshInstance3D).material_override = stoff
		bild.top_level = true
		bild.visible = false     # erst sichtbar, wenn es an der Waffe sitzt (_geister_folgen)
		add_child(bild)
		_geister.append({"knoten": bild, "nachzug": 9.0 - i * 4.0, "versatz": Vector3(-0.007, 0.005, 0.01) * (i + 1)})
	if stufe >= 2:
		for i in stufe - 1:
			var stoff := Wirkung._leucht(farbe, 0.8)
			var ring := _torus(0.011 * g, 0.0007 * g, stoff)
			ring.rotation.x = PI / 2
			ring.position = w._muendung.position + Vector3(0, 0, 0.012)
			add_child(ring)
			_wellen.append({"knoten": ring, "stoff": stoff, "phase": float(i) / (stufe - 1)})
	return Vector3(-0.03, w._muendung_y, -w._vorn * 0.5)


func _geister_folgen(delta: float) -> void:
	var vorlage := _waffe._modell
	if not is_instance_valid(vorlage) or not vorlage.is_inside_tree():
		return
	for d: Dictionary in _geister:
		var bild: Node3D = d.knoten
		var ziel := vorlage.global_transform
		ziel.origin += _waffe._halter.global_basis * (d.versatz as Vector3)
		if not _geister_bereit or bild.global_position.distance_to(ziel.origin) > 0.25:
			bild.global_transform = ziel
			bild.visible = true
		else:
			bild.global_transform = bild.global_transform.interpolate_with(ziel, 1.0 - exp(-delta * float(d.nachzug)))
		if randf() < 0.04 + _stoss * 0.3:
			bild.global_position += Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.003
	_geister_bereit = true


# --- Kristallsaat: Kristalle wachsen aus Lauf und Seite, Stufe III mit kreisenden Splittern ---------------------------

func _kristalle(w: Waffe, quer: float, g: float, z: RandomNumberGenerator) -> Vector3:
	var stoff := StandardMaterial3D.new()
	stoff.albedo_color = Color(farbe.r * 0.3, farbe.g * 0.5, farbe.b * 0.35, 0.82)
	stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	stoff.metallic = 0.3
	stoff.roughness = 0.06
	stoff.emission_enabled = true
	stoff.emission = farbe
	stoff.emission_energy_multiplier = 1.4
	stoff.rim_enabled = true
	stoff.rim = 0.8
	_puls.append(stoff)
	var anzahl: int = [4, 7, 11][stufe - 1]
	for i in anzahl:
		var t := float(i) / anzahl
		var unten := i % 4 == 3
		var basis := Vector3(-quer * 0.7, w._muendung_y + (-0.008 if unten else z.randf_range(-0.004, 0.01)), lerpf(-w._vorn * 0.3, -w._vorn * 0.9, t))
		var raus := Vector3(-1.0, -0.7 if unten else z.randf_range(0.2, 1.1), z.randf_range(-0.5, 0.4)).normalized()
		var spitze := _spitze(z.randf_range(0.0028, 0.0055) * g, z.randf_range(0.013, 0.03) * g, stoff, raus)
		spitze.position = basis
		add_child(spitze)
	if stufe >= 3:
		var kreis := Node3D.new()
		kreis.position = Vector3(0, w._muendung_y, -w._vorn * 0.82)
		add_child(kreis)
		for i in 3:
			var winkel := TAU * i / 3.0
			var splitter := _spitze(0.0022 * g, 0.011 * g, stoff, Vector3(cos(winkel), sin(winkel), 0.3).normalized())
			splitter.position = Vector3(cos(winkel), sin(winkel), 0) * (quer + 0.016 * g)
			kreis.add_child(splitter)
		_drehen.append({"knoten": kreis, "achse": Vector3.BACK, "tempo": 2.4})
		var glitzer := _teilchen(10, 0.6, 0.0014, Wirkung._leucht(farbe.lightened(0.5), 1.0))
		glitzer.position = Vector3(-quer, w._muendung_y + 0.006, -w._vorn * 0.6)
		glitzer.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		glitzer.emission_box_extents = Vector3(0.006, 0.01, w._vorn * 0.3)
		add_child(glitzer)
	return Vector3(-quer - 0.02, w._muendung_y, -w._vorn * 0.6)


# --- Seelenfaden: rote Adern an der Seite, pochend im Herzschlag; Stufe III mit Herz und Tropfen ---------------------

func _adern(w: Waffe, quer: float, g: float, z: RandomNumberGenerator) -> Vector3:
	var stoff := Wirkung._leucht(farbe, 0.9)
	_puls.append(stoff)
	var adern := stufe
	for a in adern:
		var punkte: Array[Vector3] = []
		var hoehe := w._muendung_y - 0.006 + a * 0.007
		var schritte := 14
		for i in schritte + 1:
			var t := float(i) / schritte
			var welle := sin(t * TAU * 2.2 + a * 1.7) * 0.0035 * g
			punkte.append(Vector3(-(quer + 0.0012 + a * 0.0006), hoehe + welle, lerpf(-w._vorn * 0.06, -w._vorn * (0.86 - a * 0.1), t)))
		var rohr := MeshInstance3D.new()
		rohr.mesh = Schussspur.rohr(punkte, (0.0012 + 0.0004 * stufe) * g, stoff)
		add_child(rohr)
		# kleine Abzweige
		for i in stufe:
			var von: Vector3 = punkte[z.randi_range(3, schritte - 3)]
			var nach := von + Vector3(-0.001, z.randf_range(-0.012, 0.012), z.randf_range(-0.012, 0.012)) * g
			var ast := MeshInstance3D.new()
			ast.mesh = Schussspur.rohr([von, (von + nach) * 0.5 + Vector3(0, 0.002, 0), nach], 0.0008 * g, stoff)
			add_child(ast)
	if stufe >= 3:
		_herz = Node3D.new()
		_herz.position = Vector3(-(quer + 0.011 * g), w._muendung_y - 0.012, -w._vorn * 0.2)
		add_child(_herz)
		_herz.add_child(Wirkung._kugel(0.0062 * g, Color(0.25, 0.0, 0.02), false))
		var huelle := Wirkung._kugel(0.0085 * g, farbe, true)
		var huell_stoff := Wirkung._leucht(farbe, 0.5)
		(huelle.mesh as SphereMesh).material = huell_stoff
		_puls.append(huell_stoff)
		_herz.add_child(huelle)
		var tropfen := _teilchen(5, 0.9, 0.0022, Wirkung._leucht(farbe, 1.0))
		tropfen.local_coords = false
		tropfen.gravity = Vector3(0, -5.0, 0)
		tropfen.explosiveness = 0.0
		tropfen.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		tropfen.emission_box_extents = Vector3(0.002, 0.002, w._vorn * 0.3)
		tropfen.position = Vector3(-(quer + 0.002), w._muendung_y - 0.01, -w._vorn * 0.5)
		add_child(tropfen)
		return _herz.position
	return Vector3(-quer - 0.02, w._muendung_y, -w._vorn * 0.5)


static func _herzschlag(t: float) -> float:
	var p := fmod(t, 1.05)
	return exp(-pow(p / 0.07, 2.0)) + 0.7 * exp(-pow((p - 0.24) / 0.07, 2.0))


# --- Zeitriss: goldene Uhrringe um den Lauf, die ruckweise ticken; Stufe III mit Goldstaub -----------------------------

func _uhrringe(w: Waffe, quer: float, g: float) -> Vector3:
	var stoff := Wirkung._leucht(farbe, 0.95)
	var strich := Wirkung._leucht(farbe.lightened(0.3), 1.0)
	var orte := [0.58, 0.74, 0.42]
	for i in stufe:
		var r := maxf(quer, 0.013) + 0.009 * g + i * 0.004
		var halter := Node3D.new()
		halter.position = Vector3(0, w._muendung_y, -w._vorn * float(orte[i]))
		halter.rotation.x = PI / 2      # Ringebene quer zum Lauf
		add_child(halter)
		var dreh := Node3D.new()
		halter.add_child(dreh)
		dreh.add_child(_torus(r, 0.0009 * g, stoff))
		for k in 12:
			var winkel := TAU * k / 12.0
			var gross := k % 3 == 0
			var marke := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(0.0012, 0.0012, (0.005 if gross else 0.0028) * g)
			box.material = strich
			marke.mesh = box
			marke.position = Vector3(cos(winkel), 0, sin(winkel)) * (r + 0.0018 * g)
			marke.rotation.y = PI / 2 - winkel   # lange Seite zeigt nach außen
			dreh.add_child(marke)
		_ticken.append({"knoten": dreh, "tempo": 1.6 + i * 0.7, "schritt": (TAU / 12.0) * (1.0 if i % 2 == 0 else -1.0)})
	if stufe >= 3:
		var staub := _teilchen(14, 1.4, 0.0013, Wirkung._leucht(farbe.lightened(0.2), 1.0))
		staub.local_coords = false
		staub.explosiveness = 0.0
		staub.gravity = Vector3(0, 0.05, 0)
		staub.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		staub.emission_box_extents = Vector3(0.02, 0.012, w._vorn * 0.3)
		staub.position = Vector3(0, w._muendung_y, -w._vorn * 0.6)
		add_child(staub)
	return Vector3(-quer - 0.02, w._muendung_y, -w._vorn * 0.6)


# --- Bausteine ----------------------------------------------------------------------------------------------------

func _torus(radius: float, dicke: float, stoff: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var t := TorusMesh.new()
	t.inner_radius = radius - dicke
	t.outer_radius = radius + dicke
	t.rings = 28
	t.ring_segments = 6
	t.material = stoff
	m.mesh = t
	return m


## Kristallspitze, die von ihrem Fuß aus in Richtung raus zeigt.
func _spitze(breite: float, laenge: float, stoff: Material, raus: Vector3) -> Node3D:
	var fuss := Node3D.new()
	var m := MeshInstance3D.new()
	m.mesh = Schussspur.kristall_mesh(breite, laenge, stoff)
	m.position.y = laenge * 0.5
	fuss.add_child(m)
	fuss.basis = Schussspur.basis_zu(raus)
	return fuss


func _teilchen(menge: int, dauer: float, groesse: float, stoff: Material) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = menge
	p.lifetime = dauer
	p.local_coords = true
	var box := BoxMesh.new()
	box.size = Vector3.ONE * groesse
	box.material = stoff
	p.mesh = box
	p.gravity = Vector3.ZERO
	p.initial_velocity_min = 0.0
	p.initial_velocity_max = 0.01
	p.emitting = true
	return p
