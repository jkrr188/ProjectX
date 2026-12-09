class_name Bunker
extends Node3D
## Hauptszene: baut den Forschungsbunker aus dem Grundriss (BunkerPlan), richtet Licht, Nebel und
## Wegfindung ein und startet eine Partie im Wellen-Modus (Regie) oder einen Run (RunRegie, Steuerung.modus).

const MUNITION_PREIS := 250

var bau: Bau
var licht: Beleuchtung
var konto := Konto.new()
var spieler: Spieler
var hud: Hud
var regie: Regie
var schotte: Array[Schott] = []
var wandkaeufe: Array[Wandkauf] = []
var werkbank: Werkbank
var resonanzkammer: Resonanzkammer
var anzugstation: Anzugstation
var rohrpost: Rohrpost
var einstiege: Array[Einstieg] = []
var offen := {BunkerPlan.EINGANG: true}   ## freigeschaltete Bereiche
var umgebung: Environment

var _navigation: NavigationRegion3D
var _backt := false
var _nochmal_backen := false
var _sonden: Array[ReflectionProbe] = []
var _hall: Array[Dictionary] = []          ## Geräusche der Umgebung: {zeit, klang, orte}
var _zufall := RandomNumberGenerator.new()


## Render-Ebene eines Bereichs: Ebenen 4 bis 9, die Werkstatt auf 11 (Ebene 10 gehört den Zombies).
static func ebene_von(bereich: int) -> int:
	var bit := 3 + bereich
	if bit >= 9:
		bit += 1
	return 1 << bit


## Render-Ebene am Ort (0 außerhalb aller Räume). Für den Lichtmesser: Lampen leuchten nur in ihrem Bereich.
static func ebene_bei(ort: Vector3) -> int:
	var bereich := BunkerPlan.bereich_von(ort)
	return ebene_von(bereich) if bereich >= 0 else 0


func _ready() -> void:
	_zufall.randomize()
	Klang.raum_hall()
	bau = Bau.new(self)
	licht = Beleuchtung.new(bau)
	add_child(licht)
	_umgebung()
	for i in BunkerPlan.RAEUME.size():
		_raum(i)
	var einrichtung := Einrichtung.new(self)
	einrichtung.alles()
	rohrpost = Rohrpost.new()
	add_child(rohrpost)
	rohrpost.aufstellen(self)
	_schotte()
	_einstiege()
	_navigation_anlegen()
	Grafik.anwenden(get_tree(), Steuerung.grafik_stufe)
	Klang.vorbereiten()
	spieler = Spieler.new()
	_skilltree_anwenden()
	spieler.start_waffe = Steuerung.startwaffe_daten()
	spieler.position = BunkerPlan.START
	add_child(spieler)
	spieler.gestorben.connect(_spieler_gestorben)
	spieler.lichtmesser.ebene_bei = ebene_bei
	regie = RunRegie.new(self) if Steuerung.modus == Steuerung.RUN else Regie.new(self)
	add_child(regie)
	regie.partie_vorbei.connect(_splitter_abrechnen)   # vor dem HUD, damit das Endbild die Splitter kennt
	hud = Hud.new()
	add_child(hud)
	hud.verbinden(spieler.waffe)
	hud.verbinden_partie(self)
	licht.strom_ist_an.connect(_strom_ist_an)


func _process(delta: float) -> void:
	for h in _hall:
		h.zeit -= delta
		if h.zeit <= 0.0:
			h.zeit = _zufall.randf_range(h.abstand.x, h.abstand.y)
			_umgebungsklang(h)


# --- Umgebung ----------------------------------------------------------------------------------

