class_name Sonderwaffen
extends RefCounted
## Sonderwaffen aus der Rohrpost: eigener Schuss und Modell aus Code (Maße in Metern, Griff am Ursprung, Lauf nach +X).
##   Zerleger:   Strahl; wer daran stirbt, zerfällt in seine Kästen, die als Splitter weitere Zombies treffen.
##   Nietkanone: Niete schlägt durch zwei Zombies; wer daran stirbt, fliegt an die Wand dahinter und bleibt hängen.
##   Bohrkopf:   langsamer Bohrer, der sich durch eine ganze Reihe Zombies fräst und am Ende in der Wand stecken bleibt.

const CYAN := Color(0.25, 0.95, 1.0)
const ORANGE := Color(1.0, 0.55, 0.12)
const SPLITTER := 8              ## so viele Kästen fliegen aus einem zerlegten Zombie
const SPLITTER_SCHADEN := 55.0
const SPLITTER_KETTE := 1        ## Splitter, die töten, zerlegen noch eine Stufe weiter (dann mit weniger Teilen)
const NIETE_TEMPO := 75.0
const NAGEL_WEITE := 6.0         ## so weit hinter dem Zombie sucht die Niete eine Wand
const BOHRER_TEMPO := 11.0


static func schuss(w: Waffe) -> void:
	match w.werte.sonder:
		"zerleger":
			_zerleger(w)
		"nietkanone":
			_niete(w)
		"bohrkopf":
			_bohrer(w)


static func _richtung(w: Waffe) -> Vector3:
	var b := w.kamera.global_basis
	return Waffe.streuen(-b.z, w.streuung_grad(), b.x, b.y)


## quelle: WeakRef auf die Waffe (sie kann weg sein, wenn ein Geschoss später trifft).
static func _melden(quelle: WeakRef, zone: StringName, tot: bool) -> void:
	var w := quelle.get_ref() as Waffe
	if w:
		w.treffer_melden(Waffe.KILL if tot else (Waffe.KOPF if zone == &"kopf" else Waffe.TREFFER))


# --- Zerleger ------------------------------------------------------------------------------------

static func _zerleger(w: Waffe) -> void:
	var welt := w.get_tree().current_scene
	var start := w.kamera.global_position
	var richtung := _richtung(w)
	var abfrage := PhysicsRayQueryParameters3D.create(start, start + richtung * 200.0, Waffe.MASKE_SCHUSS, [w.spieler.get_rid()])
	abfrage.collide_with_areas = true
	var e := w.get_world_3d().direct_space_state.intersect_ray(abfrage)
	var ende := start + richtung * 80.0
	if not e.is_empty():
		ende = e.position
		var ziel: Object = e.collider
		if ziel is Area3D and ziel.has_meta("zone"):
			var zone: StringName = ziel.get_meta("zone")
			var gegner: Object = ziel.get_meta("besitzer")
			var menge := Schaden.berechne(w.werte, zone, start.distance_to(ende))
			var tot: bool = gegner.treffer(menge, zone, ende, richtung)
			Effekte.blut(welt, ende, richtung, zone == &"kopf")
			Effekte.schadenszahl(welt, ende, menge, zone == &"kopf")
			_melden(weakref(w), zone, tot)
			if tot:
				zerlegen(welt, gegner, richtung, weakref(w), 0)
		else:
			Effekte.einschlag(welt, ende, e.normal)
	strahl(welt, w.muendung_ort(), ende, CYAN)


