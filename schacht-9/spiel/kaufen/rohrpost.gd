class_name Rohrpost
extends Kaufpunkt
## Eine Station der Rohrpost (Zufallskiste, siehe Rohrpostnetz): Stahlschrank mit Glasvitrine an der Wand, darüber das
## Glasrohr zur Decke. Liegt die Kapsel hier, leuchtet die Lampe grün. E zieht: Die Kapsel schießt hoch, Waffen rattern
## durch die Vitrine, eine bleibt liegen und kann mit E genommen werden. Ist die Leitung gestört, faucht die Kapsel weg.
## Lokales +Z zeigt in den Raum, die Wand liegt bei z = 0.

enum Zustand { LEER, BEREIT, LAEUFT, ANGEBOT, STOERUNG }

const BREITE := 1.0
const TIEFE := 0.55
const SCHRANK := 1.0            ## Höhe des Schranks
const VITRINE := 0.55           ## Höhe der Glasvitrine darüber
const ROHR := 0.2               ## Radius des Glasrohrs
const GRUEN := Color(0.3, 1.0, 0.45)
const GELB := Color(1.0, 0.75, 0.25)
const ROT := Color(1.0, 0.18, 0.08)

var netz: Rohrpostnetz
var bereich := -1
var zustand := Zustand.LEER
var angebot: WaffenDaten        ## die gezogene Waffe, solange sie bereitliegt
var _auslage: Node3D
## Waffenmodelle in der Vitrine, einmal gebaut und danach nur ein- und ausgeblendet: Beim Rattern wechselt das Bild
## alle paar Bilder, ständiges Bauen und Freigeben wäre teuer (und gibt im Testlauf ohne Grafik Fehlermeldungen).
var _modelle := {}
var _kapsel: Node3D
var _lampe: StandardMaterial3D
var _licht: OmniLight3D
var _schild: Label3D
var _rohr_oben := 3.0
var _ebene := 1
var _laufzeit := 0.0
var _wechsel := 0.0
var _angebot_rest := 0.0
var _ergebnis := ""
var _stoert := false


func _init() -> void:
	reichweite = 2.4
	pruefung = _pruefen
	benutzt.connect(_benutzt)


func vorbereiten(_sp: Spieler) -> void:
	match zustand:
		Zustand.BEREIT:
			text = "Rohrpost ziehen"
			kosten = Rohrpostnetz.PREIS if konto else 0
		Zustand.ANGEBOT:
			text = "%s nehmen" % angebot.name
			kosten = 0


## Benutzen geht nur, wenn die Kapsel bereitliegt oder eine Waffe wartet.
func _setze(z: Zustand) -> void:
	zustand = z
	aktiv = z == Zustand.BEREIT or z == Zustand.ANGEBOT


func _pruefen(sp: Spieler) -> String:
	if sp == null or sp.arsenal == null:
		return "-"
	return ""


func _benutzt(sp: Spieler) -> void:
	match zustand:
		Zustand.BEREIT:
			_ziehen(sp)
		Zustand.ANGEBOT:
			sp.arsenal.geben(angebot)
			Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)
			_zurueck_in_ruhe()


