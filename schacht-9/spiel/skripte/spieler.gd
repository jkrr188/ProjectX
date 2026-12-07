class_name Spieler
extends CharacterBody3D
## Ich-Perspektive: Gehen, Sprinten, Ducken, Springen, Umsehen, Kopfwippen und Rückstoß der Kamera.

const TEMPO_GEHEN := 4.5
const TEMPO_SPRINT := 7.0
const TEMPO_DUCKEN := 2.5
const TEMPO_ZIELEN := 3.0
const BESCHLEUNIGUNG := 11.0
const BREMSEN := 13.0
const LUFTSTEUERUNG := 2.5
const SPRUNG := 4.6
const KOPF_STEHEN := 1.62
const KOPF_DUCKEN := 1.0
const ANTEIL_BLEIBT := 0.35   ## Teil des Rückstoßes, der die Blickrichtung dauerhaft hebt

@export var start_waffe: WaffenDaten

var kopf: Node3D
var kamera: Camera3D
var waffe: Waffe
var schritt_phase := 0.0

var _blick := Vector2.ZERO        ## x = Gier (Grad), y = Nick (Grad)
var _rueckstoss := Vector2.ZERO   ## federt zurück
var _duckt := false
var _form: CapsuleShape3D
var _schwerkraft: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _neigung := 0.0
var _landung := 0.0
var _war_am_boden := true
var _kopf_hoehe := KOPF_STEHEN


func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 8
	floor_snap_length = 0.3
	_form = CapsuleShape3D.new()
	_form.radius = 0.38
	_form.height = 1.8
	var huelle := CollisionShape3D.new()
	huelle.shape = _form
	huelle.position.y = 0.9
	add_child(huelle)
	# Der Kopf folgt dem (interpolierten) Körper selbst und dreht sofort mit der Maus:
	# weich bei jeder Bildrate und ohne Eingabeverzögerung durch die Physik-Interpolation.
	kopf = Node3D.new()
	kopf.top_level = true
	kopf.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(kopf)
	kopf.global_position = global_position + Vector3(0, KOPF_STEHEN, 0)
	kamera = Camera3D.new()
	kamera.fov = Waffe.FOV_HUEFTE
	kamera.near = 0.02
	kamera.far = 300.0
	kamera.current = true
	kopf.add_child(kamera)
	_blick = Vector2(rotation_degrees.y, 0.0)
	rotation = Vector3.ZERO
	if start_waffe:
		waffe = Waffe.new()
		kamera.add_child(waffe)
		waffe.einrichten(start_waffe, self, kamera)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Steuerung.ist_gefangen():
		var zielt := waffe.zielen if waffe else 0.0
		var e := lerpf(Steuerung.empfindlichkeit, Steuerung.empfindlichkeit_visier, zielt)
		_blick.x -= event.relative.x * e * 57.2958
		_blick.y = clampf(_blick.y - event.relative.y * e * 57.2958, -88.0, 88.0)


func _physics_process(delta: float) -> void:
	var eingabe := Input.get_vector("links", "rechts", "vor", "zurueck") if Steuerung.ist_gefangen() else Vector2.ZERO
	_duckt = Input.is_action_pressed("ducken") and Steuerung.ist_gefangen()
	var richtung := (Basis(Vector3.UP, deg_to_rad(_blick.x)) * Vector3(eingabe.x, 0, eingabe.y)).normalized()
	var ziel_tempo := TEMPO_GEHEN
	if _duckt:
		ziel_tempo = TEMPO_DUCKEN
	elif sprintet_mit(eingabe):
		ziel_tempo = TEMPO_SPRINT
	elif waffe and waffe.zielen > 0.5:
		ziel_tempo = TEMPO_ZIELEN
	var ziel := richtung * ziel_tempo
	var horizontal := Vector3(velocity.x, 0, velocity.z)
	var rate := (BESCHLEUNIGUNG if richtung != Vector3.ZERO else BREMSEN) if is_on_floor() else LUFTSTEUERUNG
	horizontal = horizontal.lerp(ziel, 1.0 - exp(-rate * delta))
	velocity.x = horizontal.x
	velocity.z = horizontal.z
	if is_on_floor():
		if Input.is_action_just_pressed("springen") and Steuerung.ist_gefangen() and not _duckt:
			velocity.y = SPRUNG
	else:
		velocity.y -= _schwerkraft * delta
	var fall := velocity.y
	move_and_slide()
	if is_on_floor() and not _war_am_boden:
		_landung = clampf(-fall / 8.0, 0.0, 1.0)
	_war_am_boden = is_on_floor()
	_form.height = move_toward(_form.height, 1.2 if _duckt else 1.8, delta * 4.0)
	get_child(0).position.y = _form.height / 2.0
	var tempo := horizontal_tempo()
	if is_on_floor() and tempo > 0.3:
		schritt_phase += delta * tempo * 1.9
	_neigung = lerpf(_neigung, -eingabe.x * 1.2, 1.0 - exp(-delta * 8.0))


func _process(delta: float) -> void:
	_rueckstoss = Rueckstoss.erholen(_rueckstoss, delta, 9.0)
	_landung = move_toward(_landung, 0.0, delta * 4.0)
	var hoehe := KOPF_DUCKEN if _duckt else KOPF_STEHEN
	var zielt := waffe.zielen if waffe else 0.0
	var wipp := clampf(horizontal_tempo() / TEMPO_GEHEN, 0.0, 1.6) * lerpf(1.0, 0.25, zielt) if is_on_floor() else 0.0
	_kopf_hoehe = lerpf(_kopf_hoehe, hoehe, 1.0 - exp(-delta * 12.0))
	var fuesse := get_global_transform_interpolated().origin
	kopf.global_position = fuesse + Vector3(0, _kopf_hoehe - absf(sin(schritt_phase)) * 0.035 * wipp - ease(_landung, 0.5) * 0.08, 0)
	kopf.rotation_degrees = Vector3(_blick.y + _rueckstoss.y, _blick.x + _rueckstoss.x, 0.0)
	kamera.rotation_degrees.z = _neigung + sin(schritt_phase * 0.5) * 0.35 * wipp


## Wird von der Waffe pro Schuss aufgerufen (Grad).
func rueckstoss_geben(kick: Vector2) -> void:
	_blick.y = clampf(_blick.y + kick.y * ANTEIL_BLEIBT, -88.0, 88.0)
	_blick.x -= kick.x * ANTEIL_BLEIBT
	_rueckstoss += Vector2(-kick.x, kick.y) * (1.0 - ANTEIL_BLEIBT)


func sprintet() -> bool:
	var eingabe := Input.get_vector("links", "rechts", "vor", "zurueck") if Steuerung.ist_gefangen() else Vector2.ZERO
	return sprintet_mit(eingabe) and horizontal_tempo() > TEMPO_GEHEN * 0.8


func sprintet_mit(eingabe: Vector2) -> bool:
	return Input.is_action_pressed("sprinten") and eingabe.y < -0.5 and not _duckt and is_on_floor()


func horizontal_tempo() -> float:
	return Vector2(velocity.x, velocity.z).length()
