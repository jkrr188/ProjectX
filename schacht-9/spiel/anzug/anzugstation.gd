class_name Anzugstation
extends Node3D
## Anzugstation: In der Mitte hängt ein Schutzanzug, links und rechts stehen die sechs Module in Vitrinen.
## Man schaut auf eine Vitrine und drückt E (Modulkauf), das Modul steckt danach im Anzug des Spielers.
## Ein Lämpchen an jeder Vitrine zeigt grün, was schon eingebaut ist. Lokales +Z zeigt in den Raum.

const BREITE := 3.0
const HOEHE := 2.5
const TIEFE := 0.38
const VITRINE := Vector3(0.62, 0.38, 0.26)
const SPALTE := 1.0                        ## Abstand der Vitrinen-Spalten zur Mitte
const REIHEN := [2.0, 1.45, 0.9]           ## Höhe der Vitrinen-Mitten
const ANZUG_FARBE := Color(0.78, 0.42, 0.1)

var kaeufe: Array[Modulkauf] = []
var _ebene := 1
var _lampen := {}                          ## Modul → Material des Lämpchens
var _anzug: Anzug


## Stellt die Station auf. wand = Punkt auf der Wandlinie in Bodenhöhe, normale zeigt in den Raum.
## ebene = Render-Ebene des Bereichs, maske = welche Ebenen die Lampe über der Station beleuchtet.
func aufstellen(bau: Bau, wand: Vector3, normale: Vector3, konto: Konto, ebene := 1, maske := 0xFFFFF) -> void:
	_ebene = ebene
	var dreh := rad_to_deg(atan2(normale.x, normale.z))
	var b := Basis(Vector3.UP, deg_to_rad(dreh))
	position = wand
	rotation.y = deg_to_rad(dreh)
	var stahl := Stoffe.metall(Color(0.2, 0.24, 0.27), 0.5, 0.7)
	var rahmen := Stoffe.metall(Color(0.12, 0.13, 0.14), 0.45, 0.8)
	# Rückwand, Sockel mit Warnstreifen, Dach mit Schild; ein Block für Kollision und Navigation
	bau.block(wand + b * Vector3(0, HOEHE / 2.0, 0.03), Vector3(BREITE, HOEHE, 0.06), stahl, false, dreh)
	bau.block(wand + b * Vector3(0, 0.08, TIEFE / 2.0), Vector3(BREITE, 0.16, TIEFE), Stoffe.warnstreifen(), false, dreh)
	bau.block(wand + b * Vector3(0, HOEHE + 0.06, TIEFE / 2.0), Vector3(BREITE + 0.1, 0.12, TIEFE + 0.04), rahmen, false, dreh)
	for x in [-1.0, 1.0]:
		bau.block(wand + b * Vector3(x * (BREITE / 2.0 - 0.03), HOEHE / 2.0, TIEFE / 2.0), Vector3(0.06, HOEHE, TIEFE), rahmen, false, dreh)
	bau.kollision(Transform3D(b, wand + b * Vector3(0, HOEHE / 2.0, TIEFE / 2.0)), Vector3(BREITE, HOEHE, TIEFE))
	_schrift("ANZUGSTATION", Vector3(0, HOEHE + 0.06, TIEFE + 0.025), 64, 0.0016, Color(0.95, 0.75, 0.3))
	_puppe()
	var ids := Anzug.MODULE.keys()
	for i in ids.size():
		var id: String = ids[i]
		var ort := Vector3((-SPALTE if i < 3 else SPALTE), REIHEN[i % 3], 0.0)
		_vitrine(id, ort, rahmen)
		_schrift("%s\n%s" % [Anzug.name_von(id), str(Anzug.preis_von(id)) if konto else "frei"],
			ort + Vector3(0, -VITRINE.y / 2.0 - 0.07, VITRINE.z + 0.07), 40, 0.0009, Color(0.9, 0.88, 0.8, 0.95))
		var k := Modulkauf.new().fuer_modul(id, konto, self)
		k.position = ort + Vector3(0, 0, VITRINE.z)
		add_child(k)
		kaeufe.append(k)
	_ebene_setzen(self)
	var l := OmniLight3D.new()
	l.position = Vector3(0, HOEHE - 0.1, 0.9)
	l.light_color = Color(0.85, 0.92, 1.0)
	l.light_energy = 1.6
	l.omni_range = 3.4
	l.light_cull_mask = maske
	l.shadow_enabled = false
	Bau.ausblenden(l, 18.0)
	add_child(l)


## Lämpchen an den Vitrinen folgen dem Anzug des Spielers (auch wenn der Injektor sich verbraucht).
func verbinden(anzug: Anzug) -> void:
	if _anzug != anzug:
		if _anzug and _anzug.geaendert.is_connected(anzeigen):
			_anzug.geaendert.disconnect(anzeigen)
		_anzug = anzug
		_anzug.geaendert.connect(anzeigen)
	anzeigen()


