class_name Regie
extends Node
## Führt Regie im Wellen-Modus: zählt Wellen hoch, schickt Zombies aus den Einstiegen der offenen
## Bereiche, verbucht Punkte und meldet das Ende der Partie.

signal welle_beginnt(nummer: int)
signal welle_endet(nummer: int)
signal partie_vorbei(statistik: Dictionary)
signal spezial_erscheint(art: String)   ## eine Art Spezialgegner taucht zum ersten Mal in der Partie auf

const MIN_ABSTAND := 6.0       ## so nah taucht kein Zombie neben dem Spieler auf
const ZU_WEIT := 42.0          ## wer so weit weg ist, wird näher neu eingesetzt
const ZU_WEIT_DAUER := 6.0
const FEST_DAUER := 9.0        ## so lange ohne Vorankommen = festgesteckt
const EINSTIEG_PAUSE := 2.2

var bunker: Bunker
var welle := 0
var stufe := Wellen.Stufe.NORMAL
var laeuft := false
var vorbei := false
var zu_spawnen := 0
var lebend: Array[Zombie] = []
var statistik := {"welle": 0, "kills": 0, "kopfschuesse": 0, "punkte": 0, "zeit": 0.0}

var _pause := Wellen.PAUSE_ERSTE
var _bis_naechster := 0.0
var _weit_weg := {}            ## Zombie -> Sekunden zu weit weg
var _pruef_zeit := 1.0
var _zufall := RandomNumberGenerator.new()
var _gesehen := {}             ## Arten von Spezialgegnern, die schon angekündigt wurden


func _init(b: Bunker) -> void:
	bunker = b
	_zufall.randomize()


func _ready() -> void:
	stufe = Steuerung.schwierigkeit


func _physics_process(delta: float) -> void:
	if vorbei:
		return
	statistik.zeit += delta
	if not laeuft:
		_pause -= delta
		if _pause <= 0.0:
			_naechste_welle()
		return
	_bis_naechster -= delta
	if zu_spawnen > 0 and _bis_naechster <= 0.0 and lebend.size() < Wellen.max_gleichzeitig(stufe):
		if _spawne():
			zu_spawnen -= 1
			_bis_naechster = Wellen.abstand(welle) * _zufall.randf_range(0.7, 1.3)
		else:
			_bis_naechster = 0.5
	_pruef_zeit -= delta
	if _pruef_zeit <= 0.0:
		_pruef_zeit = 1.0
		_nachzuegler_pruefen()
	if zu_spawnen == 0 and lebend.is_empty():
		laeuft = false
		_pause = Wellen.PAUSE
		if welle > Steuerung.skilltree.beste_welle:
			Steuerung.skilltree.wellen_abschluss(welle)
			Steuerung._speichern()
		welle_endet.emit(welle)


func _naechste_welle() -> void:
	stufe = Steuerung.schwierigkeit
	welle += 1
	statistik.welle = welle
	zu_spawnen = Wellen.anzahl(welle)
	_bis_naechster = 1.5
	bunker.spieler.tarnung.neu_wittern()   # neue Zombies streifen erst wieder weit herum
	laeuft = true
	welle_beginnt.emit(welle)


## Wählt einen Einstieg in einem offenen Bereich: nicht zu nah, eher in der Nähe, nicht gerade belegt.
func waehle_einstieg(spieler_ort: Vector3, jetzt: float) -> Einstieg:
	var kandidaten: Array[Dictionary] = []
	for e in bunker.einstiege:
		if not bunker.offen.get(e.bereich, false) or e.frei_ab > jetzt:
			continue
		var d := e.ausgang.distance_to(spieler_ort)
		if d < MIN_ABSTAND:
			continue
		kandidaten.append({"e": e, "d": d})
	if kandidaten.is_empty():
		return null
	kandidaten.sort_custom(func(a, b): return a.d < b.d)
	var auswahl := kandidaten.slice(0, 4)
	var summe := 0.0
	for k in auswahl:
		k.g = 1.0 / (1.0 + k.d / 8.0)
		summe += k.g
	var wurf := _zufall.randf() * summe
	for k in auswahl:
		wurf -= k.g
		if wurf <= 0.0:
			return k.e
	return auswahl[-1].e


func _spawne() -> bool:
	var jetzt := Time.get_ticks_msec() / 1000.0
	var e := waehle_einstieg(bunker.spieler.global_position, jetzt)
	if e == null:
		return false
	e.frei_ab = jetzt + EINSTIEG_PAUSE
	var gangart := Wellen.gang(welle, stufe, _zufall.randf())
	var werte := {
		"sorte": ZombieKoerper.zufall(_zufall),
		"leben": Wellen.leben(welle, stufe),
		"tempo": Wellen.tempo(gangart, _zufall.randf()),
		"gang": gangart,
		"schaden": Wellen.schaden(stufe),
		"ziel": bunker.spieler,
	}
	var art := Spezialgegner.waehlen(welle, _zufall, Wellen.LEBEN_FAKTOR[stufe])
	if art != "":
		werte = Spezialgegner.werte(art, werte)
	var z := Zombie.new().einrichten(werte)
	Spezialgegner.ausstatten(z)
	bunker.add_child(z)
	z.auftauchen(e)
	anmelden(z)
	if art != "" and not _gesehen.has(art):
		_gesehen[art] = true
		spezial_erscheint.emit(art)
	return true


## Zählt einen Zombie zur Welle (Punkte, Kills, Ende der Welle), auch die Splitter eines Zerfallers.
func anmelden(z: Zombie) -> void:
	z.verletzt.connect(_verletzt)
	z.gestorben.connect(_gestorben)
	z.nachwuchs.connect(anmelden)
	z.tree_exiting.connect(_weg.bind(z))
	lebend.append(z)


func _verletzt(_z: Zombie, zone: StringName, _menge: float, toedlich: bool) -> void:
	bunker.konto.fuer_treffer(zone, toedlich)


func _gestorben(z: Zombie, zone: StringName) -> void:
	statistik.kills += 1
	if zone == &"kopf":
		statistik.kopfschuesse += 1
	lebend.erase(z)
	_weit_weg.erase(z)


func _weg(z: Zombie) -> void:
	if lebend.has(z):
		lebend.erase(z)
		_weit_weg.erase(z)
		if not vorbei:
			zu_spawnen += 1   # kommt später wieder, zählt nicht als Kill


## Zombies, die weit weg herumirren oder festhängen, werden näher am Spieler neu eingesetzt.
func _nachzuegler_pruefen() -> void:
	var ort := bunker.spieler.global_position
	var jetzt := Time.get_ticks_msec() / 1000.0
	for z: Zombie in lebend.duplicate():
		if z.zustand != Zombie.Zustand.JAGEN and z.zustand != Zombie.Zustand.SUCHEN:
			continue
		var weit := z.global_position.distance_to(ort) > ZU_WEIT
		_weit_weg[z] = (_weit_weg.get(z, 0.0) + 1.0) if weit else 0.0
		var fest := jetzt - z.steckt_seit > FEST_DAUER and z.global_position.distance_to(ort) > 4.0
		if _weit_weg[z] >= ZU_WEIT_DAUER or fest:
			z.zurueckziehen()


func spieler_gestorben() -> void:
	vorbei = true
	laeuft = false
	statistik.punkte = bunker.konto.verdient
	partie_vorbei.emit(statistik)
