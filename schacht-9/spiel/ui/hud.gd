class_name Hud
extends CanvasLayer
## Fadenkreuz, Trefferanzeige, Munition, Bildrate, Tastenhilfe und Pausenhinweis.
## In einer Partie zusätzlich: Punkte, Welle, Ansagen, Kaufhinweis, Verletzung (roter Rand und Richtung), Partie-Ende
## und die Tarnung (VersteckAnzeige: Auge, Stufe, Ring, wenn ein Zombie etwas bemerkt). Im Run statt der Welle die
## Abschnitte, das Ziel und der Balken des Reaktorwesens (RunAnzeige).
## In der Zombie-Grube (Schießbude): Punkte, Kopfschuss-Serie als großes „×3“ und Statistik oben links.

const FARBE_TREFFER := Color(1, 1, 1)
const FARBE_KOPF := Color(1.0, 0.82, 0.2)
const FARBE_KILL := Color(1.0, 0.25, 0.2)
const FARBE_WELLE := Color(0.78, 0.1, 0.06)
const FARBE_PUNKTE := Color(0.96, 0.9, 0.68)
const PLUS_OBEN := -344.0   ## Ruhelage der „+100“-Anzeige über dem Punktestand
## Blick durchs Zielfernrohr (Werkbank): runder Ausschnitt, Rest schwarz, feines Fadenkreuz mit dickeren Enden.
const FERNROHR_SHADER := """
shader_type canvas_item;
uniform vec2 groesse = vec2(1920.0, 1080.0);
void fragment() {
	vec2 p = (UV - 0.5) * groesse / groesse.y;
	float r = length(p);
	float rand = smoothstep(0.43, 0.445, r);
	float schatten = smoothstep(0.3, 0.44, r) * 0.55;
	float duenn = step(abs(p.x), 0.0012) + step(abs(p.y), 0.0012);
	float dick = (step(abs(p.x), 0.004) * step(0.14, abs(p.y))) + (step(abs(p.y), 0.004) * step(0.14, abs(p.x)));
	float linie = clamp(duenn + dick, 0.0, 1.0) * (1.0 - rand);
	COLOR = vec4(0.0, 0.0, 0.0, clamp(max(rand, schatten) + linie * 0.9, 0.0, 1.0));
}
"""
const RAND_SHADER := """
shader_type canvas_item;
uniform float staerke = 0.0;
uniform vec4 farbe : source_color = vec4(0.5, 0.0, 0.0, 1.0);
void fragment() {
	vec2 d = (UV - 0.5) * vec2(1.0, 0.8);
	float a = smoothstep(0.22, 0.75, length(d)) * staerke;
	COLOR = vec4(farbe.rgb, a);
}
"""

var waffe: Waffe
var _kreuz: Control
var _marker: Control
var _marker_farbe := FARBE_TREFFER
var _marker_zeit := 0.0
var _munition: Label
var _reserve: Label
var _waffen_name: Label
var _zweitwaffe: Label
var _fps: Label
var _anzeige_takt := 0.0
var _pause: Label
var _hilfe: Label
var _rot: ColorRect
var _meldung: Label
var _spieler: Spieler
var _bunker: Bunker
var _punkte: Label
var _punkte_plus: Label
var _welle: Label
var _ansage: Label
var _kauf: Label
var _stufe: Label
var _rand: ColorRect
var _fernrohr: ColorRect
var _rand_stoff: ShaderMaterial
var _richtung: Control
var _schlaege: Array[Dictionary] = []   ## {von: Vector3, zeit: float}
var _blitz := 0.0                      ## kurzes Aufflackern des roten Rands nach einem Schlag
var _ende: Control
var _ende_titel: Label
var _ende_text: Label
var _ansage_tween: Tween
var _plus_tween: Tween
var _bude: Schiessbude
var _statistik: Label
var _faktor_gezeigt := 0
var versteck: VersteckAnzeige


func verbinden(w: Waffe) -> void:
	_spieler = w.spieler
	_spieler.verletzt.connect(_verletzt)
	_spieler.waffe_gewechselt.connect(_waffe_binden)
	_waffe_binden(w)


