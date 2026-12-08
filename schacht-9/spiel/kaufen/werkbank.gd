class_name Werkbank
extends Node3D
## Werkbank mit Lochwand: Alle Aufsätze hängen nebeneinander an der Wand, darunter Name und Preis.
## Man schaut auf einen und drückt E (Aufsatzkauf), kein Menü, das Spiel läuft weiter.
## Die Bank steht mit dem Rücken an einer Wand; lokales +Z zeigt in den Raum.

const BREITE := 3.3          ## Lochwand und Bank
const TIEFE := 0.7
const HOEHE_BANK := 0.95
const REIHEN := [2.2, 1.55]   ## Höhe der beiden Reihen an der Lochwand
const ABSTAND := 0.31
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
	var oben := 2.55
	bau.block(wand + b * Vector3(0, (unten + oben) / 2.0, 0.07), Vector3(BREITE, oben - unten, 0.03), lochblech, false, dreh, false)
	for y in [unten, oben]:
		bau.block(wand + b * Vector3(0, y, 0.09), Vector3(BREITE + 0.04, 0.04, 0.04), stahl, false, dreh, false)
	# Auf der Bank: Schraubstock und ein paar Kleinteile
	bau.block(wand + b * Vector3(-1.05, HOEHE_BANK + 0.07, 0.45), Vector3(0.18, 0.14, 0.12), stahl, false, dreh)
	bau.block(wand + b * Vector3(-1.05, HOEHE_BANK + 0.16, 0.45), Vector3(0.24, 0.04, 0.06), stahl, false, dreh)
	bau.block(wand + b * Vector3(0.95, HOEHE_BANK + 0.04, 0.35), Vector3(0.3, 0.08, 0.2), Stoffe.farbe(Color(0.6, 0.12, 0.06), 0.5), false, dreh)
	# Aufsätze in zwei Reihen, nach Platz gruppiert; über jeder Gruppe ihr Platzname
	var ids := Aufsaetze.ALLE.keys()
	var reihen := verteilen(ids)
	for r in reihen.size():
		var reihe: Array = reihen[r]
		var hoehe: float = REIHEN[r]
		var gruppe_start := 0
		for i in reihe.size():
			var id: String = reihe[i]
			var x := (i - (reihe.size() - 1) / 2.0) * ABSTAND
			var haken := Vector3(x, hoehe, 0.17)
			var m := Aufsaetze.modell(id, ebene)
			m.rotation.y = PI / 2.0 + 0.35     # schräg, damit man die Form erkennt
			var box := _umriss(m)
			var g := minf(GROESSE, (ABSTAND - 0.04) / maxf(maxf(box.size.z, box.size.x), 0.01))   # lange Teile passen in ihr Feld
			m.scale = Vector3.ONE * g
			m.position = haken - Vector3(0, box.get_center().y, 0) * g
			add_child(m)
			_schrift("%s\n%s" % [Aufsaetze.name_von(id), str(Aufsaetze.preis_von(id)) if konto else "frei"],
				Vector3(x, hoehe - 0.2, 0.095), 0.0008, Color(0.12, 0.1, 0.08, 0.95), ebene)
			var k := Aufsatzkauf.new().fuer_aufsatz(id, konto)
			k.position = haken
			add_child(k)
			kaeufe.append(k)
			var letzte := i == reihe.size() - 1 or Aufsaetze.platz_von(reihe[i + 1]) != Aufsaetze.platz_von(id)
			if letzte:
				var mitte := ((gruppe_start + i) / 2.0 - (reihe.size() - 1) / 2.0) * ABSTAND
				_schrift(Aufsaetze.PLATZ_NAMEN[Aufsaetze.platz_von(id)], Vector3(mitte, hoehe + 0.17, 0.095), 0.0011,
					Color(0.55, 0.3, 0.05, 0.95), ebene)
				gruppe_start = i + 1
	var l := OmniLight3D.new()
	l.position = Vector3(0, oben + 0.25, 0.7)
	l.light_color = Color(1.0, 0.88, 0.66)
	l.light_energy = 2.2
	l.omni_range = 3.2
	l.light_cull_mask = maske
	l.shadow_enabled = false
	Bau.ausblenden(l, 18.0)
	add_child(l)


## Teilt die Aufsätze auf zwei Reihen, ohne einen Platz zu zerreißen: die ersten Plätze oben, bis etwa die Hälfte voll ist.
static func verteilen(ids: Array) -> Array:
	var oben: Array = []
	var unten: Array = []
	for id: String in ids:
		var platz := Aufsaetze.platz_von(id)
		var gleich_oben := not oben.is_empty() and Aufsaetze.platz_von(oben[-1]) == platz
		if unten.is_empty() and (oben.size() < ids.size() / 2.0 - 1 or gleich_oben):
			oben.append(id)
		else:
			unten.append(id)
	return [oben, unten]


func _schrift(text: String, ort: Vector3, groesse: float, farbe: Color, ebene: int) -> void:
	var s := Label3D.new()
	s.text = text
	s.font_size = 48
	s.pixel_size = groesse
	s.modulate = farbe
	s.outline_size = 0
	s.position = ort
	s.layers = ebene
	s.shaded = true
	s.double_sided = false
	add_child(s)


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
