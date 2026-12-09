class_name Zombie
extends CharacterBody3D
## Zombie im Bunker: kriecht aus einem Einstieg, sucht mit der Wegfindung den Weg zum Spieler,
## schlägt zu, zuckt bei Treffern und fällt um. Aussehen und Trefferzonen: Blockmann (ZombieKoerper, Blockfigur).
## Er jagt nur, wen er bemerkt hat (Tarnung): Sehen hängt von Abstand, Blickfeld, freier Sicht und davon ab, wie gut
## der Spieler zu sehen ist (Licht, Ducken); Lärm lockt ihn an. Er weiß nur, was er selbst sieht oder hört: ohne
## freie Sicht und ohne Geräusch verliert er die Spur und sucht dort, wo er den Spieler zuletzt sah. Ohne Spur streift
## er im weiten Umkreis herum (Witterung). Wer im Dunkeln geduckt still hält, an dem läuft er vorbei.
## Harmlos (Zombie-Grube): greift nie an, sondern bleibt unter dem Spieler stehen und greift ins Leere.

signal verletzt(zombie: Zombie, zone: StringName, menge: float, toedlich: bool)
signal gestorben(zombie: Zombie, zone: StringName)
signal nachwuchs(kind: Zombie)     ## ein Zerfaller ist in kleine Zombies zerfallen (gegner/spezial/)

enum Zustand { AUFTAUCHEN, JAGEN, ANGRIFF, TOT, SUCHEN }
## Warum er sucht: ohne Spur (Witterung), einem Geräusch nach oder dort, wo er den Spieler aus den Augen verlor.
enum Grund { WITTERUNG, GERAEUSCH, VERLOREN }

const EBENE_ZOMBIE := 512          ## Render-Ebene 10: von allen Lampen beleuchtet
const ANGRIFF_ABSTAND := 1.45
const TREFFER_ABSTAND := 1.95
const ANGRIFF_TREFFER := 0.38      ## Sekunden bis der Schlag sitzt
const ANGRIFF_DAUER := 0.85
const ANGRIFF_PAUSE := 0.45       ## Atempause nach einem Schlag, bevor der nächste beginnt
const LIEGEN_BLEIBEN := 6.0
const HALT_HARMLOS := Vector2(2.5, 7.0)   ## harmlos: Abstand zum Spieler, in dem er stehen bleibt (von, bis)
const AUGEN := 1.6                ## Augenhöhe über den Füßen
const WAHRNEHMEN_TAKT := 0.2      ## Sekunden zwischen zwei Blicken
const SUCH_TEMPO := 0.6           ## Anteil des Tempos beim Suchen (alarmiert: volles Tempo)
const UMSEHEN := Vector2(1.2, 2.6)   ## so lange steht er an einer Stelle und sieht sich um

var leben := 100.0
var max_leben := 100.0
var tempo := 1.2
var gang := Wellen.Gang.SCHLURFEN
var schaden := 40.0
var harmlos := false
## Spezialgegner (gegner/spezial/): Art, und was an Sinnen und Körper anders ist. Normale Zombies: "" und 1.0.
var spezial := ""
var sicht_faktor := 1.0            ## 0 = blind (Horcher), über 1 sieht weiter (Nachtwache mit Lampe)
var hoer_faktor := 1.0             ## Lärm wird so viel weiter gehört
var alarm_umkreis := Tarnung.ALARM_UMKREIS   ## wer im Umkreis das Knurren beim Entdecken hört (Schreier: viel weiter)
var groesse := 1.0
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
var _festgenietet := 0.0
var _zeitfelder: Dictionary = {}
var _letzter_ort := Vector3.ZERO
var _ort_pruefen := 2.0
var _versatz := Vector3.ZERO       ## harmlose Zombies verteilen sich um den Punkt unter dem Spieler
var _steht := false
var _halt := 0.0                   ## harmlos: so weit vom Spieler (waagrecht) bleibt er stehen, damit man ihn sieht
## Wie sehr er den Spieler bemerkt hat (0..1); bei 1 jagt er.
var aufmerksamkeit := 0.0
## Wo er den Spieler zuletzt gesehen oder gehört hat bzw. wohin er beim Suchen geht.
var spur := Vector3.ZERO
var alarmiert := false             ## von Lärm angelockt: läuft mit vollem Tempo zur Spur
var such_grund := Grund.WITTERUNG
var _spur_rest := 0                ## so viele Stellen sucht er um die Spur herum ab, bevor er wieder der Witterung folgt
var _zuletzt_gesehen := 0.0
var _wahrnehmen := 0.0
var _umsehen := 0.0
var _umsehen_dreh := 0.0
var _zufall := RandomNumberGenerator.new()