func _umgebung() -> void:
	var u := Environment.new()
	u.background_mode = Environment.BG_COLOR
	u.background_color = Color(0.01, 0.012, 0.015)
	u.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	u.ambient_light_color = Color(0.32, 0.38, 0.48)
	u.ambient_light_energy = 0.25
	u.tonemap_mode = Environment.TONE_MAPPER_AGX
	u.tonemap_exposure = 1.1
	u.sdfgi_enabled = true
	u.sdfgi_use_occlusion = true
	u.sdfgi_energy = 1.0
	u.sdfgi_cascades = 4
	u.sdfgi_min_cell_size = 0.2
	u.ssr_enabled = true
	u.ssr_max_steps = 96
	u.ssr_fade_in = 0.1
	u.ssr_fade_out = 2.5
	u.ssr_depth_tolerance = 0.3
	u.ssao_enabled = true
	u.ssao_radius = 1.4
	u.ssao_intensity = 2.2
	u.ssil_enabled = true
	u.glow_enabled = true
	u.glow_intensity = 0.7
	u.glow_bloom = 0.06
	u.glow_hdr_threshold = 1.1
	u.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	u.volumetric_fog_enabled = true
	u.volumetric_fog_density = 0.024
	u.volumetric_fog_albedo = Color(0.75, 0.8, 0.85)
	u.volumetric_fog_anisotropy = 0.35
	u.volumetric_fog_length = 48.0
	u.volumetric_fog_ambient_inject = 0.15
	u.adjustment_enabled = true
	u.adjustment_contrast = 1.08
	u.adjustment_saturation = 0.92
	umgebung = u
	var welt := WorldEnvironment.new()
	welt.environment = u
	welt.add_to_group(Grafik.GRUPPE_UMGEBUNG)
	add_child(welt)


# --- Räume -------------------------------------------------------------------------------------

## Wandgestaltung je Raum: Grundstoff, Sockel (Farbe oder Fliesen) und Höhe des Sockels.
func _stil(raum: Dictionary) -> Dictionary:
	var beton := Stoffe.beton(Color(0.42, 0.41, 0.39), 0.85, 0.35)
	match raum.name:
		"eingang":
			return {"wand": Stoffe.beton(Color(0.34, 0.34, 0.33), 0.9, 0.3), "sockel": Stoffe.farbe(Color(0.2, 0.21, 0.17)), "hoehe": 1.2, "streifen": true}
		"schleuse":
			return {"wand": Stoffe.beton(Color(0.3, 0.3, 0.3), 0.9, 0.3), "sockel": Stoffe.warnstreifen(), "hoehe": 0.5, "streifen": false}
		"gang_lager", "gang_kantine":
			return {"wand": beton, "sockel": Stoffe.farbe(Color(0.16, 0.24, 0.24)), "hoehe": 1.4, "streifen": true}
		"werkstatt", "gang_werkstatt":
			return {"wand": Stoffe.beton(Color(0.44, 0.43, 0.4), 0.85, 0.35), "sockel": Stoffe.farbe(Color(0.14, 0.24, 0.3)), "hoehe": 1.5, "streifen": true}
		"lager":
			return {"wand": Stoffe.beton(Color(0.38, 0.38, 0.37), 0.9, 0.3), "sockel": Stoffe.farbe(Color(0.2, 0.25, 0.32)), "hoehe": 1.6, "streifen": true}
		"kantine":
			return {"wand": Stoffe.beton(Color(0.5, 0.48, 0.44), 0.85, 0.35), "sockel": Stoffe.fliesen(Color(0.66, 0.68, 0.6), 0.25), "hoehe": 1.8, "streifen": false}
		"labor", "gang_labor":
			return {"wand": Stoffe.beton(Color(0.55, 0.56, 0.55), 0.8, 0.35), "sockel": Stoffe.fliesen(Color(0.78, 0.82, 0.82), 0.25), "hoehe": 2.2, "streifen": false}
		"generator", "gang_generator":
			return {"wand": Stoffe.beton(Color(0.36, 0.35, 0.33), 0.9, 0.3), "sockel": Stoffe.farbe(Color(0.42, 0.17, 0.1)), "hoehe": 1.3, "streifen": true}
		"reaktor", "gang_reaktor_west", "gang_reaktor_ost":
			return {"wand": Stoffe.beton(Color(0.3, 0.3, 0.3), 0.9, 0.25), "sockel": Stoffe.warnstreifen(), "hoehe": 0.6, "streifen": false}
	return {"wand": beton, "sockel": null, "hoehe": 0.0, "streifen": false}


