class_name Hauptmenue
extends Control
## Hauptmenü: Map wählen (Bunker mit Wellen, Run durch den Bunker, Zombie-Grube zum Spaß, Schießstand zum Üben),
## Schwierigkeit, Startwaffe und Beenden. Bunker und Run laden dieselbe Map, der Eintrag setzt Steuerung.modus.
## „Anpassen“ öffnet den Waffeneditor (ui/waffeneditor.gd); oben rechts schaltet man zwischen „Frei“ (Startwaffe mit
## Aufsätzen und Resonanz aus dem Editor) und „Normal“ (nackte Startwaffe).
## Rechts steht ein Blockmann im Lichtkegel und zeigt, was einen in der gewählten Map erwartet.
## Mit F3 kommt man aus jeder Map hierher zurück (Steuerung.zum_menue).

const EINTRAEGE := [
	{"titel": "Bunker", "text": "Wellen überleben, Schotte kaufen, den Strom einschalten", "pfad": Steuerung.BUNKER, "animation": "Walk"},
	{"titel": "Run", "text": "Lager halten, Proben bergen, das Reaktorwesen besiegen", "pfad": Steuerung.BUNKER,
		"modus": Steuerung.RUN, "animation": "Run"},
	{"titel": "Zombie-Grube", "text": "Nur zum Spaß: von oben in die Grube schießen, kein Körperkontakt", "pfad": Steuerung.GRUBE, "animation": "Idle_Attack"},
	{"titel": "Schießstand", "text": "In Ruhe auf stehende Ziele üben", "pfad": Steuerung.SCHIESSSTAND, "animation": "Idle"},
]
const KNOCHEN := Color(0.9, 0.86, 0.76)
const AKZENT := Color(0.78, 0.1, 0.06)
const GRUND_SHADER := """
shader_type canvas_item;
float zufall(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float wert(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(zufall(i), zufall(i + vec2(1.0, 0.0)), f.x), mix(zufall(i + vec2(0.0, 1.0)), zufall(i + vec2(1.0, 1.0)), f.x), f.y);
}
float nebel(vec2 p) {
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) { s += a * wert(p); p *= 2.03; a *= 0.5; }
	return s;
}
void fragment() {
	vec2 uv = UV;
	float t = TIME * 0.025;
	float n = nebel(uv * vec2(3.0, 2.0) + vec2(t, -t * 0.4));
	vec3 farbe = mix(vec3(0.012, 0.016, 0.02), vec3(0.07, 0.085, 0.09), n * smoothstep(1.0, 0.2, uv.y));
	// Lichtkegel von oben auf den Blockmann
	float kegel = smoothstep(0.32, 0.0, abs(uv.x - 0.72 + (uv.y - 0.5) * 0.08)) * smoothstep(1.05, 0.05, uv.y);
	farbe += vec3(0.2, 0.18, 0.14) * kegel * (0.55 + 0.45 * n);
	// rotes Notlicht von unten
	farbe += vec3(0.22, 0.02, 0.01) * smoothstep(0.6, 1.0, uv.y) * (0.4 + 0.6 * n);
	farbe *= smoothstep(1.0, 0.3, length((uv - 0.5) * vec2(1.25, 1.0)));
	farbe += (zufall(uv * 900.0 + fract(TIME) * 17.0) - 0.5) * 0.018;
	COLOR = vec4(farbe, 1.0);
}
"""

var eintraege: Array[Button] = []
var stufen: Array[Button] = []
var startwahl: Button             ## zeigt die Startwaffe; Klick nimmt die nächste
var _waffen_text: Label
var _ausruestung_text: Label
var anpassen: Button               ## öffnet den Waffeneditor
var editor: Waffeneditor
var frei_knopf: Button
var normal_knopf: Button
var _schalter: Control
var _figur_viewport: SubViewport
var figur: Blockfigur
var _etikett: Label
var _zufall := RandomNumberGenerator.new()


func _ready() -> void:
	add_to_group(Steuerung.GRUPPE_MENUE)
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_zufall.randomize()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_hintergrund()
	_vorschau()
	_spalte()
	_modus_schalter()
	eintraege[0].grab_focus.call_deferred()


func _hintergrund() -> void:
	var grund := ColorRect.new()
	var stoff := ShaderMaterial.new()
	stoff.shader = Shader.new()
	stoff.shader.code = GRUND_SHADER
	grund.material = stoff
	grund.set_anchors_preset(Control.PRESET_FULL_RECT)
	grund.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(grund)