## Nach einem Wechsel oder Kauf zeigt das HUD die Waffe in der Hand; die zweite steht klein darüber.
func _waffe_binden(w: Waffe) -> void:
	if waffe and is_instance_valid(waffe):
		if waffe.munition_geaendert.is_connected(_munition_neu):
			waffe.munition_geaendert.disconnect(_munition_neu)
		if waffe.getroffen.is_connected(_getroffen):
			waffe.getroffen.disconnect(_getroffen)
	waffe = w
	waffe.munition_geaendert.connect(_munition_neu)
	waffe.getroffen.connect(_getroffen)
	_munition_neu(waffe.magazin.inhalt, waffe.magazin.reserve)
	var andere := PackedStringArray()
	if _spieler and _spieler.arsenal:
		for x in _spieler.arsenal.waffen:
			if x != w:
				andere.append(x.daten.name)
	_zweitwaffe.text = "" if andere.is_empty() else "Mausrad: %s" % " · ".join(andere)


## Partie im Bunker: Punkte, Wellen und Ende anzeigen.
func verbinden_partie(b: Bunker) -> void:
	_bunker = b
	_punkte.visible = true
	_welle.visible = true
	_stufe.visible = true
	_punkte.text = str(b.konto.stand)
	b.konto.geaendert.connect(_punkte_neu)
	b.regie.welle_beginnt.connect(func(n: int):
		_welle.text = str(n)
		_welle_puls()
		ansage("Welle %d" % n, FARBE_WELLE))
	b.regie.welle_endet.connect(func(n: int): ansage("Welle %d überstanden" % n))
	b.regie.partie_vorbei.connect(_partie_vorbei)
	b.regie.spezial_erscheint.connect(func(art: String):
		ansage("%s – %s" % [Spezialgegner.name_von(art), Spezialgegner.ARTEN[art].text], Color(1.0, 0.6, 0.35)))
	_stufe.text = "Schwierigkeit: %s" % Wellen.STUFEN_NAMEN[Steuerung.schwierigkeit]
	ansage("Schacht 9 · Wellen", Color(0.9, 0.88, 0.8))
	versteck = VersteckAnzeige.new()
	versteck.verbinden(b.spieler)
	add_child(versteck)
	move_child(versteck, 0)   # unter Texten und Pausenschleier
	if b.regie is RunRegie:
		_run_verbinden(b.regie as RunRegie)


## Run: statt der Wellenzahl oben die Abschnitte, das Ziel und der Balken des Reaktorwesens (RunAnzeige).
func _run_verbinden(r: RunRegie) -> void:
	_welle.visible = false
	ansage("Schacht 9 · Run", Color(0.9, 0.88, 0.8))
	r.ansage.connect(ansage)
	var anzeige := RunAnzeige.new()
	anzeige.verbinden(r)
	add_child(anzeige)
	move_child(anzeige, 0)


## Schießbude in der Zombie-Grube: Punkte, Serie und Statistik anzeigen.
func verbinden_schiessbude(s: Schiessbude) -> void:
	_bude = s
	_punkte.visible = true
	_statistik.visible = true
	_punkte.text = "0"
	s.wertung.geaendert.connect(_punkte_neu)
	s.wertung.serie_erreicht.connect(func(n: int): ansage("%d Kopfschüsse in Folge" % n, FARBE_KOPF))
	ansage("Zombie-Grube · nur zum Spaß", Color(0.9, 0.88, 0.8))


