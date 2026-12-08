class_name Geschoss
extends Node3D
## Sichtbares Geschoss der Sonderwaffen (Niete, Bohrer, Splitter des Zerlegers): fliegt mit Tempo und Schwerkraft,
## trifft Zombies über ihre Trefferzonen und hält an Wänden an. Ein Strahl (radius = 0) trifft die erste Zone auf
## dem Weg, eine Kugel (radius > 0) alles, was sie berührt. Was beim Treffen passiert, entscheidet der Werfer
## über die Signale (Sonderwaffen).

signal gegner_getroffen(gegner: Object, zone: StringName, punkt: Vector3, toedlich: bool)
signal wand_getroffen(punkt: Vector3, normale: Vector3)

const MASKE_WELT := 1
const MASKE_ZONEN := 4

var tempo := Vector3.ZERO
var schwerkraft := 0.0
var weite := 60.0               ## so weit fliegt es höchstens (Meter)
var lebensdauer := 6.0
var radius := 0.0               ## 0: Strahl, sonst Kugel mit diesem Radius
var durchschlag := 1            ## nach so vielen Gegnern ist Schluss (-1: unbegrenzt)
var schaden := 50.0
var nachlassen := 1.0           ## der Schaden schrumpft nach jedem Gegner um diesen Faktor
var kopf_faktor := 2.0
var takt := 0.0                 ## > 0: trifft denselben Gegner nach so vielen Sekunden wieder (Bohrer)
var im_ziel_tempo := 1.0        ## Anteil des Tempos, solange es in einem Gegner steckt (Bohrer fräst langsam)
var nachlauf := 0.0             ## so lange bleibt das Bild nach dem Ende liegen bzw. stecken (Sekunden)
var drehen := Vector3.ZERO      ## Drehung des Bildes pro Sekunde (Bogenmaß um die lokalen Achsen)
var bild: Node3D                ## das Sichtbare; startet um „versatz“ verschoben (Mündung) und wandert auf die Bahn
var versatz := Vector3.ZERO
var ausrichten := true          ## Bild zeigt in Flugrichtung (lokales -Z)
var aus := false

var _gereist := 0.0
var _zeit := 0.0
var _getroffen := {}            ## Kennung des Gegners -> Zeit des letzten Treffers
var _treffer := 0
var _im_ziel := false
var _ende_zeit := 0.0


## Diesen Gegner nie treffen (z. B. den, aus dem die Splitter fliegen).
func ausschliessen(gegner: Object) -> void:
	if gegner:
		_getroffen[gegner.get_instance_id()] = INF


func _ready() -> void:
	top_level = true
	if bild:
		add_child(bild)
		_bild_setzen()


func _physics_process(delta: float) -> void:
	_zeit += delta
	if aus:
		if bild and ausrichten and drehen != Vector3.ZERO and _zeit - _ende_zeit < nachlauf * 0.6:
			_bild_drehen(delta)
		if _zeit - _ende_zeit >= nachlauf:
			queue_free()
		elif bild and nachlauf > 0.0 and _zeit - _ende_zeit > nachlauf - 0.4:
			bild.scale = Vector3.ONE * maxf((nachlauf - (_zeit - _ende_zeit)) / 0.4, 0.01)
		return
	var raum := get_world_3d().direct_space_state
	var alt := global_position
	tempo.y -= schwerkraft * delta
	var neu := alt + tempo * delta * (im_ziel_tempo if _im_ziel else 1.0)
	var welt := raum.intersect_ray(PhysicsRayQueryParameters3D.create(alt, neu, MASKE_WELT))
	var bis: Vector3 = welt.position if not welt.is_empty() else neu
	if radius > 0.0:
		_kugel(raum, bis)
	else:
		_strahl(raum, alt, bis)
	if aus:
		return
	global_position = bis
	_gereist += alt.distance_to(bis)
	if not welt.is_empty():
		wand_getroffen.emit(welt.position, welt.normal)
		beenden()
	elif _gereist >= weite or _zeit >= lebensdauer:
		beenden()
	_bild_setzen()
	_bild_drehen(delta)


func beenden() -> void:
	if aus:
		return
	aus = true
	_ende_zeit = _zeit
	if nachlauf <= 0.0:
		queue_free()


