class_name Resonanzkammer
extends Node3D
## Die Resonanzkammer: Ein Ring aus Säulen um einen leuchtenden Kern, davor ein Pult mit sechs Kristallen, einer pro
## Resonanz (Resonanzwahl). Wer einen wählt, legt die Waffe in die Kammer: Sie schwebt im Kern, es summt und blitzt in
## der Farbe der Resonanz, nach DAUER Sekunden kommt sie aufgeladen zurück (Waffe.resonanz_setzen).
## Im Bunker läuft sie nur mit Strom (strom_da). Lokales +Z zeigt zum Spieler.

signal fertig(waffe: Waffe)

const DAUER := 3.2
const RUHE_FARBE := Color(0.55, 0.6, 0.75)

var wahlen: Array[Resonanzwahl] = []
var beschaeftigt := false
var strom_da: Callable          ## gibt true zurück, wenn Strom da ist; ungesetzt = immer
var _kern: MeshInstance3D
var _kern_stoff: StandardMaterial3D
var _licht: OmniLight3D
var _summen: AudioStreamPlayer3D
var _auflade_tween: Tween
var _schwebe: Node3D


func aufstellen(bau: Bau, ort: Vector3, blick: Vector3, konto: Konto, ebene := 1, maske := 0xFFFFF) -> void:
	var dreh := atan2(blick.x, blick.z)
	position = ort
	rotation.y = dreh
	var b := Basis(Vector3.UP, dreh)
	var stahl := Stoffe.metall(Color(0.18, 0.19, 0.21), 0.4, 0.85)
	var messing := Stoffe.metall(Color(0.55, 0.42, 0.18), 0.35, 0.9)
	# Sockel und Deckel, fest (Zombies laufen außen herum)
	bau.zylinder(ort + Vector3(0, 0.15, 0), 1.25, 0.3, stahl, Vector3.UP, true, 24)
	bau.zylinder(ort + Vector3(0, 0.34, 0), 0.9, 0.08, messing, Vector3.UP, false, 24)
	bau.zylinder(ort + Vector3(0, 3.0, 0), 1.25, 0.35, stahl, Vector3.UP, false, 24)
	bau.zylinder(ort + Vector3(0, 2.8, 0), 0.9, 0.06, messing, Vector3.UP, false, 24)
	for i in 6:
		var w := TAU * (i + 0.5) / 6.0
		var o := Vector3(sin(w), 0, cos(w)) * 1.05
		bau.block(ort + o + Vector3(0, 1.6, 0), Vector3(0.14, 2.6, 0.14), stahl, true, rad_to_deg(w))
		bau.block(ort + o * 0.97 + Vector3(0, 1.6, 0), Vector3(0.05, 2.3, 0.05), messing, false, rad_to_deg(w))
	# Kern: leuchtende Säule in der Mitte, darin schwebt später die Waffe
	_kern_stoff = StandardMaterial3D.new()
	_kern_stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_kern_stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_kern_stoff.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_kern_stoff.albedo_color = Color(RUHE_FARBE, 0.12)
	_kern = MeshInstance3D.new()
	var saeule := CylinderMesh.new()
	saeule.top_radius = 0.55
	saeule.bottom_radius = 0.55
	saeule.height = 2.4
	saeule.material = _kern_stoff
	_kern.mesh = saeule
	_kern.position = Vector3(0, 1.6, 0)
	_kern.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_kern.layers = ebene
	add_child(_kern)
	_licht = OmniLight3D.new()
	_licht.position = Vector3(0, 1.6, 0)
	_licht.light_color = RUHE_FARBE
	_licht.light_energy = 0.6
	_licht.omni_range = 4.5
	_licht.light_volumetric_fog_energy = 2.0
	_licht.light_cull_mask = maske
	_licht.shadow_enabled = false
	Bau.ausblenden(_licht, 30.0)
	add_child(_licht)
	# Pult vor der Kammer, leicht schräg, darauf die sechs Kristalle
	var pult := Vector3(0, 0, 1.75)
	bau.block(ort + b * (pult + Vector3(0, 0.5, 0)), Vector3(2.2, 1.0, 0.5), stahl, true, rad_to_deg(dreh))
	bau.block(ort + b * (pult + Vector3(0, 1.03, -0.02)), Vector3(2.3, 0.06, 0.6), messing, false, rad_to_deg(dreh))
	var arten := Resonanz.ARTEN.keys()
	for i in arten.size():
		var art: String = arten[i]
		var x := (i - (arten.size() - 1) / 2.0) * 0.36
		var ort_k := pult + Vector3(x, 1.06, 0.0)
		var kristall := MeshInstance3D.new()
		var prisma := PrismMesh.new()
		prisma.size = Vector3(0.12, 0.26, 0.12)
		var leucht := StandardMaterial3D.new()
		leucht.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		leucht.albedo_color = Resonanz.farbe_von(art) * 1.3
		prisma.material = leucht
		kristall.mesh = prisma
		kristall.position = ort_k + Vector3(0, 0.13, 0)
		kristall.layers = ebene
		kristall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(kristall)
		var schrift := Label3D.new()
		schrift.text = Resonanz.name_von(art)
		schrift.font_size = 40
		schrift.pixel_size = 0.0011
		schrift.modulate = Resonanz.farbe_von(art).lerp(Color.WHITE, 0.4)
		schrift.outline_size = 0
		schrift.position = ort_k + Vector3(0, -0.06, 0.26)
		schrift.rotation.x = -0.5
		schrift.layers = ebene
		schrift.shaded = false
		schrift.double_sided = false
		add_child(schrift)
		var k := Resonanzwahl.new().fuer_resonanz(art, self, konto)
		k.position = ort_k + Vector3(0, 0.15, 0)
		add_child(k)
		wahlen.append(k)
	var schild := Label3D.new()
	schild.text = "RESONANZKAMMER"
	schild.font_size = 96
	schild.pixel_size = 0.004
	schild.modulate = Color(0.85, 0.82, 0.72, 0.85)
	schild.outline_size = 0
	schild.position = Vector3(0, 3.45, 0.9)
	schild.layers = ebene
	schild.double_sided = false
	add_child(schild)
	_summen = AudioStreamPlayer3D.new()
	_summen.position = Vector3(0, 1.5, 0)
	_summen.stream = Klang.schleife("res://assets/klang/forceField_000.ogg")
	_summen.volume_db = -14.0
	_summen.unit_size = 3.0
	_summen.max_distance = 20.0
	_summen.bus = &"Raum"
	add_child(_summen)


