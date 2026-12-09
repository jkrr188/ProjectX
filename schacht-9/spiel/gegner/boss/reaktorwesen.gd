class_name Reaktorwesen
extends Node
## Endboss des Run-Modus in der Reaktorhalle: ein riesiger Blockmann mit glühendem Kern in der Brust (Sorte
## „reaktorwesen“ in ZombieKoerper.SORTEN). Hängt wie das Spezialverhalten am Zombie: Laufen, Faustschlag, Treffer und
## Tod macht der Zombie selbst, dazu kommen hier
##   Ansturm: steht der Spieler weiter weg, holt er aus, brüllt und rennt geradeaus los; wer im Weg steht, fliegt.
##   Stampfer: steht der Spieler nah, stampft er auf, die Druckwelle trifft im Umkreis (abnehmend nach außen).
##   Helfer: bei zwei Dritteln und einem Drittel seines Lebens brüllt er und ruft Zombies (helfer_rufen, die RunRegie
##   schickt sie aus den Einstiegen der Halle).
## Er weiß immer, wo der Spieler ist: Verstecken hilft gegen ihn nicht.

signal helfer_rufen(anzahl: int)

const SORTE := "reaktorwesen"
const NAME := "Reaktorwesen"
const LEBEN := 12000.0            ## auf Normal; Leicht/Schwer über Wellen.LEBEN_FAKTOR
const SCHADEN := 55.0             ## Faustschlag auf Normal
const TEMPO := 2.2
const GROESSE := 1.7              ## passt mit 3 m gerade noch durch die Schotte
const HELFER_BEI := [0.66, 0.33]  ## Anteil des Lebens, bei dem er Helfer ruft
const HELFER := 5
const KERN := Color(0.35, 0.95, 1.0)
const TAKT := 0.25

const ANSTURM_WEITE := Vector2(7.0, 24.0)   ## so weit muss der Spieler weg sein
const ANSTURM_PAUSE := Vector2(7.0, 11.0)
const ANSTURM_AUSHOLEN := 0.9
const ANSTURM_TEMPO := 9.5
const ANSTURM_DAUER := 1.7
const ANSTURM_TREFFER := 1.9      ## so nah muss er beim Rennen kommen
const ANSTURM_SCHADEN := 50.0
const STAMPF_WEITE := 5.5
const STAMPF_NAH := 3.6           ## so nah muss der Spieler stehen, damit er stampft
const STAMPF_PAUSE := Vector2(5.0, 8.0)
const STAMPF_AUSHOLEN := 0.8
const STAMPF_SCHADEN := 40.0

enum Zug { NICHTS, ANSTURM_AUSHOLEN, ANSTURM, STAMPF_AUSHOLEN }

var zombie: Zombie
var zug := Zug.NICHTS
var stufe := Wellen.Stufe.NORMAL
var gerufen := 0                  ## so oft hat er schon Helfer gerufen

var _takt := 0.0
var _zeit := 0.0                  ## Sekunden im aktuellen Zug
var _bis_ansturm := 5.0
var _bis_stampf := 3.0
var _richtung := Vector3.FORWARD
var _getroffen := false
var _licht: OmniLight3D


## Werte für Zombie.einrichten.
static func werte(schwierigkeit: int, ziel: Spieler) -> Dictionary:
	return {
		"sorte": SORTE,
		"spezial": SORTE,
		"leben": LEBEN * Wellen.LEBEN_FAKTOR[schwierigkeit],
		"tempo": TEMPO,
		"gang": Wellen.Gang.TRABEN,
		"schaden": SCHADEN * Wellen.SCHADEN_FAKTOR[schwierigkeit],
		"groesse": GROESSE,
		"sicht": 2.0,
		"ziel": ziel,
	}


## Hängt das Verhalten an den Zombie (vor oder nach add_child).
static func ausstatten(z: Zombie, schwierigkeit: int) -> Reaktorwesen:
	var r := Reaktorwesen.new()
	r.name = NAME
	r.stufe = schwierigkeit
	z.add_child(r)
	return r


