class_name Waffeneditor
extends Control
## Waffeneditor im Hauptmenü: Startwaffe wählen, Aufsätze an alle sechs Plätze setzen und eine Resonanz mit Stufe wählen.
## Links dreht sich die echte Waffe mit allen Aufsätzen und dem Leuchten der Resonanz (mit der Maus drehbar),
## rechts stehen die Plätze untereinander, darunter die Werte im Vergleich zur nackten Waffe.
## Die Waffenliste richtet sich nach dem gewählten Spawn-Modus.
## Gespeichert wird bei jeder Änderung (Steuerung.setze_ausruestung); im freien Modus spawnt man so in jeder Map.

signal geschlossen

const BREITE_LINKS := 0.54          ## Anteil der Vorschau an der Breite
const GROESSE := 1.9                 ## so lang erscheint die Waffe in der Vorschau
const HINTERGRUND := """
shader_type canvas_item;

void fragment() {
	vec2 ort = (UV - vec2(0.255, 0.48)) * vec2(1.7, 1.0);
	float licht = pow(max(1.0 - length(ort) * 1.6, 0.0), 2.7);
	vec3 grund = vec3(0.019, 0.022, 0.026);
	COLOR = vec4(grund + licht * vec3(0.11, 0.125, 0.135), 1.0);
}
"""
const PENDEL := 0.45                 ## so weit schwenkt die Waffe von selbst hin und her (Bogenmaß), solange niemand zieht
## Werte im Vergleich: Name, Feld, Einheit, größer ist besser?, Nachkommastellen
const WERTE := [
	["Schaden", "schaden", "", true, 0],
	["Feuerrate", "feuerrate", " / s", true, 1],
	["Magazin", "magazin", "", true, 0],
	["Reserve", "reserve", "", true, 0],
	["Nachladen", "nachladezeit", " s", false, 2],
	["Streuung Hüfte", "streuung_huefte", "°", false, 2],
	["Volle Wirkung bis", "reichweite_voll", " m", true, 0],
	["Rückstoß", "rueckstoss_hoch", "", false, 2],
]

var menue: Hauptmenue
var vorschau: Waffe                  ## die Waffe in der Vorschau (echte Waffe ohne Spieler, steht still)
var kennung := ""
var eintrag: Dictionary = {}
var waffen_name: Label
var reihen := {}                     ## Platz → Knopf mit dem Namen des Aufsatzes
var resonanz_knopf: Button
var stufen: Array[Button] = []
var fertig: Button
var _infos := {}                     ## Platz → Label mit der Wirkung
var _resonanz_info: Label
var _waffen_info: Label
var _zaehler: Label
var _werte_zeilen := {}              ## Feld → [Label Wert, Label Unterschied]
var _schrot_hinweis: Label
var _modus_hinweis: Label
var _aufsatzgruppe: VBoxContainer
var _scroll: ScrollContainer
var _dreher: Node3D
var _ziehen := false
var _blick := Vector2(PI / 2.0 - 0.3, 0.12)   ## Drehung der Vorschau (Gier, Nick): von der Seite, Lauf nach links
var _pendel := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var grund := ColorRect.new()
	var stoff := ShaderMaterial.new()
	stoff.shader = Shader.new()
	stoff.shader.code = HINTERGRUND
	grund.material = stoff
	grund.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	grund.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(grund)
	_buehne()
	_links()
	_rechts()
	kennung = Steuerung.startwaffe
	_waffe_laden()
	_startfokus.call_deferred()


func _startfokus() -> void:
	var fokus := resonanz_knopf
	for platz: String in Aufsaetze.PLAETZE:
		if not reihen[platz].disabled:
			fokus = reihen[platz]
			break
	fokus.grab_focus()
	_scroll.scroll_vertical = 0


func _process(delta: float) -> void:
	if not _ziehen:
		_pendel += delta * 0.5
	if _dreher:
		_dreher.rotation = Vector3(_blick.y, _blick.x + sin(_pendel) * PENDEL, 0.0)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
		schliessen()
		get_viewport().set_input_as_handled()


func schliessen() -> void:
	geschlossen.emit()
	queue_free()


# --- Bedienung (auch für die Tests) --------------------------------------------------------------

## Nächste (1) oder vorige (-1) Waffe des Modus; sie wird zur Startwaffe.
func waffe_waehlen(schritt: int) -> void:
	var waffen := Arsenal.startwahl(Steuerung.frei)
	kennung = waffen[posmod(waffen.find(kennung) + schritt, waffen.size())]
	Steuerung.setze_startwaffe(kennung)
	_waffe_laden()


