class_name Einrichtung
extends RefCounted
## Einrichtung und Licht der sechs Bereiche und ihrer Gänge: Regale, Tanks, Generatoren, Reaktor,
## Tische, Betten, Rohre, Schilder und Lampen. Koordinaten passen zu BunkerPlan.RAEUME.

const FABRIK := "res://assets/fabrik/"
const STATION := "res://assets/station/"
const PROPS := "res://assets/props/"
const KLANG := "res://assets/klang/"

var bunker: Bunker
var bau: Bau
var licht: Beleuchtung
var _zufall := RandomNumberGenerator.new()
var _rohr_stoff: Material
var _stahl: Material


func _init(b: Bunker) -> void:
	bunker = b
	bau = b.bau
	licht = b.licht
	_zufall.seed = 9
	_rohr_stoff = Stoffe.metall(Color(0.3, 0.27, 0.22), 0.45)
	_stahl = Stoffe.metall(Color(0.32, 0.33, 0.33), 0.45, 0.85)


func alles() -> void:
	_bereich(BunkerPlan.EINGANG)
	_eingang()
	_bereich(BunkerPlan.LAGER)
	_gang_lager()
	_lager()
	_bereich(BunkerPlan.LABOR)
	_gang_labor()
	_labor()
	_bereich(BunkerPlan.REAKTOR)
	_gaenge_reaktor()
	_reaktor()
	_bereich(BunkerPlan.GENERATOR)
	_gang_generator()
	_generator()
	_bereich(BunkerPlan.KANTINE)
	_gang_kantine()
	_kantine()
	_geraeusche()


func _bereich(b: int) -> void:
	bau.ebene = Bunker.ebene_von(b)


# --- Eingangsschleuse: x -7..7, z 0..12, Höhe 4.5 ----------------------------------------------

