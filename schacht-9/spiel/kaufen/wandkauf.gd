class_name Wandkauf
extends Kaufpunkt
## Waffe an der Wand: eine Stahltafel mit der Waffe, ihrem leuchtenden Umriss, Name und Preis.
## E kauft die Waffe (in einen freien Platz, sonst ersetzt sie die Waffe in der Hand). Wer sie schon trägt,
## kauft für den halben Preis volle Munition. Ohne Konto (Zombie-Grube, Schießstand) ist alles umsonst:
## eine Waffenwand zum Ausprobieren.

const GRUPPE_WAND := &"wandkaeufe"
const BREITE := 1.25
const HOEHE := 0.62
const MITTE := 1.45        ## Höhe der Tafelmitte über dem Boden
const UMRISS := Color(0.95, 0.78, 0.42)

var waffe: WaffenDaten


## Waffenwand zum Ausprobieren: alle Waffen nebeneinander, umsonst (Zombie-Grube, Schießstand).
## mitte liegt auf der Wandlinie in Bodenhöhe, normale zeigt in den Raum.
static func waffenwand(wurzel: Node, mitte: Vector3, normale: Vector3, ebene := 1, maske := 0xFFFFF) -> Array[Wandkauf]:
	var tafeln: Array[Wandkauf] = []
	var rechts := (-normale).cross(Vector3.UP).normalized()
	var abstand := BREITE + 0.05
	# unten die normalen Waffen, darüber in einer zweiten Reihe die Sonderwaffen
	var reihen := [Arsenal.ALLE.filter(func(k: String): return not k in Arsenal.SONDER), Arsenal.SONDER]
	for r in reihen.size():
		var reihe: Array = reihen[r]
		for i in reihe.size():
			var versatz := (i - (reihe.size() - 1) / 2.0) * abstand
			var w := Wandkauf.new().fuer_waffe(Arsenal.daten(reihe[i]), null)
			wurzel.add_child(w)
			w.aufhaengen(mitte + rechts * versatz + Vector3(0, r * (HOEHE + 0.12), 0), normale, ebene, maske)
			tafeln.append(w)
	return tafeln


## Munition kostet die Hälfte des Waffenpreises, auf 50 gerundet.
static func munitionspreis(preis: int) -> int:
	return maxi(50, roundi(preis / 100.0) * 50)


func fuer_waffe(d: WaffenDaten, punkte: Konto) -> Wandkauf:
	waffe = d
	einrichten(d.name, d.preis if punkte else 0, punkte, 2.4)
	pruefung = _pruefen
	benutzt.connect(_gekauft)
	add_to_group(GRUPPE_WAND)
	return self


## Text und Preis hängen davon ab, ob der Spieler die Waffe schon trägt.
func vorbereiten(sp: Spieler) -> void:
	var hat := sp != null and sp.arsenal != null and sp.arsenal.hat(waffe)
	if konto == null:
		text = ("Munition: %s" if hat else "%s nehmen") % waffe.name
		kosten = 0
	else:
		text = ("Munition: %s" if hat else "%s kaufen") % waffe.name
		kosten = munitionspreis(waffe.preis) if hat else waffe.preis


func _pruefen(sp: Spieler) -> String:
	if sp == null or sp.arsenal == null:
		return ""
	var w := sp.arsenal.waffe_mit(waffe)
	if w and w.munition_voll() and w.magazin.inhalt >= w.magazin.groesse:
		return "Munition ist voll"
	return ""


func _gekauft(sp: Spieler) -> void:
	sp.arsenal.geben(waffe)
	if is_inside_tree():
		Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)


## Hängt die Tafel an eine Wand. boden = Punkt auf der Wandlinie in Bodenhöhe, normale zeigt in den Raum.
## ebene = Render-Ebene des Bereichs, maske = welche Ebenen die kleine Lampe über der Tafel beleuchtet.
func aufhaengen(boden: Vector3, normale: Vector3, ebene := 1, maske := 0xFFFFF) -> void:
	position = boden + normale * 0.04 + Vector3(0, MITTE, 0)
	rotation.y = atan2(normale.x, normale.z)   # lokales +Z zeigt in den Raum
	var stahl := StandardMaterial3D.new()
	stahl.albedo_color = Color(0.13, 0.14, 0.14)
	stahl.metallic = 0.7
	stahl.roughness = 0.55
	_kasten(Vector3(BREITE, HOEHE, 0.04), Vector3.ZERO, stahl, ebene)
	var kante := StandardMaterial3D.new()
	kante.albedo_color = Color(0.55, 0.42, 0.12)
	kante.metallic = 0.5
	kante.roughness = 0.5
	for y in [-1.0, 1.0]:
		_kasten(Vector3(BREITE + 0.04, 0.025, 0.05), Vector3(0, y * HOEHE / 2.0, 0.005), kante, ebene)
	for x in [-1.0, 1.0]:
		_kasten(Vector3(0.025, HOEHE, 0.05), Vector3(x * BREITE / 2.0, 0, 0.005), kante, ebene)
	if waffe.sonder != "" or (waffe.modell != "" and ResourceLoader.exists(waffe.modell)):
		var modell := Waffe.modell_von(waffe)
		var umriss := Waffe.modell_von(waffe)
		var box := Bau.umriss(modell)
		var s := minf(waffe.skala * 1.7, minf(BREITE * 0.88 / maxf(box.size.x, 0.01), HOEHE * 0.72 / maxf(box.size.y, 0.01)))
		var mitte := box.get_center() * s
		modell.scale = Vector3.ONE * s
		modell.position = Vector3(-mitte.x, 0.045 - mitte.y, 0.07)
		add_child(modell)
		Waffe.materialien(modell)
		# leuchtender Umriss: dieselbe Waffe etwas größer und flach eingefärbt dahinter
		var leuchten := StandardMaterial3D.new()
		leuchten.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		leuchten.albedo_color = UMRISS
		umriss.scale = Vector3(s * 1.045, s * 1.09, s * 0.2)
		umriss.position = modell.position + Vector3(-box.get_center().x * s * 0.045, -box.get_center().y * s * 0.09, -0.045)
		add_child(umriss)
		for netz in umriss.find_children("*", "MeshInstance3D", true, false):
			var mi := netz as MeshInstance3D
			mi.material_override = leuchten
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mi.layers = ebene
		for netz in modell.find_children("*", "MeshInstance3D", true, false):
			(netz as MeshInstance3D).layers = ebene
	var schrift := Label3D.new()
	schrift.text = waffe.name.to_upper() + ("  ·  %d" % waffe.preis if konto else "")
	schrift.font_size = 64
	schrift.pixel_size = 0.0011
	schrift.modulate = Color(0.95, 0.88, 0.7, 0.9)
	schrift.outline_size = 0
	schrift.position = Vector3(0, -HOEHE / 2.0 + 0.055, 0.03)
	schrift.layers = ebene
	schrift.shaded = true
	schrift.double_sided = false
	add_child(schrift)
	var l := OmniLight3D.new()
	l.position = Vector3(0, HOEHE / 2.0 + 0.3, 0.5)
	l.light_color = Color(1.0, 0.86, 0.62)
	l.light_energy = 0.9
	l.omni_range = 1.9
	l.light_cull_mask = maske
	l.shadow_enabled = false
	Bau.ausblenden(l, 18.0)
	add_child(l)


func _kasten(groesse: Vector3, ort: Vector3, stoff: Material, ebene: int) -> void:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	box.material = stoff
	netz.mesh = box
	netz.position = ort
	netz.layers = ebene
	add_child(netz)