## Am Platz zum nächsten passenden Aufsatz blättern („nichts“ gehört dazu).
func aufsatz_waehlen(platz: String, schritt: int) -> void:
	var liste: Array = eintrag.aufsaetze
	var moeglich := Ausruestung.auswahl(platz, vorschau.daten)
	var neu := Ausruestung.blaettern(moeglich, Ausruestung.am_platz(liste, platz), schritt)
	eintrag.aufsaetze = Ausruestung.belegen(liste, platz, neu)
	_uebernehmen()


## Durch die Resonanzen blättern („keine“ gehört dazu); eine neue Resonanz beginnt mit Stufe I.
func resonanz_waehlen(schritt: int) -> void:
	var neu := Ausruestung.blaettern(Resonanz.ARTEN.keys(), eintrag.resonanz, schritt)
	eintrag.resonanz = neu
	eintrag.stufe = 0 if neu == "" else maxi(int(eintrag.stufe), 1)
	_uebernehmen()


func stufe_setzen(stufe: int) -> void:
	if eintrag.resonanz == "":
		return
	eintrag.stufe = clampi(stufe, 1, Resonanz.STUFEN)
	_uebernehmen()


func alles_abnehmen() -> void:
	eintrag = Ausruestung.bereinigen(kennung, {})
	_uebernehmen()


# --- Ablauf --------------------------------------------------------------------------------------

func modus_gewechselt() -> void:
	kennung = Steuerung.startwaffe
	_waffe_laden()
	_scroll.scroll_vertical = 0


func _waffe_laden() -> void:
	eintrag = Steuerung.ausruestung_von(kennung)
	if vorschau:
		vorschau.get_parent().remove_child(vorschau)
		vorschau.queue_free()
	vorschau = Waffe.new()
	_dreher.add_child(vorschau)
	vorschau.einrichten(Arsenal.daten(kennung), null, null)
	vorschau.set_process(false)
	vorschau.set_physics_process(false)
	vorschau.set_process_unhandled_input(false)
	var d := vorschau.daten
	waffen_name.text = d.name
	_waffen_info.text = d.beschreibung
	var waffen := Arsenal.startwahl(Steuerung.frei)
	_zaehler.text = "%d / %d" % [waffen.find(kennung) + 1, waffen.size()]
	_uebernehmen(false)


## Eintrag speichern, an die Vorschau setzen und alles neu beschriften.
func _uebernehmen(speichern := true) -> void:
	if speichern:
		Steuerung.setze_ausruestung(kennung, eintrag)
	eintrag = Steuerung.ausruestung_von(kennung) if speichern else Ausruestung.bereinigen(kennung, eintrag)
	Ausruestung.anwenden(vorschau, eintrag)
	_einpassen()
	var d := vorschau.daten
	_aufsatzgruppe.visible = d.art != "sonder"
	for platz: String in Aufsaetze.PLAETZE:
		var id := Ausruestung.am_platz(eintrag.aufsaetze, platz)
		var moeglich := Ausruestung.auswahl(platz, d)
		var knopf: Button = reihen[platz]
		var info: Label = _infos[platz]
		knopf.disabled = moeglich.is_empty()
		(knopf.get_parent().get_child(1) as Button).disabled = knopf.disabled
		(knopf.get_parent().get_child(3) as Button).disabled = knopf.disabled
		knopf.text = Aufsaetze.name_von(id) if id != "" else ("passt nicht" if moeglich.is_empty() else "—")
		info.text = str(Aufsaetze.ALLE[id].info) if id != "" else ("%d zur Wahl" % moeglich.size() if moeglich.size() else "")
		knopf.tooltip_text = info.text
		info.add_theme_color_override("font_color", Color(Hauptmenue.KNOCHEN, 0.75) if id != "" else Color(1, 1, 1, 0.3))
	var art: String = eintrag.resonanz
	var farbe := Resonanz.farbe_von(art)
	resonanz_knopf.text = Resonanz.name_von(art) if art != "" else "keine"
	resonanz_knopf.add_theme_color_override("font_color", farbe if art != "" else Color(Hauptmenue.KNOCHEN, 0.8))
	resonanz_knopf.add_theme_color_override("font_focus_color", farbe if art != "" else Hauptmenue.KNOCHEN)
	resonanz_knopf.add_theme_color_override("font_hover_color", farbe if art != "" else Hauptmenue.KNOCHEN)
	_resonanz_info.text = str(Resonanz.ARTEN[art].info) if art != "" else "Magie aus der Resonanzkammer: stärker plus Spezialeffekt"
	resonanz_knopf.tooltip_text = _resonanz_info.text
	_resonanz_info.add_theme_color_override("font_color", Color(farbe, 0.85) if art != "" else Color(1, 1, 1, 0.3))
	for i in stufen.size():
		stufen[i].disabled = art == ""
		stufen[i].set_pressed_no_signal(art != "" and i + 1 == int(eintrag.stufe))
	_werte_zeigen()
	_modus_hinweis.visible = not Steuerung.frei


