class_name Beleuchtung
extends Node
## Lampen des Bunkers. Neonröhren und Hängelampen hängen am Stromnetz und bleiben dunkel, bis im
## Generatorraum der Strom eingeschaltet wird. Rotes Notlicht und Akku-Scheinwerfer brennen immer.
## Hier laufen auch das Flackern, die Rundumleuchten und die Einschalt-Folge.

signal strom_ist_an

const WEISS := Color(0.85, 0.92, 1.0)
const WARM := Color(1.0, 0.86, 0.66)
const NOTROT := Color(1.0, 0.16, 0.06)
## Ebenen, die jede Lampe zusätzlich beleuchtet: 1 = Effekte, 2 = Waffe, 10 = Zombies
const ALLGEMEIN := 1 | 2 | 512

var bau: Bau
var strom := false
var generator := Vector3.ZERO   ## von hier breitet sich der Strom beim Einschalten aus

var _netz: Array[Dictionary] = []        ## {licht, stoff, energie, stoff_energie, ort}
var _notlicht: Array[Dictionary] = []    ## {licht, stoff, energie}
var _flackern: Array[Dictionary] = []    ## {licht, stoff, energie, stoff_energie, zeit}
var _drehen: Array[Node3D] = []
var _zufall := RandomNumberGenerator.new()


func _init(baukasten: Bau) -> void:
	bau = baukasten
	_zufall.seed = 1234


## Neonröhre unter der Decke. am_netz: erst mit Strom an. quer: Röhre entlang x statt z.
func neonroehre(ort: Vector3, quer := false, schatten := false, flackert := false, am_netz := true,
		farbe := WEISS, energie := 2.6, reichweite := 11.0) -> OmniLight3D:
	var drehung := 90.0 if quer else 0.0
	var halter := bau.block(ort + Vector3(0, 0.1, 0), Vector3(0.22, 0.06, 1.7), Stoffe.metall(Color(0.25, 0.25, 0.26), 0.5), false, drehung, false)
	halter.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var stoff := Stoffe.leucht(farbe, 5.0)
	var roehre := MeshInstance3D.new()
	var zyl := CylinderMesh.new()
	zyl.top_radius = 0.035
	zyl.bottom_radius = 0.035
	zyl.height = 1.6
	zyl.radial_segments = 8
	zyl.material = stoff
	roehre.mesh = zyl
	roehre.rotation_degrees = Vector3(90, drehung, 0)
	roehre.position = ort
	roehre.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bau.wurzel.add_child(roehre)
	var licht := OmniLight3D.new()
	licht.position = ort + Vector3(0, -0.15, 0)
	licht.light_color = farbe
	licht.light_energy = energie
	licht.omni_range = reichweite
	licht.omni_attenuation = 1.2
	licht.light_size = 0.4
	licht.light_volumetric_fog_energy = 1.2
	_schatten(licht, schatten)
	Bau.ausblenden(licht)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(licht)
	_anmelden(licht, stoff, am_netz, flackert)
	return licht


## Industrielle Hängelampe mit Schirm, strahlt nach unten (am Netz).
func haengelampe(ort: Vector3, schatten := false, flackert := false, energie := 7.0, winkel := 55.0) -> SpotLight3D:
	var schirm := MeshInstance3D.new()
	var kegel := CylinderMesh.new()
	kegel.top_radius = 0.08
	kegel.bottom_radius = 0.38
	kegel.height = 0.28
	kegel.radial_segments = 14
	kegel.material = Stoffe.metall(Color(0.18, 0.2, 0.19), 0.55, 0.6)
	schirm.mesh = kegel
	schirm.position = ort
	bau.wurzel.add_child(schirm)
	bau.zylinder(ort + Vector3(0, 0.9, 0), 0.012, 1.6, Stoffe.metall(Color(0.1, 0.1, 0.1), 0.6))
	var stoff := Stoffe.leucht(WARM, 6.0)
	var birne := MeshInstance3D.new()
	var kugel := SphereMesh.new()
	kugel.radius = 0.09
	kugel.height = 0.18
	kugel.material = stoff
	birne.mesh = kugel
	birne.position = ort + Vector3(0, -0.12, 0)
	birne.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bau.wurzel.add_child(birne)
	var licht := SpotLight3D.new()
	licht.position = ort + Vector3(0, -0.15, 0)
	licht.rotation_degrees = Vector3(-90, 0, 0)
	licht.light_color = WARM
	licht.light_energy = energie
	licht.spot_range = 14.0
	licht.spot_angle = winkel
	licht.spot_attenuation = 1.1
	licht.light_size = 0.15
	licht.light_volumetric_fog_energy = 2.0
	_schatten(licht, schatten)
	Bau.ausblenden(licht)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(licht)
	# etwas Streulicht nach oben, damit die Decke nicht schwarz ist
	var streu := OmniLight3D.new()
	streu.position = ort + Vector3(0, -0.4, 0)
	streu.light_color = WARM
	streu.light_energy = energie * 0.08
	streu.omni_range = 7.0
	streu.light_volumetric_fog_energy = 0.0
	Bau.ausblenden(streu)
	streu.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(streu)
	_anmelden(licht, stoff, true, flackert)
	_anmelden(streu, null, true, false)
	return licht


