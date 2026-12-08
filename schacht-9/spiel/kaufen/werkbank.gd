class_name Werkbank
extends Node3D
## Werkbank mit Lochwand: Alle Aufsätze hängen nebeneinander an der Wand, darunter Name und Preis.
## Man schaut auf einen und drückt E (Aufsatzkauf), kein Menü, das Spiel läuft weiter.
## Die Bank steht mit dem Rücken an einer Wand; lokales +Z zeigt in den Raum.

const BREITE := 2.8          ## Lochwand und Bank
const TIEFE := 0.7
const HOEHE_BANK := 0.95
const HOEHE_HAKEN := 1.72    ## Mitte der Aufsätze an der Lochwand
const ABSTAND := 0.34
const GROESSE := 2.6         ## so viel größer als an der Waffe hängen die Aufsätze an der Wand

var kaeufe: Array[Aufsatzkauf] = []


## Stellt die Bank auf. wand = Punkt auf der Wandlinie in Bodenhöhe, normale zeigt in den Raum.
## ebene = Render-Ebene des Bereichs, maske = welche Ebenen die Lampe über der Bank beleuchtet.
func aufstellen(bau: Bau, wand: Vector3, normale: Vector3, konto: Konto, ebene := 1, maske := 0xFFFFF) -> void:
	var dreh := rad_to_deg(atan2(normale.x, normale.z))
	var b := Basis(Vector3.UP, deg_to_rad(dreh))
	position = wand
	rotation.y = deg_to_rad(dreh)
	var holz := Stoffe.farbe(Color(0.36, 0.25, 0.14), 0.7)
	var stahl := Stoffe.metall(Color(0.26, 0.29, 0.3), 0.5, 0.75)
	var lochblech := Stoffe.farbe(Color(0.5, 0.52, 0.47), 0.75)
	# Bank: Holzplatte auf Stahlgestell, darunter eine Ablage; fest, damit Zombies außen herum laufen
	bau.block(wand + b * Vector3(0, HOEHE_BANK - 0.03, TIEFE / 2.0), Vector3(BREITE, 0.06, TIEFE), holz, true, dreh)
	for x in [-1.0, 1.0]:
		for z in [0.08, TIEFE - 0.08]:
			bau.block(wand + b * Vector3(x * (BREITE / 2.0 - 0.08), (HOEHE_BANK - 0.06) / 2.0, z), Vector3(0.06, HOEHE_BANK - 0.06, 0.06), stahl, false, dreh)
	bau.block(wand + b * Vector3(0, 0.25, TIEFE / 2.0), Vector3(BREITE - 0.2, 0.04, TIEFE - 0.1), stahl, false, dreh)
	bau.kollision(Transform3D(b, wand + b * Vector3(0, HOEHE_BANK / 2.0, TIEFE / 2.0)), Vector3(BREITE, HOEHE_BANK, TIEFE))
	# Lochwand mit Rahmen
	var unten := HOEHE_BANK + 0.12
	var oben := 2.45
	bau.block(wand + b * Vector3(0, (unten + oben) / 2.0, 0.07), Vector3(BREITE, oben - unten, 0.03), lochblech, false, dreh, false)
	for y in [unten, oben]:
		bau.block(wand + b * Vector3(0, y, 0.09), Vector3(BREITE + 0.04, 0.04, 0.04), stahl, false, dreh, false)
	# Auf der Bank: Schraubstock und ein paar Kleinteile
	bau.block(wand + b * Vector3(-1.05, HOEHE_BANK + 0.07, 0.45), Vector3(0.18, 0.14, 0.12), stahl, false, dreh)
	bau.block(wand + b * Vector3(-1.05, HOEHE_BANK + 0.16, 0.45), Vector3(0.24, 0.04, 0.06), stahl, false, dreh)
	bau.block(wand + b * Vector3(0.95, HOEHE_BANK + 0.04, 0.35), Vector3(0.3, 0.08, 0.2), Stoffe.farbe(Color(0.6, 0.12, 0.06), 0.5), false, dreh)
	# Aufsätze, nach Platz gruppiert
	var ids := Aufsaetze.ALLE.keys()
	for i in ids.size():
		var id: String = ids[i]
		var x := (i - (ids.size() - 1) / 2.0) * ABSTAND
		var haken := Vector3(x, HOEHE_HAKEN, 0.17)
		var m := Aufsaetze.modell(id, ebene)
		m.rotation.y = PI / 2.0 + 0.35     # schräg, damit man die Form erkennt
		var box := _umriss(m)
		var g := minf(GROESSE, (ABSTAND - 0.04) / maxf(box.size.z, 0.01))   # lange Teile (Zielfernrohr) passen in ihr Feld
		m.scale = Vector3.ONE * g
		m.position = haken - Vector3(0, box.get_center().y, 0) * g
		add_child(m)
		var schrift := Label3D.new()
		schrift.text = "%s\n%s" % [Aufsaetze.name_von(id), str(Aufsaetze.preis_von(id)) if konto else "frei"]
		schrift.font_size = 48
		schrift.pixel_size = 0.0009
		schrift.modulate = Color(0.12, 0.1, 0.08, 0.95)
		schrift.outline_size = 0
		schrift.position = Vector3(x, HOEHE_HAKEN - 0.27, 0.095)
		schrift.layers = ebene
		schrift.shaded = true
		schrift.double_sided = false
		add_child(schrift)
		var k := Aufsatzkauf.new().fuer_aufsatz(id, konto)
		k.position = haken
		add_child(k)
		kaeufe.append(k)
	# Platzschilder über den Gruppen
	var gruppen := {}
	for i in ids.size():
		var platz := Aufsaetze.platz_von(ids[i])
		gruppen[platz] = gruppen.get(platz, []) + [i]
	for platz: String in gruppen:
		var liste: Array = gruppen[platz]
		var mitte: float = ((liste[0] + liste[-1]) / 2.0 - (ids.size() - 1) / 2.0) * ABSTAND
		var s := Label3D.new()
		s.text = Aufsaetze.PLATZ_NAMEN[platz]
		s.font_size = 48
		s.pixel_size = 0.0014
		s.modulate = Color(0.55, 0.3, 0.05, 0.95)
		s.outline_size = 0
		s.position = Vector3(mitte, oben - 0.12, 0.095)
		s.layers = ebene
		s.shaded = true
		s.double_sided = false
		add_child(s)
	var l := OmniLight3D.new()
	l.position = Vector3(0, oben + 0.25, 0.7)
	l.light_color = Color(1.0, 0.88, 0.66)
	l.light_energy = 2.2
	l.omni_range = 3.2
	l.light_cull_mask = maske
	l.shadow_enabled = false
	Bau.ausblenden(l, 18.0)
	add_child(l)


## Umriss eines Aufsatzes in seinen eigenen Maßen (ohne Skalierung der Wurzel).
static func _umriss(m: Node3D) -> AABB:
	var box := AABB()
	var erst := true
	for netz in m.find_children("*", "MeshInstance3D", true, false):
		var mi := netz as MeshInstance3D
		var b := mi.transform * mi.get_aabb()
		box = b if erst else box.merge(b)
		erst = false
	return box
