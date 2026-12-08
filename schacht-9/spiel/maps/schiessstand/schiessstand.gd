extends Node3D
## Testraum „Schießstand“ im Bunker: Betonhalle mit Neonröhren, Notlicht, nassem Boden, Nebel und Zombie-Zielen.
## Alles wird hier aus Code gebaut, damit es lesbar bleibt und ohne Editor geändert werden kann.

const BREITE := 20.0     ## x von -10 bis 10
const VORNE := 8.0       ## z-Ende hinter dem Spieler
const HINTEN := -46.0    ## z-Ende am Kugelfang
const HOEHE := 6.0
const PISTOLE := preload("res://waffen/daten/dienstpistole.tres")

var _flackern: Array[Dictionary] = []
var _rundumlicht: Node3D
var _zufall := RandomNumberGenerator.new()


func _ready() -> void:
	_zufall.seed = 99
	_umgebung()
	_halle()
	_lichter()
	_ausstattung()
	_ziele()
	Grafik.anwenden(get_tree(), Steuerung.grafik_stufe)
	Klang.vorbereiten()
	var spieler := Spieler.new()
	spieler.start_waffe = PISTOLE
	spieler.position = Vector3(0, 0.05, 1.5)
	add_child(spieler)
	var hud := Hud.new()
	add_child(hud)
	hud.verbinden(spieler.waffe)


func _process(delta: float) -> void:
	for f in _flackern:
		f.zeit -= delta
		if f.zeit <= 0.0:
			var an := _zufall.randf() > 0.35
			f.zeit = _zufall.randf_range(0.03, 0.18) if _zufall.randf() < 0.7 else _zufall.randf_range(0.8, 3.0)
			f.licht.light_energy = f.energie if an else f.energie * 0.05
			f.material.emission_energy_multiplier = 5.0 if an else 0.2
	if _rundumlicht:
		_rundumlicht.rotate_y(delta * 3.2)


# --- Umgebung -------------------------------------------------------------------------------

func _umgebung() -> void:
	var u := Environment.new()
	u.background_mode = Environment.BG_COLOR
	u.background_color = Color(0.01, 0.012, 0.015)
	u.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	u.ambient_light_color = Color(0.32, 0.38, 0.48)
	u.ambient_light_energy = 0.25
	u.tonemap_mode = Environment.TONE_MAPPER_AGX
	u.tonemap_exposure = 1.05
	u.sdfgi_enabled = true
	u.sdfgi_use_occlusion = true
	u.sdfgi_energy = 0.9
	u.ssr_enabled = true
	u.ssr_max_steps = 96
	u.ssr_fade_in = 0.1
	u.ssr_fade_out = 2.5
	u.ssr_depth_tolerance = 0.3
	u.ssao_enabled = true
	u.ssao_radius = 1.4
	u.ssao_intensity = 2.2
	u.ssil_enabled = true
	u.glow_enabled = true
	u.glow_intensity = 0.7
	u.glow_bloom = 0.06
	u.glow_hdr_threshold = 1.1
	u.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	u.volumetric_fog_enabled = true
	u.volumetric_fog_density = 0.022
	u.volumetric_fog_albedo = Color(0.75, 0.8, 0.85)
	u.volumetric_fog_anisotropy = 0.35
	u.volumetric_fog_length = 48.0
	u.adjustment_enabled = true
	u.adjustment_contrast = 1.08
	u.adjustment_saturation = 0.92
	var welt := WorldEnvironment.new()
	welt.environment = u
	welt.add_to_group(Grafik.GRUPPE_UMGEBUNG)
	add_child(welt)
	var sonde := ReflectionProbe.new()
	sonde.size = Vector3(BREITE, HOEHE, VORNE - HINTEN)
	sonde.position = Vector3(0, HOEHE / 2.0, (VORNE + HINTEN) / 2.0)
	sonde.box_projection = true
	sonde.interior = true
	sonde.update_mode = ReflectionProbe.UPDATE_ONCE
	add_child(sonde)


# --- Halle ----------------------------------------------------------------------------------

