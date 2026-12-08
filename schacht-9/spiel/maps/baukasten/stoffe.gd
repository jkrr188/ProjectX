class_name Stoffe
extends RefCounted
## Materialien des Bunkers, prozedural erzeugt und zwischengespeichert: Beton, nasser Boden, Fliesen,
## Metall, Glas, Leuchtflächen, Warnstreifen. Jede Kombination wird nur einmal gebaut.

static var _cache := {}


static func _hole(schluessel: String, macher: Callable) -> Material:
	if not _cache.has(schluessel):
		_cache[schluessel] = macher.call()
	return _cache[schluessel]


static func beton(grund: Color, rauheit := 0.85, uv := 0.35) -> StandardMaterial3D:
	return _hole("beton%s%s%s" % [grund, rauheit, uv], func():
		var m := StandardMaterial3D.new()
		m.albedo_texture = textur(rauschen(0.02, 5, 11), verlauf([grund.darkened(0.18), grund, grund.lightened(0.07)], [0.0, 0.55, 1.0]))
		m.normal_enabled = true
		m.normal_texture = textur(rauschen(0.06, 4, 12), null, true)
		m.normal_scale = 0.6
		m.roughness = rauheit
		_dreifach(m, uv)
		return m)


## Beton mit Pfützen: Rauheit aus Rauschen, in den Pfützen fast spiegelglatt.
static func nasser_boden(grund := Color(0.3, 0.3, 0.29)) -> StandardMaterial3D:
	return _hole("boden%s" % grund, func():
		var m := beton(grund, 1.0, 0.18).duplicate() as StandardMaterial3D
		var pfuetzen := verlauf([Color(0.04, 0.04, 0.04), Color(0.06, 0.06, 0.06), Color(0.72, 0.72, 0.72), Color(0.85, 0.85, 0.85)], [0.0, 0.42, 0.52, 1.0])
		m.roughness_texture = textur(rauschen(0.012, 3, 21), pfuetzen)
		m.roughness = 1.0
		m.metallic_specular = 0.6
		return m)


## Fliesen mit Fugen und Schmutz (Kantine, Labor). hell = Grundton der Fliese.
static func fliesen(hell: Color, groesse := 0.5, nass := false) -> StandardMaterial3D:
	return _hole("fliesen%s%s%s" % [hell, groesse, nass], func():
		var n := 256
		var bild := Image.create(n, n, false, Image.FORMAT_RGBA8)
		var schmutz := rauschen(0.03, 4, 41)
		var zufall := RandomNumberGenerator.new()
		zufall.seed = 7
		var toene := []
		for i in 4:
			toene.append(hell.darkened(zufall.randf_range(0.0, 0.12)))
		for y in n:
			for x in n:
				var fuge := (x % 128) < 5 or (y % 128) < 5
				var feld := int(x / 128) + int(y / 128) * 2
				var c: Color = Color(0.17, 0.17, 0.16) if fuge else toene[feld % 4]
				var d := (schmutz.get_noise_2d(x, y) + 1.0) * 0.5
				bild.set_pixel(x, y, c.darkened(clampf(d - 0.45, 0.0, 0.5) * 0.7))
		bild.generate_mipmaps()
		var m := StandardMaterial3D.new()
		m.albedo_texture = ImageTexture.create_from_image(bild)
		m.roughness = 0.35 if not nass else 0.12
		m.metallic_specular = 0.55
		m.normal_enabled = true
		m.normal_texture = textur(rauschen(0.08, 3, 42), null, true, 256)
		m.normal_scale = 0.25
		_dreifach(m, 1.0 / (groesse * 2.0))
		return m)


static func farbe(f: Color, rauheit := 0.75) -> StandardMaterial3D:
	return _hole("farbe%s%s" % [f, rauheit], func():
		var m := StandardMaterial3D.new()
		m.albedo_color = f
		m.roughness = rauheit
		m.albedo_texture = textur(rauschen(0.05, 3, 31), verlauf([Color(0.78, 0.78, 0.78), Color.WHITE], [0.0, 1.0]), false, 256)
		_dreifach(m, 0.5)
		return m)


