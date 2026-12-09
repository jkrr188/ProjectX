class_name Steuerung
extends Node
## Autoload „Eingabe“: Tastenbelegung, Mausfang, Pause, Vollbild, Mausempfindlichkeit, Grafikstufe, Schwierigkeit und Startwaffe.
## Im Hauptmenü (Gruppe „menue“) bleibt die Maus frei und es gibt keine Pause; F3 führt aus jeder Map dorthin zurück.
## Einstellungen werden in user://einstellungen.cfg gespeichert (~/.local/share/schacht-9/).

const BELEGUNG := {
	"vor": [KEY_W], "zurueck": [KEY_S], "links": [KEY_A], "rechts": [KEY_D],
	"springen": [KEY_SPACE], "sprinten": [KEY_SHIFT], "ducken": [KEY_CTRL, KEY_C],
	"nachladen": [KEY_R], "benutzen": [KEY_E], "vollbild": [KEY_F11], "pause": [KEY_ESCAPE], "grafik": [KEY_F2],
	"szene": [KEY_F3], "waffe_1": [KEY_1], "waffe_2": [KEY_2], "waffe_3": [KEY_3],
}
## Diese Tasten zählen nach dem aufgedruckten Zeichen (deutsches Layout: + neben Ü, - neben .)
const ZEICHEN := {"maus_schneller": [KEY_PLUS, KEY_KP_ADD], "maus_langsamer": [KEY_MINUS, KEY_KP_SUBTRACT]}
const MAUS := {"schiessen": MOUSE_BUTTON_LEFT, "zielen": MOUSE_BUTTON_RIGHT,
	"waffe_weiter": MOUSE_BUTTON_WHEEL_DOWN, "waffe_zurueck": MOUSE_BUTTON_WHEEL_UP}
const DATEI := "user://einstellungen.cfg"
const MENUE := "res://ui/menue.tscn"
const GRUPPE_MENUE := &"menue"
const BUNKER := "res://maps/bunker/bunker.tscn"
const GRUBE := "res://maps/grube/grube.tscn"
const SCHIESSSTAND := "res://maps/schiessstand/schiessstand.tscn"
const WELLEN := "wellen"                ## Modi im Bunker: Wellen (modi/wellen/) oder Run (modi/runs/)
const RUN := "run"
const GRUND_EMPFINDLICHKEIT := 0.0012   ## Bogenmaß pro Mauspunkt bei Stufe 1.0
const SPERRE_NACH_FANG_MS := 200        ## so lange zählt ein Klick nach dem Zurückholen nicht als Schuss

static var maus_stufe := 1.0
static var empfindlichkeit := GRUND_EMPFINDLICHKEIT
static var empfindlichkeit_visier := GRUND_EMPFINDLICHKEIT * 0.7
static var grafik_stufe := Grafik.HOCH
static var schwierigkeit := Wellen.Stufe.NORMAL   ## gilt ab der nächsten Partie bzw. Welle
static var modus := WELLEN                        ## Modus im Bunker, wählt das Hauptmenü (nicht gespeichert)
static var startwaffe := Arsenal.START            ## Kennung der Waffe, mit der man in jede Map startet
static var frei := true                           ## freier Modus: Startwaffe mit Aufsätzen und Resonanz aus dem Editor
static var skilltree := Skilltree.new()
static var ausruestung := {}                      ## Kennung → Eintrag aus dem Waffeneditor (siehe Ausruestung)
static var meldung := ""
static var meldung_bis := 0
static var _gefangen_seit := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for aktion in BELEGUNG:
		_aktion(aktion)
		for taste in BELEGUNG[aktion]:
			var e := InputEventKey.new()
			e.physical_keycode = taste
			InputMap.action_add_event(aktion, e)
	for aktion in ZEICHEN:
		_aktion(aktion)
		for taste in ZEICHEN[aktion]:
			var e := InputEventKey.new()
			e.keycode = taste
			InputMap.action_add_event(aktion, e)
	for aktion in MAUS:
		_aktion(aktion)
		var m := InputEventMouseButton.new()
		m.button_index = MAUS[aktion]
		InputMap.action_add_event(aktion, m)
	_laden()