## Stellt die Station auf. boden = Punkt auf der Wandlinie, normale zeigt in den Raum, hoehe = Raumhöhe.
## ebene = Render-Ebene des Bereichs, maske = welche Ebenen die Lampe beleuchtet.
func aufstellen(bau: Bau, boden: Vector3, normale: Vector3, punkte: Konto, hoehe: float, ebene := 1, maske := 0xFFFFF) -> void:
	konto = punkte
	_ebene = ebene
	bereich = BunkerPlan.bereich_von(boden + normale * 0.5)
	var dreh := rad_to_deg(atan2(normale.x, normale.z))
	var b := Basis(Vector3.UP, deg_to_rad(dreh))
	var stahl := Stoffe.metall(Color(0.24, 0.27, 0.27), 0.5, 0.8)
	var dunkel := Stoffe.metall(Color(0.12, 0.13, 0.13), 0.55, 0.7)
	var messing := Stoffe.metall(Color(0.62, 0.46, 0.2), 0.35, 1.0)
	# Schrank (fest, damit Zombies herum laufen) und Vitrine aus Glas mit Stahlrahmen
	bau.block(boden + b * Vector3(0, SCHRANK / 2.0, TIEFE / 2.0), Vector3(BREITE, SCHRANK, TIEFE), stahl, false, dreh)
	bau.kollision(Transform3D(b, boden + b * Vector3(0, (SCHRANK + VITRINE) / 2.0, TIEFE / 2.0)), Vector3(BREITE, SCHRANK + VITRINE, TIEFE))
	bau.block(boden + b * Vector3(0, SCHRANK + 0.01, TIEFE / 2.0), Vector3(BREITE + 0.04, 0.03, TIEFE + 0.04), dunkel, false, dreh)
	bau.block(boden + b * Vector3(0, SCHRANK + VITRINE, TIEFE / 2.0), Vector3(BREITE + 0.04, 0.04, TIEFE + 0.04), dunkel, false, dreh)
	for x in [-1.0, 1.0]:
		bau.block(boden + b * Vector3(x * BREITE / 2.0, SCHRANK + VITRINE / 2.0, TIEFE - 0.01), Vector3(0.04, VITRINE, 0.04), dunkel, false, dreh, false)
	var glas := bau.block(boden + b * Vector3(0, SCHRANK + VITRINE / 2.0, TIEFE - 0.01), Vector3(BREITE - 0.04, VITRINE - 0.02, 0.012),
		Stoffe.glas(Color(0.7, 0.85, 0.85, 0.12)), false, dreh, false)
	glas.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Glasrohr von der Vitrine bis knapp unter die Decke, oben mit einem Bogen in die Wand
	_rohr_oben = minf(hoehe - 0.4, 4.4)
	var rohr_mitte := Vector3(0, (SCHRANK + VITRINE + _rohr_oben) / 2.0, 0.26)
	var rohr := bau.zylinder(boden + b * rohr_mitte, ROHR, _rohr_oben - SCHRANK - VITRINE, Stoffe.glas(Color(0.7, 0.85, 0.85, 0.16)), Vector3.UP, false, 16)
	rohr.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var y := SCHRANK + VITRINE + 0.1
	while y < _rohr_oben:
		bau.zylinder(boden + b * Vector3(0, y, 0.26), ROHR + 0.025, 0.05, messing, Vector3.UP, false, 16)
		y += 0.7
	bau.zylinder(boden + b * Vector3(0, _rohr_oben, 0.13), ROHR + 0.02, 0.3, messing, b * Vector3.BACK, false, 16)
	bau.zylinder(boden + b * Vector3(0, _rohr_oben + 0.02, 0.26), ROHR + 0.03, 0.12, messing, Vector3.UP, false, 16)
	# Bewegliches: Kapsel, Auslage, Lampe, Schild (hängen an dieser Station)
	position = boden + b * Vector3(0, SCHRANK + VITRINE / 2.0, TIEFE / 2.0)
	rotation.y = deg_to_rad(dreh)
	_auslage = Node3D.new()
	add_child(_auslage)
	_kapsel = _kapsel_bauen(messing)
	add_child(_kapsel)
	var lampe := MeshInstance3D.new()
	var kugel := SphereMesh.new()
	kugel.radius = 0.05
	kugel.height = 0.1
	_lampe = StandardMaterial3D.new()
	_lampe.emission_enabled = true
	_lampe.emission_energy_multiplier = 4.0
	kugel.material = _lampe
	lampe.mesh = kugel
	lampe.position = Vector3(BREITE / 2.0 - 0.1, VITRINE / 2.0 + 0.06, 0.1)
	lampe.layers = ebene
	add_child(lampe)
	_licht = OmniLight3D.new()
	_licht.position = Vector3(0, VITRINE / 2.0 + 0.2, 0.5)
	_licht.light_energy = 0.8
	_licht.omni_range = 2.6
	_licht.light_cull_mask = maske
	_licht.shadow_enabled = false
	Bau.ausblenden(_licht, 20.0)
	add_child(_licht)
	_schild = Label3D.new()
	_schild.font_size = 64
	_schild.pixel_size = 0.0011
	_schild.outline_size = 0
	_schild.position = Vector3(0, -VITRINE / 2.0 - 0.2, TIEFE / 2.0 + 0.005)
	_schild.layers = ebene
	_schild.shaded = true
	_schild.double_sided = false
	add_child(_schild)
	kapsel_setzen(false, false)