## Warum es gerade nicht geht ("" = geht).
func hindernis_fuer(w: Waffe, stufe: int) -> String:
	if strom_da.is_valid() and not strom_da.call():
		return "Kein Strom"
	if beschaeftigt:
		return "Die Kammer arbeitet"
	if stufe <= 0:
		return "Schon höchste Stufe"
	if w.in_kammer:
		return "Liegt schon in der Kammer"
	return ""


## Die Show: Waffe verschwindet aus der Hand, schwebt im Kern, Summen und Blitze, dann aufgeladen zurück.
func aufladen(sp: Spieler, art: String, stufe: int) -> void:
	var w := sp.waffe
	if w == null or hindernis_fuer(w, stufe) != "" or not Resonanz.ARTEN.has(art):
		return
	beschaeftigt = true
	w.in_kammer = true
	w.nachladen_abbrechen()
	var farbe := Resonanz.farbe_von(art)
	_schwebe = Waffe.modell_bauen(w.daten)
	_schwebe.scale = Vector3.ONE * w.daten.skala * 3.0
	_schwebe.position = Vector3(0, 1.5, 0)
	add_child(_schwebe)
	_kern_stoff.albedo_color = Color(farbe, 0.3)
	_licht.light_color = farbe
	if is_inside_tree() and _summen.stream:
		_summen.play()
	Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)
	if _auflade_tween:
		_auflade_tween.kill()
	var t := create_tween()
	_auflade_tween = t
	t.tween_property(_licht, "light_energy", 5.0, DAUER * 0.8).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.parallel().tween_property(_kern_stoff, "albedo_color:a", 0.7, DAUER * 0.8)
	if _schwebe:
		t.parallel().tween_property(_schwebe, "rotation:y", TAU * 3.0, DAUER).set_trans(Tween.TRANS_SINE)
	# Blitze zwischen den Säulen und dem Kern
	for i in 6:
		var blitz_tween := create_tween()
		blitz_tween.tween_interval(DAUER * (0.25 + i * 0.11))
		blitz_tween.tween_callback(func():
			var wi := TAU * (i + 0.5) / 6.0
			Wirkung.blitz(get_tree().current_scene, to_global(Vector3(sin(wi), 2.0 - i * 0.2, cos(wi)) * Vector3(1.0, 1.0, 1.0)),
				to_global(Vector3(0, 1.5, 0)), farbe, 0.12))
	t.tween_callback(func():
		if is_instance_valid(w):
			w.resonanz_setzen(art, stufe)
			w.in_kammer = false
		beschaeftigt = false
		if _schwebe:
			_schwebe.queue_free()
			_schwebe = null
		_summen.stop()
		Effekte.klang_bei(get_parent(), Klang.resonanz_klang("blitz"), global_position + Vector3(0, 1.5, 0), 2.0)
		if is_instance_valid(w):
			fertig.emit(w))
	t.tween_property(_licht, "light_energy", 0.6, 0.8)
	t.parallel().tween_property(_kern_stoff, "albedo_color", Color(RUHE_FARBE, 0.12), 0.8)
