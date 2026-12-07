extends SceneTree
## Bildschirmfoto der Hauptszene zur Sichtkontrolle (braucht Fenster, z. B. Xvfb):
##   godot --path schacht-9/spiel --rendering-method gl_compatibility --script res://tests/foto.gd -- /tmp/foto.png [schuesse] [zielen]

func _init() -> void:
	var argumente := OS.get_cmdline_user_args()
	var ziel := argumente[0] if argumente.size() > 0 else "/tmp/foto.png"
	var schuesse := int(argumente[1]) if argumente.size() > 1 else 0
	var zielen := argumente.size() > 2 and argumente[2] == "zielen"
	change_scene_to_file.call_deferred("res://szenen/haupt.tscn")
	for i in 30:
		await process_frame
	var szene := current_scene
	var spieler: Spieler = szene.find_children("*", "Spieler", true, false)[0]
	if zielen:
		spieler.waffe.zielen = 1.0
		spieler.waffe.set_process(false)
		spieler.waffe.position = Waffe.POS_VISIER
		spieler.kamera.fov = Waffe.FOV_VISIER
	for i in schuesse:
		spieler.waffe._abklingen = 0.0
		spieler.waffe.schiessen()
		for j in 3:
			await process_frame
	for i in 4:
		await process_frame
	get_root().get_texture().get_image().save_png(ziel)
	print("Foto: ", ziel)
	quit()
