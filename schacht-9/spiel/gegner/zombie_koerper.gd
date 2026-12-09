class_name ZombieKoerper
extends RefCounted
## Blockmänner: kantige Zombies aus Kästen mit Pixeltexturen, alles hier aus Code gebaut.
## Von den CC0-Modellen in assets/gegner/ kommen nur Skelett und Animationen; ihre Netze werden verworfen.
## Jeder Kasten („Teil“) hängt an genau einem Knochen und ist zugleich seine Trefferzone, damit Bild und Treffer übereinstimmen
## (einzige Ausnahme: der Halsstumpf im Kopf, Zone leer).
## Körper und Kopf sind je ein gehäutetes Netz (zwei Zeichenaufrufe pro Zombie); der Kopf kann bei einem Kopfschuss abfliegen.

const SKELETTE := {
	"schlank": "res://assets/gegner/zombie_basic.gltf",
	"schwer": "res://assets/gegner/zombie_chubby.gltf",
}
const SCHLEIFEN := ["Idle", "Idle_Attack", "Walk", "Run", "Run_Arms", "Crawl"]
const SHADER := preload("res://gegner/blockmann.gdshader")
const DICHTE := 44.0          ## Pixel pro Meter (vor der Skalierung) – grob genug für den Look der frühen 2000er
const ATLAS_BREITE := 128
const KOPF_TEILE := ["kopf", "helm", "muetze", "schirm"]

