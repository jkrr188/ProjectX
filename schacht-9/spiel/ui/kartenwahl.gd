class_name Kartenwahl
extends CanvasLayer
## Kartenwahl im Run-Modus (modi/runs/karten.gd): drei Karten nebeneinander, eine nimmt man mit Klick oder 1/2/3.
## Das Spiel läuft weiter, es ist aber kein Zombie mehr da; solange die Maus frei ist, steht der Spieler still.
## Danach fängt der Spieler die Maus wieder, und die RunRegie öffnet den nächsten Abschnitt.

signal gewaehlt(karte: Dictionary)

const KNOCHEN := Color(0.9, 0.86, 0.76)
const FARBEN := {
	"kraft": Color(0.95, 0.72, 0.28),
	"aufsatz": Color(0.72, 0.78, 0.84),
	"modul": Color(0.45, 0.85, 0.6),
	"resonanz": Color(0.72, 0.5, 1.0),
	"punkte": Color(0.96, 0.9, 0.68),
}

var karten: Array[Dictionary] = []
var knoepfe: Array[Button] = []
var _fertig := false


func zeigen(liste: Array[Dictionary]) -> Kartenwahl:
	karten = liste
	return self


func _ready() -> void:
	layer = 5
	process_mode = Node.PROCESS_MODE_ALWAYS
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var grund := ColorRect.new()
	grund.color = Color(0.02, 0.02, 0.025, 0.78)
	grund.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grund.mouse_filter = Control.MOUSE_FILTER_STOP   # Klicks daneben fangen nicht die Maus
	add_child(grund)
	var mitte := CenterContainer.new()
	mitte.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mitte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(mitte)
	var spalte := VBoxContainer.new()
	spalte.add_theme_constant_override("separation", 14)
	spalte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mitte.add_child(spalte)
	spalte.add_child(_text("Wähle eine Karte", 54, KNOCHEN, HORIZONTAL_ALIGNMENT_CENTER))
	spalte.add_child(_text("gilt bis zum Ende des Runs · Klick oder 1 / 2 / 3 · danach sind alle Waffen voll", 20,
		Color(KNOCHEN, 0.55), HORIZONTAL_ALIGNMENT_CENTER))
	var abstand := Control.new()
	abstand.custom_minimum_size.y = 16
	spalte.add_child(abstand)
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 28)
	reihe.alignment = BoxContainer.ALIGNMENT_CENTER
	reihe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	spalte.add_child(reihe)
	for i in karten.size():
		var knopf := _karte(i, karten[i])
		reihe.add_child(knopf)
		knoepfe.append(knopf)
	if not knoepfe.is_empty():
		knoepfe[0].grab_focus.call_deferred()


func _input(event: InputEvent) -> void:
	if _fertig or not (event is InputEventKey and event.pressed and not event.echo):
		return
	var taste: Key = (event as InputEventKey).physical_keycode
	if taste in [KEY_1, KEY_2, KEY_3]:
		get_viewport().set_input_as_handled()
		waehlen(taste - KEY_1)


func waehlen(i: int) -> void:
	if _fertig or i < 0 or i >= karten.size():
		return
	_fertig = true
	Steuerung.fangen()
	get_tree().paused = false   # falls zwischendurch Esc gedrückt wurde
	gewaehlt.emit(karten[i])
	queue_free()


func _karte(i: int, k: Dictionary) -> Button:
	var farbe: Color = FARBEN.get(k.art, KNOCHEN)
	var knopf := Button.new()
	knopf.custom_minimum_size = Vector2(400, 300)
	knopf.focus_mode = Control.FOCUS_ALL
	for zustand: String in ["normal", "hover", "pressed", "focus"]:
		var kasten := StyleBoxFlat.new()
		var hell := zustand != "normal"
		kasten.bg_color = Color(0.07, 0.07, 0.08, 0.96) if not hell else Color(0.11, 0.105, 0.1, 0.98)
		kasten.border_color = farbe if hell else Color(farbe, 0.45)
		kasten.set_border_width_all(4 if hell else 2)
		kasten.border_width_top = 10
		kasten.set_corner_radius_all(4)
		knopf.add_theme_stylebox_override(zustand, kasten)
	knopf.pressed.connect(waehlen.bind(i))
	knopf.mouse_entered.connect(knopf.grab_focus)
	var rand := MarginContainer.new()
	rand.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for seite in ["left", "right", "top", "bottom"]:
		rand.add_theme_constant_override("margin_" + seite, 26)
	rand.mouse_filter = Control.MOUSE_FILTER_IGNORE
	knopf.add_child(rand)
	var inhalt := VBoxContainer.new()
	inhalt.add_theme_constant_override("separation", 10)
	inhalt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rand.add_child(inhalt)
	var kopf := _text("%d · %s%s" % [i + 1, Runkarten.ART_NAMEN.get(k.art, ""), " · selten" if k.get("selten", false) else ""],
		18, Color(farbe, 0.85), HORIZONTAL_ALIGNMENT_LEFT)
	inhalt.add_child(kopf)
	inhalt.add_child(_text(k.name, 34, KNOCHEN, HORIZONTAL_ALIGNMENT_LEFT))
	var text := _text(k.text, 21, Color(1, 1, 1, 0.78), HORIZONTAL_ALIGNMENT_LEFT)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.custom_minimum_size.x = 340
	inhalt.add_child(text)
	return knopf


func _text(text: String, groesse: int, farbe: Color, ausrichtung: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = ausrichtung
	l.add_theme_font_size_override("font_size", groesse)
	l.add_theme_color_override("font_color", farbe)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", maxi(4, groesse / 7))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