func _werte_zeigen() -> void:
	var nackt := Arsenal.daten(kennung)
	var w := vorschau.werte
	for zeile: Array in WERTE:
		var feld: String = zeile[1]
		var stellen: int = zeile[4]
		var jetzt := float(w.get(feld))
		var vorher := float(nackt.get(feld))
		var labels: Array = _werte_zeilen[feld]
		(labels[0] as Label).text = _zahl(jetzt, stellen) + str(zeile[2])
		var unterschied := jetzt - vorher
		var unterschied_label: Label = labels[1]
		if absf(unterschied) < 0.005:
			unterschied_label.text = ""
			continue
		var besser := (unterschied > 0.0) == bool(zeile[3])
		unterschied_label.text = ("+" if unterschied > 0.0 else "−") + _zahl(absf(unterschied), stellen)
		unterschied_label.add_theme_color_override("font_color", Color(0.45, 0.9, 0.5) if besser else Color(1.0, 0.45, 0.35))
	_schrot_hinweis.text = "Schaden pro Schrotkugel, %d Kugeln pro Schuss" % w.schrot if w.schrot > 1 else ""


static func _zahl(wert: float, stellen: int) -> String:
	return str(roundi(wert)) if stellen == 0 else String.num(wert, stellen)


## Waffe in die Mitte der Bühne rücken und so groß machen, dass sie mit allen Aufsätzen hineinpasst.
func _einpassen() -> void:
	vorschau.position = Vector3.ZERO
	vorschau.rotation = Vector3.ZERO
	_dreher.scale = Vector3.ONE
	_dreher.rotation = Vector3.ZERO
	var box := AABB()
	var erste := true
	var zurueck := _dreher.global_transform.affine_inverse()
	for netz in vorschau.find_children("*", "MeshInstance3D", true, false):
		var m := netz as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree() or m == vorschau._laserstrahl or m == vorschau._laserpunkt:
			continue
		var teil := (zurueck * m.global_transform) * m.get_aabb()
		box = teil if erste else box.merge(teil)
		erste = false
	if erste or box.get_longest_axis_size() <= 0.0:
		return
	vorschau.position = -box.get_center()
	_dreher.scale = Vector3.ONE * (GROESSE / box.get_longest_axis_size())


# --- Aufbau --------------------------------------------------------------------------------------

## 3D-Bühne links: eigene Welt, Kamera von der Seite, Licht von oben und ein warmer Gegenschein.
func _buehne() -> void:
	var rahmen := SubViewportContainer.new()
	rahmen.stretch = true
	rahmen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	rahmen.anchor_right = BREITE_LINKS
	rahmen.offset_top = 150
	rahmen.offset_bottom = -170
	rahmen.mouse_default_cursor_shape = Control.CURSOR_MOVE
	rahmen.gui_input.connect(_ziehen_mit_maus)
	add_child(rahmen)
	var ansicht := SubViewport.new()
	ansicht.own_world_3d = true
	ansicht.transparent_bg = true
	ansicht.msaa_3d = Viewport.MSAA_2X
	rahmen.add_child(ansicht)
	var u := Environment.new()
	u.background_mode = Environment.BG_CLEAR_COLOR
	u.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	u.ambient_light_color = Color(0.62, 0.68, 0.78)
	u.ambient_light_energy = 0.67
	u.tonemap_mode = Environment.TONE_MAPPER_AGX
	var welt := WorldEnvironment.new()
	welt.environment = u
	ansicht.add_child(welt)
	var kamera := Camera3D.new()
	kamera.fov = 30.0
	kamera.position = Vector3(0.0, 0.35, 3.6)
	ansicht.add_child(kamera)
	kamera.look_at(Vector3.ZERO)
	var sonne := DirectionalLight3D.new()
	sonne.light_color = Color(1.0, 0.93, 0.82)
	sonne.light_energy = 1.6
	sonne.rotation_degrees = Vector3(-50, 30, 0)
	ansicht.add_child(sonne)
	var gegen := OmniLight3D.new()
	gegen.light_color = Color(1.0, 0.62, 0.38)
	gegen.light_energy = 2.2
	gegen.omni_range = 5.0
	gegen.position = Vector3(-1.8, 0.6, -1.6)
	ansicht.add_child(gegen)
	var kalt := OmniLight3D.new()
	kalt.light_color = Color(0.55, 0.7, 1.0)
	kalt.light_energy = 1.4
	kalt.omni_range = 5.0
	kalt.position = Vector3(1.8, -0.4, 1.8)
	ansicht.add_child(kalt)
	_dreher = Node3D.new()
	ansicht.add_child(_dreher)