## Körperbau und Kleidung je Sorte. Maße in Metern vor der Skalierung (skala).
## oben: kittel, overall, uniform, hemd, unterhemd · aermel: lang, kurz, keine
const SORTEN := {
	"laborant": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.12, "bein": 0.16, "tiefe": 0.24,
		"haut": Color(0.55, 0.6, 0.5), "haare": Color(0.17, 0.12, 0.08), "augen": Color(1.0, 0.72, 0.25),
		"oben": "kittel", "aermel": "lang", "hose": Color(0.17, 0.17, 0.19), "schuhe": Color(0.08, 0.07, 0.07),
		"extras": ["brille"]},
	"arbeiter": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.125, "bein": 0.165, "tiefe": 0.25,
		"haut": Color(0.5, 0.55, 0.42), "haare": Color(0.27, 0.2, 0.13), "augen": Color(0.8, 1.0, 0.3),
		"oben": "overall", "aermel": "kurz", "hose": Color(0.74, 0.33, 0.07), "schuhe": Color(0.3, 0.2, 0.11),
		"extras": ["helm"]},
	"wachmann": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.125, "bein": 0.16, "tiefe": 0.25,
		"haut": Color(0.56, 0.51, 0.57), "haare": Color(0.07, 0.06, 0.06), "augen": Color(1.0, 0.25, 0.12),
		"oben": "uniform", "aermel": "lang", "hose": Color(0.1, 0.11, 0.15), "schuhe": Color(0.04, 0.04, 0.045),
		"extras": ["muetze", "guertel"]},
	"techniker": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.12, "bein": 0.16, "tiefe": 0.24,
		"haut": Color(0.6, 0.58, 0.44), "haare": Color(0.42, 0.4, 0.36), "augen": Color(1.0, 0.55, 0.18),
		"oben": "hemd", "aermel": "lang", "hose": Color(0.32, 0.25, 0.15), "schuhe": Color(0.2, 0.13, 0.08),
		"extras": ["werkzeuggurt"]},
	"koloss": {"skelett": "schwer", "skala": 1.2, "kopf": 0.36, "arm": 0.17, "bein": 0.21, "tiefe": 0.36,
		"haut": Color(0.5, 0.56, 0.46), "glatze": true, "augen": Color(1.0, 0.35, 0.08),
		"oben": "unterhemd", "aermel": "keine", "hose": Color(0.27, 0.27, 0.26), "schuhe": Color(0.12, 0.1, 0.08),
		"extras": ["bauch", "naht"]},
	# Spezialgegner (gegner/spezial/): kommen nicht über den Zufall, sondern nur über Spezialgegner.waehlen
	"lampenschlaeger": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.135, "bein": 0.165, "tiefe": 0.26,
		"haut": Color(0.47, 0.5, 0.44), "haare": Color(0.1, 0.08, 0.06), "augen": Color(1.0, 0.9, 0.55),
		"oben": "overall", "aermel": "lang", "hose": Color(0.2, 0.22, 0.24), "schuhe": Color(0.06, 0.06, 0.06),
		"extras": ["helm", "werkzeuggurt"]},
	"horcher": {"skelett": "schlank", "skala": 1.5, "kopf": 0.32, "arm": 0.11, "bein": 0.15, "tiefe": 0.22,
		"haut": Color(0.68, 0.7, 0.66), "glatze": true, "augen": Color(0.82, 0.86, 0.84),   # milchig: blind
		"oben": "kittel", "aermel": "lang", "hose": Color(0.6, 0.62, 0.62), "schuhe": Color(0.5, 0.5, 0.5),
		"extras": ["naht"]},
	"nachtwache": {"skelett": "schlank", "skala": 1.5, "kopf": 0.3, "arm": 0.13, "bein": 0.165, "tiefe": 0.26,
		"haut": Color(0.5, 0.48, 0.52), "haare": Color(0.05, 0.05, 0.05), "augen": Color(0.4, 0.85, 1.0),
		"oben": "uniform", "aermel": "lang", "hose": Color(0.06, 0.07, 0.09), "schuhe": Color(0.03, 0.03, 0.03),
		"extras": ["muetze", "guertel"]},
	"schreier": {"skelett": "schlank", "skala": 1.42, "kopf": 0.33, "arm": 0.1, "bein": 0.14, "tiefe": 0.2,
		"haut": Color(0.74, 0.68, 0.66), "glatze": true, "augen": Color(1.0, 0.1, 0.1),
		"oben": "unterhemd", "aermel": "keine", "hose": Color(0.3, 0.12, 0.12), "schuhe": Color(0.1, 0.05, 0.05)},
	"zerfaller": {"skelett": "schwer", "skala": 1.2, "kopf": 0.36, "arm": 0.18, "bein": 0.22, "tiefe": 0.38,
		"haut": Color(0.42, 0.55, 0.3), "glatze": true, "augen": Color(0.6, 1.0, 0.2),
		"oben": "unterhemd", "aermel": "keine", "hose": Color(0.22, 0.26, 0.18), "schuhe": Color(0.12, 0.1, 0.08),
		"extras": ["bauch", "naht"]},
	"splitter": {"skelett": "schlank", "skala": 1.5, "kopf": 0.32, "arm": 0.11, "bein": 0.14, "tiefe": 0.22,
		"haut": Color(0.42, 0.55, 0.3), "glatze": true, "augen": Color(0.6, 1.0, 0.2),
		"oben": "unterhemd", "aermel": "keine", "hose": Color(0.22, 0.26, 0.18), "schuhe": Color(0.12, 0.1, 0.08),
		"extras": ["naht"]},
	# Endboss des Run-Modus (gegner/boss/reaktorwesen.gd): ein Koloss mit glühendem Kern in der Brust
	"reaktorwesen": {"skelett": "schwer", "skala": 1.2, "kopf": 0.36, "arm": 0.19, "bein": 0.22, "tiefe": 0.4,
		"haut": Color(0.38, 0.5, 0.53), "glatze": true, "augen": Color(0.35, 0.95, 1.0), "kern": Color(0.35, 0.95, 1.0),
		"oben": "unterhemd", "aermel": "keine", "hose": Color(0.6, 0.5, 0.12), "schuhe": Color(0.1, 0.09, 0.08),
		"extras": ["bauch", "naht", "kern"]},
}
## Reihenfolge für Zufallswahl und Schießstand; der Koloss kommt seltener.
const VARIANTEN := ["laborant", "arbeiter", "wachmann", "techniker", "koloss"]
const GEWICHTE := [3.0, 3.0, 3.0, 3.0, 1.2]

## Seiten eines Kastens: Normale, u-Achse (Bild nach rechts) und v-Achse (Bild nach unten), jeweils im Kasten-Raum.
## Im Kasten-Raum zeigt +Z nach vorn, +Y nach oben (bei Gliedern: zur Wurzel hin) und +X zur linken Körperseite.
const SEITEN := {
	"vorne": [Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, -1, 0)],
	"hinten": [Vector3(0, 0, -1), Vector3(-1, 0, 0), Vector3(0, -1, 0)],
	"links": [Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, -1, 0)],
	"rechts": [Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, -1, 0)],
	"oben": [Vector3(0, 1, 0), Vector3(1, 0, 0), Vector3(0, 0, 1)],
	"unten": [Vector3(0, -1, 0), Vector3(1, 0, 0), Vector3(0, 0, -1)],
}