## Der Zombie fällt in seine Kästen auseinander; sie fliegen weg und treffen, wen sie erwischen.
static func zerlegen(welt: Node, gegner: Object, richtung: Vector3, quelle: WeakRef, stufe: int) -> void:
	if not is_instance_valid(gegner) or not gegner is Node3D:
		return
	var mitte := (gegner as Node3D).global_position + Vector3(0, 1.0, 0)
	var farben := _farben(gegner)
	if gegner is Zombie:
		(gegner as Zombie).visible = false   # der Körper ist jetzt in den Splittern
	Effekte.klang_bei(welt, Klang.datei("impactPlate_heavy_000.ogg"), mitte, -1.0, randf_range(0.9, 1.1))
	Effekte.klang_bei(welt, Klang.datei("forceField_000.ogg"), mitte, -6.0, 1.6)
	var zahl := SPLITTER if stufe == 0 else SPLITTER / 2
	for i in zahl:
		var g := Geschoss.new()
		var flug := (Vector3(randf_range(-1, 1), randf_range(0.2, 1.0), randf_range(-1, 1)).normalized() + richtung * 0.7).normalized()
		g.tempo = flug * randf_range(7.0, 12.0)
		g.schwerkraft = 14.0
		g.radius = 0.2
		g.durchschlag = 1
		g.schaden = SPLITTER_SCHADEN * pow(0.7, stufe)
		g.lebensdauer = 1.4
		g.nachlauf = 2.5
		g.ausrichten = false
		g.drehen = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9))
		var groesse := randf_range(0.12, 0.24)
		g.bild = _kasten(Vector3(groesse, groesse * randf_range(0.7, 1.3), groesse), _stoff(farben[i % farben.size()], i == 0))
		g.ausschliessen(gegner)
		g.position = mitte + flug * 0.25
		welt.add_child(g)
		g.gegner_getroffen.connect(func(geg: Object, zone: StringName, _p: Vector3, tot: bool):
			_melden(quelle, zone, tot)
			if tot and stufe < SPLITTER_KETTE:
				zerlegen(g.get_parent(), geg, flug, quelle, stufe + 1))


## Farben der Kästen: Haut, Kleidung, Schuhe und ein leuchtendes Auge (aus der Sorte des Blockmanns).
static func _farben(gegner: Object) -> Array[Color]:
	var sorte: String = gegner.get("sorte") if gegner.get("sorte") is String else ""
	var werte: Dictionary = ZombieKoerper.SORTEN.get(sorte, ZombieKoerper.SORTEN[ZombieKoerper.VARIANTEN[0]])
	var liste: Array[Color] = [werte.get("augen", CYAN)]
	for k in ["haut", "hose", "haut", "schuhe", "haare"]:
		if werte.has(k):
			liste.append(werte[k])
	return liste


## Kurzer leuchtender Strahl von der Mündung zum Treffpunkt.
static func strahl(welt: Node, von: Vector3, bis: Vector3, farbe: Color) -> void:
	var laenge := von.distance_to(bis)
	if laenge < 0.05 or welt == null:
		return
	var netz := MeshInstance3D.new()
	var zyl := CylinderMesh.new()
	zyl.top_radius = 0.012
	zyl.bottom_radius = 0.012
	zyl.height = laenge
	zyl.radial_segments = 6
	zyl.rings = 1
	var stoff := StandardMaterial3D.new()
	stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	stoff.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	stoff.albedo_color = Color(farbe.r, farbe.g, farbe.b, 0.9)
	zyl.material = stoff
	netz.mesh = zyl
	netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	welt.add_child(netz)
	var mitte := (von + bis) / 2.0
	var achse := (bis - von).normalized()
	var quer := achse.cross(Vector3.UP if absf(achse.y) < 0.98 else Vector3.RIGHT).normalized()
	netz.global_transform = Transform3D(Basis(quer, achse, quer.cross(achse)), mitte)
	var licht := OmniLight3D.new()
	licht.light_color = farbe
	licht.light_energy = 2.5
	licht.omni_range = 4.0
	licht.shadow_enabled = false
	welt.add_child(licht)
	licht.global_position = bis - achse * 0.2
	var t := netz.create_tween()
	t.tween_property(stoff, "albedo_color:a", 0.0, 0.12)
	t.parallel().tween_property(licht, "light_energy", 0.0, 0.12)
	t.tween_callback(func():
		netz.queue_free()
		licht.queue_free())


# --- Nietkanone ----------------------------------------------------------------------------------

static func _niete(w: Waffe) -> void:
	var welt := w.get_tree().current_scene
	var start := w.kamera.global_position
	var richtung := _richtung(w)
	var g := Geschoss.new()
	g.tempo = richtung * NIETE_TEMPO
	g.schwerkraft = 1.5
	g.durchschlag = 2
	g.nachlassen = 0.6
	g.schaden = w.werte.schaden
	g.kopf_faktor = w.werte.kopf_faktor
	g.weite = 90.0
	g.bild = _nietbild()
	g.versatz = w.muendung_ort() - start
	g.position = start
	welt.add_child(g)
	var quelle: WeakRef = weakref(w)
	g.gegner_getroffen.connect(func(geg: Object, zone: StringName, punkt: Vector3, tot: bool):
		_melden(quelle, zone, tot)
		if tot:
			nageln(g.get_parent(), geg, punkt, richtung))
	g.wand_getroffen.connect(func(punkt: Vector3, normale: Vector3):
		var hier := g.get_parent()
		Effekte.einschlag(hier, punkt, normale)
		_stecken(hier, _nietbild(), punkt, richtung, 12.0)
		Effekte.klang_bei(hier, Klang.datei("impactMetal_000.ogg"), punkt, -6.0, randf_range(1.1, 1.3)))