func _eingang() -> void:
	# verriegelte Schleuse nach oben (Südwand), darüber eine Rundumleuchte
	var tor := Stoffe.metall(Color(0.3, 0.31, 0.3), 0.5, 0.85)
	bau.block(Vector3(0, 1.9, 11.86), Vector3(5.0, 3.8, 0.28), tor)
	for x in [-2.65, 2.65]:
		bau.block(Vector3(x, 2.0, 11.8), Vector3(0.35, 4.0, 0.4), Stoffe.warnstreifen(), false)
	bau.block(Vector3(0, 4.05, 11.8), Vector3(5.65, 0.35, 0.4), Stoffe.warnstreifen(), false)
	for y in [0.9, 1.9, 2.9]:
		bau.block(Vector3(0, y, 11.68), Vector3(4.8, 0.14, 0.1), Stoffe.metall(Color(0.18, 0.18, 0.18), 0.6), false)
	bau.zylinder(Vector3(0, 1.9, 11.66), 0.55, 0.12, Stoffe.metall(Color(0.22, 0.2, 0.17), 0.55), Vector3.BACK)
	_schild("SCHLEUSE VERRIEGELT", Vector3(0, 3.4, 11.55), Vector3(0, 0, -1), 0.0042, Color(0.95, 0.3, 0.2))
	licht.rundumlicht(Vector3(0, 4.25, 11.55), 8.0)
	_schild("SCHACHT 9", Vector3(0, 2.75, 0.03), Vector3(0, 0, 1), 0.012, Color(0.85, 0.82, 0.72, 0.8))
	_schild("FORSCHUNGSBUNKER · EBENE -3", Vector3(0, 2.25, 0.03), Vector3(0, 0, 1), 0.005, Color(0.8, 0.78, 0.7, 0.7))
	_schild("← LAGER", Vector3(-6.97, 2.6, 2.4), Vector3(1, 0, 0), 0.006)
	_schild("KANTINE →", Vector3(6.97, 2.6, 2.4), Vector3(-1, 0, 0), 0.006)
	# Licht: zwei Akku-Scheinwerfer, Neonröhren am Netz, Notlicht
	licht.scheinwerfer(Vector3(-5.6, 0, 10.6), Vector3(0, 0.6, 3.0))
	licht.scheinwerfer(Vector3(5.8, 0, 1.3), Vector3(-1.5, 0.6, 7.5), 7.0)
	for x in [-3.5, 3.5]:
		for z in [2.5, 6.0, 9.5]:
			licht.neonroehre(Vector3(x, 4.25, z), false, x < 0 and z == 6.0, x > 0 and z == 9.5)
	licht.notlampe(Vector3(-6.93, 2.7, 9.5), Vector3(1, 0, 0))
	licht.notlampe(Vector3(6.93, 2.7, 1.2), Vector3(-1, 0, 0), true)
	licht.notlampe(Vector3(0, 3.6, 0.07), Vector3(0, 0, 1))
	# Ausstattung
	bau.modell(PROPS + "plasticbarrier.gltf", Vector3(-3.4, 0, 10.7), 12.0, 1.3)
	bau.modell(PROPS + "plasticbarrier.gltf", Vector3(3.3, 0, 10.9), -8.0, 1.3)
	_tisch(Vector3(-5.6, 0, 1.6), 90.0, [STATION + "computer-screen.glb", STATION + "computer-system.glb"])
	bau.modell(STATION + "container-tall.glb", Vector3(6.45, 0, 0.75), -90.0, 1.9)
	bau.modell(STATION + "container-tall.glb", Vector3(6.45, 0, 2.0), -90.0, 1.9)
	_palette(Vector3(5.6, 0, 7.6), 15.0)
	bau.modell(PROPS + "barrel.gltf", Vector3(6.3, 0, 11.35), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", Vector3(5.5, 0, 11.45), 40.0, 1.15)
	bau.modell(PROPS + "trashbag_1.gltf", Vector3(-6.3, 0, 0.6), 30.0, 1.2)
	bau.modell(PROPS + "blood_2.gltf", Vector3(1.6, 0.0, 3.4), 30.0, 1.0, false)
	_rohr(Vector3(-7, 4.0, 0.45), Vector3(7, 4.0, 0.45), 0.12)
	_rohr(Vector3(-7, 4.15, 0.8), Vector3(7, 4.15, 0.8), 0.07)
	_rohr(Vector3(6.55, 3.9, 0), Vector3(6.55, 3.9, 12), 0.1)
	# Munitionsschrank an der Ostwand, erste Wandwaffe gegenüber
	_munitionsschrank(Vector3(7, 0, 9.6), Vector3(-1, 0, 0))
	bunker.wandkauf("wachpistole", Vector3(-7, 0, 8.1), Vector3(1, 0, 0))


# --- Lager: x -34..-14, z -6..12, Höhe 6 -------------------------------------------------------

func _gang_lager() -> void:
	licht.neonroehre(Vector3(-10.5, 3.0, 5.0), true)
	licht.notlampe(Vector3(-11.8, 2.4, 3.55), Vector3(0, 0, 1), true)
	_rohr(Vector3(-14, 2.85, 6.15), Vector3(-7, 2.85, 6.15), 0.1)
	_rohr(Vector3(-14, 2.95, 5.85), Vector3(-7, 2.95, 5.85), 0.06)
	bau.modell(PROPS + "trashbag_2.gltf", Vector3(-12.6, 0, 6.05), 80.0, 1.1)


func _lager() -> void:
	for x in [-29.5, -25.0, -20.5]:
		for z in [-1.75, 0.75, 3.25, 5.75]:
			_regal(Vector3(x, 0, z))
	bau.modell(PROPS + "container_red.gltf", Vector3(-32.3, 0, -2.6), 90.0, 1.0)
	bau.modell(PROPS + "container_green.gltf", Vector3(-19.6, 0, 10.6), 0.0, 1.0)
	_palette(Vector3(-16.2, 0, -4.4), 70.0)
	_palette(Vector3(-27.3, 0, 9.6), 5.0)
	bau.modell(PROPS + "wheels_stack.gltf", Vector3(-33.1, 0, 10.8), 0.0, 1.6)
	bau.modell(PROPS + "barrel.gltf", Vector3(-15.0, 0, 11.1), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", Vector3(-15.1, 0, 10.2), 60.0, 1.15)
	bau.modell(PROPS + "pallet_broken.gltf", Vector3(-23.0, 0, -4.6), 25.0, 1.3, false)
	bau.modell(PROPS + "blood_3.gltf", Vector3(-22.8, 0.0, 2.0), 80.0, 1.0, false)
	_schild("LAGER B-2", Vector3(-24.0, 4.6, -5.97), Vector3(0, 0, 1), 0.012, Color(0.85, 0.82, 0.72, 0.75))
	_schild("LABOR ↑", Vector3(-27.2, 3.4, -5.97), Vector3(0, 0, 1), 0.006)
	for x in [-27.25, -22.75]:
		for z in [-2.5, 4.5]:
			licht.haengelampe(Vector3(x, 4.9, z), x < -25 and z < 0, x > -25 and z > 0)
	licht.haengelampe(Vector3(-17.0, 4.9, 1.0), true)
	licht.haengelampe(Vector3(-17.0, 4.9, 7.5))
	licht.notlampe(Vector3(-33.93, 3.0, 8.0), Vector3(1, 0, 0))
	licht.notlampe(Vector3(-14.07, 3.0, -2.5), Vector3(-1, 0, 0))
	licht.notlampe(Vector3(-30.0, 3.0, -5.93), Vector3(0, 0, 1), true)
	licht.notlampe(Vector3(-24.0, 3.0, 11.93), Vector3(0, 0, -1))
	licht.scheinwerfer(Vector3(-15.6, 0, 1.2), Vector3(-24.0, 1.0, 4.0), 7.0, false)
	_rohr(Vector3(-34, 5.5, -5.5), Vector3(-14, 5.5, -5.5), 0.18)
	# Wandwaffen: Pumpgun an der Südwand, Doppelflinte an der Ostwand neben dem Gang
	bunker.wandkauf("pumpgun", Vector3(-25.0, 0, 12), Vector3(0, 0, -1))
	bunker.wandkauf("doppelflinte", Vector3(-14, 0, 8.4), Vector3(-1, 0, 0))
	_rohr(Vector3(-33.5, 5.4, -6), Vector3(-33.5, 5.4, 12), 0.14)


# --- Labor: x -34..-16, z -32..-14, Höhe 4.5 ---------------------------------------------------

func _gang_labor() -> void:
	licht.neonroehre(Vector3(-24.5, 3.0, -8.0))
	licht.neonroehre(Vector3(-24.5, 3.0, -12.0), false, false, true)
	licht.notlampe(Vector3(-25.95, 2.4, -10.0), Vector3(1, 0, 0))
	_rohr(Vector3(-25.6, 2.85, -14), Vector3(-25.6, 2.85, -6), 0.1)
	_rohr(Vector3(-23.4, 2.9, -14), Vector3(-23.4, 2.9, -6), 0.06)


func _labor() -> void:
	var farben := [Color(0.25, 1.0, 0.45), Color(0.2, 0.85, 1.0), Color(0.6, 1.0, 0.2), Color(0.2, 0.85, 1.0)]
	var tanks := [Vector3(-31.0, 0, -29.8), Vector3(-31.0, 0, -26.8), Vector3(-31.0, 0, -16.5), Vector3(-28.0, 0, -16.5)]
	for i in tanks.size():
		_tank(tanks[i], farben[i])
	# Glaswand vor den beiden hinteren Tanks
	for z in [-31.2, -29.6, -28.0, -26.4]:
		bau.block(Vector3(-28.9, 1.4, z + 0.8), Vector3(0.04, 2.8, 1.5), Stoffe.glas(), true, 0.0, false)
		bau.block(Vector3(-28.9, 1.45, z), Vector3(0.1, 2.9, 0.1), _stahl, true)
	bau.block(Vector3(-28.9, 2.9, -28.4), Vector3(0.12, 0.1, 6.0), _stahl, false)
	# Labortische mit Rechnern
	_labortisch(Vector3(-23.0, 0, -18.4), 0.0)
	_labortisch(Vector3(-23.0, 0, -27.0), 0.0)
	bau.modell(FABRIK + "scanner-high.glb", Vector3(-17.4, 0, -29.0), -90.0, 1.7)
	bau.modell(FABRIK + "robot-arm-a.glb", Vector3(-27.6, 0, -22.8), 30.0, 0.9)
	for x in [-31.0, -19.0]:
		bau.modell(FABRIK + "screen-panel-wide.glb", Vector3(x, 1.3, -31.75), 0.0, 1.0, false)
	_schild("LABOR 3 · BIOCHEMIE", Vector3(-25.0, 3.6, -31.97), Vector3(0, 0, 1), 0.008, Color(0.85, 0.88, 0.9, 0.8))
	_schild("ZUTRITT NUR MIT SCHUTZANZUG", Vector3(-25.0, 3.15, -31.97), Vector3(0, 0, 1), 0.004, Color(0.95, 0.4, 0.2, 0.85))
	bau.modell(PROPS + "blood_1.gltf", Vector3(-21.5, 0.0, -23.0), 10.0, 0.7, false)
	for x in [-30.5, -25.0, -19.5]:
		for z in [-17.5, -23.0, -28.5]:
			if x == -30.5 and z == -17.5:
				continue
			licht.neonroehre(Vector3(x, 4.25, z), false, x == -25.0 and z == -23.0, x == -19.5 and z == -28.5, true,
				Color(0.82, 0.92, 1.0), 2.2, 8.0)
	licht.notlampe(Vector3(-33.93, 2.8, -24.0), Vector3(1, 0, 0))
	licht.notlampe(Vector3(-16.07, 2.8, -19.0), Vector3(-1, 0, 0), true)
	licht.notlampe(Vector3(-22.0, 2.8, -31.93), Vector3(0, 0, 1))
	_rohr(Vector3(-34, 4.1, -31.6), Vector3(-16, 4.1, -31.6), 0.1)
	# Sturmgewehr an der Südwand neben dem Gang zum Lager
	bunker.wandkauf("sturmgewehr", Vector3(-19.5, 0, -14), Vector3(0, 0, -1))


func _tank(fuss: Vector3, farbe: Color) -> void:
	var r := 0.7
	bau.zylinder(fuss + Vector3(0, 0.2, 0), r + 0.15, 0.4, _stahl, Vector3.UP, true)
	bau.zylinder(fuss + Vector3(0, 3.05, 0), r + 0.15, 0.3, _stahl)
	var fluessig := Stoffe.fluessigkeit(farbe, 1.8)
	var inhalt := bau.zylinder(fuss + Vector3(0, 1.55, 0), r - 0.06, 2.3, fluessig)
	inhalt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var huelle := bau.zylinder(fuss + Vector3(0, 1.8, 0), r, 2.8, Stoffe.glas(Color(0.7, 0.85, 0.85, 0.12)), Vector3.UP, true)
	huelle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for w in [0.0, 120.0, 240.0]:
		var o := Basis(Vector3.UP, deg_to_rad(w)) * Vector3(r + 0.02, 0, 0)
		bau.block(fuss + o + Vector3(0, 1.8, 0), Vector3(0.06, 2.8, 0.06), _stahl, false, w)
	_rohr(fuss + Vector3(0, 3.2, 0), fuss + Vector3(0, 4.5, 0), 0.12)
	var l := OmniLight3D.new()
	l.position = fuss + Vector3(0, 1.6, 0) + Vector3(1.0, 0, 0).rotated(Vector3.UP, 0.0)
	l.light_color = farbe
	l.light_energy = 1.6
	l.omni_range = 5.0
	l.light_volumetric_fog_energy = 1.5
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(l)
	bau.wurzel.add_child(l)
	licht.am_netz(l, fluessig, 0.3)


func _labortisch(ort: Vector3, drehung: float) -> void:
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	bau.block(ort + b * Vector3(0, 0.88, 0), Vector3(3.2, 0.06, 1.0), Stoffe.metall(Color(0.6, 0.62, 0.62), 0.3, 0.7), false, drehung)
	bau.block(ort + b * Vector3(0, 0.45, 0), Vector3(3.0, 0.85, 0.9), Stoffe.farbe(Color(0.75, 0.77, 0.76), 0.6), false, drehung)
	bau.kollision(Transform3D(b, ort + Vector3(0, 0.46, 0)), Vector3(3.2, 0.92, 1.0))
	bau.modell(STATION + "computer-screen.glb", ort + b * Vector3(-0.8, 0.91, 0.1), drehung + 180.0, 1.6, false)
	bau.modell(STATION + "computer-wide.glb", ort + b * Vector3(0.7, 0.91, 0.0), drehung + 180.0, 1.6, false)
	var schirm := OmniLight3D.new()
	schirm.position = ort + b * Vector3(-0.8, 1.4, -0.6)
	schirm.light_color = Color(0.4, 0.75, 1.0)
	schirm.light_energy = 0.6
	schirm.omni_range = 2.5
	schirm.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(schirm)
	bau.wurzel.add_child(schirm)
	licht.am_netz(schirm)


# --- Reaktorhalle: x -12..12, z -46..-16, Höhe 10 -----------------------------------------------

func _gaenge_reaktor() -> void:
	licht.neonroehre(Vector3(-14.0, 3.0, -24.5), true)
	licht.notlampe(Vector3(-14.0, 2.4, -25.95), Vector3(0, 0, 1))
	licht.neonroehre(Vector3(14.0, 3.0, -24.5), true, false, true)
	licht.notlampe(Vector3(14.0, 2.4, -25.95), Vector3(0, 0, 1))
	_rohr(Vector3(-16, 2.85, -23.4), Vector3(-12, 2.85, -23.4), 0.1)
	_rohr(Vector3(12, 2.85, -23.4), Vector3(16, 2.85, -23.4), 0.1)


func _reaktor() -> void:
	var mitte := Vector3(0, 0, -32)
	var dunkel := Stoffe.metall(Color(0.16, 0.17, 0.18), 0.45, 0.9)
	bau.zylinder(mitte + Vector3(0, 0.2, 0), 4.2, 0.4, Stoffe.beton(Color(0.28, 0.28, 0.28), 0.8, 0.3), Vector3.UP, true, 32)
	bau.zylinder(mitte + Vector3(0, 4.6, 0), 2.4, 8.4, dunkel, Vector3.UP, true, 32)
	var kern := Stoffe.leucht(Color(0.3, 0.85, 1.0), 6.0)
	for y in [1.6, 3.4, 5.2, 7.0]:
		var ring := bau.zylinder(mitte + Vector3(0, y, 0), 2.46, 0.22, kern, Vector3.UP, false, 32)
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bau.zylinder(mitte + Vector3(0, 9.0, 0), 2.9, 0.6, _stahl, Vector3.UP, false, 32)
	for w in [45.0, 135.0, 225.0, 315.0]:
		var o := Basis(Vector3.UP, deg_to_rad(w)) * Vector3(2.0, 0, 0)
		_rohr(mitte + o + Vector3(0, 8.6, 0), mitte + o * 2.2 + Vector3(0, 10.0, 0), 0.32)
	# Geländer rund um den Sockel mit Lücke vorne
	for i in 20:
		var w := TAU * i / 20.0
		var o := Vector3(cos(w), 0, sin(w)) * 5.2
		bau.zylinder(mitte + o + Vector3(0, 0.55, 0), 0.04, 1.1, Stoffe.warnstreifen())
	var gelaender := 5.2
	for i in 20:
		var w1 := TAU * i / 20.0
		var w2 := TAU * (i + 1) / 20.0
		var a := mitte + Vector3(cos(w1), 0, sin(w1)) * gelaender + Vector3(0, 1.08, 0)
		var b := mitte + Vector3(cos(w2), 0, sin(w2)) * gelaender + Vector3(0, 1.08, 0)
		_rohr(a, b, 0.035, Stoffe.farbe(Color(0.72, 0.58, 0.12), 0.5))
	bau.kollision(Transform3D(Basis.IDENTITY, mitte + Vector3(0, 0.6, 0)), Vector3(10.0, 1.2, 10.0))
	var kernlicht := OmniLight3D.new()
	kernlicht.position = mitte + Vector3(0, 5.0, 0)
	kernlicht.light_color = Color(0.3, 0.85, 1.0)
	kernlicht.light_energy = 4.0
	kernlicht.omni_range = 18.0
	kernlicht.omni_attenuation = 1.3
	kernlicht.light_volumetric_fog_energy = 1.2
	kernlicht.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(kernlicht, 34.0)
	bau.wurzel.add_child(kernlicht)
	licht.am_netz(kernlicht, kern, 0.12)
	var summen := AudioStreamPlayer3D.new()
	summen.position = mitte + Vector3(0, 3.0, 0)
	summen.stream = Klang.schleife(KLANG + "forceField_000.ogg")
	summen.volume_db = -10.0
	summen.unit_size = 6.0
	summen.max_distance = 36.0
	summen.bus = &"Raum"
	bunker.add_child(summen)
	licht.strom_ist_an.connect(func(): summen.play())
	# Deckung und Kisten
	bau.modell(PROPS + "container_green.gltf", Vector3(8.2, 0, -28.0), 90.0, 1.0)
	for o in [Vector3(-7.5, 0, -39.5), Vector3(-6.3, 0, -40.1), Vector3(-7.0, 0.55, -39.8)]:
		bau.modell(FABRIK + "box-large.glb", o, _zufall.randf_range(-20, 20), 1.1)
	_palette(Vector3(6.5, 0, -41.5), 30.0)
	bau.modell(PROPS + "barrel.gltf", Vector3(-10.8, 0, -18.0), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", Vector3(-10.9, 0, -19.0), 50.0, 1.15)
	_schild("REAKTORHALLE", Vector3(0, 7.5, -45.97), Vector3(0, 0, 1), 0.02, Color(0.85, 0.85, 0.8, 0.75))
	_schild("ACHTUNG STRAHLUNG", Vector3(0, 6.4, -45.97), Vector3(0, 0, 1), 0.008, Color(0.95, 0.75, 0.15, 0.85))
	# Flutlichter oben an den Wänden, aufs Zentrum gerichtet
	for ort in [Vector3(-11.3, 8.5, -19.0), Vector3(11.3, 8.5, -19.0), Vector3(-11.3, 8.5, -44.5), Vector3(11.3, 8.5, -44.5)]:
		_flutlicht(ort, mitte + Vector3(0, 1.0, 0), ort.z > -30.0)
	licht.notlampe(Vector3(-11.93, 3.0, -30.0), Vector3(1, 0, 0), true)
	licht.notlampe(Vector3(11.93, 3.0, -34.0), Vector3(-1, 0, 0))
	licht.notlampe(Vector3(-4.0, 3.0, -45.93), Vector3(0, 0, 1))
	licht.notlampe(Vector3(4.0, 3.0, -16.07), Vector3(0, 0, -1))
	licht.rundumlicht(Vector3(0, 9.6, -16.6), 9.0)


func _flutlicht(ort: Vector3, ziel: Vector3, schatten: bool) -> void:
	var kopf := Node3D.new()
	kopf.position = ort
	bau.wurzel.add_child(kopf)
	kopf.look_at(ziel, Vector3.UP)
	var gehaeuse := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.7, 0.5, 0.4)
	box.material = Stoffe.metall(Color(0.2, 0.2, 0.2), 0.5)
	gehaeuse.mesh = box
	gehaeuse.layers = bau.ebene
	kopf.add_child(gehaeuse)
	var stoff := Stoffe.leucht(Beleuchtung.WEISS, 8.0)
	var scheibe := MeshInstance3D.new()
	var flaeche := BoxMesh.new()
	flaeche.size = Vector3(0.62, 0.42, 0.02)
	flaeche.material = stoff
	scheibe.mesh = flaeche
	scheibe.position.z = -0.21
	scheibe.layers = bau.ebene
	kopf.add_child(scheibe)
	var l := SpotLight3D.new()
	l.position.z = -0.25
	l.light_color = Color(0.9, 0.95, 1.0)
	l.light_energy = 14.0
	l.spot_range = 32.0
	l.spot_angle = 32.0
	l.spot_attenuation = 0.8
	l.light_volumetric_fog_energy = 2.5
	l.shadow_enabled = schatten
	if schatten:
		l.add_to_group(Grafik.GRUPPE_SCHATTEN)
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(l, 40.0)
	kopf.add_child(l)
	licht.am_netz(l, stoff)


# --- Generatorraum: x 16..32, z -32..-14, Höhe 6 -----------------------------------------------

func _gang_generator() -> void:
	licht.neonroehre(Vector3(24.5, 3.0, -8.0))
	licht.neonroehre(Vector3(24.5, 3.0, -12.0))
	licht.notlampe(Vector3(25.95, 2.4, -10.0), Vector3(-1, 0, 0), true)
	_rohr(Vector3(23.4, 2.85, -14), Vector3(23.4, 2.85, -6), 0.12)


func _generator() -> void:
	licht.generator = Vector3(24.0, 1.5, -28.0)
	bau.modell(FABRIK + "machine-fortified.glb", Vector3(19.6, 0, -28.4), 0.0, 2.2, true, 0.55)
	bau.modell(FABRIK + "machine-fortified.glb", Vector3(26.2, 0, -28.4), 0.0, 2.2, true, 0.55)
	bau.modell(FABRIK + "machine.glb", Vector3(30.2, 0, -25.6), -90.0, 2.0, true, 0.55)
	bau.modell(FABRIK + "hopper-high-round.glb", Vector3(30.4, 0, -15.6), 0.0, 1.7, true, 0.45)
	bau.modell(FABRIK + "hopper-high-round.glb", Vector3(28.0, 0, -15.6), 0.0, 1.7, true, 0.45)
	for x in [19.6, 26.2]:
		_rohr(Vector3(x, 3.1, -28.4), Vector3(x, 6.0, -28.4), 0.3)
		var lampe := Stoffe.leucht(Color(1.0, 0.5, 0.1), 3.0)
		bau.block(Vector3(x - 0.6, 2.4, -26.6), Vector3(0.12, 0.12, 0.04), lampe, false, 0.0, false)
	_rohr(Vector3(16, 4.8, -31.4), Vector3(32, 4.8, -31.4), 0.25)
	_rohr(Vector3(31.4, 4.4, -32), Vector3(31.4, 4.4, -14), 0.2)
	# Schaltpult mit Hebel an der Nordwand
	var pult := Vector3(22.9, 0, -31.35)
	bau.block(pult + Vector3(0, 0.6, 0), Vector3(1.8, 1.2, 0.7), Stoffe.metall(Color(0.28, 0.3, 0.29), 0.5, 0.7))
	bau.block(pult + Vector3(0, 1.22, 0.1), Vector3(1.8, 0.06, 0.5), Stoffe.metall(Color(0.15, 0.15, 0.15), 0.5), false)
	bau.block(pult + Vector3(0, 2.1, -0.3), Vector3(1.6, 1.0, 0.1), Stoffe.metall(Color(0.2, 0.21, 0.2), 0.5), false)
	var anzeige := Stoffe.leucht(Color(1.0, 0.25, 0.1), 2.5)
	for i in 4:
		bau.block(pult + Vector3(-0.6 + i * 0.4, 2.2, -0.24), Vector3(0.22, 0.16, 0.02), anzeige, false, 0.0, false)
	bau.modell(FABRIK + "lever-single.glb", pult + Vector3(0, 1.25, 0.12), 180.0, 2.0, false, 0.4)
	_schild("HAUPTSTROM", pult + Vector3(0, 2.75, -0.24), Vector3(0, 0, 1), 0.007, Color(0.95, 0.85, 0.3))
	var hebel := Kaufpunkt.new()
	hebel.position = pult + Vector3(0, 1.3, 0.5)
	bunker.add_child(hebel)
	bunker.stromhebel(hebel)
	licht.rundumlicht(Vector3(22.9, 3.4, -31.5), 7.0)
	for x in [20.0, 28.0]:
		for z in [-24.0, -18.0]:
			licht.haengelampe(Vector3(x, 4.9, z), x < 24.0 and z < -20.0, x > 24.0 and z > -20.0, 8.0)
	licht.notlampe(Vector3(16.07, 3.0, -18.0), Vector3(1, 0, 0))
	licht.notlampe(Vector3(31.93, 3.0, -29.0), Vector3(-1, 0, 0), true)
	licht.notlampe(Vector3(18.0, 3.0, -14.07), Vector3(0, 0, -1))
	_schild("GENERATOR 2", Vector3(31.97, 3.6, -22.0), Vector3(-1, 0, 0), 0.01, Color(0.85, 0.82, 0.72, 0.75))
	bunker.wandkauf("revolver", Vector3(16, 0, -20.6), Vector3(1, 0, 0))
	# Brummen der Generatoren, sobald der Strom läuft
	var brummen := AudioStreamPlayer3D.new()
	brummen.position = licht.generator
	brummen.stream = Klang.schleife(KLANG + "spaceEngineLow_000.ogg")
	brummen.volume_db = -6.0
	brummen.unit_size = 5.0
	brummen.max_distance = 40.0
	brummen.bus = &"Raum"
	bunker.add_child(brummen)
	licht.strom_ist_an.connect(func(): brummen.play())


# --- Kantine und Quartiere: x 14..34, z -6..12, Höhe 4 -----------------------------------------

func _gang_kantine() -> void:
	licht.neonroehre(Vector3(10.5, 3.0, 5.0), true)
	licht.notlampe(Vector3(9.5, 2.4, 3.55), Vector3(0, 0, 1))
	_rohr(Vector3(7, 2.85, 6.15), Vector3(14, 2.85, 6.15), 0.1)


func _kantine() -> void:
	# Essensausgabe an der Nordwand
	bau.block(Vector3(30.3, 0.48, -4.9), Vector3(5.2, 0.96, 1.0), Stoffe.fliesen(Color(0.6, 0.62, 0.56), 0.25))
	bau.block(Vector3(30.3, 0.99, -4.9), Vector3(5.3, 0.05, 1.1), Stoffe.metall(Color(0.6, 0.62, 0.62), 0.3, 0.8), false)
	for x in [28.5, 30.0, 31.5]:
		bau.modell(FABRIK + "box-small.glb", Vector3(x, 1.01, -5.2), _zufall.randf_range(-10, 10), 0.7, false)
	_schild("AUSGABE", Vector3(30.3, 2.6, -5.97), Vector3(0, 0, 1), 0.008, Color(0.9, 0.85, 0.7, 0.8))
	# Tische mit Stühlen
	for x in [18.5, 24.0, 29.5]:
		for z in [-1.0, 4.0]:
			_esstisch(Vector3(x, 0, z))
	# Quartiere im Süden: Stockbetten, Spinde, Sofa
	for x in [17.0, 21.0, 25.0]:
		_stockbett(Vector3(x, 0, 10.6))
	for z in [7.3, 8.5, 9.7, 10.9]:
		bau.modell(STATION + "container-tall.glb", Vector3(33.45, 0, z), -90.0, 1.95)
	bau.modell(PROPS + "couch.gltf", Vector3(31.0, 0, 5.8), -90.0, 1.0)
	bau.modell(PROPS + "trashbag_1.gltf", Vector3(14.6, 0, -5.4), 0.0, 1.2)
	bau.modell(PROPS + "blood_2.gltf", Vector3(26.5, 0.0, 1.6), 120.0, 1.1, false)
	_schild("KANTINE", Vector3(14.03, 2.9, -1.0), Vector3(1, 0, 0), 0.012, Color(0.85, 0.82, 0.72, 0.75))
	_schild("QUARTIERE", Vector3(14.03, 2.9, 9.0), Vector3(1, 0, 0), 0.008, Color(0.85, 0.82, 0.72, 0.7))
	for x in [18.5, 29.5]:
		for z in [-2.5, 3.0, 8.5]:
			licht.neonroehre(Vector3(x, 3.75, z), false, x < 20 and z == 3.0, x > 20 and z == -2.5, true, Beleuchtung.WEISS, 2.2, 8.5)
	licht.neonroehre(Vector3(24.0, 3.75, 0.5), false, false, false, true, Beleuchtung.WEISS, 2.2, 8.5)
	licht.neonroehre(Vector3(24.0, 3.75, 6.5), false, false, false, true, Beleuchtung.WEISS, 2.2, 8.5)
	licht.notlampe(Vector3(33.93, 2.6, -3.0), Vector3(-1, 0, 0))
	licht.notlampe(Vector3(19.0, 2.6, 11.93), Vector3(0, 0, -1), true)
	licht.notlampe(Vector3(20.0, 2.6, -5.93), Vector3(0, 0, 1))
	_rohr(Vector3(14, 3.6, 11.55), Vector3(34, 3.6, 11.55), 0.1)
	# Wandwaffen: Maschinenpistole an der Westwand, Schnellfeuerpistole bei den Quartieren
	bunker.wandkauf("maschinenpistole", Vector3(14, 0, 1.2), Vector3(1, 0, 0))
	bunker.wandkauf("schnellfeuerpistole", Vector3(27.6, 0, 12), Vector3(0, 0, -1))


func _esstisch(ort: Vector3) -> void:
	bau.modell(STATION + "table-large.glb", ort, 0.0, 1.85)
	for x in [-0.8, 0.8]:
		for seite in [-1.0, 1.0]:
			var stuhl := ort + Vector3(x + _zufall.randf_range(-0.1, 0.1), 0, seite * 1.15)
			var umgekippt := _zufall.randf() < 0.15
			var m := bau.modell(STATION + "chair.glb", stuhl, (0.0 if seite < 0 else 180.0) + _zufall.randf_range(-20, 20), 1.7, false)
			if m and umgekippt:
				m.rotation.x = deg_to_rad(-80.0)
				m.position.y = 0.2


func _stockbett(ort: Vector3) -> void:
	var rahmen := Stoffe.metall(Color(0.25, 0.3, 0.27), 0.55, 0.7)
	for x in [-0.55, 0.55]:
		for z in [-1.0, 1.0]:
			bau.block(ort + Vector3(x, 0.95, z), Vector3(0.06, 1.9, 0.06), rahmen, false)
	for y in [0.0, 1.05]:
		bau.modell(STATION + "bed-single.glb", ort + Vector3(0, y, 0), 0.0, 2.0, false)
	bau.kollision(Transform3D(Basis.IDENTITY, ort + Vector3(0, 0.95, 0)), Vector3(1.2, 1.9, 2.1))


# --- Bausteine ---------------------------------------------------------------------------------

## Schwerlastregal 2,5 m mit drei Böden, darauf Kisten und Fässer.
func _regal(ort: Vector3) -> void:
	var blau := Stoffe.metall(Color(0.12, 0.2, 0.36), 0.55, 0.6)
	var orange := Stoffe.metall(Color(0.65, 0.32, 0.08), 0.55, 0.6)
	for x in [-0.45, 0.45]:
		for z in [-1.2, 1.2]:
			bau.block(ort + Vector3(x, 1.8, z), Vector3(0.08, 3.6, 0.08), blau, false)
	for y in [0.15, 1.3, 2.45, 3.55]:
		bau.block(ort + Vector3(0, y, 0), Vector3(1.0, 0.06, 2.5), Stoffe.metall(Color(0.3, 0.3, 0.29), 0.6, 0.6), false)
		for x in [-0.47, 0.47]:
			bau.block(ort + Vector3(x, y - 0.06, 0), Vector3(0.06, 0.1, 2.5), orange, false)
	bau.kollision(Transform3D(Basis.IDENTITY, ort + Vector3(0, 1.8, 0)), Vector3(1.0, 3.6, 2.5))
	var kisten := ["box-large.glb", "box-long.glb", "box-small.glb", "box-wide.glb"]
	for y in [0.18, 1.33, 2.48]:
		var z := -1.05
		while z < 1.0:
			if _zufall.randf() < 0.75:
				var k: String = kisten[_zufall.randi() % kisten.size()]
				if _zufall.randf() < 0.18:
					bau.modell(PROPS + "barrel.gltf", ort + Vector3(_zufall.randf_range(-0.1, 0.1), y, z + 0.3), _zufall.randf_range(0, 90), 0.85, false)
				else:
					bau.modell(FABRIK + k, ort + Vector3(_zufall.randf_range(-0.12, 0.12), y, z + 0.3), 90.0 + _zufall.randf_range(-8, 8), 0.82, false)
			z += 0.68


func _palette(ort: Vector3, drehung: float) -> void:
	bau.modell(PROPS + "pallet.gltf", ort, drehung, 1.2, false)
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	bau.modell(FABRIK + "box-large.glb", ort + Vector3(0, 0.17, 0) + b * Vector3(-0.1, 0, -0.2), drehung + 5.0, 0.95, false)
	bau.modell(FABRIK + "box-small.glb", ort + Vector3(0, 0.17, 0) + b * Vector3(0.2, 0, 0.45), drehung - 12.0, 0.95, false)
	if _zufall.randf() < 0.6:
		bau.modell(FABRIK + "box-wide.glb", ort + Vector3(0, 0.7, 0) + b * Vector3(-0.1, 0, -0.1), drehung + 80.0, 0.9, false)
	bau.kollision(Transform3D(b, ort + Vector3(0, 0.6, 0)), Vector3(1.1, 1.2, 1.5))


func _tisch(ort: Vector3, drehung: float, geraete: Array) -> void:
	bau.modell(STATION + "table-large.glb", ort, drehung, 1.85)
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	for i in geraete.size():
		bau.modell(geraete[i], ort + Vector3(0, 0.74, 0) + b * Vector3(-0.5 + i * 1.0, 0, 0), drehung + 180.0, 1.6, false)


func _munitionsschrank(wand: Vector3, normale: Vector3) -> void:
	var dreh := rad_to_deg(atan2(normale.x, normale.z))
	var b := Basis(Vector3.UP, deg_to_rad(dreh))
	var ort := wand + Vector3(0, 0, 0)
	bau.block(ort + b * Vector3(0, 1.45, 0.18), Vector3(1.3, 1.5, 0.34), Stoffe.farbe(Color(0.22, 0.3, 0.2), 0.6), true, dreh)
	bau.block(ort + b * Vector3(0, 1.45, 0.36), Vector3(1.16, 1.36, 0.03), Stoffe.metall(Color(0.12, 0.13, 0.12), 0.5), false, dreh)
	bau.block(ort + b * Vector3(0, 1.05, 0.42), Vector3(1.1, 0.04, 0.16), Stoffe.metall(Color(0.3, 0.3, 0.3), 0.5), false, dreh)
	for i in 3:
		bau.modell(FABRIK + "box-small.glb", ort + b * Vector3(-0.35 + i * 0.35, 1.08, 0.42), dreh + 90.0, 0.4, false)
	var waffe := bau.modell("res://assets/waffen/dienstpistole.glb", ort + b * Vector3(0, 1.62, 0.4), dreh + 90.0, 0.32, false, -1.0)
	if waffe:
		waffe.rotation_degrees.z = 0.0
	_schild("PISTOLENMUNITION · 250", ort + b * Vector3(0, 2.38, 0.38), normale, 0.0052, Color(0.85, 0.95, 0.75))
	var l := OmniLight3D.new()
	l.position = ort + b * Vector3(0, 2.0, 0.8)
	l.light_color = Color(0.75, 1.0, 0.7)
	l.light_energy = 0.7
	l.omni_range = 2.2
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	bau.wurzel.add_child(l)
	bunker.munitionsschrank(ort, normale)


## Gerades Rohr von a nach b.
func _rohr(a: Vector3, b: Vector3, radius: float, stoff: Material = null) -> void:
	var richtung := b - a
	var netz := bau.zylinder((a + b) / 2.0, radius, richtung.length(), stoff if stoff else _rohr_stoff, Vector3.UP, false, 12)
	var y := richtung.normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.dot(Vector3.FORWARD)) < 0.9 else Vector3.RIGHT).normalized()
	var z := x.cross(y)
	netz.transform = Transform3D(Basis(x, y, z), (a + b) / 2.0)
	netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if radius > 0.09 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Schrift an der Wand; normale zeigt aus der Wand in den Raum.