## Große Ansage in der Bildmitte oben, blendet nach ein paar Sekunden aus.
func ansage(text: String, farbe := Color(0.95, 0.92, 0.82)) -> void:
	_ansage.text = text
	_ansage.modulate = farbe
	_ansage.modulate.a = 0.0
	if _ansage_tween:
		_ansage_tween.kill()
	_ansage_tween = create_tween()
	_ansage_tween.tween_property(_ansage, "modulate:a", 1.0, 0.35)
	_ansage_tween.tween_interval(2.4)
	_ansage_tween.tween_property(_ansage, "modulate:a", 0.0, 1.2)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_kreuz = Control.new()
	_kreuz.set_anchors_preset(Control.PRESET_FULL_RECT)
	_kreuz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_kreuz.draw.connect(_zeichne_kreuz)
	add_child(_kreuz)
	_marker = Control.new()
	_marker.set_anchors_preset(Control.PRESET_FULL_RECT)
	_marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marker.draw.connect(_zeichne_marker)
	add_child(_marker)
	_munition = _label(64, HORIZONTAL_ALIGNMENT_RIGHT)
	_munition.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_munition.offset_left = -320
	_munition.offset_top = -150
	_munition.offset_right = -150
	_munition.offset_bottom = -60
	_reserve = _label(30, HORIZONTAL_ALIGNMENT_LEFT)
	_reserve.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_reserve.offset_left = -142
	_reserve.offset_top = -112
	_reserve.offset_right = -40
	_reserve.offset_bottom = -70
	_reserve.modulate = Color(1, 1, 1, 0.6)
	_waffen_name = _label(20, HORIZONTAL_ALIGNMENT_RIGHT)
	_waffen_name.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_waffen_name.offset_left = -400
	_waffen_name.offset_top = -60
	_waffen_name.offset_right = -44
	_waffen_name.offset_bottom = -32
	_waffen_name.modulate = Color(1, 1, 1, 0.55)
	_zweitwaffe = _label(17, HORIZONTAL_ALIGNMENT_RIGHT)
	_zweitwaffe.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_zweitwaffe.offset_left = -400
	_zweitwaffe.offset_top = -178
	_zweitwaffe.offset_right = -44
	_zweitwaffe.offset_bottom = -152
	_zweitwaffe.modulate = Color(1, 1, 1, 0.4)
	_fps = _label(16, HORIZONTAL_ALIGNMENT_LEFT)
	_fps.position = Vector2(20, 14)
	_fps.modulate = Color(1, 1, 1, 0.45)
	_hilfe = _label(17, HORIZONTAL_ALIGNMENT_LEFT)
	_hilfe.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_hilfe.offset_left = 40
	_hilfe.offset_top = -95
	_hilfe.offset_right = 900
	_hilfe.offset_bottom = -36
	_hilfe.modulate = Color(1, 1, 1, 0.5)
	_hilfe.text = "WASD laufen · Shift sprinten · Strg ducken · Leertaste springen · Linksklick schießen · Rechtsklick zielen · R nachladen\nE benutzen · Mausrad oder 1–3 Waffe wechseln · +/− Mausempfindlichkeit · F2 Grafikstufe · F3 Hauptmenü · F11 Vollbild · Esc Pause"
	_pause = _label(34, HORIZONTAL_ALIGNMENT_CENTER)
	_pause.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_pause.offset_left = -700
	_pause.offset_right = 700
	_pause.offset_top = -40
	_pause.offset_bottom = 40
	_pause.text = "Pause – zum Weiterspielen ins Fenster klicken · F3 Hauptmenü"
	_meldung = _label(26, HORIZONTAL_ALIGNMENT_CENTER)
	_meldung.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_meldung.offset_left = -400
	_meldung.offset_right = 400
	_meldung.offset_top = 90
	_meldung.offset_bottom = 130
	_punkte = _label(40, HORIZONTAL_ALIGNMENT_LEFT)
	_punkte.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_punkte.offset_left = 44
	_punkte.offset_top = -306
	_punkte.offset_right = 400
	_punkte.offset_bottom = -256
	_punkte.modulate = FARBE_PUNKTE
	_punkte.visible = false
	_punkte_plus = _label(26, HORIZONTAL_ALIGNMENT_LEFT)
	_punkte_plus.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_punkte_plus.offset_left = 44
	_punkte_plus.offset_top = PLUS_OBEN
	_punkte_plus.offset_right = 400
	_punkte_plus.offset_bottom = PLUS_OBEN + 35
	_punkte_plus.modulate.a = 0.0
	_welle = _label(110, HORIZONTAL_ALIGNMENT_LEFT)
	_welle.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_welle.offset_left = 40
	_welle.offset_top = -262
	_welle.offset_right = 400
	_welle.offset_bottom = -112
	_welle.modulate = FARBE_WELLE
	_welle.add_theme_constant_override("outline_size", 22)
	_welle.add_theme_color_override("font_outline_color", Color(0.05, 0, 0, 0.85))
	_welle.visible = false
	_stufe = _label(16, HORIZONTAL_ALIGNMENT_LEFT)
	_stufe.position = Vector2(20, 36)
	_stufe.modulate = Color(1, 1, 1, 0.45)
	_stufe.visible = false
	_statistik = _label(20, HORIZONTAL_ALIGNMENT_LEFT)
	_statistik.position = Vector2(20, 40)
	_statistik.modulate = Color(1, 1, 1, 0.75)
	_statistik.visible = false
	_ansage = _label(54, HORIZONTAL_ALIGNMENT_CENTER)
	_ansage.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_ansage.offset_left = -700
	_ansage.offset_right = 700
	_ansage.offset_top = 170
	_ansage.offset_bottom = 250
	_ansage.modulate.a = 0.0
	_kauf = _label(26, HORIZONTAL_ALIGNMENT_CENTER)
	_kauf.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_kauf.offset_left = -600
	_kauf.offset_right = 600
	_kauf.offset_top = 90
	_kauf.offset_bottom = 130
	_kauf.visible = false
	_rand_stoff = ShaderMaterial.new()
	_rand_stoff.shader = Shader.new()
	_rand_stoff.shader.code = RAND_SHADER
	_rand = ColorRect.new()
	_rand.material = _rand_stoff
	_rand.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rand.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_rand)
	_fernrohr = ColorRect.new()
	var fernrohr_stoff := ShaderMaterial.new()
	fernrohr_stoff.shader = Shader.new()
	fernrohr_stoff.shader.code = FERNROHR_SHADER
	_fernrohr.material = fernrohr_stoff
	_fernrohr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fernrohr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fernrohr.visible = false
	add_child(_fernrohr)
	move_child(_rand, 0)
	_richtung = Control.new()
	_richtung.set_anchors_preset(Control.PRESET_FULL_RECT)
	_richtung.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_richtung.draw.connect(_zeichne_richtung)
	add_child(_richtung)
	_ende_bauen()
	_rot = ColorRect.new()
	_rot.color = Color(0, 0, 0, 0.45)
	_rot.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_rot)
	move_child(_rot, 0)
	get_tree().create_timer(15.0).timeout.connect(func():
		create_tween().tween_property(_hilfe, "modulate:a", 0.0, 2.0))