func _halle() -> void:
	var laenge := VORNE - HINTEN
	var mitte_z := (VORNE + HINTEN) / 2.0
	var beton := _beton(Color(0.42, 0.41, 0.39), 0.85, 0.35)
	var boden := _nasser_boden()
	var farbe := _farbe(Color(0.16, 0.24, 0.24))
	_block(Vector3(0, -0.25, mitte_z), Vector3(BREITE + 1, 0.5, laenge + 1), boden)
	_block(Vector3(0, HOEHE + 0.25, mitte_z), Vector3(BREITE + 1, 0.5, laenge + 1), _beton(Color(0.2, 0.2, 0.2), 0.9, 0.4))
	for seite in [-1.0, 1.0]:
		_block(Vector3(seite * (BREITE / 2.0 + 0.25), HOEHE / 2.0, mitte_z), Vector3(0.5, HOEHE, laenge + 1), beton)
		# gestrichener Sockel, typisch für Bunker
		_block(Vector3(seite * (BREITE / 2.0 - 0.01), 0.7, mitte_z), Vector3(0.04, 1.4, laenge), farbe, false)
		_block(Vector3(seite * (BREITE / 2.0 - 0.02), 1.42, mitte_z), Vector3(0.05, 0.06, laenge), _farbe(Color(0.75, 0.6, 0.12)), false)
	_block(Vector3(0, HOEHE / 2.0, VORNE + 0.25), Vector3(BREITE, HOEHE, 0.5), beton)
	# Kugelfang hinten: dunkle Gummimatten auf Beton
	_block(Vector3(0, HOEHE / 2.0, HINTEN - 0.25), Vector3(BREITE, HOEHE, 0.5), beton)
	_block(Vector3(0, 2.2, HINTEN + 0.12), Vector3(BREITE - 2, 4.4, 0.24), _beton(Color(0.06, 0.06, 0.065), 0.95, 0.6))
	# Säulen mit Warnstreifen
	var streifen := _warnstreifen()
	for z in [-4.0, -16.0, -28.0, -40.0]:
		for x in [-6.5, 6.5]:
			_block(Vector3(x, HOEHE / 2.0, z), Vector3(0.8, HOEHE, 0.8), beton)
			_block(Vector3(x, 0.5, z), Vector3(0.84, 1.0, 0.84), streifen, false)
	# Theke des Schießstands
	_block(Vector3(0, 0.47, 0.2), Vector3(12, 0.94, 0.6), _beton(Color(0.3, 0.3, 0.3), 0.7, 0.3))
	_block(Vector3(0, 0.965, 0.2), Vector3(12.1, 0.05, 0.7), _metall(Color(0.35, 0.36, 0.38), 0.35))
	# Bahnen auf dem Boden
	for x in [-3.0, 3.0]:
		_block(Vector3(x, 0.005, (HINTEN + 0.0) / 2.0), Vector3(0.08, 0.01, -HINTEN), _farbe(Color(0.7, 0.62, 0.3)), false)
	for d in [10, 25, 40]:
		var schild := Label3D.new()
		schild.text = "%d m" % d
		schild.font_size = 160
		schild.pixel_size = 0.004
		schild.modulate = Color(0.85, 0.82, 0.7, 0.8)
		schild.rotation_degrees = Vector3(-90, 0, 0)
		schild.position = Vector3(-5.0, 0.02, 4.0 - d + 1.5)
		add_child(schild)
	var titel := Label3D.new()
	titel.text = "SCHACHT 9 · SCHIESSSTAND"
	titel.font_size = 200
	titel.pixel_size = 0.006
	titel.modulate = Color(0.8, 0.78, 0.7, 0.75)
	titel.position = Vector3(0, 4.9, HINTEN + 0.3)
	add_child(titel)
	# Rohre unter der Decke
	var rohr_metall := _metall(Color(0.3, 0.27, 0.22), 0.45)
	for x in [-8.8, -8.2, 8.5]:
		_rohr(Vector3(x, HOEHE - 0.5, (VORNE + HINTEN) / 2.0), laenge, 0.12 if x != -8.2 else 0.07, rohr_metall)


# --- Licht ----------------------------------------------------------------------------------

func _lichter() -> void:
	var nr := 0
	var z := 5.0
	while z > HINTEN + 2.0:
		for x in [-4.0, 4.0]:
			var flackert := nr == 9
			_neonroehre(Vector3(x, HOEHE - 0.25, z), nr % 3 == 0, flackert)
			nr += 1
		z -= 6.5
	# rotes Rundumlicht über dem Kugelfang
	_rundumlicht = Node3D.new()
	_rundumlicht.position = Vector3(0, 5.3, HINTEN + 0.8)
	add_child(_rundumlicht)
	var strahl := SpotLight3D.new()
	strahl.light_color = Color(1.0, 0.12, 0.05)
	strahl.light_energy = 14.0
	strahl.spot_range = 30.0
	strahl.spot_angle = 22.0
	strahl.light_volumetric_fog_energy = 2.5
	strahl.rotation_degrees = Vector3(-15, 0, 0)
	_rundumlicht.add_child(strahl)
	var gehaeuse := MeshInstance3D.new()
	var kugel := SphereMesh.new()
	kugel.radius = 0.16
	kugel.height = 0.24
	var rot := StandardMaterial3D.new()
	rot.albedo_color = Color(0.6, 0.05, 0.02)
	rot.emission_enabled = true
	rot.emission = Color(1.0, 0.1, 0.03)
	rot.emission_energy_multiplier = 6.0
	kugel.material = rot
	gehaeuse.mesh = kugel
	gehaeuse.position = Vector3(0, 5.3, HINTEN + 0.8)
	add_child(gehaeuse)
	var notlicht := OmniLight3D.new()
	notlicht.light_color = Color(1.0, 0.15, 0.06)
	notlicht.light_energy = 1.2
	notlicht.omni_range = 9.0
	notlicht.position = Vector3(0, 4.8, HINTEN + 1.5)
	add_child(notlicht)