static func metall(f: Color, rauheit := 0.45, metallisch := 0.9) -> StandardMaterial3D:
	return _hole("metall%s%s%s" % [f, rauheit, metallisch], func():
		var m := StandardMaterial3D.new()
		m.albedo_color = f
		m.metallic = metallisch
		m.roughness = rauheit
		m.roughness_texture = textur(rauschen(0.04, 3, 51), verlauf([Color(0.7, 0.7, 0.7), Color.WHITE], [0.0, 1.0]), false, 256)
		_dreifach(m, 0.6)
		return m)


## Selbstleuchtend (Röhren, Lampen, Bildschirme). Energie lässt sich später pro Material ändern.
static func leucht(f: Color, energie := 5.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = f
	m.emission_enabled = true
	m.emission = f
	m.emission_energy_multiplier = energie
	return m


static func glas(f := Color(0.75, 0.85, 0.9, 0.18)) -> StandardMaterial3D:
	return _hole("glas%s" % f, func():
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = f
		m.roughness = 0.04
		m.metallic_specular = 0.9
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		return m)


## Leuchtende Flüssigkeit in den Labortanks.
static func fluessigkeit(f: Color, energie := 1.6) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(f.r, f.g, f.b, 0.55)
	m.emission_enabled = true
	m.emission = f
	m.emission_energy_multiplier = energie
	m.roughness = 0.1
	return m


static func dunkel() -> StandardMaterial3D:
	return _hole("dunkel", func():
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.008, 0.008, 0.01)
		m.roughness = 1.0
		return m)


static func warnstreifen() -> StandardMaterial3D:
	return _hole("warnstreifen", func():
		var bild := Image.create(128, 128, false, Image.FORMAT_RGBA8)
		for y in 128:
			for x in 128:
				var gelb := int(floor((x + y) / 32.0)) % 2 == 0
				bild.set_pixel(x, y, Color(0.78, 0.6, 0.08) if gelb else Color(0.05, 0.05, 0.05))
		bild.generate_mipmaps()
		var m := StandardMaterial3D.new()
		m.albedo_texture = ImageTexture.create_from_image(bild)
		m.roughness = 0.7
		_dreifach(m, 0.8)
		return m)


## Gitterrost für Bodengitter und Lüftungen: dunkles Metall mit Stegen (Alpha-Schere).
static func gitter() -> StandardMaterial3D:
	return _hole("gitter", func():
		var bild := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for y in 64:
			for x in 64:
				var steg := (x % 16) < 4 or (y % 16) < 3
				bild.set_pixel(x, y, Color(0.16, 0.16, 0.17, 1.0) if steg else Color(0, 0, 0, 0))
		bild.generate_mipmaps()
		var m := StandardMaterial3D.new()
		m.albedo_texture = ImageTexture.create_from_image(bild)
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.5
		m.metallic = 0.8
		m.roughness = 0.5
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		_dreifach(m, 1.5)
		return m)


# --- Bausteine für Texturen --------------------------------------------------------------------

static func rauschen(frequenz: float, oktaven: int, saat: int) -> FastNoiseLite:
	var r := FastNoiseLite.new()
	r.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	r.frequency = frequenz
	r.fractal_octaves = oktaven
	r.seed = saat
	return r


static func textur(r: FastNoiseLite, v: Gradient, normal := false, groesse := 512) -> NoiseTexture2D:
	var t := NoiseTexture2D.new()
	t.width = groesse
	t.height = groesse
	t.seamless = true
	t.noise = r
	t.color_ramp = v
	t.as_normal_map = normal
	t.bump_strength = 6.0
	t.generate_mipmaps = true
	return t


static func verlauf(farben: Array, punkte: Array) -> Gradient:
	var g := Gradient.new()
	g.colors = PackedColorArray(farben)
	g.offsets = PackedFloat32Array(punkte)
	return g


static func _dreifach(m: StandardMaterial3D, uv: float) -> void:
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE * uv
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
