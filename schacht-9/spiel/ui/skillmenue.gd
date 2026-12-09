class_name Skillmenue
extends Control
## Skilltree im Hauptmenü: drei Spalten (Zweige) mit ihren Knoten. Klick auf einen Knoten lernt die nächste Stufe
## für Kernsplitter (Steuerung.skilltree, wird gleich gespeichert). Gilt ab der nächsten Partie im Bunker.
## Esc oder „Zurück“ schließt die Seite. Neue Knoten erscheinen von selbst (Skilltree.KNOTEN).

var menue: Hauptmenue
var knoepfe := {}              ## Knoten → Button
var _stand: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var grund := ColorRect.new()
	grund.color = Color(0.02, 0.02, 0.025, 1.0)
	grund.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grund.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(grund)
	var rand := MarginContainer.new()
	rand.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for seite in ["left", "right", "top", "bottom"]:
		rand.add_theme_constant_override("margin_" + seite, 110 if seite in ["left", "right"] else 44)
	add_child(rand)
	var spalte := VBoxContainer.new()
	spalte.add_theme_constant_override("separation", 14)
	rand.add_child(spalte)
	spalte.add_child(menue._text("SKILLTREE", 54, Hauptmenue.KNOCHEN))
	_stand = menue._text("", 22, Color(0.55, 0.95, 0.85))
	spalte.add_child(_stand)
	var hinweis := menue._text("Kernsplitter gibt es am Ende jeder Partie im Bunker: drei je überstandene Welle, einen je acht Kills. "
		+ "Was du lernst, gilt ab der nächsten Partie dort.", 17, Color(1, 1, 1, 0.5))
	hinweis.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	spalte.add_child(hinweis)
	spalte.add_child(menue._abstand(4))
	var spalten := HBoxContainer.new()
	spalten.add_theme_constant_override("separation", 28)
	spalte.add_child(spalten)
	for zweig: String in Skilltree.ZWEIGE:
		var s := VBoxContainer.new()
		s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		s.add_theme_constant_override("separation", 10)
		spalten.add_child(s)
		s.add_child(menue._text(Skilltree.ZWEIG_NAMEN[zweig], 30, Hauptmenue.KNOCHEN))
		for id in Skilltree.knoten_im_zweig(zweig):
			var k := menue._knopf("", 17, Vector2(0, 84))
			k.size_flags_horizontal = Control.SIZE_FILL
			k.alignment = HORIZONTAL_ALIGNMENT_LEFT
			k.clip_text = true
			k.pressed.connect(lernen.bind(id))
			k.mouse_entered.connect(k.grab_focus)
			s.add_child(k)
			knoepfe[id] = k
	spalte.add_child(menue._abstand(8))
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 12)
	spalte.add_child(reihe)
	var zurueck := menue._knopf("Zurück", 20, Vector2(150, 46))
	zurueck.pressed.connect(queue_free)
	reihe.add_child(zurueck)
	var neu := menue._knopf("Alles zurücksetzen", 20, Vector2(240, 46))
	neu.pressed.connect(func():
		Steuerung.skilltree.zuruecksetzen()
		Steuerung._speichern()
		auffrischen())
	reihe.add_child(neu)
	auffrischen()
	zurueck.grab_focus.call_deferred()


func auffrischen() -> void:
	var baum := Steuerung.skilltree
	_stand.text = "Kernsplitter: %d" % baum.splitter
	for id: String in knoepfe:
		var k: Button = knoepfe[id]
		var n := baum.stufe(id)
		var hoch := Skilltree.max_stufe(id)
		var grund := baum.hindernis(id)
		var preis := Skilltree.kosten(id, n)
		var unten := "Ausgereizt"
		if n < hoch:
			unten = "%d Kernsplitter" % preis
			if grund.begins_with("Erst"):
				unten = "%s · %d" % [grund, preis]
			elif grund != "":
				unten += " · fehlen noch"
		k.text = "%s   %d/%d\n%s\n%s" % [Skilltree.KNOTEN[id].name, n, hoch, Skilltree.KNOTEN[id].text, unten]
		k.modulate = Color(1, 1, 1, 1.0 if grund == "" else (0.85 if n >= hoch else 0.55))


## Lernt die nächste Stufe eines Knotens und speichert. Gibt false zurück, wenn es nicht geht.
func lernen(id: String) -> bool:
	var ok := Steuerung.skilltree.lernen(id)
	if ok:
		Steuerung._speichern()
	auffrischen()
	return ok


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		queue_free()
