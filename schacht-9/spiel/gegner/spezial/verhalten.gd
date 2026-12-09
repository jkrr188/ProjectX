class_name Spezialverhalten
extends Node
## Hängt am Zombie und gibt ihm das Eigene seiner Art (Zombie.spezial, Tabelle in Spezialgegner):
##   Lampenschläger: sucht, solange er den Spieler nicht jagt, Lampen in seinem Bereich und schlägt sie kaputt.
##   Horcher: nichts extra – blind und mit feinem Gehör über Zombie.sicht_faktor/hoer_faktor.
##   Nachtwache: trägt eine Taschenlampe. Ihr Licht zählt im Lichtmesser, wen sie anleuchtet, der wird gesehen.
##   Schreier: schreit beim Entdecken (der weite Alarm-Umkreis steht in Zombie.alarm_umkreis).
##   Zerfaller: zerfällt beim Tod in drei kleine, schnelle Zombies (Zombie.nachwuchs, die Regie zählt sie mit).

const TAKT := 0.25
const LAMPEN_WEITE := 14.0     ## so weit sucht der Lampenschläger nach Lampen
const LAMPE_NAH := 2.2         ## so nah (waagrecht) unter der Lampe schlägt er zu …
const LAMPE_WURF := 4.5        ## … und kommt er nicht näher heran, wirft er aus dieser Entfernung
const LAMPEN_PAUSE := 5.0      ## Atempause nach einer Lampe
const LAMPE_ENERGIE := 3.2
const LAMPE_AUFGEBEN := 12.0   ## kommt er so lange nicht unter die Lampe (zu hoch, verstellt), lässt er sie

var zombie: Zombie
var lampe: SpotLight3D         ## Taschenlampe der Nachtwache
var ziel_lampe: Light3D        ## Lampe, zu der der Lampenschläger gerade geht
var zerschlagen := 0           ## so viele Lampen hat er schon kaputt gemacht

var _takt := 0.0
var _pause := 0.0
var _schlag := -1.0
var _jagte := false
var _lampe_seit := 0.0


func _ready() -> void:
	zombie = get_parent() as Zombie
	if zombie == null:
		return
	zombie.gestorben.connect(_gestorben)
	if zombie.spezial == "nachtwache":
		_taschenlampe.call_deferred()   # der Zombie baut gerade selbst noch seine Kinder auf


func _physics_process(delta: float) -> void:
	if zombie == null or zombie.ist_tot():
		return
	_pause = maxf(_pause - delta, 0.0)
	if _schlag >= 0.0:
		_schlag -= delta
		if _schlag < 0.0:
			_lampe_kaputt()
	_takt -= delta
	if _takt > 0.0:
		return
	_takt = TAKT
	var jagt := zombie.zustand == Zombie.Zustand.JAGEN or zombie.zustand == Zombie.Zustand.ANGRIFF
	if jagt and not _jagte and zombie.spezial == "schreier":
		_schreien()
	_jagte = jagt
	match zombie.spezial:
		"lampenschlaeger":
			_lampen_suchen(jagt)
		"nachtwache":
			_lampe_ausrichten()


# --- Lampenschläger ----------------------------------------------------------------------------

func _beleuchtung() -> Beleuchtung:
	var b := zombie.get_parent() as Bunker
	return b.licht if b else null


func _lampen_suchen(jagt: bool) -> void:
	if _schlag >= 0.0:
		return   # holt gerade aus
	if jagt or zombie.zustand != Zombie.Zustand.SUCHEN:
		ziel_lampe = null
		return
	var licht := _beleuchtung()
	if licht == null:
		return
	if ziel_lampe == null or not is_instance_valid(ziel_lampe) or not ziel_lampe.visible:
		ziel_lampe = null
		if _pause > 0.0:
			return
		var l := licht.lampe_bei(zombie.global_position, LAMPEN_WEITE)
		# nur Lampen im eigenen Bereich (jede Lampe leuchtet nur dort, siehe Bunker.ebene_von)
		var ebene := Bunker.ebene_bei(zombie.global_position)
		if l and (ebene == 0 or l.light_cull_mask & ebene != 0):
			ziel_lampe = l
			_lampe_seit = 0.0
	if ziel_lampe == null:
		return
	_lampe_seit += TAKT
	if _lampe_seit > LAMPE_AUFGEBEN:
		ziel_lampe = null
		_pause = LAMPEN_PAUSE
		return
	var unter := ziel_lampe.global_position
	unter.y = zombie.global_position.y
	var weg := Vector2(unter.x - zombie.global_position.x, unter.z - zombie.global_position.z)
	if weg.length() < LAMPE_NAH or (weg.length() < LAMPE_WURF and zombie.agent.is_navigation_finished()):
		zombie.rotation.y = atan2(weg.x, weg.y)
		zombie._spiele("Idle_Attack", 1.4)
		_schlag = 0.45
	elif zombie.spur.distance_to(unter) > 1.0:
		zombie.suchen_bei(unter, 0)


