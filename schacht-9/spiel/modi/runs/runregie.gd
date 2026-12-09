class_name RunRegie
extends Regie
## Regie im Run-Modus: führt auf fester Strecke durch Lager, Labor und Reaktorhalle (Run.ABSCHNITTE). Die Zombies
## schickt sie wie im Wellen-Modus (Regie: Einstiege der offenen Bereiche, Spezialgegner, Nachzügler), nur das Tempo
## bestimmt der Abschnitt:
##   Lager: Wellen wie im Wellen-Modus halten.
##   Labor: Zombies rücken ohne Pause nach, bis alle Proben aus den Kühlschränken (Probenschrank) geborgen sind; jede
##          Probe löst Alarm aus und lockt mehr an. Danach die letzten erledigen.
##   Reaktorhalle: ruhig, bis man hineingeht, dann erwacht das Reaktorwesen (gegner/boss/) mit Begleitern und Helfern.
## Ist ein Ziel erfüllt und kein Zombie mehr übrig, kommt die Kartenwahl (ui/kartenwahl.gd, Runkarten), danach sind alle
## Waffen voll und das Schott zum nächsten Abschnitt fährt hoch. Die Schotte auf dem Weg kann man nicht kaufen.

signal abschnitt_beginnt(nummer: int)      ## 0 = Lager, 1 = Labor, 2 = Reaktorhalle
signal ziel_geaendert(text: String)
signal ansage(text: String, farbe: Color)
signal karten_gezogen(karten: Array)
signal boss_erscheint(boss: Zombie)

enum Phase { START, LAGER, LABOR, AUFRAEUMEN, KARTEN, REAKTOR, BOSS, GESCHAFFT }

const FARBE := Color(1.0, 0.82, 0.35)
## Kühlschränke im Labor (Rohmaß, Ort an der Wand, blick in den Raum); zufällig Run.ABSCHNITTE[1].menge davon mit Probe.
const SCHRAENKE_ROH := [
	{"ort": Vector3(-33.6, 0, -23.2), "blick": Vector3(1, 0, 0)},
	{"ort": Vector3(-33.6, 0, -18.4), "blick": Vector3(1, 0, 0)},
	{"ort": Vector3(-26.8, 0, -31.6), "blick": Vector3(0, 0, 1)},
	{"ort": Vector3(-16.4, 0, -20.0), "blick": Vector3(-1, 0, 0)},
	{"ort": Vector3(-16.4, 0, -30.9), "blick": Vector3(-1, 0, 0)},
	{"ort": Vector3(-21.2, 0, -14.4), "blick": Vector3(0, 0, -1)},
	{"ort": Vector3(-32.0, 0, -14.4), "blick": Vector3(0, 0, -1)},
]
const BOSS_ROH := Vector3(0, 0.05, -42.5)                                         ## hinter dem Reaktorkern
const MUNITION_ROH := {"ort": Vector3(-11.6, 0, -28.5), "blick": Vector3(1, 0, 0)}   ## Munitionskiste neben dem Eingang
const MUNITION_PAUSE := 30.0

var phase := Phase.START
var abschnitt := 0
var abschnitte_geschafft := 0
var stand := 0                     ## geschaffte Wellen bzw. geborgene Proben im aktuellen Abschnitt
var proben := 0
var schraenke: Array[Probenschrank] = []
var boss: Zombie
var reaktorwesen: Reaktorwesen
var kraefte := {}                  ## genommene Kräfte (Runkarten) → true
var genommen: Array[String] = []
var karten: Array[Dictionary] = []
var kartenwahl: Kartenwahl
var munitionskiste: Kaufpunkt

var _start := Run.START_PAUSE
var _ruhe := Run.LABOR_RUHE
var _extra := 0                    ## so viele Zombies kommen noch zusätzlich (Alarm, Helfer)
var _ende_in := 0.0
var _munition_ab := 0.0


func _ready() -> void:
	super._ready()
	statistik.merge({"run": true, "abschnitt": 0, "abschnitte": 0, "proben": 0, "geschafft": false})
	welle_beginnt.connect(_welle_beginnt)
	welle_endet.connect(_welle_geschafft)
	_schotte_sperren()
	_schraenke_aufstellen()
	_munitionskiste_aufstellen()
	bunker.navigation_backen()


