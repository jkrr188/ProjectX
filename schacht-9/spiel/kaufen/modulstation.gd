class_name Modulstation
extends Kaufpunkt

var modul: String


func aufstellen(id: String, ort: Vector3, normale: Vector3, punkte: Konto) -> void:
	modul = id
	var daten: Array = Anzug.MODULE[id]
	position = ort
	rotation.y = atan2(normale.x, normale.z)
	einrichten(daten[0], daten[1], punkte)
	pruefung = func(sp: Spieler): return sp.anzug.hindernis(modul)
	benutzt.connect(func(sp: Spieler): sp.modul_einsetzen(modul))
	var tafel := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.93, 0.56, 0.14)
	box.material = Stoffe.metall(Color(0.19, 0.25, 0.24), 0.55, 0.6)
	tafel.mesh = box
	var bereich := BunkerPlan.bereich_von(ort)
	if bereich >= 0:
		tafel.layers = Bunker.ebene_von(bereich)
	add_child(tafel)
	var schild := Label3D.new()
	schild.position.z = 0.09
	schild.pixel_size = 0.0032
	schild.font_size = 35
	schild.text = "ANZUGMODUL\n%s" % daten[0]
	schild.modulate = Color(0.66, 0.94, 0.81)
	add_child(schild)


func vorbereiten(sp: Spieler) -> void:
	var daten: Array = Anzug.MODULE[modul]
	text = "%s · %s [%d/%d]" % [daten[0], daten[2], sp.anzug.belegt.size(), Anzug.PLAETZE]