func _raum(i: int) -> void:
	var raum: Dictionary = BunkerPlan.RAEUME[i]
	var r: Rect2 = raum.rechteck
	var h: float = raum.hoehe
	var w := BunkerPlan.WAND
	bau.ebene = ebene_von(raum.bereich)
	var mitte := Vector3(r.get_center().x, 0, r.get_center().y)
	var boden: Material
	match raum.boden:
		"fliesen":
			boden = Stoffe.fliesen(Color(0.5, 0.52, 0.5) if raum.name == "kantine" else Color(0.66, 0.7, 0.7), 0.4, true)
		"werk":
			boden = Stoffe.nasser_boden(Color(0.36, 0.37, 0.36))
		_:
			boden = Stoffe.nasser_boden()
	var b := bau.block(mitte + Vector3(0, -0.25, 0), Vector3(r.size.x, 0.5, r.size.y), boden)
	b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_decke(r.grow(w), h, raum.get("deckenloch", Rect2()))
	_verdecker(mitte + Vector3(0, h + 0.25, 0), Vector3(r.size.x, 0.5, r.size.y), raum.get("deckenloch", Rect2()))
	var stil := _stil(raum)
	for seite in BunkerPlan.seiten(r):
		_wand(i, seite, stil)
	if not raum.get("gang", false):
		_traeger(r, h, raum.get("deckenloch", Rect2()))
		var sonde := ReflectionProbe.new()
		sonde.size = Vector3(r.size.x, h, r.size.y)
		sonde.position = mitte + Vector3(0, h / 2.0, 0)
		sonde.box_projection = true
		sonde.interior = true
		sonde.update_mode = ReflectionProbe.UPDATE_ONCE
		sonde.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
		add_child(sonde)
		_sonden.append(sonde)


## Stahlträger unter der Decke quer über die kürzere Seite, etwa alle 5 m, dazu Eckpfeiler. Gliedert große
## Räume und wirft im Licht der Lampen Schatten. Über einem Deckenloch bleibt die Stelle frei.
func _traeger(r: Rect2, h: float, loch: Rect2) -> void:
	var stahl := Stoffe.metall(Color(0.22, 0.23, 0.23), 0.55, 0.8)
	var quer_x := r.size.x <= r.size.y   # Träger laufen entlang x und folgen einander in z
	var laenge := r.size.y if quer_x else r.size.x
	var anzahl := maxi(int(round(laenge / 5.0)) - 1, 1)
	for k in anzahl:
		var t := (k + 1) * laenge / (anzahl + 1)
		var ort := Vector3(r.get_center().x, h - 0.22, r.position.y + t) if quer_x else Vector3(r.position.x + t, h - 0.22, r.get_center().y)
		var groesse := Vector3(r.size.x, 0.44, 0.3) if quer_x else Vector3(0.3, 0.44, r.size.y)
		var streifen := Rect2(ort.x - groesse.x / 2.0, ort.z - groesse.z / 2.0, groesse.x, groesse.z)
		if loch.size != Vector2.ZERO and streifen.intersects(loch.grow(0.3)):
			continue
		bau.block(ort, groesse, stahl, false)
		bau.block(ort + Vector3(0, -0.2, 0), Vector3(groesse.x + 0.0, 0.04, groesse.z + 0.0) * (Vector3(1, 1, 1.6) if quer_x else Vector3(1.6, 1, 1)), stahl, false, 0.0, false)
	for x in [r.position.x + 0.25, r.end.x - 0.25]:
		for z in [r.position.y + 0.25, r.end.y - 0.25]:
			bau.block(Vector3(x, h / 2.0, z), Vector3(0.5, h, 0.5), Stoffe.beton(Color(0.3, 0.3, 0.29), 0.9, 0.4))


## Decke über dem Rechteck r, mit Loch (z. B. für den Förderschacht der Schachthalle).
func _decke(r: Rect2, h: float, loch: Rect2) -> void:
	for teil in _ohne_loch(r, loch):
		var t: Rect2 = teil
		bau.block(Vector3(t.get_center().x, h + 0.25, t.get_center().y), Vector3(t.size.x, 0.5, t.size.y), Stoffe.beton(Color(0.2, 0.2, 0.2), 0.9, 0.4))


## Rechteck r ohne das Loch, als bis zu vier Streifen (Nord, Süd, West, Ost).
static func _ohne_loch(r: Rect2, loch: Rect2) -> Array[Rect2]:
	if loch.size == Vector2.ZERO:
		return [r]
	var teile: Array[Rect2] = [
		Rect2(r.position.x, r.position.y, r.size.x, loch.position.y - r.position.y),
		Rect2(r.position.x, loch.end.y, r.size.x, r.end.y - loch.end.y),
		Rect2(r.position.x, loch.position.y, loch.position.x - r.position.x, loch.size.y),
		Rect2(loch.end.x, loch.position.y, r.end.x - loch.end.x, loch.size.y),
	]
	return teile.filter(func(t: Rect2) -> bool: return t.size.x > 0.01 and t.size.y > 0.01)