static var _szenen := {}
static var _bauten := {}


## Baut einen Blockmann der Sorte unter „eltern“ und gibt ihn zurück.
static func laden(eltern: Node3D, sorte: String) -> Blockfigur:
	if not SORTEN.has(sorte):
		sorte = VARIANTEN[0]
	var werte: Dictionary = SORTEN[sorte]
	var pfad: String = SKELETTE[werte.skelett]
	if not _szenen.has(pfad):
		_szenen[pfad] = load(pfad)
	var modell: Node3D = (_szenen[pfad] as PackedScene).instantiate()
	# die Netze des Vorlagenmodells braucht es nicht – nur Skelett und Animationen
	for netz in modell.find_children("*", "MeshInstance3D", true, false):
		netz.get_parent().remove_child(netz)
		netz.free()
	var skelett: Skeleton3D = modell.find_child("Skeleton3D", true, false)
	var anim: AnimationPlayer = modell.find_child("AnimationPlayer", true, false)
	if anim:
		for name in SCHLEIFEN:
			if anim.has_animation(name):
				anim.get_animation(name).loop_mode = Animation.LOOP_LINEAR
	var bau := bau_fuer(sorte, skelett)
	var figur := Blockfigur.new()
	figur.name = "Blockmann"
	figur.add_child(modell)
	figur.einrichten(sorte, bau, skelett, anim)
	eltern.add_child(figur)
	return figur


## Zufällige Sorte nach GEWICHTE.
static func zufall(z: RandomNumberGenerator) -> String:
	var summe := 0.0
	for g: float in GEWICHTE:
		summe += g
	var wurf := z.randf() * summe
	for i in VARIANTEN.size():
		wurf -= GEWICHTE[i]
		if wurf <= 0.0:
			return VARIANTEN[i]
	return VARIANTEN[-1]


static func zonen_schalten(liste: Array[Area3D], an: bool) -> void:
	for z in liste:
		z.set_deferred("monitorable", an)
		z.set_deferred("collision_layer", 4 if an else 0)


## Netze, Haut, Stoff und Teile einer Sorte – einmal gebaut, dann für alle Zombies dieser Sorte geteilt.
static func bau_fuer(sorte: String, skelett: Skeleton3D) -> Dictionary:
	if _bauten.has(sorte):
		return _bauten[sorte]
	var werte: Dictionary = SORTEN[sorte]
	var liste := teile(skelett, werte)
	var flaechen: Array[Dictionary] = []
	var groessen: Array[Vector2i] = []
	for i in liste.size():
		var t: Dictionary = liste[i]
		for seite: String in SEITEN:
			var achsen: Array = SEITEN[seite]
			var g: Vector3 = t.groesse
			var w := maxi(2, roundi(absf((achsen[1] as Vector3).dot(g)) * DICHTE))
			var h := maxi(2, roundi(absf((achsen[2] as Vector3).dot(g)) * DICHTE))
			flaechen.append({"teil": i, "seite": seite})
			groessen.append(Vector2i(w, h))
	var atlas := packen(groessen, ATLAS_BREITE)
	var orte: Array[Vector2i] = atlas.orte
	var format: Vector2i = atlas.groesse
	var bild := Image.create(format.x, format.y, false, Image.FORMAT_RGBA8)
	var leucht := Image.create(format.x, format.y, false, Image.FORMAT_RGBA8)
	bild.fill(Color(0.1, 0.1, 0.1))
	leucht.fill(Color.BLACK)
	var zufall_maler := RandomNumberGenerator.new()
	zufall_maler.seed = hash(sorte)
	for i in flaechen.size():
		var f: Dictionary = flaechen[i]
		var r := Rect2i(orte[i], groessen[i])
		Blockmaler.flaeche(bild, leucht, r, werte, liste[f.teil], f.seite, zufall_maler)
		f["rechteck"] = r
	bild.generate_mipmaps()
	leucht.generate_mipmaps()
	var stoff := ShaderMaterial.new()
	stoff.shader = SHADER
	stoff.set_shader_parameter("atlas", ImageTexture.create_from_image(bild))
	stoff.set_shader_parameter("leucht", ImageTexture.create_from_image(leucht))
	# Haut: ein Bindeglied pro benutztem Knochen, Ruhelage als Bindung – so fährt jeder Kasten starr mit seinem Knochen
	var haut := Skin.new()
	var bindung := {}
	for t: Dictionary in liste:
		if not bindung.has(t.knochen):
			bindung[t.knochen] = haut.get_bind_count()
			haut.add_named_bind(t.knochen, _ruhe(skelett, t.knochen).affine_inverse())
	var kopf_teil: Dictionary = liste[0]
	for t: Dictionary in liste:
		if t.art == "kopf":
			kopf_teil = t
	var skala: float = werte.skala
	var bau := {
		"teile": liste,
		"haut": haut,
		"stoff": stoff,
		"koerper": _netz(liste, flaechen, format, skelett, bindung, func(t: Dictionary) -> bool: return not t.art in KOPF_TEILE),
		"kopf": _netz(liste, flaechen, format, skelett, bindung, func(t: Dictionary) -> bool: return t.art in KOPF_TEILE),
		"kopf_frei": _netz(liste, flaechen, format, null, {}, func(t: Dictionary) -> bool: return t.art in KOPF_TEILE,
			kopf_teil.lage, skala),
		"kopf_knochen": kopf_teil.knochen,
		"kopf_lage": kopf_teil.lage,
		"kopf_groesse": (kopf_teil.groesse as Vector3) * skala,
		"skala": skala,
		"atlas": format,
	}
	for netz: ArrayMesh in [bau.koerper, bau.kopf, bau.kopf_frei]:
		if netz.get_surface_count() > 0:
			netz.surface_set_material(0, stoff)
	_bauten[sorte] = bau
	return bau


