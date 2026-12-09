class_name Spieler
extends CharacterBody3D
## Ich-Perspektive: Gehen, Sprinten, Ducken, Springen, Umsehen, Kopfwippen und Rückstoß der Kamera.
## Dazu Leben (heilt nach kurzer Ruhe), Tod und die Benutzen-Taste E für Kaufpunkte.
## Tarnung: Der Lichtmesser schätzt, wie hell es am Spieler ist; daraus, aus Ducken und Tempo wird die Sichtbarkeit.
## Schritte machen Lärm (geduckt keinen), auf den Zombies hören.

signal verletzt(menge: float, von: Vector3)
signal gestorben
signal waffe_gewechselt(waffe: Waffe)
signal aufgestanden                 ## der Notfallinjektor hat vor dem Tod bewahrt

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
const EBENE_SPERRE := 16       ## unsichtbare Sperren nur für den Spieler (Schüsse und Zombies gehen hindurch)
const ANTEIL_BLEIBT := 0.35   ## Teil des Rückstoßes, der die Blickrichtung dauerhaft hebt
const BLICK_WINKEL := 0.55    ## Kaufpunkt gilt als „im Blick“ ab diesem Skalarprodukt (etwa 57°)

@export var start_waffe: WaffenDaten

var kopf: Node3D
var kamera: Camera3D
var waffe: Waffe                  ## die Waffe in der Hand (aus dem Arsenal)
var arsenal: Arsenal              ## alle getragenen Waffen (höchstens zwei)
var schritt_phase := 0.0
var gesundheit := Gesundheit.new()
var tarnung := Tarnung.new()
var lichtmesser: Lichtmesser
var tot := false
var anzug := Anzug.new()          ## Module aus der Anzugstation
## Wirkung des Skilltrees (Fertigkeiten.wirkung), nur im Bunker gesetzt; leer = keine Boni
var fertigkeiten: Dictionary = {}
var lade_tempo := 1.0             ## Tempo des Nachladens (Handschuh, Skilltree)
var schritt_laerm := 1.0          ## Anteil des Schrittlärms (Leisesohlen)
var sprint_faktor := 1.0          ## Sprinttempo (Skilltree)
## Kaufpunkt, auf den der Spieler gerade schaut und der nah genug ist (oder null)
var kaufpunkt: Kaufpunkt

var _blick := Vector2.ZERO        ## x = Gier (Grad), y = Nick (Grad)
var _rueckstoss := Vector2.ZERO   ## federt zurück
var _duckt := false
var _form: CapsuleShape3D
var _schwerkraft: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _neigung := 0.0
var _landung := 0.0
var _war_am_boden := true
var _kopf_hoehe := KOPF_STEHEN
var _schritt_nr := 0
var _geraeusch: AudioStreamPlayer
var _schritte: AudioStreamPlayer
var _messen := 0.0
var _linse: OmniLight3D           ## Restlichtlinse: schwaches Licht nur für die eigenen Augen


func _ready() -> void:
	Steuerung.fangen()
	collision_layer = 2
	collision_mask = 1 | 8 | EBENE_SPERRE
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
	arsenal = Arsenal.new()
	kamera.add_child(arsenal)
	arsenal.einrichten(self, kamera)
	arsenal.gewechselt.connect(func(w: Waffe):
		waffe = w
		waffe_gewechselt.emit(w))
	if start_waffe:
		arsenal.geben(start_waffe, false)
	_geraeusch = AudioStreamPlayer.new()
	_geraeusch.max_polyphony = 3
	add_child(_geraeusch)
	_schritte = AudioStreamPlayer.new()
	add_child(_schritte)
	lichtmesser = Lichtmesser.new()
	add_child(lichtmesser)
	anzug.geaendert.connect(ausstattung_anwenden)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Steuerung.ist_gefangen() and not tot:
		var zielt := waffe.zielen if waffe else 0.0
		var e := lerpf(Steuerung.empfindlichkeit, Steuerung.empfindlichkeit_visier, zielt)
		if waffe and waffe.werte.fov_visier < Waffe.FOV_VISIER:
			# Optik mit Vergrößerung: Maus im selben Verhältnis langsamer wie das Bild größer
			e *= lerpf(1.0, tan(deg_to_rad(waffe.werte.fov_visier) / 2.0) / tan(deg_to_rad(Waffe.FOV_VISIER) / 2.0), zielt)
		_blick.x -= event.relative.x * e * 57.2958
		_blick.y = clampf(_blick.y - event.relative.y * e * 57.2958, -88.0, 88.0)