func _bild_setzen() -> void:
	if bild == null:
		return
	if ausrichten and tempo.length() > 0.01:
		var oben := Vector3.UP if absf(tempo.normalized().y) < 0.98 else Vector3.FORWARD
		bild.global_basis = Basis.looking_at(tempo.normalized(), oben) * Basis.from_euler(bild.get_meta("drall", Vector3.ZERO))
	# das Bild startet an der Mündung und gleitet in den ersten 0,15 s auf die Bahn aus der Kamera
	bild.global_position = global_position + versatz * clampf(1.0 - _zeit / 0.15, 0.0, 1.0)


func _bild_drehen(delta: float) -> void:
	if bild == null or drehen == Vector3.ZERO:
		return
	var drall: Vector3 = bild.get_meta("drall", Vector3.ZERO) + drehen * delta
	bild.set_meta("drall", drall)
	if not ausrichten:
		bild.rotation = drall


## Strahl von → bis: trifft die erste Zone eines Gegners, der noch nicht getroffen wurde; mit Durchschlag weiter.
func _strahl(raum: PhysicsDirectSpaceState3D, von: Vector3, bis: Vector3) -> void:
	var ausnahmen: Array[RID] = []
	for i in 8:
		var abfrage := PhysicsRayQueryParameters3D.create(von, bis, MASKE_ZONEN, ausnahmen)
		abfrage.collide_with_areas = true
		abfrage.collide_with_bodies = false
		var e := raum.intersect_ray(abfrage)
		if e.is_empty():
			return
		var zone: Object = e.collider
		ausnahmen.append(e.rid)
		if not zone.has_meta("besitzer"):
			continue
		var gegner: Object = zone.get_meta("besitzer")
		if not _darf(gegner):
			continue
		treffen(gegner, zone.get_meta("zone"), e.position)
		if aus:
			return


## Kugel am Ort: trifft jeden Gegner, dessen Zonen sie berührt (Kopf zählt, wenn er dabei ist).
func _kugel(raum: PhysicsDirectSpaceState3D, ort: Vector3) -> void:
	var form := SphereShape3D.new()
	form.radius = radius
	var abfrage := PhysicsShapeQueryParameters3D.new()
	abfrage.shape = form
	abfrage.transform = Transform3D(Basis.IDENTITY, ort)
	abfrage.collision_mask = MASKE_ZONEN
	abfrage.collide_with_areas = true
	abfrage.collide_with_bodies = false
	var gefunden := {}   ## Kennung -> {gegner, zone}
	for e in raum.intersect_shape(abfrage, 24):
		var zone: Object = e.collider
		if zone == null or not zone.has_meta("besitzer"):
			continue
		var gegner: Object = zone.get_meta("besitzer")
		var kennung := gegner.get_instance_id()
		var z: StringName = zone.get_meta("zone")
		if not gefunden.has(kennung) or z == &"kopf":
			gefunden[kennung] = {"gegner": gegner, "zone": z}
	_im_ziel = false
	for g: Dictionary in gefunden.values():
		var gegner: Object = g.gegner
		if not is_instance_valid(gegner) or (gegner.has_method("ist_tot") and gegner.ist_tot()):
			continue
		if _getroffen.get(gegner.get_instance_id(), -1.0) == INF:
			continue
		_im_ziel = true
		if _darf(gegner):
			treffen(gegner, g.zone, ort)
			if aus:
				return


func _darf(gegner: Object) -> bool:
	if not is_instance_valid(gegner):
		return false
	var kennung := gegner.get_instance_id()
	if not _getroffen.has(kennung):
		return true
	var zuletzt: float = _getroffen[kennung]
	return takt > 0.0 and zuletzt != INF and _zeit - zuletzt >= takt


func treffen(gegner: Object, zone: StringName, punkt: Vector3) -> void:
	var menge := schaden * zonen_faktor(zone, kopf_faktor)
	var richtung := tempo.normalized()
	var tot: bool = gegner.treffer(menge, zone, punkt, richtung)
	var welt := get_parent()
	Effekte.blut(welt, punkt, -richtung, zone == &"kopf")
	Effekte.schadenszahl(welt, punkt, menge, zone == &"kopf")
	_getroffen[gegner.get_instance_id()] = _zeit
	_treffer += 1
	schaden *= nachlassen
	gegner_getroffen.emit(gegner, zone, punkt, tot)
	if durchschlag >= 0 and _treffer >= durchschlag:
		beenden()


static func zonen_faktor(zone: StringName, kopf: float) -> float:
	match zone:
		&"kopf":
			return kopf
		&"glied":
			return Schaden.FAKTOR_GLIED
	return 1.0
