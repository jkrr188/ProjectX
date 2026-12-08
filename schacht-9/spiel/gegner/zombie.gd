class_name Zombie
extends CharacterBody3D
## Zombie im Bunker: kriecht aus einem Einstieg, sucht mit der Wegfindung den Weg zum Spieler,
## schlägt zu, zuckt bei Treffern und fällt um. Aussehen und Trefferzonen: Blockmann (ZombieKoerper, Blockfigur).
## Harmlos (Zombie-Grube): greift nie an, sondern bleibt unter dem Spieler stehen und greift ins Leere.

signal verletzt(zombie: Zombie, zone: StringName, menge: float, toedlich: bool)
signal gestorben(zombie: Zombie, zone: StringName)

enum Zustand { AUFTAUCHEN, JAGEN, ANGRIFF, TOT }

const EBENE_ZOMBIE := 512          ## Render-Ebene 10: von allen Lampen beleuchtet
const ANGRIFF_ABSTAND := 1.45
const TREFFER_ABSTAND := 1.95
const ANGRIFF_TREFFER := 0.38      ## Sekunden bis der Schlag sitzt
const ANGRIFF_DAUER := 0.85
const ANGRIFF_PAUSE := 0.45       ## Atempause nach einem Schlag, bevor der nächste beginnt
const LIEGEN_BLEIBEN := 6.0
const HALT_HARMLOS := Vector2(2.5, 7.0)   ## harmlos: Abstand zum Spieler, in dem er stehen bleibt (von, bis)

var leben := 100.0
var max_leben := 100.0
var tempo := 1.2
var gang := Wellen.Gang.SCHLURFEN
var schaden := 40.0
var harmlos := false
var ziel: Spieler
var zustand := Zustand.AUFTAUCHEN
var agent: NavigationAgent3D
## Zeitpunkt (Sekunden seit Start), seit dem der Zombie nicht vorankommt; für die Regie.
var steckt_seit := 0.0

var sorte: String = ZombieKoerper.VARIANTEN[0]
var _figur: Blockfigur
var _anim: AnimationPlayer
var _zonen: Array[Area3D] = []
var _form: CollisionShape3D
var _stimme: AudioStreamPlayer3D
var _schwerkraft: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _pfad_zeit := 0.0
var _naechste_stimme := 2.0
var _angriff_zeit := 0.0
var _schlag_gesetzt := false
var _angriff_pause := 0.0
var _stolpern := 0.0
var _letzter_ort := Vector3.ZERO
var _ort_pruefen := 2.0
var _versatz := Vector3.ZERO       ## harmlose Zombies verteilen sich um den Punkt unter dem Spieler
var _steht := false
var _halt := 0.0                   ## harmlos: so weit vom Spieler (waagrecht) bleibt er stehen, damit man ihn sieht


func einrichten(werte: Dictionary) -> Zombie:
	sorte = werte.get("sorte", sorte)
	max_leben = werte.get("leben", max_leben)
	leben = max_leben
	tempo = werte.get("tempo", tempo)
	gang = werte.get("gang", gang)
	schaden = werte.get("schaden", schaden)
	harmlos = werte.get("harmlos", harmlos)
	ziel = werte.get("ziel")
	return self


func _ready() -> void:
	collision_layer = 8
	collision_mask = 1 | 2
	floor_snap_length = 0.4
	safe_margin = 0.02
	_form = CollisionShape3D.new()
	var kapsel := CapsuleShape3D.new()
	kapsel.radius = 0.32
	kapsel.height = 1.75
	_form.shape = kapsel
	_form.position.y = 0.875
	add_child(_form)
	_figur = ZombieKoerper.laden(self, sorte)
	for v in _figur.find_children("*", "VisualInstance3D", true, false):
		(v as VisualInstance3D).layers = EBENE_ZOMBIE
	_anim = _figur.anim
	if _anim:
		_anim.animation_finished.connect(_animation_fertig)
	_zonen = _figur.zonen(self)
	agent = NavigationAgent3D.new()
	agent.path_desired_distance = 0.7
	agent.target_desired_distance = 1.0
	agent.path_max_distance = 3.0
	agent.radius = 0.42
	agent.height = 1.8
	agent.neighbor_distance = 3.5
	agent.max_neighbors = 8
	agent.max_speed = tempo * 1.3
	agent.avoidance_enabled = true
	agent.velocity_computed.connect(_bewegen)
	add_child(agent)
	_stimme = AudioStreamPlayer3D.new()
	_stimme.position.y = 1.6
	_stimme.unit_size = 3.5
	_stimme.max_distance = 32.0
	_stimme.bus = &"Raum"
	add_child(_stimme)
	_naechste_stimme = randf_range(0.5, 4.0)
	if harmlos:
		schaden = 0.0
		var winkel := randf() * TAU
		_versatz = Vector3(cos(winkel), 0.0, sin(winkel)) * randf_range(0.5, 2.0)
		_halt = randf_range(HALT_HARMLOS.x, HALT_HARMLOS.y)


