class_name Resonanztreffer
extends RefCounted
## Was ein Resonanz-Treffer am Zombie zeigt: Der ganze Körper leuchtet kurz in der Resonanzfarbe auf (Hülle über dem Netz),
## farbige Funken sprühen, und an der Wunde erscheint ein kleines Zeichen der Resonanz (Sog, Funkenbogen, Schallring,
## Kristallsplitter, roter Dunst, Zeitring). Überspannung zeigt ihre Ladung: der Zombie knistert immer stärker, bis
## der Bogen überspringt. Tödliche Treffer übergibt es an Resonanztod. Aufgerufen von Wirkung.ausloesen.

const GEIST := preload("res://magie/geist.gdshader")
const HUELLE_META := &"resonanz_huelle"   ## am Ziel: Leucht-Hülle (ShaderMaterial), einmal pro Ziel gebaut
const HUELLE_TWEEN := &"resonanz_huelle_tween"


static func treffer(welt: Node, ziel: Node3D, art: String, stufe: int, punkt: Vector3, richtung: Vector3, tot: bool, spieler: Node3D = null) -> void:
	if not is_instance_valid(ziel) or not Resonanz.ARTEN.has(art):
		return
	var farbe := Resonanz.farbe_von(art)
	Wirkung._funken(welt, punkt, farbe, 3 + stufe * 2)
	_zeichen(welt, art, stufe, punkt, richtung, farbe)
	if tot:
		Resonanztod.ausloesen(welt, ziel, art, stufe, richtung, spieler)
		return
	var rest := 0.0
	if art == "ueberspannung":
		# Ladung nach diesem Treffer (Wirkung zählt sie gleich danach hoch); bei der Entladung wieder 0
		var r := Resonanz.aufladen(int(ziel.get_meta(Wirkung.LADUNG_META, 0)), stufe)
		rest = 0.0 if r[1] else float(r[0]) / float(Resonanz.ueberspannung(stufe).ladung) * 0.7
	aufleuchten(ziel, farbe, 0.8 + stufe * 0.2, rest, art == "ueberspannung")


## Lässt den Körper aufleuchten und über 0,2 s auf rest abklingen (0 = Hülle wieder weg).
static func aufleuchten(ziel: Node3D, farbe: Color, staerke: float, rest := 0.0, flackern := false) -> void:
	var netze := huellen_netze(ziel)
	if netze.is_empty():
		return
	var stoff: ShaderMaterial = ziel.get_meta(HUELLE_META) if ziel.has_meta(HUELLE_META) else null
	if stoff == null:
		stoff = ShaderMaterial.new()
		stoff.shader = GEIST
		stoff.set_shader_parameter("kern", 0.3)
		ziel.set_meta(HUELLE_META, stoff)
	stoff.set_shader_parameter("farbe", farbe)
	stoff.set_shader_parameter("flackern", 1.0 if flackern else 0.0)
	stoff.set_shader_parameter("staerke", staerke)
	for n in netze:
		n.material_overlay = stoff
	if ziel.has_meta(HUELLE_TWEEN):
		var alt: Tween = ziel.get_meta(HUELLE_TWEEN)
		if alt and alt.is_valid():
			alt.kill()
	var t := ziel.create_tween()
	t.tween_property(stoff, "shader_parameter/staerke", rest, 0.22).from(staerke).set_ease(Tween.EASE_OUT)
	if rest <= 0.0:
		t.tween_callback(func():
			for n in netze:
				if is_instance_valid(n):
					n.material_overlay = null)
	ziel.set_meta(HUELLE_TWEEN, t)


## Die sichtbaren Netze eines Ziels: beim Blockmann Körper und Kopf.
static func huellen_netze(ziel: Node3D) -> Array[MeshInstance3D]:
	var liste: Array[MeshInstance3D] = []
	if ziel is Zombie and is_instance_valid((ziel as Zombie)._figur):
		var figur: Blockfigur = (ziel as Zombie)._figur
		liste.append(figur.koerper)
		if figur.kopf.visible:
			liste.append(figur.kopf)
	return liste


## Kleines Zeichen der Resonanz an der Wunde.
static func _zeichen(welt: Node, art: String, stufe: int, punkt: Vector3, richtung: Vector3, farbe: Color) -> void:
	var k := 0.8 + 0.2 * stufe
	match art:
		"singularitaet":
			# winziges Loch, das in sich zusammenfällt
			var loch := Node3D.new()
			welt.add_child(loch)
			loch.global_position = punkt
			loch.add_child(Wirkung._kugel(0.045 * k, Color(0.01, 0.0, 0.03), false))
			var ring := MeshInstance3D.new()
			var torus := TorusMesh.new()
			torus.inner_radius = 0.07 * k
			torus.outer_radius = 0.085 * k
			torus.rings = 20
			torus.ring_segments = 5
			torus.material = Wirkung._leucht(farbe, 0.95)
			ring.mesh = torus
			ring.basis = Schussspur.basis_zu(-richtung)
			loch.add_child(ring)
			var t := loch.create_tween()
			t.tween_property(loch, "scale", Vector3.ONE * 0.05, 0.22).from(Vector3.ONE * 1.3).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_BACK)
			t.tween_callback(loch.queue_free)
		"ueberspannung":
			for i in stufe:
				var weg := Vector3(randf_range(-1, 1), randf_range(-0.8, 0.8), randf_range(-1, 1)).normalized() * randf_range(0.2, 0.4)
				Wirkung.blitz(welt, punkt, punkt + weg, farbe.lightened(0.3), 0.06)
		"echo":
			Schussspur.ring(welt, punkt, richtung, 0.08 * k, farbe, 0.6, 3.2, 0.25)
			if stufe >= 2:
				var t := welt.create_tween()
				t.tween_interval(0.08)
				t.tween_callback(func(): Schussspur.ring(welt, punkt, richtung, 0.08 * k, farbe, 0.6, 2.4, 0.22))
		"kristallsaat":
			var p := Schussspur.teilchen(welt, punkt, Schussspur.kristall_mesh(0.012 * k, 0.05 * k, Wirkung._leucht(farbe.lightened(0.2), 1.0)), 2 + stufe * 2, 0.5)
			p.direction = -richtung
			p.spread = 60.0
			p.initial_velocity_min = 1.5
			p.initial_velocity_max = 3.0
			p.gravity = Vector3(0, -9.0, 0)
			p.particle_flag_align_y = true
		"seelenfaden":
			var p := Schussspur.teilchen(welt, punkt, Schussspur.kugel_mesh(0.018 * k, Wirkung._leucht(farbe, 0.7)), 3 + stufe * 2, 0.7)
			p.direction = Vector3.UP
			p.spread = 50.0
			p.initial_velocity_min = 0.3
			p.initial_velocity_max = 0.9
			p.gravity = Vector3(0, 0.4, 0)
			p.damping_min = 0.6
			p.damping_max = 1.2
		"zeitriss":
			Schussspur.ring(welt, punkt, -richtung, 0.1 * k, farbe, 0.3, 1.6 + stufe * 0.3, 0.5)