## Rote Notlampe an der Wand (immer an, mit Strom gedimmt). normale zeigt in den Raum.
func notlampe(ort: Vector3, normale: Vector3, flackert := false, energie := 1.6) -> OmniLight3D:
	var drehung := rad_to_deg(atan2(normale.x, normale.z))
	bau.block(ort, Vector3(0.36, 0.2, 0.12), Stoffe.metall(Color(0.15, 0.15, 0.15), 0.6), false, drehung, false)
	var stoff := Stoffe.leucht(NOTROT, 4.0)
	bau.block(ort + normale * 0.07, Vector3(0.3, 0.12, 0.04), stoff, false, drehung, false)
	var licht := OmniLight3D.new()
	licht.position = ort + normale * 0.35
	licht.light_color = NOTROT
	licht.light_energy = energie
	licht.omni_range = 7.0
	licht.omni_attenuation = 1.4
	licht.light_volumetric_fog_energy = 2.2
	Bau.ausblenden(licht)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(licht)
	_notlicht.append({"licht": licht, "stoff": stoff, "energie": energie})
	if flackert:
		_flackern.append({"licht": licht, "stoff": stoff, "energie": energie, "stoff_energie": 4.0, "zeit": 0.3, "immer": true})
	return licht


## Akku-Scheinwerfer auf Stativ (immer an): gibt dem Anfang Licht, bevor der Strom läuft.
func scheinwerfer(fuss: Vector3, ziel: Vector3, energie := 9.0, schatten := true) -> SpotLight3D:
	var stahl := Stoffe.metall(Color(0.12, 0.12, 0.12), 0.5)
	for w in [0.0, 120.0, 240.0]:
		var bein := bau.block(fuss + Vector3(0, 0.7, 0) + Basis(Vector3.UP, deg_to_rad(w)) * Vector3(0, 0, 0.25),
			Vector3(0.03, 1.45, 0.03), stahl, false, w, false)
		bein.rotation.x = deg_to_rad(-12.0)
		bein.rotation.y = deg_to_rad(w)
	bau.zylinder(fuss + Vector3(0, 1.55, 0), 0.02, 0.4, stahl)
	var kopf := Node3D.new()
	kopf.position = fuss + Vector3(0, 1.8, 0)
	bau.wurzel.add_child(kopf)
	kopf.look_at_from_position(kopf.position, ziel, Vector3.UP)
	var gehaeuse := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.42, 0.3, 0.16)
	box.material = Stoffe.farbe(Color(0.62, 0.48, 0.08), 0.6)
	gehaeuse.mesh = box
	kopf.add_child(gehaeuse)
	var scheibe := MeshInstance3D.new()
	var flaeche := BoxMesh.new()
	flaeche.size = Vector3(0.36, 0.24, 0.02)
	flaeche.material = Stoffe.leucht(WARM, 8.0)
	scheibe.mesh = flaeche
	scheibe.position = Vector3(0, 0, -0.085)
	scheibe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	kopf.add_child(scheibe)
	var licht := SpotLight3D.new()
	licht.position = Vector3(0, 0, -0.12)
	licht.light_color = WARM
	licht.light_energy = energie
	licht.spot_range = 18.0
	licht.spot_angle = 38.0
	licht.spot_attenuation = 0.9
	licht.light_size = 0.2
	licht.light_volumetric_fog_energy = 2.5
	_schatten(licht, schatten)
	Bau.ausblenden(licht, 30.0)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	kopf.add_child(licht)
	bau.kollision(Transform3D(Basis.IDENTITY, fuss + Vector3(0, 0.9, 0)), Vector3(0.5, 1.8, 0.5))
	return licht