func einrichten(werte: Dictionary) -> Zombie:
	sorte = werte.get("sorte", sorte)
	max_leben = werte.get("leben", max_leben)
	leben = max_leben
	tempo = werte.get("tempo", tempo)
	gang = werte.get("gang", gang)
	schaden = werte.get("schaden", schaden)
	harmlos = werte.get("harmlos", harmlos)
	spezial = werte.get("spezial", spezial)
	sicht_faktor = werte.get("sicht", sicht_faktor)
	hoer_faktor = werte.get("hoeren", hoer_faktor)
	alarm_umkreis = werte.get("alarm", alarm_umkreis)
	groesse = werte.get("groesse", groesse)
	ziel = werte.get("ziel")
	return self


func _ready() -> void:
	add_to_group(Resonanz.GRUPPE_ZIELE)
	collision_layer = 8
	collision_mask = 1 | 2
	floor_snap_length = 0.4
	safe_margin = 0.02
	_form = CollisionShape3D.new()
	var kapsel := CapsuleShape3D.new()
	kapsel.radius = 0.32 * clampf(groesse, 0.8, 1.3)
	kapsel.height = 1.75 * groesse
	_form.shape = kapsel
	_form.position.y = 0.875 * groesse
	add_child(_form)
	_figur = ZombieKoerper.laden(self, sorte)
	if groesse != 1.0:
		_figur.scale *= groesse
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
	_zufall.randomize()
	_wahrnehmen = randf() * WAHRNEHMEN_TAKT
	if not harmlos:
		add_to_group(Tarnung.GRUPPE_HOERER)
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
	_form.disabled = false
	agent.avoidance_enabled = true
	_letzter_ort = global_position
	steckt_seit = _jetzt()
	if harmlos or ziel == null:
		zustand = Zustand.JAGEN
		_gehen()
	elif zustand == Zustand.AUFTAUCHEN:
		# weiß nicht, wo der Spieler ist: der Witterung nach
		suchen_bei(ziel.tarnung.witterung(ziel.global_position, ziel.tarnung.uhr, _zufall), 0, false)


func _physics_process(delta: float) -> void:
	if _festgenietet > 0.0 and zustand != Zustand.TOT:
		_festgenietet = maxf(0.0, _festgenietet - delta)
		return
	match zustand:
		Zustand.AUFTAUCHEN, Zustand.TOT:
			return
		Zustand.JAGEN:
			_jagen(delta)
		Zustand.ANGRIFF:
			_angreifen(delta)
		Zustand.SUCHEN:
			_suchen(delta)
	if not harmlos and ziel != null and zustand != Zustand.TOT:
		_wahrnehmen -= delta
		if _wahrnehmen <= 0.0:
			_wahrnehmen += WAHRNEHMEN_TAKT
			_wahrnehmung(WAHRNEHMEN_TAKT)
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
		# harmlos: immer zum Spieler; sonst dorthin, wo er ihn zuletzt gesehen hat
		agent.target_position = (ziel.global_position + _versatz) if harmlos else spur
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
	_laufen(delta, tempo)


## Dem Weg des Agenten folgen (Ausweichen übernimmt _bewegen) und merken, ob er vorankommt.
func _laufen(delta: float, wie_schnell: float) -> void:
	var naechster := agent.get_next_path_position()
	var richtung := naechster - global_position
	richtung.y = 0.0
	var gewollt := Vector3.ZERO
	if richtung.length() > 0.05:
		gewollt = richtung.normalized() * wie_schnell * (0.25 if _stolpern > 0.0 else 1.0)
	agent.velocity = gewollt
	_ort_pruefen -= delta
	if _ort_pruefen <= 0.0:
		_ort_pruefen = 2.0
		if global_position.distance_to(_letzter_ort) > 0.6:
			steckt_seit = _jetzt()
		_letzter_ort = global_position


