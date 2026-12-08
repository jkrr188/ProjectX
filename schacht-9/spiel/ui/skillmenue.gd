class_name Skillmenue
extends PanelContainer

var menue: Hauptmenue
var _punkte: Label
var _knoepfe: Dictionary = {}


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	offset_left = -310
	offset_right = 310
	offset_top = -230
	offset_bottom = 230
	add_theme_stylebox_override("panel", menue._kasten(Color(0.055, 0.06, 0.07), Hauptmenue.AKZENT))
	var rand := MarginContainer.new()
	for seite in ["left", "right", "top", "bottom"]:
		rand.add_theme_constant_override("margin_" + seite, 24)
	add_child(rand)
	var spalte := VBoxContainer.new()
	spalte.add_theme_constant_override("separation", 10)
	rand.add_child(spalte)
	spalte.add_child(menue._text("Skilltree", 40, Hauptmenue.KNOCHEN))
	_punkte = menue._text("", 20, Hauptmenue.KNOCHEN)
	spalte.add_child(_punkte)
	for id: String in Skilltree.KNOTEN:
		var b := menue._knopf("", 18, Vector2(510, 54))
		b.pressed.connect(_lernen.bind(id))
		spalte.add_child(b)
		_knoepfe[id] = b
	var fertig := menue._knopf("Zurück", 20, Vector2(150, 44))
	fertig.pressed.connect(queue_free)
	spalte.add_child(fertig)
	fertig.grab_focus.call_deferred()
	_aktualisieren()


func _lernen(id: String) -> void:
	if Steuerung.skilltree.lernen(id):
		Steuerung._speichern()
	_aktualisieren()


func _aktualisieren() -> void:
	var baum := Steuerung.skilltree
	_punkte.text = "%d Punkte · je 1 pro erstmals überstandener Welle" % baum.punkte
	for id: String in _knoepfe:
		var k: Dictionary = Skilltree.KNOTEN[id]
		var grund := baum.hindernis(id)
		var b: Button = _knoepfe[id]
		b.text = "%s · %s\n%s" % [k.name, k.text, grund if grund != "" else "%d Punkt(e)" % k.kosten]
		b.disabled = grund != ""
