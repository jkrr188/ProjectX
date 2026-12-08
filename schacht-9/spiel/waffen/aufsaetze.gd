class_name Aufsaetze
extends RefCounted
## Aufsätze von der Werkbank: welche es gibt, an welche Waffe sie passen und wie sie die Werte ändern.
## Standardwaffen haben sechs Plätze mit höchstens einem Aufsatz je Platz.
## Die Werte einer Waffe mit Aufsätzen sind eine Kopie ihrer WaffenDaten (werte()); die Daten selbst bleiben unverändert.
## Wie die Aufsätze aussehen, baut modell() aus Kästen und Zylindern (in Metern, Lauf zeigt nach -Z).

const PLAETZE := ["optik", "lauf", "unterlauf", "magazin", "schaft", "abzug"]
const PLATZ_NAMEN := {"optik": "Optik", "lauf": "Lauf", "unterlauf": "Unterlauf", "magazin": "Magazin", "schaft": "Schaft",
	"abzug": "Abzug"}

## Reihenfolge = Reihenfolge an der Werkbank und im Waffeneditor (nach Plätzen geordnet).
## Mit Läufen, Magazinen, Schäften und Abzügen lässt sich eine Waffe umbauen: die Maschinenpistole mit schwerem Lauf,
## Präzisionsschaft und Feinabzug zum Gewehr, das Sturmgewehr mit Kurzlauf, Klappschaft und Schnellabzug fast zur MP.
const ALLE := {
	"rotpunkt": {"name": "Rotpunktvisier", "platz": "optik", "preis": 500, "info": "ruhiger zielen"},
	"holo": {"name": "Holovisier", "platz": "optik", "preis": 750, "info": "genauer zielen, auch aus der Hüfte"},
	"zielfernrohr": {"name": "Zielfernrohr", "platz": "optik", "preis": 1000, "info": "vergrößert stark, weit tödlich"},
	"schalldaempfer": {"name": "Schalldämpfer", "platz": "lauf", "preis": 750, "info": "Zombies hören Schüsse kaum"},
	"langer_lauf": {"name": "Langer Lauf", "platz": "lauf", "preis": 750, "info": "mehr Schaden und Reichweite"},
	"kurzlauf": {"name": "Kurzlauf", "platz": "lauf", "preis": 500, "info": "handlich aus der Hüfte, kürzere Reichweite"},
	"praezisionslauf": {"name": "Präzisionslauf", "platz": "lauf", "preis": 1000, "info": "trifft genau, auch auf Distanz"},
	"schwerer_lauf": {"name": "Schwerer Lauf", "platz": "lauf", "preis": 1250, "info": "viel mehr Schaden, langsamer"},
	"griff": {"name": "Griff", "platz": "unterlauf", "preis": 500, "info": "weniger Rückstoß"},
	"laser": {"name": "Laser", "platz": "unterlauf", "preis": 750, "info": "trifft aus der Hüfte"},
	"magazin_gross": {"name": "Großes Magazin", "platz": "magazin", "preis": 1000, "info": "anderthalbmal so viel Schuss"},
	"trommel": {"name": "Trommelmagazin", "platz": "magazin", "preis": 1500, "info": "75 Schuss, lädt langsam"},
	"schnellwechsel": {"name": "Schnellwechsel", "platz": "magazin", "preis": 750, "info": "lädt viel schneller nach"},
	"gurt": {"name": "Munitionsgurt", "platz": "magazin", "preis": 2000, "info": "100 Schuss Dauerfeuer"},
	"klappschaft": {"name": "Klappschaft", "platz": "schaft", "preis": 500, "info": "wendig, schneller im Ziel"},
	"praezisionsschaft": {"name": "Präzisionsschaft", "platz": "schaft", "preis": 750, "info": "ruhig, kaum Rückstoß"},
	"schnellabzug": {"name": "Schnellabzug", "platz": "abzug", "preis": 1000, "info": "schießt deutlich schneller"},
	"feinabzug": {"name": "Feinabzug", "platz": "abzug", "preis": 1000, "info": "Einzelfeuer, viel mehr Schaden"},
}