func _ziehen_mit_maus(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_ziehen = event.pressed
	elif event is InputEventMouseMotion and _ziehen:
		_blick.x += event.relative.x * 0.01
		_blick.y = clampf(_blick.y + event.relative.y * 0.01, -1.2, 1.2)


## Links: Überschrift, darunter (unter der Bühne) die Wahl der Waffe.
func _links() -> void:
	var kopf := VBoxContainer.new()
	kopf.set_anchors_preset(Control.PRESET_TOP_WIDE)
	kopf.anchor_right = BREITE_LINKS
	kopf.offset_left = 48
	kopf.offset_right = -20
	kopf.offset_top = 54
	kopf.add_theme_constant_override("separation", 4)
	kopf.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(kopf)
	kopf.add_child(menue._text("WAFFENEDITOR", 49, Hauptmenue.KNOCHEN))
	kopf.add_child(menue._text("Startwaffe, Aufsätze und Resonanz für den Freien Modus", 18, Color(Hauptmenue.KNOCHEN, 0.55)))
	var unten := VBoxContainer.new()
	unten.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	unten.anchor_right = BREITE_LINKS
	unten.offset_left = 48
	unten.offset_right = -28
	unten.offset_top = -160
	unten.offset_bottom = -40
	unten.add_theme_constant_override("separation", 6)
	add_child(unten)
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 12)
	unten.add_child(reihe)
	var zurueck := menue._knopf("<", 30, Vector2(48, 48))
	zurueck.pressed.connect(waffe_waehlen.bind(-1))
	reihe.add_child(zurueck)
	waffen_name = menue._text("", 37, Hauptmenue.KNOCHEN)
	waffen_name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	waffen_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	waffen_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	waffen_name.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	reihe.add_child(waffen_name)
	var vor := menue._knopf(">", 30, Vector2(48, 48))
	vor.pressed.connect(waffe_waehlen.bind(1))
	reihe.add_child(vor)
	_zaehler = menue._text("", 18, Color(1, 1, 1, 0.4))
	_zaehler.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	reihe.add_child(_zaehler)
	_waffen_info = menue._text("", 17, Color(1, 1, 1, 0.55))
	_waffen_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	unten.add_child(_waffen_info)
	unten.add_child(menue._text("Mit gedrückter Maus drehen · Esc oder Fertig: zurück ins Menü", 15, Color(1, 1, 1, 0.3)))


