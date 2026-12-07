class_name Hud
extends CanvasLayer
## Fadenkreuz, Trefferanzeige, Munition, Bildrate, Tastenhilfe und Pausenhinweis.

const FARBE_TREFFER := Color(1, 1, 1)
const FARBE_KOPF := Color(1.0, 0.82, 0.2)
const FARBE_KILL := Color(1.0, 0.25, 0.2)

var waffe: Waffe
var _kreuz: Control
var _marker: Control
var _marker_farbe := FARBE_TREFFER
var _marker_zeit := 0.0
var _munition: Label
var _reserve: Label
var _waffen_name: Label
var _fps: Label
var _pause: Label
var _hilfe: Label
var _rot: ColorRect
var _meldung: Label


func verbinden(w: Waffe) -> void:
	waffe = w
	waffe.munition_geaendert.connect(_munition_neu)
	waffe.getroffen.connect(_getroffen)
	_waffen_name.text = waffe.daten.name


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
	_hilfe.text = "WASD laufen · Shift sprinten · Strg ducken · Leertaste springen · Linksklick schießen · Rechtsklick zielen · R nachladen\n+/− Mausempfindlichkeit · F2 Grafikstufe · F11 Vollbild · Esc Pause"
	_pause = _label(34, HORIZONTAL_ALIGNMENT_CENTER)
	_pause.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_pause.offset_left = -500
	_pause.offset_right = 500
	_pause.offset_top = -40
	_pause.offset_bottom = 40
	_pause.text = "Pause – zum Weiterspielen ins Fenster klicken"
	_meldung = _label(26, HORIZONTAL_ALIGNMENT_CENTER)
	_meldung.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_meldung.offset_left = -400
	_meldung.offset_right = 400
	_meldung.offset_top = 90
	_meldung.offset_bottom = 130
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
	_fps.text = "%d fps · Grafik %s (F2)" % [Engine.get_frames_per_second(), Grafik.NAMEN[Steuerung.grafik_stufe]]
	_meldung.text = Steuerung.meldung
	_meldung.visible = Time.get_ticks_msec() < Steuerung.meldung_bis
	var pausiert := get_tree().paused
	_pause.visible = pausiert
	_rot.visible = pausiert


func _munition_neu(inhalt: int, reserve: int) -> void:
	_munition.text = str(inhalt)
	_reserve.text = "/ %d" % reserve
	var leer := inhalt <= maxi(2, waffe.daten.magazin / 5) if waffe else false
	_munition.modulate = Color(1.0, 0.35, 0.3) if leer else Color.WHITE


func _getroffen(art: int) -> void:
	_marker_zeit = 0.22 if art == Waffe.KILL else 0.14
	_marker_farbe = [FARBE_TREFFER, FARBE_KOPF, FARBE_KILL][art]


func _zeichne_kreuz() -> void:
	if waffe == null:
		return
	var mitte := _kreuz.size / 2.0
	var sicht := 1.0 - clampf(waffe.zielen * 2.0, 0.0, 1.0)
	if waffe.spieler.sprintet() or waffe.laedt_nach:
		sicht *= 0.25
	if sicht <= 0.01:
		return
	var fov := deg_to_rad(waffe.kamera.fov)
	var abstand := tan(deg_to_rad(waffe.streuung_grad())) / tan(fov / 2.0) * (_kreuz.size.y / 2.0)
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