## Linke Spalte: Titel, Maps, Schwierigkeit, Beenden.
func _spalte() -> void:
	var rand := MarginContainer.new()
	rand.set_anchors_preset(Control.PRESET_FULL_RECT)
	rand.anchor_right = 0.55
	for seite in ["left", "top", "bottom"]:
		rand.add_theme_constant_override("margin_" + seite, 110 if seite == "left" else 50)
	rand.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rand)
	var spalte := VBoxContainer.new()
	spalte.alignment = BoxContainer.ALIGNMENT_CENTER
	spalte.add_theme_constant_override("separation", 12)
	rand.add_child(spalte)
	var titel := _text("SCHACHT 9", 112, KNOCHEN)
	titel.add_theme_constant_override("outline_size", 18)
	spalte.add_child(titel)
	spalte.add_child(_text("Forschungsbunker · Zombie-Survival", 22, Color(KNOCHEN, 0.6)))
	var linie := ColorRect.new()
	linie.color = AKZENT
	linie.custom_minimum_size = Vector2(440, 3)
	linie.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	spalte.add_child(linie)
	spalte.add_child(_abstand(18))
	for e in EINTRAEGE:
		var knopf := _eintrag(e.titel, e.text)
		var pfad: String = e.pfad
		var animation: String = e.animation
		var modus: String = e.get("modus", Steuerung.WELLEN)
		knopf.pressed.connect(func():
			Steuerung.modus = modus
			Steuerung.wechseln(pfad))
		knopf.focus_entered.connect(_zeige.bind(animation))
		knopf.mouse_entered.connect(knopf.grab_focus)
		spalte.add_child(knopf)
		eintraege.append(knopf)
	spalte.add_child(_abstand(12))
	spalte.add_child(_text("Schwierigkeit im Bunker und im Run", 18, Color(KNOCHEN, 0.55)))
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 10)
	spalte.add_child(reihe)
	var gruppe := ButtonGroup.new()
	for i in Wellen.STUFEN_NAMEN.size():
		var b := _knopf(Wellen.STUFEN_NAMEN[i], 20, Vector2(150, 46))
		b.toggle_mode = true
		b.button_group = gruppe
		b.button_pressed = i == Steuerung.schwierigkeit
		b.pressed.connect(Steuerung.setze_schwierigkeit.bind(i))
		reihe.add_child(b)
		stufen.append(b)
	spalte.add_child(_abstand(4))
	spalte.add_child(_text("Startwaffe (alle wählbar; weitere gibt es im Bunker an den Wänden)", 18, Color(KNOCHEN, 0.55)))
	var waffen_reihe := HBoxContainer.new()
	waffen_reihe.add_theme_constant_override("separation", 10)
	spalte.add_child(waffen_reihe)
	var zurueck := _knopf("<", 24, Vector2(56, 46))
	zurueck.pressed.connect(waffe_waehlen.bind(-1))
	waffen_reihe.add_child(zurueck)
	startwahl = _knopf("", 22, Vector2(300, 46))
	startwahl.pressed.connect(waffe_waehlen.bind(1))
	waffen_reihe.add_child(startwahl)
	var vor := _knopf(">", 24, Vector2(56, 46))
	vor.pressed.connect(waffe_waehlen.bind(1))
	waffen_reihe.add_child(vor)
	anpassen = _knopf("Anpassen", 22, Vector2(170, 46))
	anpassen.pressed.connect(editor_oeffnen)
	waffen_reihe.add_child(anpassen)
	_waffen_text = _text("", 16, Color(1, 1, 1, 0.5))
	_waffen_text.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_waffen_text.custom_minimum_size.x = 200
	_waffen_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	waffen_reihe.add_child(_abstand(4))
	waffen_reihe.add_child(_waffen_text)
	_ausruestung_text = _text("", 17, Color(KNOCHEN, 0.6))
	spalte.add_child(_ausruestung_text)
	_startwaffe_zeigen()
	spalte.add_child(_abstand(12))
	var ende := _knopf("Beenden", 20, Vector2(150, 46))
	ende.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	ende.pressed.connect(func(): get_tree().quit())
	var aktionen := HBoxContainer.new()
	aktionen.add_theme_constant_override("separation", 12)
	spalte.add_child(aktionen)
	aktionen.add_child(ende)
	var skills := _knopf("Skilltree", 20, Vector2(150, 46))
	aktionen.add_child(skills)
	skills.pressed.connect(func():
		if has_node("Skillmenue"):
			return
		var fenster := Skillmenue.new()
		fenster.name = "Skillmenue"
		fenster.menue = self
		add_child(fenster))
	spalte.add_child(_abstand(8))
	spalte.add_child(_text("Pfeiltasten und Enter oder Maus · F2 Grafikstufe · F11 Vollbild · im Spiel: Esc Pause, F3 zurück hierher, Mausrad Waffe wechseln", 16, Color(1, 1, 1, 0.35)))