func anzeigen() -> void:
	for id: String in _lampen:
		var m: StandardMaterial3D = _lampen[id]
		var an := _anzug != null and _anzug.hat(id)
		var f := Color(0.3, 1.0, 0.4) if an else Color(1.0, 0.55, 0.15)
		m.albedo_color = f
		m.emission = f
		m.emission_energy_multiplier = 3.0 if an else 1.2


func _vitrine(id: String, ort: Vector3, rahmen: Material) -> void:
	var v := VITRINE
	var innen := Stoffe.leucht(Color(0.16, 0.22, 0.26), 0.35)
	_teil(self, Vector3(v.x, v.y, 0.02), ort + Vector3(0, 0, 0.07), innen)
	for y in [-1.0, 1.0]:
		_teil(self, Vector3(v.x + 0.04, 0.03, v.z), ort + Vector3(0, y * v.y / 2.0, v.z / 2.0 + 0.06), rahmen)
	for x in [-1.0, 1.0]:
		_teil(self, Vector3(0.03, v.y, v.z), ort + Vector3(x * v.x / 2.0, 0, v.z / 2.0 + 0.06), rahmen)
	_teil(self, Vector3(v.x, v.y, 0.01), ort + Vector3(0, 0, v.z + 0.05), Stoffe.glas())
	var lampe := Stoffe.leucht(Color(1.0, 0.55, 0.15), 1.2)
	_teil(self, Vector3(0.05, 0.05, 0.03), ort + Vector3(v.x / 2.0 - 0.06, v.y / 2.0 - 0.05, 0.1), lampe)
	_lampen[id] = lampe
	var m := modell(id)
	m.position = ort + Vector3(0, 0, 0.18)
	m.rotation.y = 0.35
	add_child(m)


## Der Schutzanzug in der Mitte, aus Kästen gebaut.
func _puppe() -> void:
	var p := Node3D.new()
	p.position = Vector3(0, 0, 0.2)
	add_child(p)
	var anzug := Stoffe.farbe(ANZUG_FARBE, 0.8)
	var gummi := Stoffe.farbe(Color(0.1, 0.1, 0.1), 0.9)
	var stahl := Stoffe.metall(Color(0.5, 0.52, 0.5), 0.4, 0.8)
	_teil(p, Vector3(0.5, 0.04, 0.04), Vector3(0, 2.36, -0.1), stahl)
	_teil(p, Vector3(0.04, 0.12, 0.04), Vector3(0, 2.28, -0.06), stahl)
	_teil(p, Vector3(0.28, 0.3, 0.28), Vector3(0, 2.06, 0), anzug)
	_teil(p, Vector3(0.22, 0.13, 0.02), Vector3(0, 2.08, 0.145), Stoffe.leucht(Color(0.3, 0.75, 0.7), 0.7))
	_teil(p, Vector3(0.32, 0.06, 0.28), Vector3(0, 1.88, 0), gummi)
	_teil(p, Vector3(0.46, 0.58, 0.26), Vector3(0, 1.56, 0), anzug)
	_teil(p, Vector3(0.28, 0.2, 0.03), Vector3(0, 1.64, 0.14), stahl)
	_teil(p, Vector3(0.48, 0.07, 0.28), Vector3(0, 1.26, 0), gummi)
	for s in [-1.0, 1.0]:
		_teil(p, Vector3(0.13, 0.56, 0.15), Vector3(s * 0.31, 1.54, 0), anzug, Vector3(0, 0, s * 0.08))
		_teil(p, Vector3(0.12, 0.13, 0.13), Vector3(s * 0.34, 1.2, 0), gummi)
		_teil(p, Vector3(0.17, 0.72, 0.2), Vector3(s * 0.11, 0.86, 0), anzug)
		_teil(p, Vector3(0.18, 0.14, 0.28), Vector3(s * 0.11, 0.44, 0.03), gummi)