func _physics_process(delta: float) -> void:
	tarnung.uhr += delta
	var steuert := Steuerung.ist_gefangen() and not tot
	var eingabe := Input.get_vector("links", "rechts", "vor", "zurueck") if steuert else Vector2.ZERO
	_duckt = Input.is_action_pressed("ducken") and steuert
	var richtung := (Basis(Vector3.UP, deg_to_rad(_blick.x)) * Vector3(eingabe.x, 0, eingabe.y)).normalized()
	var ziel_tempo := TEMPO_GEHEN
	if _duckt:
		ziel_tempo = TEMPO_DUCKEN
	elif sprintet_mit(eingabe):
		ziel_tempo = TEMPO_SPRINT * sprint_faktor
	elif waffe and waffe.zielen > 0.5:
		ziel_tempo = TEMPO_ZIELEN
	var ziel := richtung * ziel_tempo
	var horizontal := Vector3(velocity.x, 0, velocity.z)
	var rate := (BESCHLEUNIGUNG if richtung != Vector3.ZERO else BREMSEN) if is_on_floor() else LUFTSTEUERUNG
	horizontal = horizontal.lerp(ziel, 1.0 - exp(-rate * delta))
	velocity.x = horizontal.x
	velocity.z = horizontal.z
	if is_on_floor():
		if Input.is_action_just_pressed("springen") and steuert and not _duckt:
			velocity.y = SPRUNG
	else:
		velocity.y -= _schwerkraft * delta
	var fall := velocity.y
	move_and_slide()
	if is_on_floor() and not _war_am_boden:
		_landung = clampf(-fall / 8.0, 0.0, 1.0)
		if fall < -4.0:
			Tarnung.laerm(get_tree(), global_position, Tarnung.LAERM_LANDUNG * schritt_laerm)
	_war_am_boden = is_on_floor()
	_form.height = move_toward(_form.height, 1.2 if _duckt else 1.8, delta * 4.0)
	get_child(0).position.y = _form.height / 2.0
	var tempo := horizontal_tempo()
	if is_on_floor() and tempo > 0.3:
		schritt_phase += delta * tempo * 1.9
		var nr := int(schritt_phase / PI)
		if nr != _schritt_nr:
			_schritt_nr = nr
			if not _duckt:
				var rennt := tempo >= TEMPO_SPRINT * 0.8
				_spiele(Klang.schritt(), (-15.0 if rennt else -20.0) + linear_to_db(schritt_laerm), randf_range(0.9, 1.1), _schritte)
				Tarnung.laerm(get_tree(), global_position, (Tarnung.LAERM_SPRINT if rennt else Tarnung.LAERM_GEHEN) * schritt_laerm)
	_neigung = lerpf(_neigung, -eingabe.x * 1.2, 1.0 - exp(-delta * 8.0))


func _process(delta: float) -> void:
	if not tot:
		gesundheit.tick(delta)
		_kaufpunkt_suchen()
		_messen -= delta
		if _messen <= 0.0:
			_messen = Lichtmesser.TAKT
			tarnung_messen()
		if kaufpunkt and Input.is_action_just_pressed("benutzen") and Steuerung.ist_gefangen():
			if not kaufpunkt.benutzen(self):
				_spiele(Klang.absage(), -8.0)
	_rueckstoss = Rueckstoss.erholen(_rueckstoss, delta, 9.0)
	_landung = move_toward(_landung, 0.0, delta * 4.0)
	var hoehe := 0.35 if tot else (KOPF_DUCKEN if _duckt else KOPF_STEHEN)
	var zielt := waffe.zielen if waffe else 0.0
	var wipp := clampf(horizontal_tempo() / TEMPO_GEHEN, 0.0, 1.6) * lerpf(1.0, 0.25, zielt) if is_on_floor() else 0.0
	_kopf_hoehe = lerpf(_kopf_hoehe, hoehe, 1.0 - exp(-delta * (2.5 if tot else 12.0)))
	var fuesse := get_global_transform_interpolated().origin
	kopf.global_position = fuesse + Vector3(0, _kopf_hoehe - absf(sin(schritt_phase)) * 0.035 * wipp - ease(_landung, 0.5) * 0.08, 0)
	kopf.rotation_degrees = Vector3(_blick.y + _rueckstoss.y, _blick.x + _rueckstoss.x, 0.0)
	kamera.rotation_degrees.z = _neigung + sin(schritt_phase * 0.5) * 0.35 * wipp + (_todes_neigung if tot else 0.0)


var _todes_neigung := 0.0


## Licht an Hüfte und Kopf messen und daraus die Sichtbarkeit für die Zombies bestimmen.
func tarnung_messen() -> void:
	var huefte := global_position + Vector3(0, 0.5, 0)
	var augen := kopf.global_position if kopf else global_position + Vector3(0, KOPF_STEHEN, 0)
	tarnung.aktualisieren(lichtmesser.messen([huefte, augen]), _duckt, horizontal_tempo())