## Die Kästen eines Blockmanns aus der Ruhelage des Skeletts. Reine Rechnung, ohne Szene.
## Glieder laufen entlang ihres Knochens; Becken, Brust, Kopf und Schuhe stehen gerade in der Ruhelage.
static func teile(skelett: Skeleton3D, werte: Dictionary) -> Array[Dictionary]:
	var liste: Array[Dictionary] = []
	var bein: float = werte.bein
	var arm: float = werte.arm
	var k: float = werte.kopf
	var tiefe: float = werte.tiefe
	var extras: Array = werte.get("extras", [])
	var ul := _ort(skelett, "UpperLeg.L")
	var ab := _ort(skelett, "Abdomen")
	var ne := _ort(skelett, "Neck")
	var he := _ort(skelett, "Head")
	var ua := _ort(skelett, "UpperArm.L")
	# Kopf zuerst (Kopfschuss-Prüfungen finden ihn so als erste Kopfzone), gerade nach vorn, leicht vor dem Hals
	var hy := _ruhe(skelett, "Head").basis.orthonormalized().y
	hy = Vector3(0, hy.y, hy.z).normalized()
	var hz := Vector3.RIGHT.cross(hy)
	var kopf_basis := Basis(Vector3.RIGHT, hy, hz)
	var kopf_mitte := he + hy * (k * 0.42) + hz * (k * 0.06)
	liste.append(_gerade(skelett, "kopf", "Head", kopf_mitte, Vector3(k, k, k), kopf_basis, &"kopf"))
	# Halsstumpf: steckt unsichtbar im Kopf und zeigt sich erst, wenn der Kopf abgeschossen ist (keine eigene Zone)
	liste.append(_gerade(skelett, "stumpf", "Head", kopf_mitte - hy * (k * 0.4), Vector3(k * 0.5, k * 0.16, k * 0.5), kopf_basis, &""))
	if "helm" in extras:
		liste.append(_gerade(skelett, "helm", "Head", kopf_mitte + hy * (k * 0.56), Vector3(k * 1.12, k * 0.24, k * 1.12), kopf_basis, &"kopf"))
		liste.append(_gerade(skelett, "schirm", "Head", kopf_mitte + hy * (k * 0.46) + hz * (k * 0.62), Vector3(k * 1.12, k * 0.05, k * 0.22), kopf_basis, &"kopf"))
	if "muetze" in extras:
		liste.append(_gerade(skelett, "muetze", "Head", kopf_mitte + hy * (k * 0.56), Vector3(k * 1.04, k * 0.2, k * 1.04), kopf_basis, &"kopf"))
		liste.append(_gerade(skelett, "schirm", "Head", kopf_mitte + hy * (k * 0.43) + hz * (k * 0.6), Vector3(k * 0.9, k * 0.04, k * 0.26), kopf_basis, &"kopf"))
	# Becken: so breit wie beide Beine, vom Hüftgelenk bis zum Bauch
	var becken_unten := ul.y - bein * 0.45
	var becken_oben := ab.y + 0.02
	liste.append(_gerade(skelett, "becken", "Hips", Vector3(0, (becken_unten + becken_oben) * 0.5, (ul.z + ab.z) * 0.5),
		Vector3(2.0 * absf(ul.x) + bein, becken_oben - becken_unten, tiefe), Basis(), &"koerper"))
	# Brust: vom Bauch bis zum Hals, folgt der gebeugten Haltung
	var achse := (ne - ab).normalized()
	var vorne := Vector3.RIGHT.cross(achse)
	var brust_unten := ab - achse * 0.04
	var brust_oben := ne + achse * 0.03
	liste.append(_gerade(skelett, "brust", "Torso", (brust_unten + brust_oben) * 0.5,
		Vector3(2.0 * absf(ua.x) - arm * 0.2, brust_unten.distance_to(brust_oben), tiefe), Basis(Vector3.RIGHT, achse, vorne), &"koerper"))
	if "bauch" in extras:
		liste.append(_gerade(skelett, "bauch", "Abdomen", ab + Vector3(0, 0.03, tiefe * 0.32),
			Vector3(2.0 * absf(ua.x) - arm * 0.6, (ne.y - ab.y) * 0.55, tiefe * 0.9), Basis(), &"koerper"))
	for seite in ["L", "R"]:
		liste.append(_glied(skelett, "arm_o", "UpperArm." + seite, "LowerArm." + seite, arm, arm * 0.45, arm * 0.2, seite))
		liste.append(_glied(skelett, "arm_u", "LowerArm." + seite, "Middle1." + seite, arm * 0.92, arm * 0.2, arm * 0.75, seite))
		liste.append(_glied(skelett, "bein_o", "UpperLeg." + seite, "LowerLeg." + seite, bein, bein * 0.3, bein * 0.25, seite))
		liste.append(_glied(skelett, "bein_u", "LowerLeg." + seite, "Foot." + seite, bein * 0.94, 0.0, -bein * 0.1, seite))
		var fuss := _ort(skelett, "Foot." + seite)
		var schuh := _gerade(skelett, "schuh", "Foot." + seite, fuss + Vector3(0, bein * 0.3, bein * 0.35),
			Vector3(bein * 1.08, bein * 0.72, bein * 1.75), Basis(), &"glied")
		schuh["seite_lr"] = seite
		liste.append(schuh)
	return liste