func _physics_process(delta: float) -> void:
	if vorbei:
		return
	if phase == Phase.LAGER:
		super._physics_process(delta)   # Wellen wie im Wellen-Modus, zählt auch die Zeit
		return
	statistik.zeit += delta
	_pruef_zeit -= delta
	if _pruef_zeit <= 0.0:
		_pruef_zeit = 1.0
		_nachzuegler_pruefen()
	match phase:
		Phase.START:
			_start -= delta
			if _start <= 0.0:
				abschnitt_starten(0)
		Phase.LABOR:
			if proben == 0 and _ruhe > 0.0 and _bereich_spieler() != BunkerPlan.LABOR:
				_ruhe -= delta   # erst Luft holen, im Labor geht es sofort los
			else:
				_nachschub(delta, Run.labor_max(stufe), Wellen.abstand(welle) * Run.LABOR_ABSTAND)
		Phase.AUFRAEUMEN:
			if lebend.is_empty():
				ziel_erfuellt()
		Phase.REAKTOR:
			if _bereich_spieler() == BunkerPlan.REAKTOR:
				boss_wecken()
		Phase.BOSS:
			_nachschub(delta, Run.BOSS_BEGLEITER, Run.BOSS_ABSTAND)
		Phase.GESCHAFFT:
			_ende_in -= delta
			if _ende_in <= 0.0:
				_run_ende()


# --- Abschnitte ------------------------------------------------------------------------------------

## Öffnet das Schott in den Abschnitt i und startet sein Ziel.
func abschnitt_starten(i: int) -> void:
	abschnitt = i
	stand = 0
	statistik.abschnitt = i
	var a := Run.abschnitt(i)
	var s := _schott(a.von, a.bereich)
	if s:
		s.oeffnen()
	laeuft = false
	match int(a.ziel):
		Run.Ziel.HALTEN:
			phase = Phase.LAGER
			_pause = Wellen.PAUSE_ERSTE
		Run.Ziel.BERGEN:
			phase = Phase.LABOR
			welle = Run.labor_welle(0)
			statistik.welle = welle
			_ruhe = Run.LABOR_RUHE
			_bis_naechster = 2.0
			laeuft = true
			bunker.spieler.tarnung.neu_wittern()
		Run.Ziel.BOSS:
			phase = Phase.REAKTOR
			munitionskiste.aktiv = true
	abschnitt_beginnt.emit(i)
	ansage.emit("Abschnitt %d · %s" % [i + 1, a.auftrag], FARBE)
	_ziel_melden()


func _welle_beginnt(n: int) -> void:
	if phase == Phase.LAGER:
		stand = n - 1
		_ziel_melden()


func _welle_geschafft(n: int) -> void:
	if phase != Phase.LAGER:
		return
	stand = n
	if n >= int(Run.abschnitt(abschnitt).menge):
		ziel_erfuellt()
	else:
		_ziel_melden()


## Ziel des Abschnitts erfüllt und kein Zombie mehr da: Karten ziehen und zeigen.
func ziel_erfuellt() -> void:
	abschnitte_geschafft = abschnitt + 1
	statistik.abschnitte = abschnitte_geschafft
	laeuft = false
	phase = Phase.KARTEN
	ansage.emit("%s geschafft" % Run.abschnitt(abschnitt).name, Color(0.5, 1.0, 0.55))
	abschnitt_beginnt.emit(abschnitt)   # Anzeige: Abschnitt abhaken
	karten = Runkarten.ziehen(_zufall, lage(), genommen, Run.KARTEN)
	karten_gezogen.emit(karten)
	if karten.is_empty():
		karte_gewaehlt({})
		return
	kartenwahl = Kartenwahl.new().zeigen(karten)
	kartenwahl.gewaehlt.connect(karte_gewaehlt)
	bunker.add_child(kartenwahl)
	ziel_geaendert.emit("Wähle eine Karte")


func karte_gewaehlt(k: Dictionary) -> void:
	kartenwahl = null
	if not k.is_empty():
		karte_anwenden(k)
	for w in bunker.spieler.arsenal.waffen:
		w.munition_auffuellen()
	abschnitt_starten(abschnitt + 1)