## Der Getroffene fliegt nach hinten an die nächste Wand (wenn eine nah genug ist) und bleibt mit einer Niete hängen.
static func nageln(welt: Node, gegner: Object, punkt: Vector3, richtung: Vector3) -> void:
	if not gegner.has_method("festnageln") or not gegner is Node3D:
		return
	var flach := Vector3(richtung.x, 0.0, richtung.z).normalized()
	if flach == Vector3.ZERO:
		return
	var brust := Vector3(punkt.x, (gegner as Node3D).global_position.y + 1.2, punkt.z)
	var abfrage := PhysicsRayQueryParameters3D.create(brust, brust + flach * NAGEL_WEITE, Geschoss.MASKE_WELT)
	var e := (gegner as Node3D).get_world_3d().direct_space_state.intersect_ray(abfrage)
	if e.is_empty():
		gegner.festnageln(brust + flach * 1.6, flach, false)
		return
	var wand: Vector3 = e.position
	gegner.festnageln(wand, flach, true)
	_stecken(welt, _nietbild(1.8), wand - flach * 0.18, flach, Zombie.LIEGEN_BLEIBEN)
	Effekte.klang_bei(welt, Klang.datei("impactMetal_heavy_000.ogg"), wand, -2.0, randf_range(0.9, 1.05))


static func _nietbild(skala := 1.0) -> Node3D:
	var n := Node3D.new()
	var schaft := _zylinder(0.011 * skala, 0.13 * skala, _stoff(Color(0.62, 0.64, 0.66), false, 0.25, 1.0))
	schaft.rotation.x = PI / 2.0
	n.add_child(schaft)
	var kopf := _zylinder(0.022 * skala, 0.016 * skala, _stoff(Color(0.5, 0.52, 0.53), false, 0.3, 1.0))
	kopf.rotation.x = PI / 2.0
	kopf.position.z = 0.065 * skala
	n.add_child(kopf)
	return n


## Ein Bild bleibt eine Weile im Raum stecken (Niete in der Wand).
static func _stecken(welt: Node, bild: Node3D, ort: Vector3, richtung: Vector3, dauer: float) -> void:
	welt.add_child(bild)
	var oben := Vector3.UP if absf(richtung.y) < 0.98 else Vector3.FORWARD
	bild.global_transform = Transform3D(Basis.looking_at(richtung, oben), ort)
	var uhr := Timer.new()
	uhr.wait_time = dauer
	uhr.one_shot = true
	uhr.autostart = true
	uhr.timeout.connect(bild.queue_free)
	bild.add_child(uhr)


# --- Bohrkopf ------------------------------------------------------------------------------------

static func _bohrer(w: Waffe) -> void:
	var welt := w.get_tree().current_scene
	var start := w.kamera.global_position
	var richtung := _richtung(w)
	var g := Geschoss.new()
	g.tempo = richtung * BOHRER_TEMPO
	g.radius = 0.38
	g.durchschlag = -1
	g.takt = 0.14
	g.im_ziel_tempo = 0.3
	g.schaden = w.werte.schaden
	g.kopf_faktor = w.werte.kopf_faktor
	g.weite = 40.0
	g.lebensdauer = 6.0
	g.nachlauf = 1.4
	g.drehen = Vector3(0, 0, 28.0)
	g.bild = _bohrerbild()
	g.versatz = w.muendung_ort() - start
	var surren := AudioStreamPlayer3D.new()
	surren.stream = Klang.schleife(Klang.ORDNER + "engineCircular_000.ogg")
	surren.pitch_scale = 2.4
	surren.volume_db = -4.0
	surren.unit_size = 4.0
	surren.max_distance = 30.0
	surren.autoplay = true
	g.add_child(surren)
	g.position = start
	welt.add_child(g)
	var quelle: WeakRef = weakref(w)
	g.gegner_getroffen.connect(func(_geg: Object, zone: StringName, _p: Vector3, tot: bool):
		_melden(quelle, zone, tot))
	g.wand_getroffen.connect(func(punkt: Vector3, normale: Vector3):
		var hier := g.get_parent()
		Effekte.einschlag(hier, punkt, normale)
		Effekte.einschlag(hier, punkt, normale)
		Effekte.klang_bei(hier, Klang.datei("impactMetal_heavy_001.ogg"), punkt, -3.0, 0.8)
		surren.create_tween().tween_property(surren, "pitch_scale", 0.6, g.nachlauf))