func _wand(i: int, seite: Dictionary, stil: Dictionary) -> void:
	var raum: Dictionary = BunkerPlan.RAEUME[i]
	var h: float = raum.hoehe
	var laengs: bool = seite.seite in ["n", "s"]
	var ueberstand := BunkerPlan.WAND if laengs and not raum.get("gang", false) else 0.0
	var t: float = seite.von - ueberstand
	for d in BunkerPlan.durchgaenge(i, seite):
		_wandstueck(seite, t, d.von, 0.0, h, stil)
		if d.hoehe < h:
			_wandstueck(seite, d.von, d.bis, d.hoehe, h, stil, false)
		t = d.bis
	_wandstueck(seite, t, seite.bis + ueberstand, 0.0, h, stil)


func _wandstueck(seite: Dictionary, a: float, b: float, y0: float, y1: float, stil: Dictionary, sockel := true) -> void:
	if b - a < 0.01 or y1 - y0 < 0.01:
		return
	var w := BunkerPlan.WAND
	var n: Vector3 = seite.normale
	var laengs: bool = seite.seite in ["n", "s"]
	var ort := BunkerPlan.punkt(seite, (a + b) / 2.0, (y0 + y1) / 2.0) + n * (w / 2.0)
	var groesse := Vector3(b - a, y1 - y0, w) if laengs else Vector3(w, y1 - y0, b - a)
	bau.block(ort, groesse, stil.wand)
	_verdecker(ort, groesse)
	if sockel and stil.sockel and stil.hoehe > 0.0:
		var sh: float = stil.hoehe
		var s_ort := BunkerPlan.punkt(seite, (a + b) / 2.0, sh / 2.0) - n * 0.02
		var s_groesse := Vector3(b - a, sh, 0.04) if laengs else Vector3(0.04, sh, b - a)
		bau.block(s_ort, s_groesse, stil.sockel, false, 0.0, false)
		if stil.streifen:
			var st_ort := BunkerPlan.punkt(seite, (a + b) / 2.0, sh + 0.03) - n * 0.025
			var st_groesse := Vector3(b - a, 0.06, 0.05) if laengs else Vector3(0.05, 0.06, b - a)
			bau.block(st_ort, st_groesse, Stoffe.farbe(Color(0.75, 0.6, 0.12)), false, 0.0, false)


## Verdecker für die Verdeckungsrechnung: was hinter Wänden liegt, wird gar nicht erst gezeichnet.
## Mit loch (nur für Decken, Rechteck in x/z) bleibt die Stelle frei.
func _verdecker(ort: Vector3, groesse: Vector3, loch := Rect2()) -> void:
	if loch.size != Vector2.ZERO:
		var flaeche := Rect2(ort.x - groesse.x / 2.0, ort.z - groesse.z / 2.0, groesse.x, groesse.z)
		for teil in _ohne_loch(flaeche, loch):
			var t: Rect2 = teil
			_verdecker(Vector3(t.get_center().x, ort.y, t.get_center().y), Vector3(t.size.x, groesse.y, t.size.y))
		return
	var v := OccluderInstance3D.new()
	var box := BoxOccluder3D.new()
	box.size = groesse
	v.occluder = box
	v.position = ort
	add_child(v)


# --- Schotte, Einstiege, Kaufpunkte -------------------------------------------------------------

func _schotte() -> void:
	for daten in BunkerPlan.SCHOTTE:
		var lage := BunkerPlan.schott_lage(daten.von, daten.nach)
		if lage.is_empty():
			push_error("Kein Durchgang für Schott %s" % [daten])
			continue
		var s := Schott.new()
		add_child(s)
		s.bauen(lage, daten, konto, ebene_von(daten.von) | ebene_von(daten.nach))
		s.geoeffnet.connect(_schott_offen)
		schotte.append(s)


func _schott_offen(s: Schott) -> void:
	for bereich in [s.von, s.nach]:
		if not offen.get(bereich, false):
			offen[bereich] = true
			if hud:
				hud.ansage("%s geöffnet" % BunkerPlan.NAMEN[bereich])
	navigation_backen()