## Rechts: sechs Plätze, Resonanz mit Stufe, Werte, Knöpfe.
func _rechts() -> void:
	var rand := MarginContainer.new()
	rand.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	rand.anchor_left = BREITE_LINKS
	rand.add_theme_constant_override("margin_left", 10)
	rand.add_theme_constant_override("margin_right", 28)
	rand.add_theme_constant_override("margin_top", 184)
	rand.add_theme_constant_override("margin_bottom", 40)
	rand.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rand)
	var rahmen := VBoxContainer.new()
	rahmen.add_theme_constant_override("separation", 12)
	rand.add_child(rahmen)
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.follow_focus = true
	rahmen.add_child(_scroll)
	var spalte := VBoxContainer.new()
	spalte.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	spalte.add_theme_constant_override("separation", 8)
	_scroll.add_child(spalte)
	_aufsatzgruppe = VBoxContainer.new()
	_aufsatzgruppe.add_theme_constant_override("separation", 7)
	spalte.add_child(_aufsatzgruppe)
	_aufsatzgruppe.add_child(_ueberschrift("Aufsätze"))
	for platz: String in Aufsaetze.PLAETZE:
		var knopf := _blaetter_reihe(_aufsatzgruppe, Aufsaetze.PLATZ_NAMEN[platz], func(schritt: int): aufsatz_waehlen(platz, schritt))
		reihen[platz] = knopf
		_infos[platz] = knopf.get_parent().get_child(-1)
	spalte.add_child(menue._abstand(6))
	spalte.add_child(_ueberschrift("Resonanz"))
	resonanz_knopf = _blaetter_reihe(spalte, "Art", resonanz_waehlen)
	_resonanz_info = resonanz_knopf.get_parent().get_child(-1)
	var stufen_reihe := HBoxContainer.new()
	stufen_reihe.add_theme_constant_override("separation", 10)
	spalte.add_child(stufen_reihe)
	var beschriftung := menue._text("Stufe", 20, Color(Hauptmenue.KNOCHEN, 0.6))
	beschriftung.custom_minimum_size.x = 99
	beschriftung.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	stufen_reihe.add_child(beschriftung)
	var gruppe := ButtonGroup.new()
	gruppe.allow_unpress = false
	for i in Resonanz.STUFEN:
		var b := menue._knopf(Resonanz.ROEMISCH[i + 1], 22, Vector2(74, 44))
		b.toggle_mode = true
		b.button_group = gruppe
		b.pressed.connect(stufe_setzen.bind(i + 1))
		stufen_reihe.add_child(b)
		stufen.append(b)
	spalte.add_child(menue._abstand(6))
	spalte.add_child(_ueberschrift("Werte"))
	var tabelle := GridContainer.new()
	tabelle.columns = 3
	tabelle.add_theme_constant_override("h_separation", 14)
	tabelle.add_theme_constant_override("v_separation", 2)
	spalte.add_child(tabelle)
	for zeile: Array in WERTE:
		var titel := menue._text(str(zeile[0]), 17, Color(1, 1, 1, 0.45))
		titel.custom_minimum_size.x = 160
		tabelle.add_child(titel)
		var wert := menue._text("", 19, Hauptmenue.KNOCHEN)
		wert.custom_minimum_size.x = 90
		wert.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		tabelle.add_child(wert)
		var plus := menue._text("", 17, Color.WHITE)
		plus.custom_minimum_size.x = 70
		tabelle.add_child(plus)
		_werte_zeilen[zeile[1]] = [wert, plus]
	_schrot_hinweis = menue._text("", 15, Color(1, 1, 1, 0.35))
	spalte.add_child(_schrot_hinweis)
	spalte.add_child(menue._abstand(4))
	var knoepfe := HBoxContainer.new()
	knoepfe.add_theme_constant_override("separation", 12)
	rahmen.add_child(knoepfe)
	fertig = menue._knopf("Fertig", 24, Vector2(155, 48))
	fertig.pressed.connect(schliessen)
	knoepfe.add_child(fertig)
	var ab := menue._knopf("Alles abnehmen", 20, Vector2(155, 48))
	ab.pressed.connect(alles_abnehmen)
	knoepfe.add_child(ab)
	_modus_hinweis = menue._text("Modus „Normal“: du startest mit der nackten Waffe", 16, Color(1.0, 0.75, 0.35, 0.85))
	_modus_hinweis.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	spalte.add_child(_modus_hinweis)


func _ueberschrift(text: String) -> Control:
	var kasten := VBoxContainer.new()
	kasten.add_theme_constant_override("separation", 2)
	kasten.add_child(menue._text(text, 24, Hauptmenue.KNOCHEN))
	var linie := ColorRect.new()
	linie.color = Color(Hauptmenue.AKZENT, 0.8)
	linie.custom_minimum_size = Vector2(220, 2)
	linie.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	kasten.add_child(linie)
	return kasten


## Eine Reihe: Name des Platzes, <, Knopf mit der Wahl (Klick = weiter), >, Wirkung. Gibt den Knopf zurück.
func _blaetter_reihe(spalte: Container, titel: String, blaettern: Callable) -> Button:
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 8)
	spalte.add_child(reihe)
	var beschriftung := menue._text(titel, 20, Color(Hauptmenue.KNOCHEN, 0.6))
	beschriftung.custom_minimum_size.x = 99
	beschriftung.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	reihe.add_child(beschriftung)
	var zurueck := menue._knopf("<", 22, Vector2(38, 44))
	zurueck.pressed.connect(blaettern.bind(-1))
	reihe.add_child(zurueck)
	var knopf := menue._knopf("", 20, Vector2(170, 44))
	knopf.pressed.connect(blaettern.bind(1))
	reihe.add_child(knopf)
	var vor := menue._knopf(">", 22, Vector2(38, 44))
	vor.pressed.connect(blaettern.bind(1))
	reihe.add_child(vor)
	var info := menue._text("", 16, Color(1, 1, 1, 0.4))
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	info.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	info.custom_minimum_size.x = 80
	reihe.add_child(info)
	return knopf