func _aktion(name: String) -> void:
	if not InputMap.has_action(name):
		InputMap.add_action(name)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("vollbild"):
		var w := get_window()
		w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
	elif event.is_action_pressed("grafik"):
		grafik_stufe = (grafik_stufe + 1) % Grafik.NAMEN.size()
		Grafik.anwenden(get_tree(), grafik_stufe)
		melden("Grafik: %s" % Grafik.NAMEN[grafik_stufe])
		_speichern()
	elif im_menue():
		return
	elif event.is_action_pressed("pause"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().paused = true
	elif event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		fangen()
		get_tree().paused = false
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("szene"):
		zum_menue()
	elif event.is_action_pressed("maus_schneller", true) or event.is_action_pressed("maus_langsamer", true):
		var faktor := 1.1 if event.is_action("maus_schneller") else 1.0 / 1.1
		setze_maus_stufe(maus_stufe * faktor)
		melden("Mausempfindlichkeit: %.2f" % maus_stufe)
		_speichern()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_inside_tree() and not im_menue():
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().paused = true


## Maus fangen (beim Start einer Map und nach einem Klick ins Fenster). Ohne Bildschirm nichts tun.
static func fangen() -> void:
	if DisplayServer.get_name() == "headless":
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_gefangen_seit = Time.get_ticks_msec()


## Läuft gerade das Hauptmenü?
static func im_menue() -> bool:
	var baum := Engine.get_main_loop() as SceneTree
	return baum != null and baum.current_scene != null and baum.current_scene.is_in_group(GRUPPE_MENUE)


## Map starten (aus dem Menü) bzw. zurück ins Hauptmenü (F3).
static func wechseln(pfad: String) -> void:
	var baum := Engine.get_main_loop() as SceneTree
	baum.paused = false
	baum.change_scene_to_file(pfad)


static func zum_menue() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	wechseln(MENUE)


static func setze_maus_stufe(wert: float) -> void:
	maus_stufe = clampf(wert, 0.2, 5.0)
	empfindlichkeit = GRUND_EMPFINDLICHKEIT * maus_stufe
	empfindlichkeit_visier = empfindlichkeit * 0.7


static func ist_gefangen() -> bool:
	return Input.mouse_mode == Input.MOUSE_MODE_CAPTURED


## Steuerung aktiv und nicht gerade erst per Klick zurückgeholt (der Klick soll keinen Schuss auslösen).
static func darf_schiessen() -> bool:
	return ist_gefangen() and Time.get_ticks_msec() - _gefangen_seit > SPERRE_NACH_FANG_MS


static func setze_schwierigkeit(stufe: int) -> void:
	schwierigkeit = clampi(stufe, 0, Wellen.STUFEN_NAMEN.size() - 1)
	_speichern()


static func setze_startwaffe(name: String) -> void:
	startwaffe = name if name in Arsenal.startwahl(frei) else Arsenal.START
	_speichern()


static func setze_frei(an: bool) -> void:
	frei = an
	if startwaffe not in Arsenal.startwahl(frei):
		startwaffe = Arsenal.START
	_speichern()


## Ausrüstung einer Waffe aus dem Editor (bereinigt; leer, wenn nichts gewählt).
static func ausruestung_von(kennung: String) -> Dictionary:
	return Ausruestung.bereinigen(kennung, ausruestung.get(kennung, {}))


static func setze_ausruestung(kennung: String, eintrag: Dictionary) -> void:
	var e := Ausruestung.bereinigen(kennung, eintrag)
	if e.aufsaetze.is_empty() and e.resonanz == "":
		ausruestung.erase(kennung)
	else:
		ausruestung[kennung] = e
	_speichern()


## Beim Spawn: im freien Modus bekommt die Startwaffe ihre Ausrüstung aus dem Editor, im normalen bleibt sie nackt.
static func ausruesten(w: Waffe) -> void:
	if w and frei:
		Ausruestung.anwenden(w, ausruestung_von(Arsenal.kennung(w.daten)))


## Daten der gewählten Startwaffe (für Bunker, Grube und Schießstand).
static func startwaffe_daten() -> WaffenDaten:
	return Arsenal.daten(startwaffe if startwaffe in Arsenal.startwahl(frei) else Arsenal.START)


static func melden(text: String) -> void:
	meldung = text
	meldung_bis = Time.get_ticks_msec() + 1800


func _laden() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(DATEI) != OK:
		return
	skilltree.laden(cfg)
	setze_maus_stufe(float(cfg.get_value("maus", "stufe", 1.0)))
	grafik_stufe = clampi(int(cfg.get_value("grafik", "stufe", Grafik.HOCH)), 0, Grafik.NAMEN.size() - 1)
	schwierigkeit = clampi(int(cfg.get_value("partie", "schwierigkeit", Wellen.Stufe.NORMAL)), 0, Wellen.STUFEN_NAMEN.size() - 1)
	var waffe := str(cfg.get_value("partie", "startwaffe", Arsenal.START))
	frei = bool(cfg.get_value("editor", "frei", true))
	startwaffe = waffe if waffe in Arsenal.startwahl(frei) else Arsenal.START
	var gespeichert: Variant = cfg.get_value("editor", "ausruestung", {})
	ausruestung = {}
	if gespeichert is Dictionary:
		for kennung: Variant in gespeichert:
			if kennung is String and kennung in Arsenal.startwahl(true):
				ausruestung[kennung] = Ausruestung.bereinigen(kennung, gespeichert[kennung])


static func _speichern() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("maus", "stufe", maus_stufe)
	cfg.set_value("grafik", "stufe", grafik_stufe)
	cfg.set_value("partie", "schwierigkeit", schwierigkeit)
	cfg.set_value("partie", "startwaffe", startwaffe)
	cfg.set_value("editor", "frei", frei)
	cfg.set_value("editor", "ausruestung", ausruestung)
	skilltree.speichern(cfg)
	cfg.save(DATEI)