## Kriecht aus dem Einstieg bzw. steigt aus dem Gitter. Danach beginnt die Jagd.
func auftauchen(e: Einstieg) -> void:
	zustand = Zustand.AUFTAUCHEN
	global_transform = e.startlage()
	reset_physics_interpolation()
	_form.disabled = true
	agent.avoidance_enabled = false
	var dauer := e.dauer()
	var t := create_tween()
	if e.art == "gitter":
		_spiele("Walk", 1.6)
		t.tween_property(self, "global_position", e.ausgang, dauer).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	else:
		_spiele("Crawl", 1.3)
		t.tween_property(self, "global_position", e.ausgang, dauer).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	t.tween_callback(_aufgetaucht)
	e.aufwirbeln()
	_rufen(Klang.zombie_stimme(), -2.0)


func _aufgetaucht() -> void:
	if zustand == Zustand.TOT:
		return
	zustand = Zustand.JAGEN
	_form.disabled = false
	agent.avoidance_enabled = true
	_letzter_ort = global_position
	steckt_seit = _jetzt()
	_gehen()


func _physics_process(delta: float) -> void:
	match zustand:
		Zustand.AUFTAUCHEN, Zustand.TOT:
			return
		Zustand.JAGEN:
			_jagen(delta)
		Zustand.ANGRIFF:
			_angreifen(delta)
	_naechste_stimme -= delta
	if _naechste_stimme <= 0.0:
		_naechste_stimme = randf_range(2.5, 6.5)
		_rufen(Klang.zombie_stimme(), randf_range(-6.0, -1.0))


func _jagen(delta: float) -> void:
	if ziel == null or ziel.tot:
		_bewegen(Vector3.ZERO)
		return
	_stolpern = maxf(_stolpern - delta, 0.0)
	_angriff_pause = maxf(_angriff_pause - delta, 0.0)
	_pfad_zeit -= delta
	if _pfad_zeit <= 0.0:
		_pfad_zeit = randf_range(0.2, 0.35)
		agent.target_position = ziel.global_position + _versatz
	var zum_spieler := ziel.global_position - global_position
	zum_spieler.y = 0.0
	if harmlos:
		if _harmlos_angekommen(delta, zum_spieler):
			return
	elif zum_spieler.length() < ANGRIFF_ABSTAND and absf(ziel.global_position.y - global_position.y) < 1.2:
		if _angriff_pause <= 0.0:
			_angriff_beginnen()
		else:
			# steht schon am Spieler: stehen bleiben und ihn ansehen, bis der nächste Schlag kommt
			agent.velocity = Vector3.ZERO
			rotation.y = lerp_angle(rotation.y, atan2(zum_spieler.x, zum_spieler.z), 1.0 - exp(-10.0 * delta))
		return
	var naechster := agent.get_next_path_position()
	var richtung := naechster - global_position
	richtung.y = 0.0
	var gewollt := Vector3.ZERO
	if richtung.length() > 0.05:
		gewollt = richtung.normalized() * tempo * (0.25 if _stolpern > 0.0 else 1.0)
	agent.velocity = gewollt
	_ort_pruefen -= delta
	if _ort_pruefen <= 0.0:
		_ort_pruefen = 2.0
		if global_position.distance_to(_letzter_ort) > 0.6:
			steckt_seit = _jetzt()
		_letzter_ort = global_position


## Harmlos: ein paar Meter vor dem Spieler (oder am Ende des Wegs) stehen bleiben, hochschauen und ins Leere greifen.
## Erst wenn der Spieler deutlich weitergeht, läuft er nach. Gibt true zurück, solange der Zombie steht.
func _harmlos_angekommen(delta: float, zum_spieler: Vector3) -> bool:
	var weite := zum_spieler.length()
	var da := agent.is_navigation_finished() or weite < _halt + (1.5 if _steht else 0.0) \
		or global_position.distance_to(agent.get_final_position()) < 0.8
	if not da:
		if _steht:
			_steht = false
			_gehen()
		return false
	agent.velocity = Vector3.ZERO
	steckt_seit = _jetzt()   # steht mit Absicht, steckt nicht fest
	if zum_spieler.length() > 0.1:
		rotation.y = lerp_angle(rotation.y, atan2(zum_spieler.x, zum_spieler.z), 1.0 - exp(-6.0 * delta))
	if not _steht:
		_steht = true
		_spiele("Idle_Attack", randf_range(0.8, 1.05))
	return true


## Bewegung mit der von der Ausweich-Logik korrigierten Geschwindigkeit.
func _bewegen(sicher: Vector3) -> void:
	if zustand == Zustand.TOT or zustand == Zustand.AUFTAUCHEN:
		return
	var dt := get_physics_process_delta_time()
	velocity.x = sicher.x
	velocity.z = sicher.z
	if is_on_floor():
		velocity.y = -0.5
	else:
		velocity.y -= _schwerkraft * dt
	move_and_slide()
	var flach := Vector2(sicher.x, sicher.z)
	if flach.length() > 0.2:
		rotation.y = lerp_angle(rotation.y, atan2(sicher.x, sicher.z), 1.0 - exp(-8.0 * dt))