## Kleines Modell eines Moduls (etwa 0,3 m), aus Kästen und Zylindern.
static func modell(id: String) -> Node3D:
	var m := Node3D.new()
	var stahl := Stoffe.metall(Color(0.35, 0.37, 0.38), 0.4, 0.85)
	var dunkel := Stoffe.farbe(Color(0.1, 0.1, 0.1), 0.85)
	match id:
		"panzerplatte":
			_teil(m, Vector3(0.24, 0.28, 0.03), Vector3.ZERO, stahl)
			_teil(m, Vector3(0.2, 0.06, 0.035), Vector3(0, 0.07, 0.002), Stoffe.metall(Color(0.22, 0.23, 0.24), 0.5, 0.8))
			for x in [-0.14, 0.14]:
				_teil(m, Vector3(0.03, 0.3, 0.02), Vector3(x, 0, -0.01), dunkel)
		"handschuh":
			var leder := Stoffe.farbe(Color(0.2, 0.2, 0.19), 0.8)
			_teil(m, Vector3(0.11, 0.12, 0.05), Vector3(0, 0, 0), leder)
			for i in 4:
				_teil(m, Vector3(0.022, 0.08, 0.03), Vector3(-0.04 + i * 0.027, 0.1, 0), leder)
			_teil(m, Vector3(0.025, 0.06, 0.03), Vector3(0.07, 0.02, 0.0), leder, Vector3(0, 0, -0.6))
			_teil(m, Vector3(0.12, 0.05, 0.06), Vector3(0, -0.08, 0), Stoffe.farbe(ANZUG_FARBE, 0.8))
			_teil(m, Vector3(0.09, 0.015, 0.01), Vector3(0, 0.0, 0.03), Stoffe.leucht(Color(0.3, 0.7, 1.0), 2.0))
		"leisesohlen":
			var sohle := Stoffe.farbe(Color(0.14, 0.15, 0.17), 0.95)
			for x in [-0.055, 0.055]:
				_teil(m, Vector3(0.085, 0.26, 0.03), Vector3(x, 0, 0), sohle)
				for y in [-0.08, 0.0, 0.08]:
					_teil(m, Vector3(0.07, 0.02, 0.01), Vector3(x, y, 0.017), Stoffe.farbe(Color(0.35, 0.36, 0.38), 0.9))
		"restlichtlinse":
			_teil(m, Vector3(0.26, 0.04, 0.02), Vector3(0, 0, -0.03), dunkel)
			_teil(m, Vector3(0.18, 0.08, 0.05), Vector3(0, 0, 0), stahl)
			for x in [-0.045, 0.045]:
				var linse := _rohr(0.03, 0.05, Stoffe.leucht(Color(0.35, 1.0, 0.45), 2.5))
				linse.position = Vector3(x, 0, 0.04)
				linse.rotation.x = PI / 2.0
				m.add_child(linse)
		"injektor":
			var koerper := _rohr(0.025, 0.18, Stoffe.fluessigkeit(Color(1.0, 0.15, 0.1), 2.0))
			koerper.rotation.z = PI / 2.0
			m.add_child(koerper)
			var nadel := _rohr(0.004, 0.08, stahl)
			nadel.rotation.z = PI / 2.0
			nadel.position = Vector3(0.13, 0, 0)
			m.add_child(nadel)
			_teil(m, Vector3(0.03, 0.07, 0.07), Vector3(-0.1, 0, 0), dunkel)
			_teil(m, Vector3(0.02, 0.05, 0.05), Vector3(0.095, 0, 0), stahl)
		"halfter":
			var leder := Stoffe.farbe(Color(0.36, 0.2, 0.09), 0.75)
			_teil(m, Vector3(0.05, 0.3, 0.015), Vector3.ZERO, leder, Vector3(0, 0, 0.6))
			_teil(m, Vector3(0.05, 0.3, 0.015), Vector3(0, 0, 0.002), leder, Vector3(0, 0, -0.6))
			_teil(m, Vector3(0.06, 0.06, 0.02), Vector3(0, 0, 0.01), Stoffe.metall(Color(0.75, 0.6, 0.3), 0.35, 0.9))
			_teil(m, Vector3(0.09, 0.14, 0.04), Vector3(0.07, -0.08, 0.02), leder)
	return m


static func _teil(eltern: Node3D, groesse: Vector3, ort: Vector3, stoff: Material, drehung := Vector3.ZERO) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	netz.mesh = box
	netz.material_override = stoff
	netz.position = ort
	netz.rotation = drehung
	eltern.add_child(netz)
	return netz


static func _rohr(r: float, laenge: float, stoff: Material) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	var z := CylinderMesh.new()
	z.top_radius = r
	z.bottom_radius = r
	z.height = laenge
	z.radial_segments = 12
	z.rings = 1
	netz.mesh = z
	netz.material_override = stoff
	return netz


func _ebene_setzen(wurzel: Node) -> void:
	for n in wurzel.find_children("*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).layers = _ebene


func _schrift(text: String, ort: Vector3, groesse: int, pixel: float, farbe: Color) -> void:
	var s := Label3D.new()
	s.text = text
	s.font_size = groesse
	s.pixel_size = pixel
	s.modulate = farbe
	s.outline_size = 0
	s.position = ort
	s.layers = _ebene
	s.shaded = true
	s.double_sided = false
	add_child(s)