## Was der Spieler gerade hat (für Runkarten.ziehen).
func lage() -> Dictionary:
	var sp := bunker.spieler
	var w := sp.waffe
	return {
		"waffe": w.daten if w else null,
		"aufsaetze": w.aufsaetze if w else [],
		"resonanz": w.resonanz if w else "",
		"resonanz_stufe": w.resonanz_stufe if w else 0,
		"module": sp.anzug.belegt,
		"plaetze": sp.anzug.plaetze,
		"abschnitt": abschnitt,
	}


func karte_anwenden(k: Dictionary) -> void:
	var sp := bunker.spieler
	var id: String = k.id
	match String(k.art):
		"kraft":
			genommen.append(id)
			kraefte[id] = true
			match id:
				"kopfjaeger":
					sp.kopfschuss_faktor += 0.25
				"flinke_haende":
					sp.nachlade_faktor /= 1.2
				"dickes_fell":
					sp.gesundheit.maximum += 25.0
					sp.gesundheit.heilen(25.0)
				"leichtfuss":
					sp.sprint_faktor += 0.1
		"aufsatz":
			var a: String = k.wert
			if sp.waffe and Aufsaetze.passt(a, sp.waffe.daten) == "":
				sp.waffe.aufsatz_anbringen(a)
		"modul":
			sp.modul_einsetzen(String(k.wert))
		"resonanz":
			var r: Array = k.wert
			if sp.waffe:
				sp.waffe.resonanz_setzen(String(r[0]), int(r[1]))
		"punkte":
			bunker.konto.gutschrift(int(k.wert))
	Steuerung.melden("%s: %s" % [k.name, k.text])


# --- Labor -----------------------------------------------------------------------------------------

func _schraenke_aufstellen() -> void:
	var bau := bunker.bau
	var ebene_vorher := bau.ebene
	bau.ebene = Bunker.ebene_von(BunkerPlan.LABOR)
	var mit_probe: Array[int] = []
	for i in SCHRAENKE_ROH.size():
		mit_probe.append(i)
	mit_probe.shuffle()
	mit_probe.resize(int(Run.abschnitt(1).menge))
	for i in SCHRAENKE_ROH.size():
		var roh: Dictionary = SCHRAENKE_ROH[i]
		var blick: Vector3 = roh.blick
		var wand := BunkerPlan.wand_hinter(BunkerPlan.strecken(roh.ort), blick)
		var s := Probenschrank.new()
		bunker.add_child(s)
		s.aufstellen(bau, wand, blick, i in mit_probe)
		s.geborgen.connect(_probe_geborgen)
		schraenke.append(s)
	bau.ebene = ebene_vorher


func _probe_geborgen(s: Probenschrank) -> void:
	if phase != Phase.LABOR:
		return
	proben += 1
	stand = proben
	statistik.proben = proben
	welle = Run.labor_welle(proben)
	statistik.welle = welle
	_ruhe = 0.0
	Tarnung.laerm(get_tree(), s.global_position, Run.PROBE_LAERM)
	var menge: int = Run.abschnitt(abschnitt).menge
	if proben >= menge:
		phase = Phase.AUFRAEUMEN
		_extra = 0
		ansage.emit("Alle Proben geborgen", FARBE)
	else:
		_extra += Run.PROBE_ALARM
		ansage.emit("Probe %d von %d · Alarm" % [proben, menge], Color(1.0, 0.45, 0.35))
	_ziel_melden()


# --- Reaktorhalle ----------------------------------------------------------------------------------