func _angriff_beginnen() -> void:
	zustand = Zustand.ANGRIFF
	_angriff_zeit = 0.0
	_schlag_gesetzt = false
	agent.velocity = Vector3.ZERO
	_spiele("Punch", 1.05)
	_rufen(Klang.zombie_angriff(), 0.0)
	Effekte.klang_bei(get_parent(), Klang.hieb(), global_position + Vector3(0, 1.3, 0), -9.0, randf_range(0.8, 1.0))


func _angreifen(delta: float) -> void:
	_angriff_zeit += delta
	velocity.x = move_toward(velocity.x, 0.0, delta * 10.0)
	velocity.z = move_toward(velocity.z, 0.0, delta * 10.0)
	velocity.y = -0.5 if is_on_floor() else velocity.y - _schwerkraft * delta
	move_and_slide()
	if ziel == null:
		return
	var zum_spieler := ziel.global_position - global_position
	zum_spieler.y = 0.0
	if zum_spieler.length() > 0.1:
		rotation.y = lerp_angle(rotation.y, atan2(zum_spieler.x, zum_spieler.z), 1.0 - exp(-10.0 * delta))
	if not _schlag_gesetzt and _angriff_zeit >= ANGRIFF_TREFFER:
		_schlag_gesetzt = true
		var vorne := Vector3(sin(rotation.y), 0, cos(rotation.y))
		if zum_spieler.length() < TREFFER_ABSTAND and vorne.dot(zum_spieler.normalized()) > 0.3 and not ziel.tot:
			ziel.schaden_nehmen(schaden, global_position)
	if _angriff_zeit >= ANGRIFF_DAUER:
		zustand = Zustand.JAGEN
		_angriff_pause = ANGRIFF_PAUSE
		_pfad_zeit = 0.0
		_gehen()


## Von der Waffe aufgerufen. Gibt true zurück, wenn dieser Treffer tötet.
func treffer(menge: float, zone: StringName, _punkt: Vector3, richtung: Vector3) -> bool:
	if zustand == Zustand.TOT:
		return false
	leben -= menge
	var toedlich := leben <= 0.0
	verletzt.emit(self, zone, menge, toedlich)
	if toedlich:
		_sterben(zone, richtung)
	else:
		_stolpern = 0.5 if zone == &"kopf" else 0.3
		if zustand == Zustand.JAGEN:
			_spiele("HitReact", 1.3)
	return toedlich


func _sterben(zone: StringName, richtung: Vector3) -> void:
	zustand = Zustand.TOT
	leben = 0.0
	collision_layer = 0
	_form.set_deferred("disabled", true)
	agent.avoidance_enabled = false
	ZombieKoerper.zonen_schalten(_zonen, false)
	if zone == &"kopf":
		_figur.kopf_ab(get_parent(), richtung)
	_spiele("Death", 1.0)
	var weg := Vector3(richtung.x, 0, richtung.z).normalized() * 0.35
	create_tween().tween_property(self, "global_position", global_position + weg, 0.35).set_ease(Tween.EASE_OUT)
	_rufen(Klang.zombie_tod(), -1.0)
	gestorben.emit(self, zone)
	var t := create_tween()
	t.tween_interval(LIEGEN_BLEIBEN)
	t.tween_property(self, "global_position:y", global_position.y - 1.2, 1.6)
	t.tween_callback(queue_free)


## Aus der Partie nehmen, ohne dass es als Kill zählt (z. B. zu weit weg oder festgesteckt).
func zurueckziehen() -> void:
	zustand = Zustand.TOT
	queue_free()


func ist_tot() -> bool:
	return zustand == Zustand.TOT


func _gehen() -> void:
	match gang:
		Wellen.Gang.SCHLURFEN:
			_spiele("Walk", clampf(tempo / 0.9, 0.7, 1.7))
		Wellen.Gang.TRABEN:
			_spiele("Run", clampf(tempo / 3.4, 0.6, 1.3))
		_:
			_spiele("Run_Arms", clampf(tempo / 3.9, 0.7, 1.3))


func _animation_fertig(name: StringName) -> void:
	if name == &"HitReact" and zustand == Zustand.JAGEN:
		_steht = false
		_gehen()


func _spiele(name: String, tempo_faktor := 1.0) -> void:
	if _anim and _anim.has_animation(name):
		_anim.play(name, 0.2, tempo_faktor)


func _rufen(strom: AudioStream, lautstaerke: float) -> void:
	if strom == null:
		return
	_stimme.stream = strom
	_stimme.volume_db = lautstaerke
	_stimme.pitch_scale = randf_range(0.85, 1.12)
	_stimme.play()


static func _jetzt() -> float:
	return Time.get_ticks_msec() / 1000.0