func _kapsel_bauen(messing: Material) -> Node3D:
	var k := Node3D.new()
	var huelle := MeshInstance3D.new()
	var zyl := CylinderMesh.new()
	zyl.top_radius = 0.15
	zyl.bottom_radius = 0.15
	zyl.height = 0.42
	zyl.radial_segments = 16
	zyl.material = messing
	huelle.mesh = zyl
	huelle.layers = _ebene
	k.add_child(huelle)
	var band := MeshInstance3D.new()
	var ring := CylinderMesh.new()
	ring.top_radius = 0.155
	ring.bottom_radius = 0.155
	ring.height = 0.06
	ring.radial_segments = 16
	ring.material = Stoffe.leucht(GRUEN, 3.0)
	band.mesh = ring
	band.layers = _ebene
	k.add_child(band)
	return k


## Kapsel ist da (oder nicht). kommt: mit Fauchen von oben durchs Rohr.
func kapsel_setzen(da: bool, kommt: bool) -> void:
	_setze(Zustand.BEREIT if da else Zustand.LEER)
	_kapsel.visible = da
	_kapsel.position = Vector3(0, -0.05, -0.02)
	_auslage_leeren()
	_farbe(GRUEN if da else Color(0.15, 0.15, 0.15), da)
	_schild.text = "ROHRPOST  ·  %d" % (Rohrpostnetz.PREIS if konto else 0) if da else "ROHRPOST"
	_schild.modulate = Color(0.95, 0.88, 0.7, 0.9) if da else Color(0.5, 0.48, 0.44, 0.6)
	if da and kommt:
		_kapsel.position = Vector3(0, _rohr_hoehe(), -0.02)
		create_tween().tween_property(_kapsel, "position:y", -0.05, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		_klang("woosh2.ogg", -2.0, 0.8)
		var t := create_tween()
		t.tween_interval(0.36)
		t.tween_callback(_klang.bind("impactMetal_heavy_000.ogg", -6.0, 1.3))


func _ziehen(sp: Spieler) -> void:
	_setze(Zustand.LAEUFT)
	_farbe(GELB, true)
	_laufzeit = 0.0
	_wechsel = 0.0
	# die Kapsel schießt hoch, dann rattern die Waffen durch die Vitrine
	create_tween().tween_property(_kapsel, "position:y", _rohr_hoehe(), 0.3).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_klang("woosh1.ogg", -1.0, 1.1)
	var getragen := sp.arsenal.namen() if sp.arsenal else []
	_stoert = netz.zug_zaehlen() if netz else false
	_ergebnis = netz.waffe_ziehen(getragen) if netz else Rohrpostnetz.ziehen(RandomNumberGenerator.new(), getragen)


func _process(delta: float) -> void:
	match zustand:
		Zustand.LAEUFT:
			_laufen(delta)
		Zustand.ANGEBOT:
			if _auslage_zeigt():
				_auslage.rotate_y(delta * 0.8)
			_angebot_rest -= delta
			if _angebot_rest <= 0.0:
				_klang("woosh3.ogg", -4.0, 1.2)
				_zurueck_in_ruhe()


## Während des Ziehens: erst schnell, dann immer langsamer wechselnde Waffen; am Ende das Ergebnis oder die Störung.
func _laufen(delta: float) -> void:
	_laufzeit += delta
	_wechsel -= delta
	if _laufzeit >= Rohrpostnetz.LAUF:
		if _stoert:
			_stoerung()
		else:
			angebot = Arsenal.daten(_ergebnis)
			_zeigen(angebot)
			_setze(Zustand.ANGEBOT)
			_angebot_rest = Rohrpostnetz.ANGEBOT
			_farbe(GRUEN, true)
			_klang("impactMetal_000.ogg", -2.0, 0.9)
		return
	if _wechsel <= 0.0:
		_wechsel = lerpf(0.07, 0.4, pow(_laufzeit / Rohrpostnetz.LAUF, 2.0))
		_zeigen(Arsenal.daten(Arsenal.ALLE[randi() % Arsenal.ALLE.size()]))
		Effekte.klang_bei(get_parent(), Klang.patrone(), global_position, -10.0, randf_range(0.9, 1.3))


## Leitung gestört: Lampe blinkt rot, Dampf zischt, die Punkte kommen zurück, die Kapsel zieht um.
func _stoerung() -> void:
	_setze(Zustand.STOERUNG)
	_auslage_leeren()
	_farbe(ROT, true)
	_schild.text = "LEITUNG GESTÖRT"
	_schild.modulate = Color(1.0, 0.35, 0.25, 0.95)
	if konto:
		konto.erstatten(Rohrpostnetz.PREIS)
	_klang("slime_001.ogg", -2.0, 0.6)
	_dampf()
	var t := create_tween()
	for i in 4:
		t.tween_callback(_farbe.bind(ROT, false))
		t.tween_interval(0.18)
		t.tween_callback(_farbe.bind(ROT, true))
		t.tween_interval(0.18)
	t.tween_callback(func():
		kapsel_setzen(false, false)
		if netz:
			netz.umziehen())


func _zurueck_in_ruhe() -> void:
	angebot = null
	kapsel_setzen(true, true)


## Zeigt eine Waffe liegend in der Vitrine.
func _zeigen(d: WaffenDaten) -> void:
	_auslage_leeren()
	var kennung := Arsenal.kennung(d)
	var m: Node3D = _modelle.get(kennung)
	if m == null:
		m = Waffe.modell_von(d)
		Waffe.materialien(m)
		var box := Bau.umriss(m)
		var s := minf((BREITE - 0.2) / maxf(box.size.x, 0.01), (VITRINE - 0.15) / maxf(box.size.y, 0.01))
		m.scale = Vector3.ONE * s
		m.position = -box.get_center() * s
		for netz_teil in m.find_children("*", "MeshInstance3D", true, false):
			(netz_teil as MeshInstance3D).layers = _ebene
		_auslage.add_child(m)
		_modelle[kennung] = m
	_auslage.rotation = Vector3.ZERO
	m.visible = true


func _auslage_leeren() -> void:
	for k in _auslage.get_children():
		(k as Node3D).visible = false


func _auslage_zeigt() -> bool:
	for k in _auslage.get_children():
		if (k as Node3D).visible:
			return true
	return false


func _farbe(f: Color, an: bool) -> void:
	_lampe.albedo_color = f * (1.0 if an else 0.3)
	_lampe.emission = f if an else Color.BLACK
	_licht.light_color = f
	_licht.visible = an


func _dampf() -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.6
	p.amount = 40
	p.lifetime = 1.6
	var quad := QuadMesh.new()
	quad.size = Vector2(0.25, 0.25)
	var stoff := StandardMaterial3D.new()
	stoff.albedo_color = Color(0.85, 0.88, 0.9, 0.25)
	stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	stoff.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	quad.material = stoff
	p.mesh = quad
	p.direction = Vector3(0, 1, 0.4)
	p.spread = 30.0
	p.initial_velocity_min = 1.0
	p.initial_velocity_max = 2.5
	p.gravity = Vector3(0, 0.6, 0)
	p.scale_amount_min = 0.6
	p.scale_amount_max = 2.0
	p.position = Vector3(0, VITRINE / 2.0 + 0.1, -0.02)
	add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)


func _rohr_hoehe() -> float:
	return _rohr_oben - (SCHRANK + VITRINE / 2.0)


func _klang(datei: String, lautstaerke: float, tonhoehe: float) -> void:
	Effekte.klang_bei(get_parent(), Klang.datei(datei), global_position + Vector3(0, 0.5, 0), lautstaerke, tonhoehe)