func _einstiege() -> void:
	for daten in BunkerPlan.EINSTIEGE:
		bau.ebene = ebene_von(daten.bereich)
		var e := Einstieg.new()
		add_child(e)
		e.bauen(bau, daten)
		einstiege.append(e)


## Munitionsschrank: füllt die Reserve der Pistole in der Hand auf (andere Waffen: Munition an ihrer Wand).
func munitionsschrank(ort: Vector3, normale: Vector3) -> Kaufpunkt:
	var k := Kaufpunkt.new()
	k.einrichten("Pistolenmunition", MUNITION_PREIS, konto, 2.2)
	k.position = ort + normale * 0.3 + Vector3(0, 1.3, 0)
	k.pruefung = func(sp: Spieler) -> String:
		if sp.waffe and sp.waffe.daten.art != "pistole":
			return "Nur für Pistolen"
		return "Munition ist voll" if sp.waffe and sp.waffe.munition_voll() else ""
	k.benutzt.connect(func(sp: Spieler):
		sp.waffe.munition_auffuellen()
		Effekte.klang_bei(self, Klang.kaufen(), k.global_position, -4.0))
	add_child(k)
	return k


## Waffe an der Wand (Wandkauf); boden liegt auf der Wandlinie, normale zeigt in den Raum.
func wandkauf(waffe: String, boden: Vector3, normale: Vector3) -> Wandkauf:
	var w := Wandkauf.new().fuer_waffe(Arsenal.daten(waffe), konto)
	add_child(w)
	w.aufhaengen(boden, normale, bau.ebene, bau.ebene | Beleuchtung.ALLGEMEIN)
	wandkaeufe.append(w)
	return w


## Werkbank für Aufsätze; wand liegt auf der Wandlinie, normale zeigt in den Raum.
func werkbank_aufstellen(wand: Vector3, normale: Vector3) -> Werkbank:
	werkbank = Werkbank.new()
	add_child(werkbank)
	werkbank.aufstellen(bau, wand, normale, konto, bau.ebene, bau.ebene | Beleuchtung.ALLGEMEIN)
	return werkbank


## Anzugstation mit den sechs Modulen; wand liegt auf der Wandlinie, normale zeigt in den Raum.
func anzugstation_aufstellen(wand: Vector3, normale: Vector3) -> Anzugstation:
	anzugstation = Anzugstation.new()
	add_child(anzugstation)
	anzugstation.aufstellen(bau, wand, normale, konto, bau.ebene, bau.ebene | Beleuchtung.ALLGEMEIN)
	return anzugstation


## Resonanzkammer (läuft nur mit Strom); ort = Mitte, blick zeigt zum Pult und zum Spieler.
func resonanzkammer_aufstellen(ort: Vector3, blick: Vector3) -> Resonanzkammer:
	resonanzkammer = Resonanzkammer.new()
	add_child(resonanzkammer)
	resonanzkammer.aufstellen(bau, ort, blick, konto, bau.ebene, bau.ebene | Beleuchtung.ALLGEMEIN)
	resonanzkammer.strom_da = func() -> bool: return licht.strom
	resonanzkammer.fertig.connect(func(w: Waffe):
		if hud:
			hud.ansage(w.anzeige_name(), Resonanz.farbe_von(w.resonanz)))
	return resonanzkammer


## Hebel im Generatorraum: schaltet den Strom ein (kostenlos, nur einmal).
func stromhebel(k: Kaufpunkt) -> void:
	k.einrichten("Strom einschalten", 0, konto, 2.4)
	k.benutzt.connect(func(_sp):
		k.aktiv = false
		licht.strom_an()
		Effekte.klang_bei(self, Klang.strom(), licht.generator, 0.0))


func _strom_ist_an() -> void:
	if hud:
		hud.ansage("Der Strom ist an")
	for s in _sonden:
		s.max_distance += 0.001   # Spiegelungen neu aufnehmen, jetzt mit Licht
	for h in _hall:
		if h.get("strom", false):
			h.aktiv = true


# --- Wegfindung --------------------------------------------------------------------------------

func _navigation_anlegen() -> void:
	_navigation = NavigationRegion3D.new()
	add_child(_navigation)
	navigation_backen()