# --- Suchen, Sehen, Hören --------------------------------------------------------------------------

## Zur Stelle gehen und dort suchen. rest = so viele Stellen in der Nähe sucht er danach noch ab.
## alarmiert: von Lärm angelockt, läuft mit vollem Tempo. grund: wem er folgt (für die Anzeige im HUD).
func suchen_bei(ort: Vector3, rest := 2, ist_alarmiert := false, grund := Grund.WITTERUNG) -> void:
	if zustand == Zustand.TOT or harmlos:
		return
	zustand = Zustand.SUCHEN
	spur = ort
	_spur_rest = rest
	alarmiert = ist_alarmiert
	such_grund = grund
	_umsehen = 0.0
	agent.target_position = spur
	_gehen()


func _suchen(delta: float) -> void:
	_stolpern = maxf(_stolpern - delta, 0.0)
	if aufmerksamkeit > 0.4 and not alarmiert:
		# hat etwas bemerkt: bleibt stehen und starrt hin (die Drehung macht _wahrnehmung)
		agent.velocity = Vector3.ZERO
		steckt_seit = _jetzt()
		return
	if _umsehen > 0.0:
		# steht und sieht sich um (mit Absicht, steckt also nicht fest)
		_umsehen -= delta
		agent.velocity = Vector3.ZERO
		steckt_seit = _jetzt()
		rotation.y += sin(_umsehen * 2.2) * _umsehen_dreh * delta
		if _umsehen <= 0.0:
			_naechste_spur()
		return
	var flach := Vector2(spur.x - global_position.x, spur.z - global_position.z)
	if flach.length() < 1.0 or agent.is_navigation_finished() or _jetzt() - steckt_seit > 3.0:
		_umsehen = _zufall.randf_range(UMSEHEN.x, UMSEHEN.y)
		_umsehen_dreh = _zufall.randf_range(1.0, 1.8) * (1.0 if _zufall.randf() < 0.5 else -1.0)
		alarmiert = false
		agent.velocity = Vector3.ZERO
		steckt_seit = _jetzt()
		_spiele("Idle", _zufall.randf_range(0.8, 1.1))
		return
	_laufen(delta, tempo if alarmiert else minf(tempo, maxf(tempo * SUCH_TEMPO, 1.0)))


## Nächste Stelle: erst rund um die Spur, dann wieder der Witterung nach.
func _naechste_spur() -> void:
	if _spur_rest > 0:
		var winkel := _zufall.randf() * TAU
		var ort := spur + Vector3(cos(winkel), 0.0, sin(winkel)) * _zufall.randf_range(2.5, 5.0)
		suchen_bei(ort, _spur_rest - 1, false, such_grund)
	else:
		suchen_bei(ziel.tarnung.witterung(ziel.global_position, ziel.tarnung.uhr, _zufall), 0, false)