static func _bohrerbild() -> Node3D:
	var n := Node3D.new()
	var spitze := _kegel(0.07, 0.24, _stoff(Color(0.7, 0.7, 0.72), false, 0.2, 1.0))
	spitze.rotation.x = -PI / 2.0   # Spitze zeigt nach -Z (Flugrichtung)
	n.add_child(spitze)
	for i in 3:
		var rippe := _kasten(Vector3(0.012, 0.15, 0.02), _stoff(ORANGE, true))
		rippe.rotation = Vector3(-PI / 2.0 + 0.25, 0.0, TAU / 3.0 * i)
		rippe.position = Vector3(cos(TAU / 3.0 * i), sin(TAU / 3.0 * i), 0.0) * 0.035
		n.add_child(rippe)
	var hals := _zylinder(0.05, 0.08, _stoff(Color(0.2, 0.2, 0.21), false, 0.4, 0.8))
	hals.rotation.x = PI / 2.0
	hals.position.z = 0.15
	n.add_child(hals)
	var glut := OmniLight3D.new()
	glut.light_color = ORANGE
	glut.light_energy = 1.4
	glut.omni_range = 2.5
	glut.shadow_enabled = false
	n.add_child(glut)
	return n


# --- Modelle in der Hand und an der Wand ----------------------------------------------------------

## Modell einer Sonderwaffe (Meter; Griff am Ursprung, Lauf nach +X, oben = Visierlinie).
static func modell(art: String) -> Node3D:
	var m := Node3D.new()
	m.name = art
	match art:
		"zerleger":
			_teil(m, Vector3(0.34, 0.085, 0.06), Vector3(0.12, 0.035, 0), _stoff(Color(0.12, 0.13, 0.15), false, 0.35, 0.7))
			_teil(m, Vector3(0.045, 0.11, 0.036), Vector3(-0.005, -0.045, 0), _stoff(Color(0.07, 0.07, 0.075)), Vector3(0, 0, 0.25))
			_teil(m, Vector3(0.17, 0.055, 0.04), Vector3(-0.14, 0.02, 0), _stoff(Color(0.12, 0.13, 0.15), false, 0.35, 0.7))
			_teil(m, Vector3(0.05, 0.09, 0.044), Vector3(-0.235, 0.0, 0), _stoff(Color(0.07, 0.07, 0.075)))
			var lauf := _zylinder(0.017, 0.2, _stoff(Color(0.35, 0.37, 0.4), false, 0.2, 1.0))
			lauf.rotation.z = PI / 2.0
			lauf.position = Vector3(0.38, 0.045, 0)
			m.add_child(lauf)
			for i in 3:
				var spule := _zylinder(0.03, 0.014, _stoff(CYAN, true))
				spule.rotation.z = PI / 2.0
				spule.position = Vector3(0.32 + i * 0.045, 0.045, 0)
				m.add_child(spule)
			var ring := _zylinder(0.024, 0.02, _stoff(CYAN, true))
			ring.rotation.z = PI / 2.0
			ring.position = Vector3(0.49, 0.045, 0)
			m.add_child(ring)
			_teil(m, Vector3(0.09, 0.03, 0.065), Vector3(0.06, 0.0, 0), _stoff(CYAN, true))
			_teil(m, Vector3(0.22, 0.012, 0.02), Vector3(0.1, 0.084, 0), _stoff(Color(0.2, 0.2, 0.22), false, 0.4, 0.8))
		"nietkanone":
			var gelb := _stoff(Color(0.85, 0.62, 0.08), false, 0.5, 0.2)
			_teil(m, Vector3(0.3, 0.11, 0.08), Vector3(0.1, 0.04, 0), gelb)
			_teil(m, Vector3(0.05, 0.12, 0.04), Vector3(-0.01, -0.05, 0), _stoff(Color(0.08, 0.08, 0.08)), Vector3(0, 0, 0.2))
			_teil(m, Vector3(0.12, 0.07, 0.05), Vector3(-0.1, 0.03, 0), gelb)
			var tank := _zylinder(0.035, 0.22, _stoff(Color(0.55, 0.08, 0.05), false, 0.4, 0.5))
			tank.rotation.z = PI / 2.0
			tank.position = Vector3(0.1, -0.04, 0)
			m.add_child(tank)
			var lauf := _zylinder(0.028, 0.18, _stoff(Color(0.3, 0.31, 0.32), false, 0.3, 1.0))
			lauf.rotation.z = PI / 2.0
			lauf.position = Vector3(0.33, 0.05, 0)
			m.add_child(lauf)
			var muendung := _zylinder(0.04, 0.04, _stoff(Color(0.22, 0.23, 0.24), false, 0.3, 1.0))
			muendung.rotation.z = PI / 2.0
			muendung.position = Vector3(0.43, 0.05, 0)
			m.add_child(muendung)
			var trommel := _zylinder(0.045, 0.05, _stoff(Color(0.3, 0.31, 0.32), false, 0.3, 1.0))
			trommel.rotation.x = PI / 2.0
			trommel.position = Vector3(0.12, 0.04, 0.06)
			m.add_child(trommel)
			_teil(m, Vector3(0.2, 0.012, 0.02), Vector3(0.1, 0.1, 0), _stoff(Color(0.1, 0.1, 0.1)))
			_teil(m, Vector3(0.03, 0.115, 0.085), Vector3(0.22, 0.04, 0), Stoffe.warnstreifen())
		"bohrkopf":
			var rohr := _zylinder(0.05, 0.4, _stoff(Color(0.22, 0.23, 0.24), false, 0.35, 0.9))
			rohr.rotation.z = PI / 2.0
			rohr.position = Vector3(0.12, 0.05, 0)
			m.add_child(rohr)
			var spitze := _kegel(0.045, 0.12, _stoff(Color(0.7, 0.7, 0.72), false, 0.2, 1.0))
			spitze.rotation.z = -PI / 2.0
			spitze.position = Vector3(0.38, 0.05, 0)
			m.add_child(spitze)
			_teil(m, Vector3(0.05, 0.12, 0.04), Vector3(-0.01, -0.05, 0), _stoff(Color(0.08, 0.08, 0.08)), Vector3(0, 0, 0.2))
			_teil(m, Vector3(0.12, 0.07, 0.07), Vector3(0.05, -0.02, 0.05), _stoff(ORANGE * 0.8, false, 0.55, 0.1))
			_teil(m, Vector3(0.04, 0.015, 0.11), Vector3(0.05, 0.02, 0.05), _stoff(ORANGE, true))
			var ring := _zylinder(0.056, 0.03, Stoffe.warnstreifen())
			ring.rotation.z = PI / 2.0
			ring.position = Vector3(0.3, 0.05, 0)
			m.add_child(ring)
			_teil(m, Vector3(0.14, 0.03, 0.03), Vector3(0.1, 0.115, 0), _stoff(Color(0.1, 0.1, 0.1)))
			_teil(m, Vector3(0.12, 0.06, 0.05), Vector3(-0.12, 0.04, 0), _stoff(Color(0.22, 0.23, 0.24), false, 0.35, 0.9))
	return m