func _ready() -> void:
	zombie = get_parent() as Zombie
	if zombie == null:
		return
	zombie.gestorben.connect(func(_z, _zone): _kern_aus())
	_licht = OmniLight3D.new()
	_licht.position = Vector3(0, 1.45 * GROESSE, 0.5)
	_licht.light_color = KERN
	_licht.light_energy = 2.2
	_licht.omni_range = 6.0
	_licht.light_volumetric_fog_energy = 2.0
	zombie.add_child.call_deferred(_licht)   # der Zombie baut gerade selbst noch seine Kinder auf


func _physics_process(delta: float) -> void:
	if zombie == null or zombie.ist_tot() or zombie.zustand == Zombie.Zustand.AUFTAUCHEN:
		return
	var ziel := zombie.ziel
	if ziel == null or ziel.tot:
		return
	_helfer_pruefen()
	_takt -= delta
	if _takt <= 0.0:
		_takt = TAKT
		# immer auf der Spur: wer ihn verloren hat, wird sofort wieder gefunden
		if zombie.zustand == Zombie.Zustand.SUCHEN:
			zombie.entdecken(false)
		elif zombie.zustand == Zombie.Zustand.JAGEN:
			zombie.spur = ziel.global_position
	_bis_ansturm -= delta
	_bis_stampf -= delta
	_zeit += delta
	var weg := ziel.global_position - zombie.global_position
	weg.y = 0.0
	match zug:
		Zug.NICHTS:
			if zombie.zustand != Zombie.Zustand.JAGEN:
				return
			var d := weg.length()
			if _bis_stampf <= 0.0 and d < STAMPF_NAH:
				_beginnen(Zug.STAMPF_AUSHOLEN)
			elif _bis_ansturm <= 0.0 and d > ANSTURM_WEITE.x and d < ANSTURM_WEITE.y and zombie.sieht_frei(zombie.global_position + Vector3(0, 2.4, 0)):
				_beginnen(Zug.ANSTURM_AUSHOLEN)
		Zug.ANSTURM_AUSHOLEN:
			zombie.festnieten(0.2)
			_drehen(weg, delta)
			if _zeit >= ANSTURM_AUSHOLEN:
				_richtung = weg.normalized() if weg.length() > 0.1 else _richtung
				_getroffen = false
				zug = Zug.ANSTURM
				_zeit = 0.0
				zombie._spiele("Run_Arms", 1.6)
		Zug.ANSTURM:
			_rennen(delta, ziel)
		Zug.STAMPF_AUSHOLEN:
			zombie.festnieten(0.2)
			_drehen(weg, delta)
			if _zeit >= STAMPF_AUSHOLEN:
				stampfen()
				_ende()


func _beginnen(neu: Zug) -> void:
	zug = neu
	_zeit = 0.0
	zombie.festnieten(0.2)
	if neu == Zug.ANSTURM_AUSHOLEN:
		_bruellen(0.0)
		zombie._spiele("Idle_Attack", 1.2)
	else:
		zombie._spiele("Punch", 0.7)
		Effekte.klang_bei(zombie.get_parent(), Klang.zombie_angriff(), zombie.global_position + Vector3(0, 2.5, 0), 2.0, 0.6)


func _ende() -> void:
	zug = Zug.NICHTS
	_zeit = 0.0
	_bis_ansturm = randf_range(ANSTURM_PAUSE.x, ANSTURM_PAUSE.y)
	_bis_stampf = randf_range(STAMPF_PAUSE.x, STAMPF_PAUSE.y)
	zombie.festnieten(0.0)
	zombie._gehen()


func _drehen(weg: Vector3, delta: float) -> void:
	if weg.length() > 0.1:
		zombie.rotation.y = lerp_angle(zombie.rotation.y, atan2(weg.x, weg.z), 1.0 - exp(-6.0 * delta))