## Wie weit ein Lauf-Aufsatz über die Mündung ragt (Meter in der Hand); die Mündung wandert mit.
const LAUF_LAENGE := {"schalldaempfer": 0.13, "langer_lauf": 0.075, "kurzlauf": 0.0, "praezisionslauf": 0.1, "schwerer_lauf": 0.09}

const FOV_ZIELFERNROHR := 15.0
const FOV_ROTPUNKT := 42.0
const SCHUSSKLANG_GEDAEMPFT := "gedaempft"
const ROT := Color(1.0, 0.12, 0.08)


static func name_von(id: String) -> String:
	return ALLE[id].name if ALLE.has(id) else id


static func platz_von(id: String) -> String:
	return ALLE[id].platz if ALLE.has(id) else ""


static func preis_von(id: String) -> int:
	return ALLE[id].preis if ALLE.has(id) else 0


## Passt der Aufsatz an diese Waffe? Grund als Text ("" = passt).
static func passt(id: String, d: WaffenDaten) -> String:
	if d == null or not ALLE.has(id):
		return "Keine Waffe"
	var kennung := Arsenal.kennung(d)
	if kennung in Arsenal.SONDER:
		return "Eigenes Rohrpost-System"
	var lang := d.art in ["mp", "gewehr"]
	match id:
		"zielfernrohr":
			if d.art != "gewehr" and kennung != "revolver":
				return "Nur für Gewehr und Revolver"
		"griff":
			if d.art == "pistole":
				return "Nicht für Pistolen"
		"magazin_gross", "schalldaempfer", "schnellwechsel", "trommel":
			if kennung in ["doppelflinte", "revolver"]:
				return "Passt nicht an %s" % d.name
		"gurt":
			if not lang:
				return "Nur für MP und Gewehr"
		"klappschaft", "praezisionsschaft":
			if d.art == "pistole":
				return "Nicht für Pistolen"
		"schnellabzug":
			if kennung == "doppelflinte":
				return "Passt nicht an %s" % d.name
	return ""


## Setzt einen Aufsatz in seinen Platz; ein Aufsatz, der dort schon saß, fliegt raus.
static func einsetzen(liste: Array, id: String) -> Array[String]:
	var neu: Array[String] = []
	var platz := platz_von(id)
	for a: String in liste:
		if platz_von(a) != platz:
			neu.append(a)
	neu.append(id)
	return neu


## Größeres Magazin: anderthalbmal so viel, mindestens zwei Schuss mehr.
static func grosses_magazin(n: int) -> int:
	return maxi(ceili(n * 1.5), n + 2)