func _munitionskiste_aufstellen() -> void:
	var bau := bunker.bau
	var ebene_vorher := bau.ebene
	bau.ebene = Bunker.ebene_von(BunkerPlan.REAKTOR)
	var blick: Vector3 = MUNITION_ROH.blick
	var wand := BunkerPlan.wand_hinter(BunkerPlan.strecken(MUNITION_ROH.ort), blick)
	var drehung := rad_to_deg(atan2(blick.x, blick.z))
	var ort := wand + blick * 0.4
	bau.block(ort + Vector3(0, 0.3, 0), Vector3(1.1, 0.6, 0.7), Stoffe.metall(Color(0.22, 0.27, 0.16), 0.6, 0.4), true, drehung)
	bau.block(ort + Vector3(0, 0.62, 0), Vector3(1.14, 0.06, 0.74), Stoffe.warnstreifen(), false, drehung)
	var schild := Label3D.new()
	schild.text = "MUNITION"
	schild.font_size = 48
	schild.pixel_size = 0.004
	schild.outline_size = 8
	schild.modulate = Color(0.95, 0.85, 0.5)
	schild.position = ort + Vector3(0, 0.35, 0) + blick * 0.36
	schild.rotation.y = deg_to_rad(drehung)
	schild.layers = bau.ebene
	bunker.add_child(schild)
	bau.ebene = ebene_vorher
	munitionskiste = Kaufpunkt.new().einrichten("Munition auffüllen", 0, null, 2.2)
	munitionskiste.position = ort + Vector3(0, 0.9, 0)
	munitionskiste.aktiv = false
	munitionskiste.pruefung = func(sp: Spieler) -> String:
		if sp.waffe == null or sp.waffe.munition_voll():
			return "Munition ist voll"
		var rest: float = _munition_ab - float(statistik.zeit)
		return "Wieder bereit in %d s" % ceili(rest) if rest > 0.0 else ""
	munitionskiste.benutzt.connect(func(sp: Spieler):
		sp.waffe.munition_auffuellen()
		_munition_ab = float(statistik.zeit) + MUNITION_PAUSE
		Effekte.klang_bei(bunker, Klang.magazin_rein(), munitionskiste.global_position, 0.0))
	bunker.add_child(munitionskiste)


## Der Spieler betritt die Halle: das Reaktorwesen erwacht hinter dem Kern.
func boss_wecken() -> void:
	phase = Phase.BOSS
	welle = Run.BOSS_WELLE
	statistik.welle = welle
	laeuft = true
	_bis_naechster = Run.BOSS_ABSTAND
	var z := Zombie.new().einrichten(Reaktorwesen.werte(stufe, bunker.spieler))
	reaktorwesen = Reaktorwesen.ausstatten(z, stufe)
	bunker.add_child(z)
	z.sofort_da(BunkerPlan.strecken(BOSS_ROH))
	z.verletzt.connect(_verletzt)
	z.gestorben.connect(_boss_tot)
	reaktorwesen.helfer_rufen.connect(_helfer)
	boss = z
	boss_erscheint.emit(z)
	ansage.emit("Das Reaktorwesen erwacht", Reaktorwesen.KERN)
	_ziel_melden()


func _helfer(anzahl: int) -> void:
	_extra += anzahl
	_bis_naechster = 0.3
	ansage.emit("Das Reaktorwesen ruft Hilfe", Color(1.0, 0.45, 0.35))


func _boss_tot(_z: Zombie, zone: StringName) -> void:
	statistik.kills += 1
	if zone == &"kopf":
		statistik.kopfschuesse += 1
	phase = Phase.GESCHAFFT
	abschnitte_geschafft = Run.anzahl()
	statistik.abschnitte = abschnitte_geschafft
	statistik.geschafft = true
	laeuft = false
	_extra = 0
	_ende_in = 4.0
	# der sterbende Kern reißt alle übrigen Zombies mit
	for z: Zombie in lebend.duplicate():
		if is_instance_valid(z) and not z.ist_tot():
			z.treffer(z.leben + 1.0, &"koerper", z.global_position, Vector3.UP)
	abschnitt_beginnt.emit(abschnitt)
	ansage.emit("Das Reaktorwesen ist besiegt", Color(0.5, 1.0, 0.55))
	ziel_geaendert.emit("Run geschafft")


func _run_ende() -> void:
	vorbei = true
	laeuft = false
	statistik.punkte = bunker.konto.verdient
	partie_vorbei.emit(statistik)


func spieler_gestorben() -> void:
	if phase == Phase.GESCHAFFT:
		_run_ende()   # gewonnen ist gewonnen
		return
	if kartenwahl:
		kartenwahl.queue_free()
		kartenwahl = null
	super.spieler_gestorben()


# --- Zombies ---------------------------------------------------------------------------------------