## Verteilt Rechtecke zeilenweise auf einen Atlas (je 1 Pixel Rand gegen Ausbluten). Größe: Zweierpotenz.
static func packen(groessen: Array[Vector2i], breite: int) -> Dictionary:
	var reihenfolge := range(groessen.size())
	reihenfolge.sort_custom(func(a: int, b: int) -> bool:
		return groessen[a].y > groessen[b].y or (groessen[a].y == groessen[b].y and a < b))
	var orte: Array[Vector2i] = []
	orte.resize(groessen.size())
	var x := 0
	var y := 0
	var reihe := 0
	for i: int in reihenfolge:
		var g := groessen[i] + Vector2i(2, 2)
		if x + g.x > breite:
			x = 0
			y += reihe
			reihe = 0
		orte[i] = Vector2i(x + 1, y + 1)
		x += g.x
		reihe = maxi(reihe, g.y)
	var hoehe := 32
	while hoehe < y + reihe:
		hoehe *= 2
	return {"orte": orte, "groesse": Vector2i(breite, hoehe)}


# --- Bausteine -----------------------------------------------------------------------------------

static func _ruhe(skelett: Skeleton3D, knochen: String) -> Transform3D:
	return skelett.get_bone_global_rest(skelett.find_bone(knochen))


static func _ort(skelett: Skeleton3D, knochen: String) -> Vector3:
	return _ruhe(skelett, knochen).origin