## Die Werte einer Waffe mit diesen Aufsätzen (Kopie; ohne Aufsätze gleich den Daten).
static func werte(d: WaffenDaten, liste: Array) -> WaffenDaten:
	var w := d.duplicate() as WaffenDaten
	for id: String in liste:
		match id:
			"rotpunkt":
				w.streuung_visier *= 0.65
				w.rueckstoss_hoch *= 0.9
				w.fov_visier = FOV_ROTPUNKT
			"holo":
				w.streuung_visier *= 0.5
				w.streuung_huefte *= 0.85
				w.fov_visier = FOV_ROTPUNKT
			"zielfernrohr":
				w.streuung_visier *= 0.15
				w.reichweite_voll *= 2.0
				w.reichweite_null *= 1.6
				w.fov_visier = FOV_ZIELFERNROHR
			"schalldaempfer":
				w.schaden *= 0.9
				w.klang = SCHUSSKLANG_GEDAEMPFT
			"langer_lauf":
				w.schaden *= 1.15
				w.reichweite_voll *= 1.4
				w.reichweite_null *= 1.3
				w.schrot_streuung *= 0.75
			"griff":
				w.rueckstoss_hoch *= 0.6
				w.rueckstoss_seite *= 0.5
			"laser":
				w.streuung_huefte *= 0.5
			"magazin_gross":
				_magazin(w, d, grosses_magazin(d.magazin), 1.0 if d.einzeln_laden else 1.12)
			"trommel":
				_magazin(w, d, maxi(roundi(d.magazin * 2.5), d.magazin + 6), 1.0 if d.einzeln_laden else 1.6)
			"gurt":
				_magazin(w, d, maxi(100, d.magazin * 3), 2.2)
				w.feuerrate *= 1.1
				w.halbautomatisch = false
			"schnellwechsel":
				w.nachladezeit *= 0.6
			"kurzlauf":
				w.streuung_huefte *= 0.75
				w.schaden *= 0.9
				w.reichweite_voll *= 0.7
				w.reichweite_null *= 0.75
				w.feuerrate *= 1.08
			"praezisionslauf":
				w.streuung_visier *= 0.55
				w.streuung_huefte *= 0.9
				w.reichweite_voll *= 1.5
				w.reichweite_null *= 1.3
				w.schrot_streuung *= 0.6
			"schwerer_lauf":
				w.schaden *= 1.35
				w.feuerrate *= 0.8
				w.reichweite_voll *= 1.4
				w.reichweite_null *= 1.4
				w.rueckstoss_hoch *= 1.2
			"klappschaft":
				w.streuung_huefte *= 0.75
				w.rueckstoss_hoch *= 1.15
				w.rueckstoss_seite *= 1.15
			"praezisionsschaft":
				w.rueckstoss_hoch *= 0.6
				w.rueckstoss_seite *= 0.6
				w.streuung_visier *= 0.75
			"schnellabzug":
				w.feuerrate *= 1.35
				w.rueckstoss_seite *= 1.15
			"feinabzug":
				w.halbautomatisch = true
				w.schaden *= 1.3
				w.kopf_faktor *= 1.2
				w.streuung_visier *= 0.7
	return w


static func _magazin(w: WaffenDaten, d: WaffenDaten, groesse: int, nachladen: float) -> void:
	w.magazin = groesse
	w.reserve = d.reserve + (groesse - d.magazin) * 3
	w.nachladezeit *= nachladen


## Wie weit Zombies einen Schuss hören.
static func hoerweite(liste: Array) -> float:
	return Tarnung.LAERM_GEDAEMPFT if liste.has("schalldaempfer") else Tarnung.LAERM_SCHUSS


# --- Aussehen ------------------------------------------------------------------------------------