## Nächste (schritt = 1) oder vorige Startwaffe; wird gespeichert und gilt ab der nächsten Map.
func waffe_waehlen(schritt: int) -> void:
	var waffen := Arsenal.startwahl(Steuerung.frei)
	Steuerung.setze_startwaffe(waffen[posmod(waffen.find(Steuerung.startwaffe) + schritt, waffen.size())])
	_startwaffe_zeigen()


func _startwaffe_zeigen() -> void:
	var d := Steuerung.startwaffe_daten()
	startwahl.text = d.name
	_waffen_text.text = "%s · %d Schuss" % [d.beschreibung, d.magazin]
	if Steuerung.frei:
		_ausruestung_text.text = "Frei: " + Ausruestung.zusammenfassung(Steuerung.ausruestung_von(Steuerung.startwaffe))
	else:
		_ausruestung_text.text = "Normal: nackte Waffe, Aufsätze und Resonanz gibt es im Bunker"


## Waffeneditor über dem Menü öffnen (der Schalter oben rechts bleibt sichtbar).
func editor_oeffnen() -> void:
	if editor:
		return
	editor = Waffeneditor.new()
	editor.menue = self
	_figur_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	figur.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(editor)
	move_child(editor, _schalter.get_index())
	editor.geschlossen.connect(func():
		editor = null
		_figur_viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
		figur.process_mode = Node.PROCESS_MODE_INHERIT
		_startwaffe_zeigen()
		anpassen.grab_focus())


## Schalter oben rechts: Frei (mit Ausrüstung spawnen) oder Normal (nackte Waffe). Wird gespeichert.
func modus_setzen(an: bool) -> void:
	Steuerung.setze_frei(an)
	frei_knopf.set_pressed_no_signal(an)
	normal_knopf.set_pressed_no_signal(not an)
	_startwaffe_zeigen()
	if editor:
		editor.modus_gewechselt()


func _modus_schalter() -> void:
	var kasten := VBoxContainer.new()
	kasten.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	kasten.offset_left = -430
	kasten.offset_right = -60
	kasten.offset_top = 46
	kasten.offset_bottom = 150
	kasten.add_theme_constant_override("separation", 6)
	add_child(kasten)
	_schalter = kasten
	kasten.add_child(_text("Spawn", 16, Color(KNOCHEN, 0.5)))
	var reihe := HBoxContainer.new()
	reihe.add_theme_constant_override("separation", 8)
	kasten.add_child(reihe)
	var gruppe := ButtonGroup.new()
	gruppe.allow_unpress = false
	frei_knopf = _knopf("Frei", 22, Vector2(176, 48))
	normal_knopf = _knopf("Normal", 22, Vector2(176, 48))
	for b: Button in [frei_knopf, normal_knopf]:
		b.toggle_mode = true
		b.button_group = gruppe
		reihe.add_child(b)
	frei_knopf.button_pressed = Steuerung.frei
	normal_knopf.button_pressed = not Steuerung.frei
	frei_knopf.pressed.connect(modus_setzen.bind(true))
	normal_knopf.pressed.connect(modus_setzen.bind(false))
	var hinweis := _text("Frei: mit Aufsätzen und Resonanz aus dem Editor\nNormal: mit nackter Startwaffe", 14, Color(1, 1, 1, 0.35))
	kasten.add_child(hinweis)


## Ein Map-Eintrag: großer Name, darunter eine Zeile, worum es geht.
func _eintrag(titel: String, text: String) -> Button:
	var knopf := _knopf("", 30, Vector2(620, 86))
	var inhalt := VBoxContainer.new()
	inhalt.set_anchors_preset(Control.PRESET_FULL_RECT)
	inhalt.offset_left = 26
	inhalt.offset_right = -16
	inhalt.alignment = BoxContainer.ALIGNMENT_CENTER
	inhalt.add_theme_constant_override("separation", 2)
	inhalt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	knopf.add_child(inhalt)
	inhalt.add_child(_text(titel, 30, KNOCHEN))
	inhalt.add_child(_text(text, 18, Color(1, 1, 1, 0.55)))
	return knopf


func _knopf(text: String, groesse: int, mindest: Vector2) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = mindest
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_font_size_override("font_size", groesse)
	b.add_theme_color_override("font_color", Color(KNOCHEN, 0.8))
	b.add_theme_color_override("font_hover_color", KNOCHEN)
	b.add_theme_color_override("font_focus_color", KNOCHEN)
	b.add_theme_color_override("font_pressed_color", Color.WHITE)
	b.add_theme_color_override("font_hover_pressed_color", Color.WHITE)
	var ruhe := _kasten(Color(0.05, 0.055, 0.06, 0.6), Color(1, 1, 1, 0.12))
	var aktiv := _kasten(Color(0.13, 0.1, 0.09, 0.8), AKZENT)
	b.add_theme_stylebox_override("normal", ruhe)
	b.add_theme_stylebox_override("hover", aktiv)
	b.add_theme_stylebox_override("focus", _kasten(Color(0, 0, 0, 0), AKZENT))
	b.add_theme_stylebox_override("pressed", _kasten(Color(0.3, 0.05, 0.03, 0.85), AKZENT))
	b.add_theme_stylebox_override("hover_pressed", _kasten(Color(0.36, 0.06, 0.04, 0.9), AKZENT))
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	return b


