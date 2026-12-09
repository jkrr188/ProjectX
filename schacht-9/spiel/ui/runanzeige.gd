class_name RunAnzeige
extends Control
## Run-Modus im HUD: oben in der Mitte die drei Abschnitte (der aktuelle gelb, geschaffte grün), darunter das Ziel.
## Ist das Reaktorwesen erwacht, zeigt ein breiter Balken darunter sein Leben.

const KNOCHEN := Color(0.9, 0.86, 0.76)
const AKTIV := Color(1.0, 0.82, 0.35)
const GESCHAFFT := Color(0.45, 0.85, 0.5)
const BALKEN := Vector2(720, 14)

var regie: RunRegie
var schritte: Array[Label] = []
var ziel: Label
var _boss_name: Label


func verbinden(r: RunRegie) -> void:
	regie = r
	r.ziel_geaendert.connect(func(text: String): ziel.text = text)
	r.abschnitt_beginnt.connect(func(_n: int): _schritte_zeigen())
	r.boss_erscheint.connect(func(_b: Zombie): _boss_name.visible = true)


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var reihe := HBoxContainer.new()
	reihe.alignment = BoxContainer.ALIGNMENT_CENTER
	reihe.add_theme_constant_override("separation", 18)
	reihe.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	reihe.offset_left = -500
	reihe.offset_right = 500
	reihe.offset_top = 14
	reihe.offset_bottom = 42
	reihe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(reihe)
	for i in Run.anzahl():
		if i > 0:
			reihe.add_child(_label("·", 20, Color(KNOCHEN, 0.35)))
		var l := _label("", 20, KNOCHEN)
		reihe.add_child(l)
		schritte.append(l)
	ziel = _label("", 24, KNOCHEN)
	ziel.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ziel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	ziel.offset_left = -600
	ziel.offset_right = 600
	ziel.offset_top = 42
	ziel.offset_bottom = 74
	add_child(ziel)
	_boss_name = _label(Reaktorwesen.NAME, 20, Reaktorwesen.KERN)
	_boss_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_boss_name.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_boss_name.offset_left = -300
	_boss_name.offset_right = 300
	_boss_name.offset_top = 80
	_boss_name.offset_bottom = 104
	_boss_name.visible = false
	add_child(_boss_name)
	if regie:
		ziel.text = regie.ziel_text()
		_boss_name.visible = regie.boss != null
	_schritte_zeigen()


func _process(_delta: float) -> void:
	if _boss_name.visible:
		queue_redraw()


func _draw() -> void:
	if regie == null or not _boss_name.visible:
		return
	var anteil := 0.0
	if is_instance_valid(regie.boss) and not regie.boss.ist_tot():
		anteil = clampf(regie.boss.leben / maxf(regie.boss.max_leben, 1.0), 0.0, 1.0)
	var r := Rect2(Vector2((size.x - BALKEN.x) / 2.0, 108), BALKEN)
	draw_rect(r.grow(3), Color(0, 0, 0, 0.6))
	draw_rect(r, Color(0.08, 0.1, 0.11, 0.85))
	draw_rect(Rect2(r.position, Vector2(r.size.x * anteil, r.size.y)), Reaktorwesen.KERN)
	for schwelle: float in Reaktorwesen.HELFER_BEI:
		var x := r.position.x + r.size.x * schwelle
		draw_line(Vector2(x, r.position.y), Vector2(x, r.end.y), Color(0, 0, 0, 0.7), 2.0)


func _schritte_zeigen() -> void:
	var jetzt := regie.abschnitt if regie else 0
	var geschafft := regie.abschnitte_geschafft if regie else 0
	for i in schritte.size():
		var l := schritte[i]
		var name: String = Run.abschnitt(i).name
		l.text = "%d %s" % [i + 1, name]
		if i < geschafft:
			l.modulate = Color(GESCHAFFT, 0.7)
		elif i == jetzt:
			l.modulate = AKTIV
		else:
			l.modulate = Color(KNOCHEN, 0.5)


func _label(text: String, groesse: int, farbe: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", groesse)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", maxi(4, groesse / 6))
	l.modulate = farbe
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