## Backt das Navigationsnetz aus allen festen Teilen; geschlossene Schotte sind Wände.
func navigation_backen() -> void:
	if _backt:
		_nochmal_backen = true
		return
	_backt = true
	var quelle := NavigationMeshSourceGeometryData3D.new()
	for h in bau.hindernisse:
		quelle.add_faces(Bau.quader_flaechen(h.groesse), h.xform)
	for s in schotte:
		if not s.offen:
			var g := Vector3(s.breite, s.hoehe, Schott.DICKE + 0.1)
			quelle.add_faces(Bau.quader_flaechen(g), s.transform * Transform3D(Basis.IDENTITY, Vector3(0, s.hoehe / 2.0, 0)))
	var netz := NavigationMesh.new()
	# Werte als Vielfache der Zellgröße, sonst rundet Godot sie mit Warnung
	netz.agent_radius = 0.5
	netz.agent_height = 1.75
	netz.agent_max_climb = 0.25
	netz.agent_max_slope = 40.0
	netz.cell_size = 0.25
	netz.cell_height = 0.25
	netz.region_min_size = 4.0
	NavigationServer3D.bake_from_source_geometry_data_async(netz, quelle, func():
		_navigation.navigation_mesh = netz
		_backt = false
		if _nochmal_backen:
			_nochmal_backen = false
			navigation_backen())


func navigation_bereit() -> bool:
	return _navigation.navigation_mesh != null and _navigation.navigation_mesh.get_polygon_count() > 0


# --- Klänge der Umgebung -----------------------------------------------------------------------

## Wiederkehrendes Geräusch an zufälligen Orten (Tropfen, fernes Poltern).
func umgebungsgeraeusch(klaenge: Array, orte: Array, abstand: Vector2, lautstaerke := -12.0, nur_mit_strom := false) -> void:
	_hall.append({"klaenge": klaenge, "orte": orte, "abstand": abstand, "lautstaerke": lautstaerke,
		"zeit": _zufall.randf_range(abstand.x, abstand.y), "aktiv": not nur_mit_strom, "strom": nur_mit_strom})


func _umgebungsklang(h: Dictionary) -> void:
	if not h.aktiv or spieler == null:
		return
	var ort: Vector3 = h.orte[_zufall.randi() % h.orte.size()]
	if ort.distance_to(spieler.global_position) > 30.0:
		return
	Effekte.klang_bei(self, h.klaenge[_zufall.randi() % h.klaenge.size()], ort, h.lautstaerke, _zufall.randf_range(0.85, 1.1))


# --- Ende ---------------------------------------------------------------------------------------

## Was im Skilltree gelernt ist, wirkt hier (Schlüssel siehe Skilltree.WIRKUNGEN).
func _skilltree_anwenden() -> void:
	var w := Steuerung.skilltree.wirkung()
	var leben: float = w.get("leben", 0.0)
	spieler.gesundheit.maximum += leben
	spieler.gesundheit.wert = spieler.gesundheit.maximum
	spieler.nachlade_faktor /= 1.0 + float(w.get("nachladen", 0.0))
	spieler.kopfschuss_faktor = 1.0 + float(w.get("kopfschuss", 0.0))
	spieler.sprint_faktor = 1.0 + float(w.get("sprint", 0.0))
	spieler.anzug.plaetze = Anzug.PLAETZE + int(w.get("anzug_plaetze", 0))
	konto.stand += int(w.get("startpunkte", 0))
	rohrpost.sonder_chance = Rohrpost.SONDER_CHANCE * (1.0 + float(w.get("glueck", 0.0)))


## Ende der Partie: Kernsplitter für den Skilltree gutschreiben und speichern (im Run nach geschafften Abschnitten).
func _splitter_abrechnen(statistik: Dictionary) -> void:
	if statistik.get("run", false):
		statistik["splitter"] = Steuerung.skilltree.run_abrechnen(Run.splitter_roh(int(statistik.get("abschnitte", 0)),
			bool(statistik.get("geschafft", false)), int(statistik.get("kills", 0))))
	else:
		statistik["splitter"] = Steuerung.skilltree.partie_abrechnen(int(statistik.get("welle", 0)), int(statistik.get("kills", 0)))
	Steuerung._speichern()


func _spieler_gestorben() -> void:
	regie.spieler_gestorben()
