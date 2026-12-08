class_name Blockfigur
extends Node3D
## Ein Blockmann in der Szene: Skelett und Animationen des Vorlagenmodells, darüber die Kästen als zwei gehäutete Netze
## (Körper und Kopf). Gebaut von ZombieKoerper.laden. Trefferzonen sind genau die Kästen; bei einem tödlichen Kopfschuss
## fliegt der Kopf als eigener Klotz davon.

const MAX_KOEPFE := 16          ## so viele abgeflogene Köpfe liegen höchstens gleichzeitig herum
const KOPF_LIEGT := 7.0

static var _koepfe: Array[Node] = []

var sorte := ""
var skelett: Skeleton3D
var anim: AnimationPlayer
var koerper: MeshInstance3D
var kopf: MeshInstance3D
var _bau: Dictionary


func einrichten(name_sorte: String, bau: Dictionary, s: Skeleton3D, a: AnimationPlayer) -> void:
	sorte = name_sorte
	_bau = bau
	skelett = s
	anim = a
	scale = Vector3.ONE * float(bau.skala)
	koerper = _gehaeutet(bau.koerper, "Koerper")
	kopf = _gehaeutet(bau.kopf, "Kopf")


## Trefferzonen (Area3D auf Ebene 4) mit den Metadaten „zone“ (kopf/koerper/glied), „besitzer“ und „teil“, eine pro Kasten.
func zonen(besitzer: Object) -> Array[Area3D]:
	var liste: Array[Area3D] = []
	var halter := {}
	for t: Dictionary in _bau.teile:
		if t.zone == &"":
			continue
		var knochen: String = t.knochen
		if not halter.has(knochen):
			var h := BoneAttachment3D.new()
			h.name = "Zone_" + knochen
			h.bone_name = knochen
			skelett.add_child(h)
			halter[knochen] = h
		var flaeche := Area3D.new()
		flaeche.collision_layer = 4
		flaeche.collision_mask = 0
		flaeche.monitoring = false
		flaeche.set_meta("zone", t.zone)
		flaeche.set_meta("besitzer", besitzer)
		flaeche.set_meta("teil", t.art)
		var huelle := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = t.groesse
		huelle.shape = box
		huelle.transform = t.lage
		flaeche.add_child(huelle)
		(halter[knochen] as Node).add_child(flaeche)
		liste.append(flaeche)
	return liste


func hat_kopf() -> bool:
	return kopf.visible


## Lässt den Kopf als Klotz in Schussrichtung davonfliegen (in „welt“, damit er liegen bleibt, wenn der Zombie verschwindet).
func kopf_ab(welt: Node, richtung: Vector3) -> RigidBody3D:
	if not kopf.visible or welt == null:
		return null
	kopf.visible = false
	var knochen := skelett.find_bone(_bau.kopf_knochen)
	var lage: Transform3D = skelett.global_transform * skelett.get_bone_global_pose(knochen) * (_bau.kopf_lage as Transform3D)
	var klotz := RigidBody3D.new()
	klotz.name = "Kopf"
	klotz.collision_layer = 0
	klotz.collision_mask = 1
	klotz.mass = 4.0
	klotz.angular_damp = 0.6
	var form := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = _bau.kopf_groesse
	form.shape = box
	klotz.add_child(form)
	var netz := MeshInstance3D.new()
	netz.mesh = _bau.kopf_frei
	netz.layers = kopf.layers
	klotz.add_child(netz)
	welt.add_child(klotz)
	klotz.global_transform = Transform3D(lage.basis.orthonormalized(), lage.origin)
	klotz.reset_physics_interpolation()
	var flach := Vector3(richtung.x, 0.0, richtung.z)
	if flach.length() < 0.01:
		flach = Vector3.FORWARD
	klotz.linear_velocity = flach.normalized() * randf_range(2.0, 3.2) + Vector3.UP * randf_range(2.6, 3.6)
	klotz.angular_velocity = Vector3(randf_range(-9, 9), randf_range(-6, 6), randf_range(-9, 9))
	var t := klotz.create_tween()
	t.tween_interval(KOPF_LIEGT)
	t.tween_property(netz, "scale", Vector3.ONE * 0.05, 0.5)
	t.tween_callback(klotz.queue_free)
	_koepfe.append(klotz)
	while _koepfe.size() > MAX_KOEPFE:
		var alt: Node = _koepfe.pop_front()
		if is_instance_valid(alt):
			alt.queue_free()
	return klotz


func kopf_wieder() -> void:
	kopf.visible = true


func _gehaeutet(netz: ArrayMesh, name_netz: String) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.name = name_netz
	m.mesh = netz
	m.skin = _bau.haut
	skelett.add_child(m)
	m.skeleton = NodePath("..")
	return m
