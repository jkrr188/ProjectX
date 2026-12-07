extends SceneTree
## Hilfswerkzeug: gibt die Umrissgröße aller Modelle in assets/<ordner> aus (Breite x Höhe x Tiefe in Metern).

func _init() -> void:
	for ordner in ["res://assets/fabrik", "res://assets/station", "res://assets/props"]:
		for datei in DirAccess.get_files_at(ordner):
			if not (datei.ends_with(".glb") or datei.ends_with(".gltf")):
				continue
			var szene: PackedScene = load(ordner + "/" + datei)
			var m: Node3D = szene.instantiate()
			var box := AABB()
			var erst := true
			for netz in m.find_children("*", "MeshInstance3D", true, false):
				var mi := netz as MeshInstance3D
				var t := Transform3D.IDENTITY
				var k: Node = mi
				while k != m and k is Node3D:
					t = (k as Node3D).transform * t
					k = k.get_parent()
				var b := t * mi.get_aabb()
				box = b if erst else box.merge(b)
				erst = false
			print("%-28s %5.2f x %5.2f x %5.2f  ab y=%5.2f  mitte x=%5.2f z=%5.2f" % [datei, box.size.x, box.size.y, box.size.z, box.position.y, box.get_center().x, box.get_center().z])
			m.free()
	quit()