## Ein Blick (alle WAHRNEHMEN_TAKT Sekunden): sieht er den Spieler, steigt die Aufmerksamkeit, bis er jagt.
## Wer jagt, verliert den Spieler erst, wenn er ihn VERLIEREN Sekunden lang nicht mehr sieht.
func _wahrnehmung(dt: float) -> void:
	var t := ziel.tarnung
	var jetzt := t.uhr
	if ziel.tot:
		return
	var augen := global_position + Vector3(0, AUGEN, 0)
	var kopf := ziel.kopf.global_position if ziel.kopf else ziel.global_position + Vector3(0, 1.5, 0)
	var abstand := augen.distance_to(kopf)
	var weite := Tarnung.erkennungsweite(t.sichtbarkeit) * sicht_faktor
	if zustand == Zustand.JAGEN or zustand == Zustand.ANGRIFF:
		# nur mit freier Sicht: durch Wände weiß er nichts, und wer sich gut versteckt, ist schneller weg
		# (Blinde spüren nur, wer direkt vor ihnen steht; sonst folgen sie dem, was sie hören)
		if abstand < maxf(Tarnung.halteweite(t.sichtbarkeit) * sicht_faktor, Tarnung.NAHSINN) and sieht_frei(augen):
			_zuletzt_gesehen = jetzt
			spur = ziel.global_position
		elif zustand == Zustand.JAGEN and jetzt - _zuletzt_gesehen > Tarnung.VERLIEREN:
			aufmerksamkeit = 0.5
			suchen_bei(spur, 3, false, Grund.VERLOREN)
			t.melden_spur(false, jetzt)
			return
		t.melden(1.0, true, jetzt)
		return
	var weg := Vector3(kopf.x - global_position.x, 0.0, kopf.z - global_position.z)
	var vorne := Vector3(sin(rotation.y), 0.0, cos(rotation.y))
	var im_blick := abstand < Tarnung.NAHSINN or (abstand < weite and vorne.dot(weg.normalized()) > Tarnung.BLICKKEGEL)
	if im_blick and sieht_frei(augen):
		aufmerksamkeit += Tarnung.zunahme(abstand, weite) * dt
		# kurz hinsehen: stehen bleiben und in die Richtung drehen
		if aufmerksamkeit > 0.35 and aufmerksamkeit < 1.0:
			rotation.y = lerp_angle(rotation.y, atan2(weg.x, weg.z), 0.5)
	else:
		aufmerksamkeit = maxf(aufmerksamkeit - Tarnung.ABNAHME * dt, 0.0)
	if aufmerksamkeit >= 1.0:
		entdecken()
		return
	if aufmerksamkeit > 0.0:
		t.melden(aufmerksamkeit, false, jetzt)
	if such_grund != Grund.WITTERUNG:
		t.melden_spur(such_grund == Grund.GERAEUSCH, jetzt)


## Freie Sicht von den Augen auf Kopf oder Brust des Spielers (nur Wände und feste Teile verdecken).
func sieht_frei(augen: Vector3) -> bool:
	var raum := get_world_3d().direct_space_state
	var kopf := ziel.kopf.global_position if ziel.kopf else ziel.global_position + Vector3(0, 1.5, 0)
	var brust := ziel.global_position + Vector3(0, 0.6 if ziel.tarnung.duckt else 1.0, 0)
	for p in [kopf, brust]:
		if raum.intersect_ray(PhysicsRayQueryParameters3D.create(augen, p, 1)).is_empty():
			return true
	return false


## Hat den Spieler bemerkt: knurrt und jagt. Zombies in der Nähe hören das Knurren und kommen nachsehen
## (jagen aber erst, wenn sie den Spieler selbst sehen).
func entdecken(rufen := true) -> void:
	if zustand == Zustand.TOT or zustand == Zustand.AUFTAUCHEN or harmlos:
		return
	var war_jagd := zustand == Zustand.JAGEN or zustand == Zustand.ANGRIFF
	aufmerksamkeit = 1.0
	alarmiert = false
	if ziel:
		_zuletzt_gesehen = ziel.tarnung.uhr
		spur = ziel.global_position
		ziel.tarnung.melden(1.0, true, _zuletzt_gesehen)
	if war_jagd:
		return
	zustand = Zustand.JAGEN
	_umsehen = 0.0
	_pfad_zeit = 0.0
	_gehen()
	if rufen:
		_rufen(Klang.zombie_stimme(), 2.0)
		for z in get_tree().get_nodes_in_group(Tarnung.GRUPPE_HOERER):
			if z != self and (z as Node3D).global_position.distance_to(global_position) < alarm_umkreis:
				z.alarm(spur)


## Ein anderer Zombie hat den Spieler entdeckt: zur Stelle laufen und selbst nachsehen.
func alarm(ort: Vector3) -> void:
	if harmlos or zustand in [Zustand.TOT, Zustand.AUFTAUCHEN, Zustand.JAGEN, Zustand.ANGRIFF]:
		return
	suchen_bei(ort, 2, true, Grund.GERAEUSCH)
	aufmerksamkeit = maxf(aufmerksamkeit, 0.4)