func _schild(text: String, ort: Vector3, normale: Vector3, groesse := 0.006, farbe := Color(0.9, 0.86, 0.7, 0.85)) -> void:
	var s := Label3D.new()
	s.text = text
	s.font_size = 96
	s.pixel_size = groesse
	s.modulate = farbe
	s.outline_size = 0
	s.position = ort
	s.rotation.y = atan2(normale.x, normale.z)
	s.layers = bau.ebene
	s.shaded = true
	s.double_sided = false
	bau.wurzel.add_child(s)


# --- Geräusche -------------------------------------------------------------------------------

func _geraeusche() -> void:
	var tropfen := []
	for n in ["drip1", "drip2", "drip3", "drip4"]:
		tropfen.append(load(KLANG + n + ".ogg"))
	bunker.umgebungsgeraeusch(tropfen, [Vector3(-5, 4, 5), Vector3(5, 4, 2), Vector3(-28, 5, 6), Vector3(-17, 5, -2),
		Vector3(-24.5, 3, -10), Vector3(24.5, 3, -10), Vector3(20, 5, -20), Vector3(-8, 9, -40), Vector3(8, 9, -22)], Vector2(2.0, 6.0), -10.0)
	var poltern := [load(KLANG + "impactMetal_heavy_000.ogg"), load(KLANG + "impactMetal_heavy_001.ogg"),
		load(KLANG + "impactPlate_heavy_000.ogg"), load(KLANG + "platesHit1.ogg")]
	bunker.umgebungsgeraeusch(poltern, [Vector3(-30, 3, 10), Vector3(30, 3, 10), Vector3(-30, 3, -30), Vector3(28, 3, -30),
		Vector3(0, 6, -44), Vector3(-10, 2, 5), Vector3(10, 2, 5)], Vector2(10.0, 26.0), -16.0)
	var rechner := [load(KLANG + "computerNoise_000.ogg"), load(KLANG + "computerNoise_001.ogg")]
	bunker.umgebungsgeraeusch(rechner, [Vector3(-23, 1.2, -18.4), Vector3(-23, 1.2, -27)], Vector2(3.0, 8.0), -18.0, true)
