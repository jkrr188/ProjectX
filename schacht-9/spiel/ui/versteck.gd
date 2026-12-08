class_name VersteckAnzeige
extends Control
## Anzeige der Tarnung unten in der Mitte: ein Auge, das sich öffnet, je besser man zu sehen ist, darunter vier
## Striche und die Stufe (Versteckt, Im Schatten, Sichtbar, Gut sichtbar). Bemerkt ein Zombie etwas, füllt sich ein
## gelber Ring um das Auge. Folgt einer einem Geräusch oder sucht, wo er den Spieler verloren hat, wird das Auge gelb
## („Gehört“, „Gesucht“); jagt einer, wird alles rot („Entdeckt“). Gut versteckt dunkelt der Bildrand leicht ab.

const WEISS := Color(0.93, 0.91, 0.86)
const GELB := Color(1.0, 0.74, 0.22)
const ROT := Color(0.92, 0.14, 0.08)
const BREITE := 44.0       ## halbe Breite des Auges
const HOEHE := 19.0        ## halbe Höhe, ganz offen
const UNTEN := 132.0       ## Abstand der Augenmitte vom unteren Rand
const SCHATTEN_MAX := 0.5  ## so dunkel wird der Rand, wenn man versteckt ist

var spieler: Spieler
var tarnung: Tarnung
var _offen := 1.0           ## geglättete Sichtbarkeit (für das Auge)
var _ring := 0.0
var _puls := 0.0
var _war_gejagt := false
var _schatten: ColorRect
var _schatten_stoff: ShaderMaterial
var _schrift: Font


func verbinden(sp: Spieler) -> void:
	spieler = sp
	tarnung = sp.tarnung


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_schrift = ThemeDB.fallback_font
	_schatten_stoff = ShaderMaterial.new()
	_schatten_stoff.shader = Shader.new()
	_schatten_stoff.shader.code = Hud.RAND_SHADER
	_schatten_stoff.set_shader_parameter("farbe", Color(0, 0, 0, 1))
	_schatten_stoff.set_shader_parameter("staerke", 0.0)
	_schatten = ColorRect.new()
	_schatten.material = _schatten_stoff
	_schatten.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_schatten.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_schatten.show_behind_parent = true
	add_child(_schatten)


func _process(delta: float) -> void:
	if tarnung == null:
		return
	visible = spieler != null and not spieler.tot
	if not visible:
		return
	var jetzt := tarnung.uhr
	var gejagt := tarnung.gejagt(jetzt)
	if gejagt and not _war_gejagt:
		_puls = 1.0
	_war_gejagt = gejagt
	_puls = maxf(_puls - delta * 2.5, 0.0)
	_offen = lerpf(_offen, tarnung.sichtbarkeit, 1.0 - exp(-delta * 6.0))
	_ring = lerpf(_ring, 1.0 if gejagt else tarnung.beachtet(jetzt), 1.0 - exp(-delta * 10.0))
	var versteckt := clampf((0.2 - _offen) / 0.14, 0.0, 1.0)
	_schatten_stoff.set_shader_parameter("staerke", 0.0 if gejagt else versteckt * SCHATTEN_MAX)
	queue_redraw()


func _draw() -> void:
	if tarnung == null:
		return
	var gejagt := tarnung.gejagt(tarnung.uhr)
	var text := tarnung.anzeige(tarnung.uhr)
	var spur := text == Tarnung.GEHOERT or text == Tarnung.GESUCHT
	var mitte := Vector2(size.x / 2.0, size.y - UNTEN)
	var gross := 1.0 + ease(_puls, 0.4) * 0.35
	var farbe := ROT if gejagt else (GELB if spur else WEISS)
	var deckkraft := 0.95 if gejagt or spur else lerpf(0.55, 0.95, clampf(_offen * 2.0, 0.0, 1.0))
	farbe.a = deckkraft
	# Auge: Mandelform aus zwei Lidern, Öffnung nach Sichtbarkeit
	var offen := lerpf(0.1, 1.0, pow(clampf(_offen, 0.0, 1.0), 0.6))
	var b := BREITE * gross
	var h := HOEHE * gross * offen
	var oben := PackedVector2Array()
	var unten := PackedVector2Array()
	for i in 25:
		var x := -1.0 + 2.0 * i / 24.0
		var y := pow(maxf(1.0 - x * x, 0.0), 0.75)
		oben.append(mitte + Vector2(x * b, -y * h))
		unten.append(mitte + Vector2(x * b, y * h))
	var umriss := oben.duplicate()
	var zurueck := unten.duplicate()
	zurueck.reverse()
	umriss.append_array(zurueck)
	draw_colored_polygon(umriss, Color(0, 0, 0, 0.35))
	var iris := minf(11.0 * gross, h * 0.9)
	if iris > 1.5:
		draw_circle(mitte, iris, farbe)
		draw_circle(mitte, iris * 0.45, Color(0.02, 0.02, 0.02, deckkraft))
	draw_polyline(oben, Color(0, 0, 0, 0.6), 5.0, true)
	draw_polyline(unten, Color(0, 0, 0, 0.6), 5.0, true)
	draw_polyline(oben, farbe, 2.5, true)
	draw_polyline(unten, farbe, 2.5, true)
	# Ring: wie sehr ein Zombie gerade etwas bemerkt
	if _ring > 0.02:
		var ring_farbe := ROT if gejagt else GELB
		ring_farbe.a = 0.9
		var r := b + 12.0
		draw_arc(mitte, r, -PI / 2.0, -PI / 2.0 + TAU * clampf(_ring, 0.0, 1.0), 64, Color(0, 0, 0, 0.5), 7.0, true)
		draw_arc(mitte, r, -PI / 2.0, -PI / 2.0 + TAU * clampf(_ring, 0.0, 1.0), 64, ring_farbe, 4.0, true)
	# vier Striche und die Stufe
	var stufe := tarnung.stufe()
	var striche := Tarnung.STUFEN.size()
	var y0 := mitte.y + BREITE + 22.0
	var x0 := mitte.x - (striche * 28.0 - 6.0) / 2.0
	for i in striche:
		var an := i <= stufe
		var f := (ROT if gejagt else WEISS) if an else Color(1, 1, 1, 0.16)
		if an:
			f.a = 0.9
		draw_rect(Rect2(x0 + i * 28.0 - 1.0, y0 - 1.0, 24.0, 8.0), Color(0, 0, 0, 0.45))
		draw_rect(Rect2(x0 + i * 28.0, y0, 22.0, 6.0), f)
	var text_farbe := ROT if gejagt else (GELB if spur else Color(WEISS, 0.85))
	var breite := _schrift.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x
	var ort := Vector2(mitte.x - breite / 2.0, y0 + 32.0)
	draw_string_outline(_schrift, ort, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, 5, Color(0, 0, 0, 0.85))
	draw_string(_schrift, ort, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, text_farbe)