## Schlag eines Zombies. von = Ort des Angreifers (für die Richtungsanzeige im HUD).
func schaden_nehmen(menge: float, von: Vector3) -> void:
	if tot or menge <= 0.0:
		return
	var toedlich := gesundheit.schaden(menge)
	if toedlich and anzug.injektor_nutzen():
		gesundheit.aufstehen(Anzug.INJEKTOR_ANTEIL)
		toedlich = false
		aufgestanden.emit()
	# Kopf ruckt vom Schlag weg
	_rueckstoss += Vector2(randf_range(-2.5, 2.5), randf_range(2.0, 3.5))
	_spiele(Klang.spieler_treffer(), -4.0, randf_range(0.9, 1.05))
	verletzt.emit(menge, von)
	if toedlich:
		sterben()


## Übernimmt, was Anzugmodule und Skilltree (fertigkeiten) am Spieler ändern. Läuft nach jeder Änderung am Anzug.
func ausstattung_anwenden() -> void:
	var extra_plaetze: int = fertigkeiten.get("anzug_plaetze", 0)
	var extra_leben: float = fertigkeiten.get("leben", 0.0)
	var schneller: float = fertigkeiten.get("nachladen", 0.0)
	var sprint: float = fertigkeiten.get("sprint", 0.0)
	anzug.plaetze = Anzug.PLAETZE + extra_plaetze
	gesundheit.maximum_setzen(anzug.max_leben() + extra_leben)
	lade_tempo = anzug.lade_tempo() * (1.0 + schneller)
	schritt_laerm = anzug.schritt_laerm()
	sprint_faktor = 1.0 + sprint
	if arsenal:
		arsenal.plaetze = anzug.waffen_plaetze()
	_linse_setzen(anzug.hat("restlichtlinse"))


func _linse_setzen(an: bool) -> void:
	if an and _linse == null and kopf:
		# hängt am Spieler, deshalb zählt der Lichtmesser es nicht: man sieht mehr, wird aber nicht sichtbarer
		_linse = OmniLight3D.new()
		_linse.light_color = Color(0.62, 1.0, 0.72)
		_linse.light_energy = 0.5
		_linse.light_specular = 0.0
		_linse.omni_range = 12.0
		_linse.omni_attenuation = 0.7
		_linse.shadow_enabled = false
		kopf.add_child(_linse)
	if _linse:
		_linse.visible = an


func sterben() -> void:
	if tot:
		return
	tot = true
	gesundheit.tot = true
	gesundheit.wert = 0.0
	kaufpunkt = null
	_todes_neigung = randf_range(-35.0, 35.0)
	if waffe:
		waffe.visible = false
	gestorben.emit()


## Sucht den nächsten Kaufpunkt in Reichweite, auf den die Kamera ungefähr zeigt.
func _kaufpunkt_suchen() -> void:
	kaufpunkt = null
	var auge := kamera.global_position
	var blick := -kamera.global_basis.z
	var bester := -1.0
	for k in get_tree().get_nodes_in_group(Kaufpunkt.GRUPPE):
		var p := k as Kaufpunkt
		if not p.aktiv:
			continue
		var weg := p.global_position - auge
		var abstand := weg.length()
		if abstand > p.reichweite:
			continue
		var winkel := blick.dot(weg / maxf(abstand, 0.001))
		# nahe Punkte auch mit etwas schrägem Blick, damit man nicht genau zielen muss
		var schwelle := BLICK_WINKEL - 0.25 * (1.0 - abstand / p.reichweite)
		var wert := winkel - abstand * 0.05
		if winkel >= schwelle and wert > bester:
			bester = wert
			kaufpunkt = p


func _spiele(strom: AudioStream, lautstaerke: float, tonhoehe := 1.0, spieler: AudioStreamPlayer = null) -> void:
	var s := spieler if spieler else _geraeusch
	if strom == null or s == null:
		return
	s.stream = strom
	s.volume_db = lautstaerke
	s.pitch_scale = tonhoehe
	s.play()


## Wird von der Waffe pro Schuss aufgerufen (Grad).
func rueckstoss_geben(kick: Vector2) -> void:
	_blick.y = clampf(_blick.y + kick.y * ANTEIL_BLEIBT, -88.0, 88.0)
	_blick.x -= kick.x * ANTEIL_BLEIBT
	_rueckstoss += Vector2(-kick.x, kick.y) * (1.0 - ANTEIL_BLEIBT)


func sprintet() -> bool:
	if tot:
		return false
	var eingabe := Input.get_vector("links", "rechts", "vor", "zurueck") if Steuerung.ist_gefangen() else Vector2.ZERO
	return sprintet_mit(eingabe) and horizontal_tempo() > TEMPO_GEHEN * 0.8


func sprintet_mit(eingabe: Vector2) -> bool:
	return Input.is_action_pressed("sprinten") and eingabe.y < -0.5 and not _duckt and is_on_floor()


func horizontal_tempo() -> float:
	return Vector2(velocity.x, velocity.z).length()
