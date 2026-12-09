class_name Schott
extends Node3D
## Panzerschott zwischen zwei Bereichen. Kostet Punkte, fährt beim Kauf rumpelnd nach oben
## und gibt den Weg für Spieler und Zombies frei.

signal geoeffnet(schott: Schott)

const DICKE := 0.3
const DAUER := 2.4

var von := 0
var nach := 0
var kosten := 0
var offen := false
var kaufpunkt: Kaufpunkt
var breite := 3.0
var hoehe := 3.2

var _platte: Node3D
var _koerper: StaticBody3D
var _lampe: StandardMaterial3D
var _schilder: Array[Label3D] = []
var _klang: AudioStreamPlayer3D


func bauen(lage: Dictionary, daten: Dictionary, konto: Konto, ebenen: int) -> void:
	von = daten.von
	nach = daten.nach
	kosten = daten.kosten
	breite = lage.breite
	hoehe = lage.hoehe
	position = lage.mitte
	var n: Vector3 = lage.normale
	rotation.y = atan2(n.x, n.z)   # lokale z-Achse zeigt aus dem Raum, x läuft entlang der Wand
	_platte = Node3D.new()
	add_child(_platte)
	var stahl := Stoffe.metall(Color(0.33, 0.34, 0.33), 0.5, 0.85)
	var dunkel := Stoffe.metall(Color(0.16, 0.16, 0.16), 0.6, 0.8)
	_teil(_platte, Vector3(0, hoehe / 2.0, 0), Vector3(breite, hoehe, DICKE), stahl, ebenen)
	# Verstärkungen, Warnstreifen unten, senkrechte Naht
	for y in [0.9, 2.2]:
		_teil(_platte, Vector3(0, y, 0), Vector3(breite - 0.1, 0.16, DICKE + 0.06), dunkel, ebenen)
	_teil(_platte, Vector3(0, 0.25, 0), Vector3(breite, 0.5, DICKE + 0.03), Stoffe.warnstreifen(), ebenen)
	_teil(_platte, Vector3(0, hoehe / 2.0, 0), Vector3(0.05, hoehe - 0.2, DICKE + 0.02), dunkel, ebenen)
	# Rahmen auf beiden Seiten der Öffnung
	for seite in [-1.0, 1.0]:
		var rahmen_z: float = seite * (DICKE / 2.0 + 0.09)
		for x in [-1.0, 1.0]:
			_teil(self, Vector3(x * (breite / 2.0 + 0.12), hoehe / 2.0, rahmen_z), Vector3(0.24, hoehe, 0.14), dunkel, ebenen)
		_teil(self, Vector3(0, hoehe + 0.12, rahmen_z), Vector3(breite + 0.48, 0.24, 0.14), dunkel, ebenen)
	# Lampe über dem Schott: rot = zu, grün = offen. Das Schild nennt den Bereich hinter dem Schott.
	var vorne := BunkerPlan.bereich_von(lage.mitte + n * 1.5)
	var hinten := BunkerPlan.bereich_von(lage.mitte - n * 1.5)
	_lampe = Stoffe.leucht(Color(1.0, 0.12, 0.05), 4.0)
	for seite in [-1.0, 1.0]:
		_teil(self, Vector3(0, hoehe + 0.42, seite * 0.25), Vector3(0.36, 0.14, 0.1), _lampe, ebenen)
		var schild := Label3D.new()
		schild.text = "%s\n%d Punkte" % [BunkerPlan.NAMEN[hinten if seite > 0 else vorne].to_upper(), kosten]
		schild.font_size = 64
		schild.pixel_size = 0.0045
		schild.outline_size = 10
		schild.modulate = Color(0.95, 0.88, 0.62)
		schild.position = Vector3(0, 1.75, seite * (DICKE / 2.0 + 0.02))
		schild.rotation.y = 0.0 if seite > 0 else PI
		schild.layers = ebenen
		_platte.add_child(schild)
		_schilder.append(schild)
	_koerper = StaticBody3D.new()
	_koerper.collision_layer = 1
	var form := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(breite, hoehe, DICKE + 0.1)
	form.shape = box
	form.position.y = hoehe / 2.0
	_koerper.add_child(form)
	add_child(_koerper)
	kaufpunkt = Kaufpunkt.new()
	kaufpunkt.einrichten("Schott öffnen", kosten, konto, 2.6)
	kaufpunkt.position = Vector3(0, 1.4, 0)
	add_child(kaufpunkt)
	kaufpunkt.benutzt.connect(func(_s): oeffnen())
	_klang = AudioStreamPlayer3D.new()
	_klang.position.y = 2.0
	_klang.unit_size = 6.0
	_klang.bus = &"Raum"
	add_child(_klang)


## Run-Modus: Das Schott lässt sich nicht kaufen, es öffnet sich erst, wenn der Run es sagt (oeffnen()).
## grund steht im Kaufhinweis, auf den Schildern steht „gesperrt“.
func sperren(grund: String) -> void:
	kaufpunkt.text = "Schott"
	kaufpunkt.kosten = 0
	kaufpunkt.pruefung = func(_sp: Spieler) -> String: return grund
	for s in _schilder:
		s.text = "%s\nGESPERRT" % s.text.get_slice("\n", 0)


func oeffnen() -> void:
	if offen:
		return
	offen = true
	kaufpunkt.aktiv = false
	_lampe.emission = Color(0.2, 1.0, 0.3)
	_lampe.albedo_color = Color(0.2, 1.0, 0.3)
	for s in _schilder:
		s.visible = false
	_klang.stream = Klang.schott()
	_klang.play()
	var t := create_tween()
	t.tween_property(_platte, "position:y", hoehe + 0.3, DAUER).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	t.tween_callback(func(): Effekte.klang_bei(self, Klang.schott_ende(), global_position + Vector3(0, hoehe, 0), -3.0, 0.8))
	get_tree().create_timer(DAUER * 0.45).timeout.connect(func():
		_koerper.collision_layer = 0
		geoeffnet.emit(self))


static func _teil(eltern: Node3D, ort: Vector3, groesse: Vector3, stoff: Material, ebenen: int) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	box.material = stoff
	netz.mesh = box
	netz.position = ort
	netz.layers = ebenen
	eltern.add_child(netz)
	return netz
