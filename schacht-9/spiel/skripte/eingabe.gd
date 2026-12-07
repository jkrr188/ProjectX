class_name Steuerung
extends Node
## Autoload „Eingabe“. Legt die Tastenbelegung an und kümmert sich um Mausfang, Pause und Vollbild.

const BELEGUNG := {
	"vor": [KEY_W], "zurueck": [KEY_S], "links": [KEY_A], "rechts": [KEY_D],
	"springen": [KEY_SPACE], "sprinten": [KEY_SHIFT], "ducken": [KEY_CTRL, KEY_C],
	"nachladen": [KEY_R], "vollbild": [KEY_F11], "pause": [KEY_ESCAPE],
}
const MAUS := {"schiessen": MOUSE_BUTTON_LEFT, "zielen": MOUSE_BUTTON_RIGHT}

static var empfindlichkeit := 0.0022
static var empfindlichkeit_visier := 0.0015


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for aktion in BELEGUNG:
		_aktion(aktion)
		for taste in BELEGUNG[aktion]:
			var e := InputEventKey.new()
			e.physical_keycode = taste
			InputMap.action_add_event(aktion, e)
	for aktion in MAUS:
		_aktion(aktion)
		var m := InputEventMouseButton.new()
		m.button_index = MAUS[aktion]
		InputMap.action_add_event(aktion, m)
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _aktion(name: String) -> void:
	if not InputMap.has_action(name):
		InputMap.add_action(name)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().paused = true
	elif event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_tree().paused = false
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("vollbild"):
		var w := get_window()
		w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and get_tree():
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		get_tree().paused = true


static func ist_gefangen() -> bool:
	return Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