## Glühbirne im Drahtkorb (z. B. im Förderkorb). Ohne am_netz hängt sie am Akku und brennt immer.
func kaefiglampe(ort: Vector3, energie := 1.4, reichweite := 5.0, flackert := false, am_netz := false, farbe := WARM) -> OmniLight3D:
	var stoff := Stoffe.leucht(farbe, 6.0)
	var birne := MeshInstance3D.new()
	var kugel := SphereMesh.new()
	kugel.radius = 0.06
	kugel.height = 0.14
	kugel.material = stoff
	birne.mesh = kugel
	birne.position = ort
	birne.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	birne.layers = bau.ebene
	bau.wurzel.add_child(birne)
	var korb := bau.zylinder(ort, 0.1, 0.2, Stoffe.gitter(), Vector3.UP, false, 8)
	korb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bau.block(ort + Vector3(0, 0.12, 0), Vector3(0.16, 0.04, 0.16), Stoffe.metall(Color(0.15, 0.15, 0.15), 0.6), false, 0.0, false)
	var licht := OmniLight3D.new()
	licht.position = ort + Vector3(0, -0.1, 0)
	licht.light_color = farbe
	licht.light_energy = energie
	licht.omni_range = reichweite
	licht.omni_attenuation = 1.3
	licht.light_size = 0.05
	licht.light_volumetric_fog_energy = 1.5
	Bau.ausblenden(licht)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(licht)
	if am_netz:
		_anmelden(licht, stoff, true, flackert)
	elif flackert:
		_flackern.append({"licht": licht, "stoff": stoff, "energie": energie, "stoff_energie": 6.0, "zeit": 0.4, "immer": true})
	return licht


## Arbeitslicht hoch oben in einem Schacht, strahlt senkrecht nach unten (Akku, immer an).
## Im Volumen-Nebel steht darunter eine Lichtsäule; mit Schatten zeichnen Gitter und Streben ihr Muster auf den Boden.
func schachtlicht(ort: Vector3, energie := 16.0, winkel := 17.0, reichweite := 24.0, farbe := Color(0.78, 0.88, 1.0)) -> SpotLight3D:
	bau.block(ort + Vector3(0, 0.18, 0), Vector3(0.7, 0.3, 0.7), Stoffe.metall(Color(0.16, 0.16, 0.16), 0.5), false, 0.0, false)
	var scheibe := bau.block(ort, Vector3(0.6, 0.04, 0.6), Stoffe.leucht(farbe, 9.0), false, 0.0, false)
	scheibe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var licht := SpotLight3D.new()
	licht.position = ort + Vector3(0, -0.1, 0)
	licht.rotation_degrees = Vector3(-90, 0, 0)
	licht.light_color = farbe
	licht.light_energy = energie
	licht.spot_range = reichweite
	licht.spot_angle = winkel
	licht.spot_attenuation = 0.7
	licht.light_size = 0.25
	licht.light_volumetric_fog_energy = 3.5
	_schatten(licht, true)
	Bau.ausblenden(licht, 44.0)
	licht.light_cull_mask = bau.ebene | ALLGEMEIN
	bau.wurzel.add_child(licht)
	return licht


## Rotierende Warnleuchte (immer an).
func rundumlicht(ort: Vector3, energie := 10.0) -> void:
	var dreh := Node3D.new()
	dreh.position = ort
	bau.wurzel.add_child(dreh)
	var strahl := SpotLight3D.new()
	strahl.light_color = NOTROT
	strahl.light_energy = energie
	strahl.spot_range = 22.0
	strahl.spot_angle = 22.0
	strahl.light_volumetric_fog_energy = 3.0
	strahl.rotation_degrees = Vector3(-18, 0, 0)
	Bau.ausblenden(strahl)
	strahl.light_cull_mask = bau.ebene | ALLGEMEIN
	dreh.add_child(strahl)
	var gegen := strahl.duplicate() as SpotLight3D
	gegen.rotation_degrees = Vector3(-18, 180, 0)
	dreh.add_child(gegen)
	_drehen.append(dreh)
	var kuppel := MeshInstance3D.new()
	var kugel := SphereMesh.new()
	kugel.radius = 0.15
	kugel.height = 0.22
	kugel.material = Stoffe.leucht(NOTROT, 6.0)
	kuppel.mesh = kugel
	kuppel.position = ort
	bau.wurzel.add_child(kuppel)
	bau.block(ort + Vector3(0, -0.12, 0), Vector3(0.3, 0.06, 0.3), Stoffe.metall(Color(0.12, 0.12, 0.12), 0.5), false)


## Beliebige Lichtquelle ans Netz hängen (z. B. Tanks, Bildschirme, Reaktorkern).
func am_netz(licht: Light3D, stoff: StandardMaterial3D = null, rest := 0.0) -> void:
	_netz.append({"licht": licht, "stoff": stoff, "energie": licht.light_energy,
		"stoff_energie": stoff.emission_energy_multiplier if stoff else 0.0, "ort": licht.global_position if licht.is_inside_tree() else licht.position, "rest": rest})
	_setze(_netz[-1], rest)