## Modell eines Aufsatzes in Metern, Ursprung am Befestigungspunkt, Lauf nach -Z.
## Optiken sitzen mit der Unterkante auf y = 0, Lauf-Aufsätze beginnen bei z = 0 und reichen nach vorn,
## Unterlauf und Magazin hängen nach unten. ebene = Render-Ebene der Netze.
static func modell(id: String, ebene := 1) -> Node3D:
	var n := Node3D.new()
	n.name = id
	var schwarz := _stoff(Color(0.06, 0.06, 0.065), 0.55, 0.5)
	var stahl := _stoff(Color(0.2, 0.21, 0.22), 0.4, 0.85)
	match id:
		"rotpunkt", "holo":
			var breit := 0.034 if id == "rotpunkt" else 0.044
			var hoch := 0.03 if id == "rotpunkt" else 0.036
			var tief := 0.03 if id == "rotpunkt" else 0.05
			_kasten(n, Vector3(breit * 0.8, 0.008, tief), Vector3(0, 0.004, 0), schwarz, ebene)
			for x in [-1.0, 1.0]:
				_kasten(n, Vector3(0.005, hoch, tief * 0.6), Vector3(x * (breit / 2.0 - 0.0025), hoch / 2.0 + 0.004, 0), schwarz, ebene)
			_kasten(n, Vector3(breit, 0.006, tief * 0.6), Vector3(0, hoch + 0.004, 0), schwarz, ebene)
			var glas := StandardMaterial3D.new()
			glas.albedo_color = Color(0.4, 0.8, 0.6, 0.12)
			glas.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			glas.metallic_specular = 1.0
			glas.roughness = 0.05
			_kasten(n, Vector3(breit - 0.01, hoch - 0.004, 0.001), Vector3(0, hoch / 2.0 + 0.006, -tief * 0.25), glas, ebene, false)
			var punkt := MeshInstance3D.new()
			var quad := QuadMesh.new()
			quad.size = Vector2.ONE * (0.0016 if id == "rotpunkt" else 0.006)
			var leucht := StandardMaterial3D.new()
			leucht.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			leucht.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			leucht.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			leucht.albedo_color = ROT
			leucht.albedo_texture = _ring_textur() if id == "holo" else _punkt_textur()
			leucht.no_depth_test = true
			leucht.render_priority = 2
			quad.material = leucht
			punkt.mesh = quad
			punkt.position = Vector3(0, hoch / 2.0 + 0.006, -tief * 0.25 - 0.001)
			punkt.layers = ebene
			punkt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			punkt.name = "Punkt"
			n.add_child(punkt)
		"zielfernrohr":
			_rohr(n, 0.017, 0.17, Vector3(0, 0.03, 0), schwarz, ebene)
			_rohr(n, 0.022, 0.04, Vector3(0, 0.03, -0.075), schwarz, ebene)
			_rohr(n, 0.02, 0.03, Vector3(0, 0.03, 0.07), schwarz, ebene)
			for z in [-0.035, 0.035]:
				_kasten(n, Vector3(0.016, 0.016, 0.012), Vector3(0, 0.008, z), stahl, ebene)
			var linse := _stoff(Color(0.15, 0.3, 0.45), 0.05, 0.6)
			_kasten(n, Vector3(0.03, 0.03, 0.002), Vector3(0, 0.03, -0.096), linse, ebene)
		"schalldaempfer":
			_rohr(n, 0.016, 0.13, Vector3(0, 0, -0.065), schwarz, ebene)
			_rohr(n, 0.017, 0.012, Vector3(0, 0, -0.128), stahl, ebene)
		"langer_lauf":
			_rohr(n, 0.008, 0.075, Vector3(0, 0, -0.0375), stahl, ebene)
			_rohr(n, 0.011, 0.016, Vector3(0, 0, -0.07), stahl, ebene)
		"griff":
			_kasten(n, Vector3(0.016, 0.008, 0.04), Vector3(0, -0.004, 0), stahl, ebene)
			_rohr(n, 0.011, 0.06, Vector3(0, -0.035, 0), schwarz, ebene, Vector3.UP)
		"laser":
			_kasten(n, Vector3(0.018, 0.02, 0.045), Vector3(0, -0.01, 0), schwarz, ebene)
			var lampe := StandardMaterial3D.new()
			lampe.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			lampe.albedo_color = ROT * 2.0
			_kasten(n, Vector3(0.008, 0.008, 0.002), Vector3(0, -0.01, -0.023), lampe, ebene, false)
		"kurzlauf":
			_rohr(n, 0.016, 0.02, Vector3(0, 0, -0.01), schwarz, ebene)
			_rohr(n, 0.019, 0.006, Vector3(0, 0, -0.02), stahl, ebene)
		"praezisionslauf":
			_rohr(n, 0.007, 0.1, Vector3(0, 0, -0.05), stahl, ebene)
			for z in [-0.03, -0.055, -0.08]:
				_rohr(n, 0.009, 0.006, Vector3(0, 0, z), schwarz, ebene)
		"schwerer_lauf":
			_rohr(n, 0.013, 0.09, Vector3(0, 0, -0.045), stahl, ebene)
			_kasten(n, Vector3(0.03, 0.012, 0.03), Vector3(0, 0.004, -0.08), schwarz, ebene)
		"magazin_gross":
			_kasten(n, Vector3(0.022, 0.075, 0.034), Vector3(0, -0.0375, 0), stahl, ebene)
			_kasten(n, Vector3(0.026, 0.01, 0.038), Vector3(0, -0.075, 0), schwarz, ebene)
		"trommel":
			_kasten(n, Vector3(0.02, 0.03, 0.03), Vector3(0, -0.015, 0), stahl, ebene)
			_rohr(n, 0.045, 0.035, Vector3(0, -0.06, 0), schwarz, ebene, Vector3.RIGHT)
		"schnellwechsel":
			for x in [-0.013, 0.013]:
				_kasten(n, Vector3(0.022, 0.06, 0.032), Vector3(x, -0.03, 0), stahl, ebene)
			_kasten(n, Vector3(0.05, 0.012, 0.036), Vector3(0, -0.03, 0), _stoff(Color(0.5, 0.42, 0.1), 0.7, 0.0), ebene)
		"gurt":
			_kasten(n, Vector3(0.05, 0.06, 0.07), Vector3(0.012, -0.035, 0), _stoff(Color(0.2, 0.24, 0.14), 0.7, 0.2), ebene)
			for i in 5:
				_rohr(n, 0.004, 0.03, Vector3(-0.02, -0.01 - i * 0.012, 0), _stoff(Color(0.75, 0.55, 0.2), 0.3, 0.9), ebene, Vector3.RIGHT)
		"klappschaft":
			for y in [0.0, -0.035]:
				_kasten(n, Vector3(0.008, 0.008, 0.12), Vector3(0, y, 0.06), stahl, ebene)
			_kasten(n, Vector3(0.012, 0.05, 0.012), Vector3(0, -0.0175, 0.12), schwarz, ebene)
		"praezisionsschaft":
			_kasten(n, Vector3(0.024, 0.045, 0.13), Vector3(0, -0.012, 0.065), schwarz, ebene)
			_kasten(n, Vector3(0.026, 0.06, 0.02), Vector3(0, -0.02, 0.13), stahl, ebene)
			_kasten(n, Vector3(0.018, 0.012, 0.06), Vector3(0, 0.016, 0.06), stahl, ebene)
		"schnellabzug", "feinabzug":
			var farbe := Color(0.8, 0.2, 0.08) if id == "schnellabzug" else Color(0.75, 0.6, 0.15)
			_kasten(n, Vector3(0.006, 0.022, 0.008), Vector3(0, -0.011, 0), _stoff(farbe, 0.4, 0.8), ebene)
			_kasten(n, Vector3(0.012, 0.004, 0.04), Vector3(0, -0.024, 0.005), stahl, ebene)
	return n