func _neonroehre(ort: Vector3, schatten: bool, flackert: bool) -> void:
	var halter := _block(ort + Vector3(0, 0.1, 0), Vector3(0.22, 0.06, 1.7), _metall(Color(0.25, 0.25, 0.26), 0.5), false)
	halter.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var roehre := MeshInstance3D.new()
	var zyl := CylinderMesh.new()
	zyl.top_radius = 0.035
	zyl.bottom_radius = 0.035
	zyl.height = 1.6
	var leucht := StandardMaterial3D.new()
	leucht.albedo_color = Color(0.9, 0.95, 1.0)
	leucht.emission_enabled = true
	leucht.emission = Color(0.82, 0.9, 1.0)
	leucht.emission_energy_multiplier = 5.0
	zyl.material = leucht
	roehre.mesh = zyl
	roehre.rotation_degrees = Vector3(90, 0, 0)
	roehre.position = ort
	roehre.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(roehre)
	var licht := OmniLight3D.new()
	licht.position = ort + Vector3(0, -0.15, 0)
	licht.light_color = Color(0.85, 0.92, 1.0)
	licht.light_energy = 2.6
	licht.omni_range = 10.0
	licht.omni_attenuation = 1.2
	licht.shadow_enabled = schatten
	if schatten:
		licht.add_to_group(Grafik.GRUPPE_SCHATTEN)
	licht.light_volumetric_fog_energy = 1.4
	licht.light_size = 0.4
	add_child(licht)
	if flackert:
		_flackern.append({"licht": licht, "material": leucht, "energie": licht.light_energy, "zeit": 0.5})


# --- Ausstattung und Ziele ------------------------------------------------------------------

func _ausstattung() -> void:
	_modell("res://assets/props/barrel.gltf", Vector3(-8.6, 0, -2), 0.0, 1.2)
	_modell("res://assets/props/barrel.gltf", Vector3(-8.9, 0, -3.1), 40.0, 1.2)
	_modell("res://assets/props/barrel.gltf", Vector3(8.7, 0, -22), 10.0, 1.2)
	_modell("res://assets/props/pallet.gltf", Vector3(8.2, 0, -10), 90.0, 1.3)
	_modell("res://assets/props/pallet.gltf", Vector3(-8.0, 0, -33), 75.0, 1.3)
	_modell("res://assets/props/cinderblock.gltf", Vector3(-2.0, 0, -18), 20.0, 1.4)
	_modell("res://assets/props/cinderblock.gltf", Vector3(2.4, 0, -31), -15.0, 1.4)
	_modell("res://assets/props/pipes.gltf", Vector3(8.4, 0, -36), 90.0, 1.2)
	_modell("res://assets/props/container_green.gltf", Vector3(-7.8, 0, 6.2), 90.0, 0.55)


func _ziele() -> void:
	var gegner := ["res://assets/gegner/zombie_basic.gltf", "res://assets/gegner/zombie_chubby.gltf",
		"res://assets/gegner/zombie_ribcage.gltf", "res://assets/gegner/zombie_arm.gltf"]
	var i := 0
	for d in [10.0, 25.0, 40.0]:
		for x in [-2.0, 1.5] if d < 40.0 else [-3.5, 0.0, 3.5]:
			var z := ZielZombie.new()
			z.modell = gegner[i % gegner.size()]
			z.position = Vector3(x + _zufall.randf_range(-0.4, 0.4), 0, 4.0 - d)
			z.rotation_degrees.y = _zufall.randf_range(-20, 20)
			add_child(z)
			i += 1


# --- Bausteine ------------------------------------------------------------------------------

