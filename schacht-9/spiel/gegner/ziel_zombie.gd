class_name ZielZombie
extends Node3D
## Zombie als Übungsziel: steht still, zuckt bei Treffern, fällt um und steht nach kurzer Zeit wieder auf.
## Aussehen wie die Zombies im Bunker (Blockmann). Trefferzonen sind die Kästen und folgen den Animationen.
## Ein Kopfschuss-Kill schlägt den Kopf ab; beim Aufstehen ist er wieder dran.

signal getoetet

const AUFSTEHEN_NACH := 3.0

@export var sorte: String = ZombieKoerper.VARIANTEN[0]   ## leer: ohne Figur (für Tests)
@export var max_leben := 100.0

var leben := 100.0
var tot := false
var _animation: AnimationPlayer
var _figur: Blockfigur
var _zonen: Array[Area3D] = []


func _ready() -> void:
	add_to_group(Resonanz.GRUPPE_ZIELE)
	leben = max_leben
	if sorte == "":
		return
	_figur = ZombieKoerper.laden(self, sorte)
	_animation = _figur.anim
	if _animation:
		_animation.animation_finished.connect(_animation_fertig)
		_spiele("Idle", randf() * 2.0)
	_zonen = _figur.zonen(self)
	# fester Körper, damit man nicht hindurchläuft (Ebene 1 = Welt; Schüsse treffen vorher die Zonen)
	var koerper := StaticBody3D.new()
	koerper.collision_layer = 8
	koerper.collision_mask = 0
	var form := CollisionShape3D.new()
	var kapsel := CapsuleShape3D.new()
	kapsel.radius = 0.35
	kapsel.height = 1.8
	form.shape = kapsel
	form.position.y = 0.9
	koerper.add_child(form)
	add_child(koerper)


## Zieht Leben ab. Gibt true zurück, wenn dieser Treffer tötet. Treffer auf Tote zählen nicht.
func nimm_schaden(menge: float, _zone: StringName = &"koerper") -> bool:
	if tot:
		return false
	leben -= menge
	if leben <= 0.0:
		leben = 0.0
		tot = true
		getoetet.emit()
		return true
	return false


## Von der Waffe aufgerufen.
func treffer(menge: float, zone: StringName, _punkt: Vector3, richtung: Vector3) -> bool:
	var toedlich := nimm_schaden(menge, zone)
	if toedlich:
		ZombieKoerper.zonen_schalten(_zonen, false)
		if zone == &"kopf" and _figur:
			_figur.kopf_ab(get_parent(), richtung)
		_spiele("Death")
		get_tree().create_timer(AUFSTEHEN_NACH).timeout.connect(aufstehen)
	elif not tot:
		_spiele("HitReact")
	return toedlich


func ist_tot() -> bool:
	return tot


func aufstehen() -> void:
	leben = max_leben
	tot = false
	ZombieKoerper.zonen_schalten(_zonen, true)
	if _figur:
		_figur.kopf_wieder()
	_spiele("Idle")


func _spiele(name: String, start := 0.0) -> void:
	if _animation and _animation.has_animation(name):
		_animation.play(name, 0.12)
		if start > 0.0:
			_animation.seek(start, true)


func _animation_fertig(name: StringName) -> void:
	if name == &"HitReact" and not tot:
		_spiele("Idle")