## Geradeaus rennen; trifft er den Spieler, fliegt der zurück. Eine Wand oder das Ende der Zeit beendet den Ansturm.
func _rennen(delta: float, ziel: Spieler) -> void:
	zombie.festnieten(0.2)
	var zeit: float = zombie.get_meta(Wirkung.ZEITLUPE_META) if zombie.has_meta(Wirkung.ZEITLUPE_META) else 1.0
	zombie.velocity = _richtung * ANSTURM_TEMPO * zeit + Vector3(0, -0.5, 0)
	zombie.rotation.y = atan2(_richtung.x, _richtung.z)
	zombie.move_and_slide()
	var zum_spieler := ziel.global_position - zombie.global_position
	zum_spieler.y = 0.0
	if not _getroffen and zum_spieler.length() < ANSTURM_TREFFER:
		_getroffen = true
		ziel.schaden_nehmen(ANSTURM_SCHADEN * Wellen.SCHADEN_FAKTOR[stufe], zombie.global_position)
		ziel.rueckstoss_geben(Vector2(randf_range(-2.0, 2.0), 3.0))
	var gegen_wand := false
	for i in zombie.get_slide_collision_count():
		var n := zombie.get_slide_collision(i).get_normal()
		if absf(n.y) < 0.5 and n.dot(_richtung) < -0.6:
			gegen_wand = true
	if gegen_wand:
		Effekte.klang_bei(zombie.get_parent(), Klang.schott_ende(), zombie.global_position + Vector3(0, 1.5, 0), 4.0, 0.7)
		Tarnung.laerm(zombie.get_tree(), zombie.global_position, 20.0)
	if gegen_wand or _zeit >= ANSTURM_DAUER:
		_ende()
		if gegen_wand:
			zombie.festnieten(0.8)   # prallt ab und braucht einen Moment


## Druckwelle: Schaden im Umkreis (innen voll, am Rand die Hälfte), Wackeln, Staubring, laut.
func stampfen() -> void:
	var welt := zombie.get_parent()
	var ort := zombie.global_position
	var ziel := zombie.ziel
	if ziel and not ziel.tot:
		var d := Vector2(ziel.global_position.x - ort.x, ziel.global_position.z - ort.z).length()
		if d < STAMPF_WEITE and ziel.global_position.y - ort.y < 1.5:
			ziel.schaden_nehmen(STAMPF_SCHADEN * Wellen.SCHADEN_FAKTOR[stufe] * (1.0 - 0.5 * d / STAMPF_WEITE), ort)
		elif d < STAMPF_WEITE * 3.0:
			ziel.rueckstoss_geben(Vector2(randf_range(-0.6, 0.6), 0.8))
	Effekte.klang_bei(welt, Klang.schott_ende(), ort + Vector3(0, 0.3, 0), 6.0, 0.55)
	Tarnung.laerm(zombie.get_tree(), ort, 25.0)
	_ring(welt, ort)


func _ring(welt: Node, ort: Vector3) -> void:
	var ring := MeshInstance3D.new()
	var form := TorusMesh.new()
	form.inner_radius = 0.85
	form.outer_radius = 1.0
	ring.mesh = form
	var stoff := StandardMaterial3D.new()
	stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	stoff.albedo_color = Color(KERN, 0.8)
	ring.material_override = stoff
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.layers = Zombie.EBENE_ZOMBIE
	welt.add_child(ring)
	ring.global_position = ort + Vector3(0, 0.1, 0)
	ring.scale = Vector3(0.5, 0.3, 0.5)
	var t := ring.create_tween().set_parallel()
	t.tween_property(ring, "scale", Vector3(STAMPF_WEITE, 0.3, STAMPF_WEITE), 0.45).set_ease(Tween.EASE_OUT)
	t.tween_property(stoff, "albedo_color:a", 0.0, 0.5)
	t.chain().tween_callback(ring.queue_free)


func _helfer_pruefen() -> void:
	if gerufen >= HELFER_BEI.size():
		return
	var anteil := zombie.leben / maxf(zombie.max_leben, 1.0)
	if anteil <= float(HELFER_BEI[gerufen]):
		gerufen += 1
		_bruellen(4.0)
		helfer_rufen.emit(HELFER)


func _bruellen(lautstaerke: float) -> void:
	Effekte.klang_bei(zombie.get_parent(), Klang.zombie_angriff(), zombie.global_position + Vector3(0, 2.6, 0), lautstaerke, 0.5)
	if _licht:
		var t := create_tween()
		t.tween_property(_licht, "light_energy", 7.0, 0.15)
		t.tween_property(_licht, "light_energy", 2.2, 0.8)


func _kern_aus() -> void:
	if _licht:
		create_tween().tween_property(_licht, "light_energy", 0.0, 2.5)