func _label(groesse: int, ausrichtung: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", groesse)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", maxi(4, groesse / 6))
	l.horizontal_alignment = ausrichtung
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l


func _process(delta: float) -> void:
	_marker_zeit = maxf(_marker_zeit - delta, 0.0)
	_kreuz.queue_redraw()
	_marker.queue_redraw()
	_anzeige_takt -= delta
	var anzeigen := _anzeige_takt <= 0.0
	if anzeigen:
		_anzeige_takt = 0.10
		_fps.text = "%d fps · Grafik %s (F2)" % [Engine.get_frames_per_second(), Grafik.NAMEN[Steuerung.grafik_stufe]]
	_meldung.text = Steuerung.meldung
	_meldung.visible = Time.get_ticks_msec() < Steuerung.meldung_bis
	var pausiert := get_tree().paused
	_pause.visible = pausiert
	_rot.visible = pausiert
	_blitz = maxf(_blitz - delta * 2.5, 0.0)
	if _spieler:
		var schwach := 1.0 - _spieler.gesundheit.anteil()
		_rand_stoff.set_shader_parameter("staerke", clampf(schwach * 1.3 + _blitz, 0.0, 1.0))
		if anzeigen or _spieler.kaufpunkt == null:
			_kauf_hinweis()
	_fernrohr.visible = waffe != null and is_instance_valid(waffe) and waffe.durchs_zielfernrohr() and not waffe.spieler.tot
	if _fernrohr.visible:
		(_fernrohr.material as ShaderMaterial).set_shader_parameter("groesse", _fernrohr.size)
	if _bude:
		_bude_anzeigen()
	for s in _schlaege:
		s.zeit -= delta
	if not _schlaege.is_empty():
		_schlaege = _schlaege.filter(func(s): return s.zeit > 0.0)
		_richtung.queue_redraw()


func _kauf_hinweis() -> void:
	var k := _spieler.kaufpunkt
	_kauf.visible = k != null and not _spieler.tot
	if not _kauf.visible:
		return
	var grund := k.hindernis(_spieler)
	var preis := "" if k.kosten <= 0 else " · %d Punkte" % k.kosten
	if grund == "":
		_kauf.text = "E  %s%s" % [k.text, preis]
		_kauf.modulate = Color(1, 1, 1, 0.95)
	else:
		_kauf.text = "%s%s  –  %s" % [k.text, preis, grund]
		_kauf.modulate = Color(1.0, 0.55, 0.45, 0.9)


func _punkte_neu(stand: int, aenderung: int) -> void:
	_punkte.text = str(stand)
	_punkte_plus.text = ("+%d" if aenderung > 0 else "%d") % aenderung
	_punkte_plus.modulate = Color(0.75, 1.0, 0.6) if aenderung > 0 else Color(1.0, 0.5, 0.4)
	if _plus_tween:
		_plus_tween.kill()
	_punkte_plus.offset_top = PLUS_OBEN
	_plus_tween = create_tween().set_parallel()
	_plus_tween.tween_property(_punkte_plus, "modulate:a", 0.0, 0.9).set_delay(0.3)
	_plus_tween.tween_property(_punkte_plus, "offset_top", PLUS_OBEN - 20.0, 1.2)