static func _teil(m: Node3D, groesse: Vector3, ort: Vector3, stoff: Material, drehung := Vector3.ZERO) -> MeshInstance3D:
	var k := _kasten(groesse, stoff)
	k.position = ort
	k.rotation = drehung
	m.add_child(k)
	return k


static func _kasten(groesse: Vector3, stoff: Material) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	netz.mesh = box
	netz.material_override = stoff
	return netz


static func _zylinder(r: float, hoehe: float, stoff: Material) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = r
	z.bottom_radius = r
	z.height = hoehe
	z.radial_segments = 14
	z.rings = 1
	netz.mesh = z
	netz.material_override = stoff
	return netz


## Kegel entlang +Y, Spitze oben.
static func _kegel(r: float, hoehe: float, stoff: Material) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = 0.0
	z.bottom_radius = r
	z.height = hoehe
	z.radial_segments = 12
	z.rings = 1
	netz.mesh = z
	netz.material_override = stoff
	return netz


## Stoff für Teile aus Code; leuchtend für Spulen, Zellen und Splitter-Augen. material_override, damit
## Waffe.materialien() ihn nicht ersetzt.
static func _stoff(farbe: Color, leuchtet := false, rauheit := 0.6, metall := 0.0) -> StandardMaterial3D:
	var s := StandardMaterial3D.new()
	s.albedo_color = farbe
	s.roughness = rauheit
	s.metallic = metall
	if leuchtet:
		s.emission_enabled = true
		s.emission = farbe
		s.emission_energy_multiplier = 3.0
	return s