func _block(ort: Vector3, groesse: Vector3, material: Material, fest := true) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	box.material = material
	netz.mesh = box
	netz.position = ort
	add_child(netz)
	if fest:
		var koerper := StaticBody3D.new()
		koerper.collision_layer = 1
		koerper.collision_mask = 0
		var form := CollisionShape3D.new()
		var b := BoxShape3D.new()
		b.size = groesse
		form.shape = b
		koerper.add_child(form)
		koerper.position = ort
		add_child(koerper)
	return netz


func _rohr(ort: Vector3, laenge: float, radius: float, material: Material) -> void:
	var netz := MeshInstance3D.new()
	var zyl := CylinderMesh.new()
	zyl.top_radius = radius
	zyl.bottom_radius = radius
	zyl.height = laenge
	zyl.material = material
	netz.mesh = zyl
	netz.rotation_degrees = Vector3(90, 0, 0)
	netz.position = ort
	add_child(netz)


func _modell(pfad: String, ort: Vector3, drehung: float, skala: float) -> void:
	if not ResourceLoader.exists(pfad):
		return
	var m: Node3D = (load(pfad) as PackedScene).instantiate()
	m.position = ort
	m.rotation_degrees.y = drehung
	m.scale = Vector3.ONE * skala
	add_child(m)
	# grobe Kollision über die Umrissbox
	var box := AABB()
	var erst := true
	for netz in m.find_children("*", "MeshInstance3D", true, false):
		var mi := netz as MeshInstance3D
		var b := (m.global_transform.affine_inverse() * mi.global_transform) * mi.get_aabb()
		box = b if erst else box.merge(b)
		erst = false
	if erst:
		return
	var koerper := StaticBody3D.new()
	koerper.collision_layer = 1
	var form := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = box.size
	form.shape = s
	form.position = box.get_center()
	koerper.add_child(form)
	m.add_child(koerper)


# --- Materialien ----------------------------------------------------------------------------

func _rauschen(frequenz: float, oktaven: int, saat: int) -> FastNoiseLite:
	var r := FastNoiseLite.new()
	r.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	r.frequency = frequenz
	r.fractal_octaves = oktaven
	r.seed = saat
	return r


func _textur(rauschen: FastNoiseLite, verlauf: Gradient, normal := false, groesse := 512) -> NoiseTexture2D:
	var t := NoiseTexture2D.new()
	t.width = groesse
	t.height = groesse
	t.seamless = true
	t.noise = rauschen
	t.color_ramp = verlauf
	t.as_normal_map = normal
	t.bump_strength = 6.0
	t.generate_mipmaps = true
	return t


func _verlauf(farben: Array, punkte: Array) -> Gradient:
	var g := Gradient.new()
	g.colors = PackedColorArray(farben)
	g.offsets = PackedFloat32Array(punkte)
	return g


func _beton(grund: Color, rauheit: float, uv: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = _textur(_rauschen(0.02, 5, 11), _verlauf([grund.darkened(0.18), grund, grund.lightened(0.07)], [0.0, 0.55, 1.0]))
	m.normal_enabled = true
	m.normal_texture = _textur(_rauschen(0.06, 4, 12), null, true)
	m.normal_scale = 0.6
	m.roughness = rauheit
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * uv
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m


## Beton mit Pfützen: Rauheit aus Rauschen, in den Pfützen fast spiegelglatt.
func _nasser_boden() -> StandardMaterial3D:
	var m := _beton(Color(0.3, 0.3, 0.29), 1.0, 0.18)
	var pfuetzen := _verlauf([Color(0.04, 0.04, 0.04), Color(0.06, 0.06, 0.06), Color(0.72, 0.72, 0.72), Color(0.85, 0.85, 0.85)], [0.0, 0.42, 0.52, 1.0])
	m.roughness_texture = _textur(_rauschen(0.012, 3, 21), pfuetzen)
	m.roughness = 1.0
	m.metallic_specular = 0.6
	return m


func _farbe(farbe: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = farbe
	m.roughness = 0.75
	m.albedo_texture = _textur(_rauschen(0.05, 3, 31), _verlauf([Color(0.8, 0.8, 0.8), Color.WHITE], [0.0, 1.0]), false, 256)
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * 0.5
	return m


func _metall(farbe: Color, rauheit: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = farbe
	m.metallic = 0.9
	m.roughness = rauheit
	return m


func _warnstreifen() -> StandardMaterial3D:
	var bild := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var gelb := int(floor((x + y) / 32.0)) % 2 == 0
			bild.set_pixel(x, y, Color(0.78, 0.6, 0.08) if gelb else Color(0.05, 0.05, 0.05))
	bild.generate_mipmaps()
	var m := StandardMaterial3D.new()
	m.albedo_texture = ImageTexture.create_from_image(bild)
	m.roughness = 0.7
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * 0.8
	return m
