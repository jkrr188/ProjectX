class_name Sondermodell
extends RefCounted

const FARBEN := {
	"zerleger": Color(0.18, 0.87, 0.78),
	"nietkanone": Color(1.0, 0.56, 0.16),
	"bohrkopf": Color(0.45, 0.68, 1.0),
}


static func bauen(id: String) -> Node3D:
	var modell := Node3D.new()
	var farbe: Color = FARBEN[id]
	var stahl := Stoffe.metall(Color(0.22, 0.27, 0.31), 0.42, 0.74).duplicate() as StandardMaterial3D
	Waffe.oberflaeche(stahl, "stahl")
	var dunkel := Stoffe.metall(Color(0.065, 0.08, 0.09), 0.61, 0.35).duplicate() as StandardMaterial3D
	Waffe.oberflaeche(dunkel, "griff")
	var hell := Stoffe.metall(Color(0.52, 0.58, 0.61), 0.31, 0.8).duplicate() as StandardMaterial3D
	Waffe.oberflaeche(hell, "stahl")
	var lack := Stoffe.metall(farbe.darkened(0.47), 0.43, 0.54).duplicate() as StandardMaterial3D
	Waffe.oberflaeche(lack, "stahl")
	var kern := StandardMaterial3D.new()
	kern.albedo_color = farbe.darkened(0.27)
	kern.emission_enabled = true
	kern.emission = farbe
	kern.emission_energy_multiplier = 0.85
	_kasten(modell, Vector3(0.47, 0.92, 0.46), Vector3(-0.15, -0.3, 0), dunkel, 11)
	_kasten(modell, Vector3(1.2, 0.51, 0.64), Vector3(0.29, 0.15, 0), stahl)
	_kasten(modell, Vector3(0.65, 0.30, 0.43), Vector3(-0.54, 0.16, 0), dunkel)
	for seite in [-1, 1]:
		_kasten(modell, Vector3(0.9, 0.15, 0.038), Vector3(0.34, 0.28, 0.33 * seite), lack)
	match id:
		"zerleger":
			for seite in [-1, 1]:
				_kasten(modell, Vector3(1.32, 0.2, 0.17), Vector3(1.0, 0.23, seite * 0.27), hell)
				for i in 4:
					_kasten(modell, Vector3(0.12, 0.1, 0.07), Vector3(0.72 + i * 0.24, 0.25, seite * 0.37), kern)
			_rohr(modell, Vector3(0.98, 0.2, 0), 0.24, 0.15, 0.61, kern)
		"nietkanone":
			_rohr(modell, Vector3(1.2, 0.18, 0), 0.16, 0.16, 1.12, hell)
			_rohr(modell, Vector3(1.52, 0.18, 0), 0.24, 0.24, 0.26, lack)
			_kasten(modell, Vector3(0.74, 0.42, 0.48), Vector3(0.79, -0.23, 0), dunkel, -12)
			for i in 4:
				_kasten(modell, Vector3(0.1, 0.09, 0.04), Vector3(0.55 + i * 0.16, -0.16, 0.25), kern)
		"bohrkopf":
			_rohr(modell, Vector3(0.87, 0.17, 0), 0.32, 0.29, 0.63, lack)
			_rohr(modell, Vector3(1.14, 0.17, 0), 0.26, 0.26, 0.09, kern)
			var spitze := bohrer(hell)
			modell.add_child(spitze)
			spitze.position = Vector3(1.46, 0.17, 0)
	return modell


static func bohrer(stoff: Material) -> Node3D:
	var vorn := Node3D.new()
	_rohr(vorn, Vector3.ZERO, 0.03, 0.22, 0.71, stoff)
	for i in 7:
		var winkel := i * 0.93
		var radius := 0.21 - 0.023 * i
		var rippe := _kasten(vorn, Vector3(0.11, 0.09, 0.17),
			Vector3(i * 0.091 - 0.28, cos(winkel) * radius, sin(winkel) * radius), stoff)
		rippe.rotation.x = winkel
	return vorn


static func _kasten(wurzel: Node3D, masse: Vector3, ort: Vector3, stoff: Material, neigung := 0) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = masse
	var netz := _netz(wurzel, box, ort, stoff)
	netz.rotation_degrees.z = neigung
	return netz


static func _rohr(wurzel: Node3D, ort: Vector3, vorn: float, hinten: float, laenge: float, stoff: Material) -> void:
	var zylinder := CylinderMesh.new()
	zylinder.top_radius = vorn
	zylinder.bottom_radius = hinten
	zylinder.height = laenge
	zylinder.radial_segments = 12
	zylinder.rings = 1
	_netz(wurzel, zylinder, ort, stoff).rotation_degrees.z = -90.0


static func _netz(wurzel: Node3D, form: PrimitiveMesh, ort: Vector3, stoff: Material) -> MeshInstance3D:
	var netz := MeshInstance3D.new()
	form.material = stoff
	netz.mesh = form
	netz.position = ort
	netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wurzel.add_child(netz)
	return netz