func _kasten(grund: Color, kante: Color) -> StyleBoxFlat:
	var k := StyleBoxFlat.new()
	k.bg_color = grund
	k.border_color = kante
	k.border_width_left = 4
	k.content_margin_left = 16
	k.content_margin_right = 16
	return k


func _text(text: String, groesse: int, farbe: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", groesse)
	l.add_theme_color_override("font_color", farbe)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("outline_size", maxi(4, groesse / 8))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _abstand(hoehe: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(0, hoehe)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


# --- Blockmann rechts ---------------------------------------------------------------------------

func _vorschau() -> void:
	var rahmen := SubViewportContainer.new()
	rahmen.stretch = true
	rahmen.set_anchors_preset(Control.PRESET_FULL_RECT)
	rahmen.anchor_left = 0.48
	rahmen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rahmen)
	var ansicht := SubViewport.new()
	_figur_viewport = ansicht
	ansicht.own_world_3d = true
	ansicht.transparent_bg = true
	ansicht.msaa_3d = Viewport.MSAA_4X
	rahmen.add_child(ansicht)
	var buehne := Node3D.new()
	ansicht.add_child(buehne)
	var u := Environment.new()
	u.background_mode = Environment.BG_CLEAR_COLOR
	u.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	u.ambient_light_color = Color(0.3, 0.36, 0.45)
	u.ambient_light_energy = 0.35
	u.tonemap_mode = Environment.TONE_MAPPER_AGX
	var welt := WorldEnvironment.new()
	welt.environment = u
	buehne.add_child(welt)
	var kamera := Camera3D.new()
	kamera.fov = 34.0
	kamera.position = Vector3(0.0, 1.45, 5.8)
	buehne.add_child(kamera)
	kamera.look_at(Vector3(0, 1.2, 0))
	# weicher Schatten unter den Füßen, damit er nicht in der Luft hängt
	var verlauf := Gradient.new()
	verlauf.colors = PackedColorArray([Color(0, 0, 0, 0.75), Color(0, 0, 0, 0)])
	var fleck := GradientTexture2D.new()
	fleck.gradient = verlauf
	fleck.fill = GradientTexture2D.FILL_RADIAL
	fleck.fill_from = Vector2(0.5, 0.5)
	fleck.fill_to = Vector2(1.0, 0.5)
	var schatten_stoff := StandardMaterial3D.new()
	schatten_stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	schatten_stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	schatten_stoff.albedo_texture = fleck
	var boden := MeshInstance3D.new()
	var platte := PlaneMesh.new()
	platte.size = Vector2(2.2, 1.6)
	platte.material = schatten_stoff
	boden.mesh = platte
	boden.position.y = 0.01
	boden.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	buehne.add_child(boden)
	var kegel := SpotLight3D.new()
	kegel.light_color = Color(1.0, 0.88, 0.7)
	kegel.light_energy = 9.0
	kegel.spot_range = 8.0
	kegel.spot_angle = 30.0
	kegel.position = Vector3(0.6, 4.2, 1.6)
	buehne.add_child(kegel)
	kegel.look_at(Vector3(0, 1.0, 0))
	var rot := OmniLight3D.new()
	rot.light_color = Color(1.0, 0.16, 0.06)
	rot.light_energy = 2.5
	rot.omni_range = 4.0
	rot.position = Vector3(-1.2, 1.4, -1.3)
	buehne.add_child(rot)
	var sorte := ZombieKoerper.zufall(_zufall)
	figur = ZombieKoerper.laden(buehne, sorte)
	figur.rotation.y = -0.35
	_etikett = _text("Probe %02d · %s" % [_zufall.randi_range(3, 41), sorte.capitalize()], 18, Color(KNOCHEN, 0.5))
	_etikett.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_etikett.offset_left = -420
	_etikett.offset_right = -80
	_etikett.offset_top = -100
	_etikett.offset_bottom = -70
	_etikett.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(_etikett)
	_zeige("Idle")


## Der Blockmann zeigt, was einen in der Map erwartet (laufen, hochgreifen, stillstehen).
func _zeige(animation: String) -> void:
	if figur == null or figur.anim == null or not figur.anim.has_animation(animation):
		return
	figur.anim.play(animation, 0.3)
