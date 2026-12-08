class_name Schiessbude
extends Node
## Spaß-Modus der Zombie-Grube: schickt ohne Ende harmlose Zombies in die Grube, mit der Zeit etwas mehr auf einmal.
## Zählt Treffer, Kills, Kopfschüsse und Serien (Wertung). Munition geht nie aus, sterben kann man hier nicht.

const START_ANZAHL := 6        ## so viele Zombies sind am Anfang gleichzeitig in der Grube
const MAX_ANZAHL := 16
const MEHR_ALLE := 20.0        ## alle so viele Sekunden einer mehr
const EINSTIEG_PAUSE := 2.0
const KOLOSS_LEBEN := 2.0      ## der Koloss braucht doppelt so viel
const FEST_DAUER := 12.0       ## wer so lange nicht vorankommt (und nicht absichtlich steht), wird ersetzt

var grube: Grube
var wertung := Wertung.new()
var lebend: Array[Zombie] = []
var zeit := 0.0

var _naechster := 1.5
var _zufall := RandomNumberGenerator.new()


func _init(g: Grube) -> void:
	grube = g
	_zufall.randomize()


func _ready() -> void:
	grube.spieler.waffe_gewechselt.connect(_waffe_zaehlen)
	_waffe_zaehlen(grube.spieler.waffe)


## Jede Waffe in der Hand zählt ihre Schüsse für die Trefferquote (einmal verbinden genügt).
func _waffe_zaehlen(w: Waffe) -> void:
	if w and not w.geschossen.is_connected(wertung.schuss):
		w.geschossen.connect(wertung.schuss)


## Wie viele Zombies gerade gleichzeitig in der Grube sein sollen.
func soll_anzahl() -> int:
	return mini(START_ANZAHL + int(zeit / MEHR_ALLE), MAX_ANZAHL)


func _physics_process(delta: float) -> void:
	zeit += delta
	# Munition geht nie aus, bei keiner Waffe
	for w in grube.spieler.arsenal.waffen:
		if w.magazin.reserve < w.daten.reserve:
			w.munition_auffuellen()
	var jetzt := Time.get_ticks_msec() / 1000.0
	for z in lebend.duplicate():
		if z.zustand == Zombie.Zustand.JAGEN and jetzt - z.steckt_seit > FEST_DAUER:
			z.zurueckziehen()
	_naechster -= delta
	if _naechster <= 0.0 and lebend.size() < soll_anzahl() and grube.navigation_bereit():
		_naechster = _zufall.randf_range(0.5, 1.4) if _spawne() else 0.4


func _spawne() -> bool:
	var jetzt := Time.get_ticks_msec() / 1000.0
	var frei: Array[Einstieg] = []
	for e in grube.einstiege:
		if e.frei_ab <= jetzt:
			frei.append(e)
	if frei.is_empty():
		return false
	var e: Einstieg = frei[_zufall.randi() % frei.size()]
	e.frei_ab = jetzt + EINSTIEG_PAUSE
	var sorte := ZombieKoerper.zufall(_zufall)
	var gangart := Wellen.gang(6, Wellen.Stufe.NORMAL, _zufall.randf())
	var z := Zombie.new().einrichten({
		"sorte": sorte,
		"leben": Wellen.leben(1, Wellen.Stufe.NORMAL) * (KOLOSS_LEBEN if sorte == "koloss" else 1.0),
		"tempo": Wellen.tempo(gangart, _zufall.randf()),
		"gang": gangart,
		"ziel": grube.spieler,
		"harmlos": true,
	})
	grube.add_child(z)
	z.auftauchen(e)
	z.verletzt.connect(func(_z: Zombie, zone: StringName, _menge: float, toedlich: bool):
		wertung.treffer_melden(zone, toedlich))
	z.gestorben.connect(func(tot: Zombie, _zone: StringName): lebend.erase(tot))
	z.tree_exiting.connect(func(): lebend.erase(z))
	lebend.append(z)
	return true