## Kasten, der in der Ruhelage mit „basis“ ausgerichtet bei „mitte“ steht (Skelett-Raum) und am Knochen hängt.
static func _gerade(skelett: Skeleton3D, art: String, knochen: String, mitte: Vector3, groesse: Vector3, basis: Basis,
		zone: StringName) -> Dictionary:
	return {"art": art, "knochen": knochen, "zone": zone, "groesse": groesse, "seite_lr": "",
		"lage": _ruhe(skelett, knochen).affine_inverse() * Transform3D(basis, mitte)}


## Kasten entlang eines Knochens bis zum nächsten Gelenk. Gedreht, damit +Y zur Wurzel zeigt wie bei allen Kästen.
static func _glied(skelett: Skeleton3D, art: String, knochen: String, ende: String, dicke: float, vor: float, nach: float,
		seite: String) -> Dictionary:
	var laenge := _ort(skelett, knochen).distance_to(_ort(skelett, ende))
	var von := -vor
	var bis := laenge + nach
	return {"art": art, "knochen": knochen, "zone": &"glied", "seite_lr": seite,
		"groesse": Vector3(dicke, bis - von, dicke),
		"lage": Transform3D(Basis(Vector3.RIGHT, PI), Vector3(0, (von + bis) * 0.5, 0))}


## Ein Netz aus allen Teilen, die „auswahl“ annimmt. Mit Skelett: gehäutet im Skelett-Raum.
## Ohne Skelett: starr im Raum von „bezug“ (für den abfliegenden Kopf), mit „skala“ vergrößert.
static func _netz(liste: Array[Dictionary], flaechen: Array[Dictionary], atlas: Vector2i, skelett: Skeleton3D,
		bindung: Dictionary, auswahl: Callable, bezug := Transform3D.IDENTITY, skala := 1.0) -> ArrayMesh:
	var punkte := PackedVector3Array()
	var normalen := PackedVector3Array()
	var uvs := PackedVector2Array()
	var knochen := PackedInt32Array()
	var gewichte := PackedFloat32Array()
	var dreiecke := PackedInt32Array()
	for f: Dictionary in flaechen:
		var t: Dictionary = liste[f.teil]
		if not auswahl.call(t):
			continue
		var lage: Transform3D
		if skelett:
			lage = _ruhe(skelett, t.knochen) * (t.lage as Transform3D)
		else:
			lage = Transform3D(Basis.from_scale(Vector3.ONE * skala)) * bezug.affine_inverse() * (t.lage as Transform3D)
		var achsen: Array = SEITEN[f.seite]
		var n: Vector3 = achsen[0]
		var u: Vector3 = achsen[1]
		var v: Vector3 = achsen[2]
		var g: Vector3 = t.groesse
		var mitte := n * g * 0.5
		var hu := absf(u.dot(g)) * 0.5
		var hv := absf(v.dot(g)) * 0.5
		var r: Rect2i = f.rechteck
		var start := punkte.size()
		for ecke: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			punkte.append(lage * (mitte + u * hu * ecke.x + v * hv * ecke.y))
			normalen.append((lage.basis * n).normalized())
			var px := Vector2(r.position) + Vector2((ecke.x + 1.0) * 0.5 * r.size.x, (ecke.y + 1.0) * 0.5 * r.size.y)
			uvs.append(px / Vector2(atlas))
			if skelett:
				knochen.append_array([bindung[t.knochen], 0, 0, 0])
				gewichte.append_array([1.0, 0.0, 0.0, 0.0])
		# Godot zeichnet Dreiecke im Uhrzeigersinn (von vorn gesehen) als Vorderseite
		var a := punkte[start]
		var b := punkte[start + 1]
		var c := punkte[start + 2]
		var nach_aussen := (lage.basis * n)
		if (b - a).cross(c - a).dot(nach_aussen) > 0.0:
			dreiecke.append_array([start, start + 2, start + 1, start, start + 3, start + 2])
		else:
			dreiecke.append_array([start, start + 1, start + 2, start, start + 2, start + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = punkte
	arrays[Mesh.ARRAY_NORMAL] = normalen
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = dreiecke
	if skelett:
		arrays[Mesh.ARRAY_BONES] = knochen
		arrays[Mesh.ARRAY_WEIGHTS] = gewichte
	var netz := ArrayMesh.new()
	if not punkte.is_empty():
		netz.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return netz