func _anmelden(licht: Light3D, stoff: StandardMaterial3D, netz: bool, flackert: bool) -> void:
	if netz:
		_netz.append({"licht": licht, "stoff": stoff, "energie": licht.light_energy,
			"stoff_energie": stoff.emission_energy_multiplier if stoff else 0.0, "ort": licht.position, "rest": 0.0,
			"flackert": flackert})
		_setze(_netz[-1], 0.0)
	elif flackert:
		_flackern.append({"licht": licht, "stoff": stoff, "energie": licht.light_energy,
			"stoff_energie": stoff.emission_energy_multiplier if stoff else 0.0, "zeit": 0.5, "immer": true})


func _schatten(licht: Light3D, an: bool) -> void:
	licht.shadow_enabled = an
	if an:
		licht.add_to_group(Grafik.GRUPPE_SCHATTEN)
		licht.shadow_bias = 0.04
		licht.shadow_normal_bias = 1.2


## Nächste leuchtende Lampe am Stromnetz, waagrecht höchstens weite entfernt (für den Lampenschläger), sonst null.
func lampe_bei(ort: Vector3, weite: float) -> Light3D:
	var beste: Light3D = null
	var naechst := weite
	for e in _netz:
		var l: Light3D = e.licht
		if not is_instance_valid(l) or not l.visible or e.get("kaputt", false):
			continue
		var p := l.global_position
		var d := Vector2(p.x - ort.x, p.z - ort.z).length()
		if d < naechst:
			naechst = d
			beste = l
	return beste


## Schlägt eine Lampe kaputt: aus, bleibt aus (auch beim Einschalten des Stroms), flackert nicht mehr.
func zerschlagen(licht: Light3D) -> void:
	for e in _netz:
		if e.licht == licht:
			e["kaputt"] = true
			_setze(e, 0.0)
			e.energie = 0.0
			e.stoff_energie = 0.0
	for i in range(_flackern.size() - 1, -1, -1):
		if _flackern[i].licht == licht:
			_flackern.remove_at(i)
	licht.visible = false


## Anteil 0 = aus, 1 = volle Helligkeit. Unsichtbare Lichter kosten nichts.
func _setze(e: Dictionary, anteil: float) -> void:
	var l: Light3D = e.licht
	l.light_energy = e.energie * anteil
	l.visible = anteil > 0.01
	if e.stoff:
		(e.stoff as StandardMaterial3D).emission_energy_multiplier = maxf(e.stoff_energie * anteil, 0.05)


## Strom an: Die Lampen springen nacheinander an, vom Generator aus nach außen, mit kurzem Flackern.
func strom_an() -> void:
	if strom:
		return
	strom = true
	var maximal := 0.0
	for e in _netz:
		var verzug: float = generator.distance_to(e.ort) * 0.035 + _zufall.randf_range(0.0, 0.35)
		maximal = maxf(maximal, verzug)
		_einschalten(e, verzug)
	for n in _notlicht:
		var nl: Light3D = n.licht
		create_tween().tween_property(nl, "light_energy", n.energie * 0.35, 2.0).set_delay(1.0)
	get_tree().create_timer(maximal + 0.8).timeout.connect(func(): strom_ist_an.emit())


func _einschalten(e: Dictionary, verzug: float) -> void:
	var t := create_tween()
	t.tween_interval(verzug)
	for schritt in [0.7, 0.0, 0.4, 0.0, 1.0]:
		t.tween_callback(_setze.bind(e, schritt))
		t.tween_interval(_zufall.randf_range(0.04, 0.12))
	if e.get("flackert", false):
		t.tween_callback(func(): _flackern.append({"licht": e.licht, "stoff": e.stoff, "energie": e.energie,
			"stoff_energie": e.stoff_energie, "zeit": 1.0}))


func _process(delta: float) -> void:
	for f in _flackern:
		f.zeit -= delta
		if f.zeit > 0.0:
			continue
		var an := _zufall.randf() > 0.35
		f.zeit = _zufall.randf_range(0.03, 0.18) if _zufall.randf() < 0.7 else _zufall.randf_range(0.8, 3.0)
		var l: Light3D = f.licht
		var anteil := 1.0 if an else 0.06
		l.light_energy = f.energie * anteil * (1.0 if f.get("immer", false) or strom else 0.0)
		if f.stoff:
			(f.stoff as StandardMaterial3D).emission_energy_multiplier = f.stoff_energie * anteil
	for d in _drehen:
		d.rotate_y(delta * 3.2)