## Lärm gehört. genau: so nah, dass er weiß, wo der Spieler steht; sonst läuft er zur Stelle und sucht.
func hoeren(ort: Vector3, genau: bool) -> void:
	if harmlos or zustand == Zustand.TOT or zustand == Zustand.AUFTAUCHEN:
		return
	if zustand == Zustand.JAGEN or zustand == Zustand.ANGRIFF:
		# wer schon jagt, hört, wohin der Spieler läuft
		if ziel:
			_zuletzt_gesehen = ziel.tarnung.uhr
			spur = ort
		return
	if genau:
		entdecken()
		return
	var ungenau := global_position.distance_to(ort) * 0.08
	var winkel := _zufall.randf() * TAU
	suchen_bei(ort + Vector3(cos(winkel), 0.0, sin(winkel)) * ungenau, 2, true, Grund.GERAEUSCH)
	aufmerksamkeit = maxf(aufmerksamkeit, 0.3)
	if ziel:
		ziel.tarnung.melden_spur(true, ziel.tarnung.uhr)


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
	if zustand == Zustand.TOT or zustand == Zustand.AUFTAUCHEN or _festgenietet > 0.0:
		return
	var dt := get_physics_process_delta_time()
	var zeit: float = get_meta(Wirkung.ZEITLUPE_META, 1.0)   # Zeitriss (Resonanz) bremst
	velocity.x = sicher.x * zeit
	velocity.z = sicher.z * zeit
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


func zeitfeld_setzen(id: int, faktor: float) -> void:
	if faktor >= 1.0:
		_zeitfelder.erase(id)
	else:
		_zeitfelder[id] = faktor
	if _zeitfelder.is_empty():
		if has_meta(Wirkung.ZEITLUPE_META):
			remove_meta(Wirkung.ZEITLUPE_META)
	else:
		set_meta(Wirkung.ZEITLUPE_META, _zeitfelder.values().min())


func festnieten(sekunden: float) -> void:
	if zustand in [Zustand.AUFTAUCHEN, Zustand.TOT]:
		return
	_festgenietet = maxf(_festgenietet, sekunden)
	velocity = Vector3.ZERO
	agent.velocity = Vector3.ZERO
	zustand = Zustand.JAGEN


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
		if zustand == Zustand.SUCHEN:
			entdecken()   # getroffen: jetzt weiß er, wo der Schütze ist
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


## Sofort mitten im Raum, ohne aus einem Einstieg zu kriechen, und gleich auf der Jagd (Splitter des Zerfallers).
func sofort_da(ort: Vector3) -> void:
	global_position = ort
	reset_physics_interpolation()
	_aufgetaucht()
	entdecken(false)


## Aus der Partie nehmen, ohne dass es als Kill zählt (z. B. zu weit weg oder festgesteckt).
func zurueckziehen() -> void:
	zustand = Zustand.TOT
	queue_free()


func zerfallen() -> void:
	if ist_tot() and is_instance_valid(_figur):
		_figur.hide()
		queue_free()


func ist_tot() -> bool:
	return zustand == Zustand.TOT


func _gehen() -> void:
	if zustand == Zustand.SUCHEN and not alarmiert:
		_spiele("Walk", clampf(minf(tempo, maxf(tempo * SUCH_TEMPO, 1.0)) / 0.9, 0.7, 1.7))
		return
	match gang:
		Wellen.Gang.SCHLURFEN:
			_spiele("Walk", clampf(tempo / 0.9, 0.7, 1.7))
		Wellen.Gang.TRABEN:
			_spiele("Run", clampf(tempo / 3.4, 0.6, 1.3))
		_:
			_spiele("Run_Arms", clampf(tempo / 3.9, 0.7, 1.3))


func _animation_fertig(name: StringName) -> void:
	if name == &"HitReact" and (zustand == Zustand.JAGEN or (zustand == Zustand.SUCHEN and _umsehen <= 0.0)):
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