## Schickt ohne Wellenpause Zombies nach, solange weniger als max_lebend da sind; zusätzliche (Alarm, Helfer) schneller.
func _nachschub(delta: float, max_lebend: int, abstand: float) -> void:
	_bis_naechster -= delta
	if _bis_naechster > 0.0:
		return
	if _extra > 0 and lebend.size() < max_lebend + _extra:
		if _spawne():
			_extra -= 1
			_bis_naechster = 0.6
		else:
			_bis_naechster = 0.5
	elif lebend.size() < max_lebend:
		_bis_naechster = abstand * _zufall.randf_range(0.7, 1.3) if _spawne() else 0.5


## Kräfte aus den Karten: mehr Punkte (Kopfgeld).
func _verletzt(z: Zombie, zone: StringName, menge: float, toedlich: bool) -> void:
	super._verletzt(z, zone, menge, toedlich)
	if kraefte.has("kopfgeld"):
		bunker.konto.gutschrift(roundi(Konto.wert(zone, toedlich) * Runkarten.KOPFGELD))


## Kräfte aus den Karten: Heilung (Blutdurst) und platzende Zombies (Kettenreaktion).
func _gestorben(z: Zombie, zone: StringName) -> void:
	super._gestorben(z, zone)
	if kraefte.has("blutdurst"):
		bunker.spieler.gesundheit.heilen(Runkarten.BLUTDURST)
	if kraefte.has("kettenreaktion"):
		_platzen.call_deferred(z.global_position + Vector3(0, 1.0, 0), z.max_leben * Runkarten.KETTE_ANTEIL)


func _platzen(ort: Vector3, schaden: float) -> void:
	if not is_inside_tree():
		return
	Effekte.klang_bei(bunker, Klang.einschlag(), ort, 2.0, 0.6)
	var blitz := OmniLight3D.new()
	blitz.light_color = Color(1.0, 0.55, 0.2)
	blitz.light_energy = 6.0
	blitz.omni_range = Runkarten.KETTE_WEITE * 1.6
	bunker.add_child(blitz)
	blitz.global_position = ort
	var t := blitz.create_tween()
	t.tween_property(blitz, "light_energy", 0.0, 0.35)
	t.tween_callback(blitz.queue_free)
	var ziele: Array[Zombie] = lebend.duplicate()
	if is_instance_valid(boss):
		ziele.append(boss)
	for z in ziele:
		if is_instance_valid(z) and not z.ist_tot() and z.global_position.distance_to(ort) < Runkarten.KETTE_WEITE + 1.0:
			z.treffer(schaden, &"koerper", z.global_position, (z.global_position - ort).normalized())


# --- Hilfen ----------------------------------------------------------------------------------------

## Was gerade zu tun ist (für die Anzeige).
func ziel_text() -> String:
	match phase:
		Phase.START:
			return "Gleich öffnet sich das Schott zum Lager"
		Phase.KARTEN:
			return "Wähle eine Karte"
		Phase.REAKTOR:
			return "Geh in die Reaktorhalle · Munitionskiste am Eingang"
		Phase.BOSS:
			return Run.abschnitt(abschnitt).auftrag
		Phase.GESCHAFFT:
			return "Run geschafft"
	return Run.ziel_text(abschnitt, stand)


func _ziel_melden() -> void:
	ziel_geaendert.emit(ziel_text())


func _bereich_spieler() -> int:
	return BunkerPlan.bereich_von(bunker.spieler.global_position)


func _schott(von: int, nach: int) -> Schott:
	for s in bunker.schotte:
		if (s.von == von and s.nach == nach) or (s.von == nach and s.nach == von):
			return s
	return null


## Die Schotte auf dem Weg öffnet nur der Run; die in Run.ZU bleiben ganz zu.
func _schotte_sperren() -> void:
	for i in Run.anzahl():
		var a := Run.abschnitt(i)
		var s := _schott(a.von, a.bereich)
		if s:
			s.sperren("öffnet sich gleich" if i == 0 else "öffnet sich nach: %s" % Run.abschnitt(i - 1).name)
	for paar: Array in Run.ZU:
		var s := _schott(paar[0], paar[1])
		if s:
			s.sperren("bleibt im Run zu")