static func _stoff(farbe: Color, rauh: float, metall: float) -> StandardMaterial3D:
	var s := StandardMaterial3D.new()
	s.albedo_color = farbe
	s.roughness = rauh
	s.metallic = metall
	s.rim_enabled = true
	s.rim = 0.15
	return s


static func _kasten(n: Node3D, groesse: Vector3, ort: Vector3, stoff: Material, ebene: int, schatten := true) -> void:
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = groesse
	b.material = stoff
	m.mesh = b
	m.position = ort
	m.layers = ebene
	if not schatten:
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.add_child(m)


## Zylinder entlang Z (Lauf), X (achse RIGHT) oder Y (achse UP).
static func _rohr(n: Node3D, radius: float, laenge: float, ort: Vector3, stoff: Material, ebene: int, achse := Vector3.FORWARD) -> void:
	var m := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = radius
	z.bottom_radius = radius
	z.height = laenge
	z.radial_segments = 12
	z.rings = 1
	z.material = stoff
	m.mesh = z
	m.position = ort
	if achse == Vector3.RIGHT:
		m.rotation.z = PI / 2.0
	elif achse != Vector3.UP:
		m.rotation.x = PI / 2.0
	m.layers = ebene
	n.add_child(m)


static func _punkt_textur() -> Texture2D:
	return _textur(func(d: float) -> float: return 1.0 - smoothstep(0.35, 1.0, d))


static func _ring_textur() -> Texture2D:
	return _textur(func(d: float) -> float:
		return maxf(1.0 - smoothstep(0.03, 0.09, absf(d - 0.85)), 1.0 - smoothstep(0.04, 0.1, d)))


static func _textur(form: Callable) -> Texture2D:
	var bild := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var d := Vector2(x - 31.5, y - 31.5).length() / 32.0
			bild.set_pixel(x, y, Color(1, 1, 1, clampf(form.call(d), 0.0, 1.0)))
	return ImageTexture.create_from_image(bild)