func _bude_anzeigen() -> void:
	var w := _bude.wertung
	_statistik.text = "Kills %d · Kopfschüsse %d · Trefferquote %d %% · beste Serie %d" % [
		w.kills, w.kopfschuesse, roundi(w.quote() * 100.0), w.beste_serie]
	# die laufende Kopfschuss-Serie steht groß da, wo im Bunker die Welle steht
	var faktor := w.faktor() if w.serie >= 2 else 0
	if faktor == _faktor_gezeigt:
		return
	_faktor_gezeigt = faktor
	_welle.visible = faktor > 0
	if faktor > 0:
		_welle.text = "×%d" % faktor
		_welle.modulate = FARBE_KOPF
		_welle_puls()


func _welle_puls() -> void:
	_welle.pivot_offset = Vector2(0, _welle.size.y)
	_welle.scale = Vector2.ONE * 1.35
	create_tween().tween_property(_welle, "scale", Vector2.ONE, 0.8).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _verletzt(_menge: float, von: Vector3) -> void:
	_blitz = 0.6
	_schlaege.append({"von": von, "zeit": 1.2})


## Rote Bögen am Rand des Fadenkreuzes zeigen, aus welcher Richtung der Schlag kam.
func _zeichne_richtung() -> void:
	if _spieler == null or _schlaege.is_empty():
		return
	var mitte := _richtung.size / 2.0
	var cam := _spieler.kamera.global_transform
	for s in _schlaege:
		var weg: Vector3 = cam.affine_inverse() * (s.von as Vector3)
		var winkel := atan2(weg.x, -weg.z)   # 0 = vorne, positiv = rechts
		var a := clampf(s.zeit / 0.6, 0.0, 1.0)
		var w := winkel - PI / 2.0
		_richtung.draw_arc(mitte, 150.0, w - 0.35, w + 0.35, 24, Color(0.9, 0.08, 0.05, 0.75 * a), 9.0, true)


func _ende_bauen() -> void:
	_ende = Control.new()
	_ende.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ende.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ende.visible = false
	add_child(_ende)
	var grund := ColorRect.new()
	grund.color = Color(0.03, 0.0, 0.0, 0.6)
	grund.set_anchors_preset(Control.PRESET_FULL_RECT)
	grund.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ende.add_child(grund)
	var titel := Label.new()
	titel.text = "Du bist gefallen"
	titel.add_theme_font_size_override("font_size", 72)
	titel.add_theme_color_override("font_color", Color(0.85, 0.12, 0.08))
	titel.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	titel.add_theme_constant_override("outline_size", 14)
	titel.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	titel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	titel.offset_left = -600
	titel.offset_right = 600
	titel.offset_top = -230
	titel.offset_bottom = -140
	_ende.add_child(titel)
	_ende_titel = titel
	_ende_text = Label.new()
	_ende_text.add_theme_font_size_override("font_size", 28)
	_ende_text.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_ende_text.add_theme_constant_override("outline_size", 6)
	_ende_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ende_text.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_ende_text.offset_left = -600
	_ende_text.offset_right = 600
	_ende_text.offset_top = -120
	_ende_text.offset_bottom = 260
	_ende.add_child(_ende_text)


func _partie_vorbei(statistik: Dictionary) -> void:
	_kauf.visible = false
	_ende.visible = true
	_ende.modulate.a = 0.0
	create_tween().tween_property(_ende, "modulate:a", 1.0, 1.5).set_delay(0.8)
	_ende_aktualisieren(statistik)