func _lampe_kaputt() -> void:
	var licht := _beleuchtung()
	var l := ziel_lampe
	ziel_lampe = null
	_pause = LAMPEN_PAUSE
	if licht == null or l == null or not is_instance_valid(l) or zombie.ist_tot():
		return
	var welt := zombie.get_parent()
	licht.zerschlagen(l)
	zerschlagen += 1
	Effekte._partikel(welt, l.global_position, Vector3.DOWN, Effekte._funken(), 26, 4.0, 0.7, Vector3(0.02, 0.02, 0.02))
	Effekte.klang_bei(welt, Klang.datei("platesHit1.ogg"), l.global_position, 0.0, 1.4)
	Effekte.klang_bei(welt, Klang.datei("impactMetal_000.ogg"), l.global_position, -4.0, 1.8)
	Tarnung.laerm(get_tree(), l.global_position, 9.0)
	zombie._gehen()


# --- Nachtwache --------------------------------------------------------------------------------

func _taschenlampe() -> void:
	var g := zombie.groesse
	var halter := Node3D.new()
	halter.position = Vector3(-0.24, 1.3, 0.3) * g
	zombie.add_child(halter)
	var koerper := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = 0.045
	z.bottom_radius = 0.03
	z.height = 0.26
	z.radial_segments = 10
	z.rings = 1
	koerper.mesh = z
	koerper.material_override = Stoffe.metall(Color(0.12, 0.12, 0.13), 0.5, 0.7)
	koerper.rotation.x = PI / 2.0
	koerper.layers = Zombie.EBENE_ZOMBIE
	halter.add_child(koerper)
	var glas := MeshInstance3D.new()
	var scheibe := CylinderMesh.new()
	scheibe.top_radius = 0.042
	scheibe.bottom_radius = 0.042
	scheibe.height = 0.01
	scheibe.radial_segments = 10
	scheibe.rings = 1
	glas.mesh = scheibe
	glas.material_override = Stoffe.leucht(Color(1.0, 0.95, 0.8), 6.0)
	glas.rotation.x = PI / 2.0
	glas.position = Vector3(0, 0, 0.135)
	glas.layers = Zombie.EBENE_ZOMBIE
	halter.add_child(glas)
	lampe = SpotLight3D.new()
	lampe.light_color = Color(1.0, 0.94, 0.8)
	lampe.light_energy = LAMPE_ENERGIE
	lampe.spot_range = 16.0
	lampe.spot_angle = 24.0
	lampe.spot_angle_attenuation = 0.6
	lampe.shadow_enabled = false
	# SpotLight leuchtet nach -Z, der Zombie schaut nach +Z; leicht nach unten geneigt
	lampe.rotation = Vector3(deg_to_rad(-10.0), PI, 0.0)
	lampe.position = Vector3(0, 0, 0.15)
	halter.add_child(lampe)
	_lampe_ausrichten()


## Die Lampe leuchtet nur in dem Bereich, in dem die Nachtwache steht (sonst schiene sie durch Wände).
func _lampe_ausrichten() -> void:
	if lampe == null:
		return
	var ebene := Bunker.ebene_bei(zombie.global_position) if zombie.get_parent() is Bunker else 0
	lampe.light_cull_mask = (ebene | Beleuchtung.ALLGEMEIN) if ebene != 0 else 0xFFFFF


# --- Schreier ----------------------------------------------------------------------------------

func _schreien() -> void:
	zombie._rufen(Klang.zombie_stimme(), 8.0)
	zombie._stimme.pitch_scale = 1.9
	zombie._stimme.max_distance = 60.0
	zombie._spiele("Idle_Attack", 1.8)


# --- Tod -----------------------------------------------------------------------------------------

func _gestorben(_z: Zombie, _zone: StringName) -> void:
	if lampe:
		var t := lampe.create_tween()
		t.tween_property(lampe, "light_energy", 0.0, 1.5).set_delay(0.6)
	if zombie.spezial == "zerfaller":
		_zerfallen.call_deferred()


func _zerfallen() -> void:
	var welt := zombie.get_parent()
	if welt == null or zombie.ziel == null:
		return
	var mitte := zombie.global_position
	Effekte.blut(welt, mitte + Vector3(0, 1.0, 0), Vector3.UP, true)
	Effekte.klang_bei(welt, Klang.datei("slime_000.ogg"), mitte, 2.0, 0.7)
	for i in Spezialgegner.SPLITTER:
		var winkel := TAU * i / Spezialgegner.SPLITTER + randf() * 0.5
		var ort := mitte + Vector3(cos(winkel), 0.0, sin(winkel)) * 0.9
		var kind := Zombie.new().einrichten(Spezialgegner.splitter_werte(zombie))
		welt.add_child(kind)
		kind.sofort_da(ort)
		zombie.nachwuchs.emit(kind)