func _ende_aktualisieren(statistik: Dictionary) -> void:
	var zeit := int(statistik.get("zeit", 0.0))
	var stufen := []
	for i in Wellen.STUFEN_NAMEN.size():
		var name: String = Wellen.STUFEN_NAMEN[i]
		stufen.append("[%s]" % name if i == Steuerung.schwierigkeit else name)
	var splitter: int = statistik.get("splitter", 0)
	if statistik.get("run", false):
		var geschafft: bool = statistik.get("geschafft", false)
		_ende_titel.text = "Run geschafft" if geschafft else "Du bist gefallen"
		_ende_titel.add_theme_color_override("font_color", Color(1.0, 0.82, 0.35) if geschafft else Color(0.85, 0.12, 0.08))
		_ende_text.text = "%s\n%d Kills · %d Kopfschüsse · %d Punkte verdient\n+%d Kernsplitter für den Skilltree (jetzt %d)\n\nEnter: neuer Run · F3: Hauptmenü\n1 / 2 / 3: Schwierigkeit  %s" % [
			Run.ende_zeile(statistik), statistik.get("kills", 0), statistik.get("kopfschuesse", 0), statistik.get("punkte", 0),
			splitter, Steuerung.skilltree.splitter, " · ".join(stufen)]
		return
	_ende_text.text = "Welle %d erreicht\n%d Kills · %d Kopfschüsse · %d Punkte verdient · %d:%02d min\n+%d Kernsplitter für den Skilltree (jetzt %d)\n\nEnter: neue Partie · F3: Hauptmenü\n1 / 2 / 3: Schwierigkeit  %s" % [
		statistik.get("welle", 0), statistik.get("kills", 0), statistik.get("kopfschuesse", 0), statistik.get("punkte", 0),
		zeit / 60, zeit % 60, splitter, Steuerung.skilltree.splitter, " · ".join(stufen)]


func _unhandled_input(event: InputEvent) -> void:
	if not _ende.visible or not (event is InputEventKey and event.pressed and not event.echo):
		return
	var taste: Key = (event as InputEventKey).physical_keycode
	if taste in [KEY_1, KEY_2, KEY_3]:
		Steuerung.setze_schwierigkeit(taste - KEY_1)
		_ende_aktualisieren(_bunker.regie.statistik if _bunker else {})
		get_viewport().set_input_as_handled()
	elif taste in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
		get_viewport().set_input_as_handled()
		get_tree().paused = false
		get_tree().reload_current_scene()


func _munition_neu(inhalt: int, reserve: int) -> void:
	if is_instance_valid(waffe):
		_waffen_name.text = waffe.anzeige_name()
		_waffen_name.modulate = Color.WHITE if waffe.resonanz == "" else Resonanz.farbe_von(waffe.resonanz).lerp(Color.WHITE, 0.35)
	_munition.text = str(inhalt)
	_reserve.text = "/ %d" % reserve
	var leer := inhalt <= maxi(2, waffe.daten.magazin / 5) if waffe else false
	_munition.modulate = Color(1.0, 0.35, 0.3) if leer else Color.WHITE


func _getroffen(art: int) -> void:
	_marker_zeit = 0.22 if art == Waffe.KILL else 0.14
	_marker_farbe = [FARBE_TREFFER, FARBE_KOPF, FARBE_KILL][art]


func _zeichne_kreuz() -> void:
	if waffe == null or waffe.spieler.tot:
		return
	var mitte := _kreuz.size / 2.0
	var sicht := 1.0 - clampf(waffe.zielen * 2.0, 0.0, 1.0)
	if waffe.spieler.sprintet() or waffe.laedt_nach or not waffe.ist_bereit():
		sicht *= 0.25
	if sicht <= 0.01:
		return
	var fov := deg_to_rad(waffe.kamera.fov)
	var abstand := tan(deg_to_rad(waffe.kreuz_grad())) / tan(fov / 2.0) * (_kreuz.size.y / 2.0)
	abstand = maxf(abstand, 6.0)
	var farbe := Color(1, 1, 1, 0.85 * sicht)
	var schatten := Color(0, 0, 0, 0.5 * sicht)
	for r in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		var a: Vector2 = mitte + r * abstand
		var b: Vector2 = mitte + r * (abstand + 11.0)
		_kreuz.draw_line(a, b, schatten, 4.0)
		_kreuz.draw_line(a, b, farbe, 2.0)
	_kreuz.draw_circle(mitte, 1.6, farbe)


func _zeichne_marker() -> void:
	if _marker_zeit <= 0.0:
		return
	var mitte := _marker.size / 2.0
	var a := clampf(_marker_zeit / 0.12, 0.0, 1.0)
	var f := _marker_farbe
	f.a = a
	var gross := 1.35 if _marker_farbe == FARBE_KILL else 1.0
	for r in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		var v: Vector2 = r.normalized()
		_marker.draw_line(mitte + v * 9.0 * gross, mitte + v * 19.0 * gross, Color(0, 0, 0, 0.5 * a), 5.0)
		_marker.draw_line(mitte + v * 9.0 * gross, mitte + v * 19.0 * gross, f, 2.5)
