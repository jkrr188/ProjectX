extends SceneTree
## Bildschirmfotos zur Sichtkontrolle (braucht ein Fenster, z. B. Xvfb):
##   godot --path schacht-9/spiel --rendering-method gl_compatibility --script res://tests/foto.gd -- /tmp/fotos [schlüssel=wert …]
## Schlüssel: szene=schiessstand (Ordner in maps/, ohne: bunker; menue = Hauptmenü) · strom=1 · welle=1 (Zombies kommen lassen) · warten=Sekunden · schuesse=3 · zielen=1
##            waffe=pumpgun (Startwaffe, Kennung aus Arsenal.ALLE; wird nicht gespeichert)
##            aufsaetze=rotpunkt,griff (Aufsätze aus Aufsaetze.ALLE an die Waffe in der Hand)
##            editor=1 (nur szene=menue: Waffeneditor offen, mit waffe=, aufsaetze= und resonanz=echo:2)
##            skilltree=1 (nur szene=menue: Skilltree-Seite mit Beispielstand)
##            run=1 (Bunker als Run) · karten=1 (Run: Kartenwahl zeigen) · boss=1 (Run: Reaktorwesen wecken)
##            ansichten=name:x:z:gier:nick;name:x:z:gier:nick  (ohne: ein Foto vom Startpunkt)
## Blick: gier 0 = Norden (-z), 90 = Westen, -90 = Osten, 180 = Süden.

func _init() -> void:
	var argumente := OS.get_cmdline_user_args()
	var ordner := argumente[0] if argumente.size() > 0 else "/tmp"
	var wahl := {}
	for a in argumente.slice(1):
		var teile := a.split("=", true, 1)
		wahl[teile[0]] = teile[1] if teile.size() > 1 else "1"
	# auch bei sehr niedriger Bildrate (Software-Renderer) soll die Spielzeit normal weiterlaufen
	Engine.max_physics_steps_per_frame = 240
	if wahl.has("waffe"):
		# erst nach dem Laden der Einstellungen (Autoload) setzen, sonst gilt die gespeicherte Wahl
		var waffe: String = wahl.waffe
		(func(): Steuerung.startwaffe = waffe).call_deferred()
	if wahl.has("run"):
		Steuerung.modus = Steuerung.RUN
	var karte: String = wahl.get("szene", "bunker")
	var pfad := Steuerung.MENUE if karte == "menue" else "res://maps/%s/%s.tscn" % [karte, karte]
	change_scene_to_file.call_deferred(pfad)
	while current_scene == null or not current_scene.is_node_ready():
		await process_frame
	var szene := current_scene
	if szene is Hauptmenue:
		if wahl.has("editor"):
			# Waffeneditor offen, mit Ausrüstung aus aufsaetze= und resonanz=art:stufe (nur für das Foto, nicht gespeichert)
			var kennung: String = wahl.get("waffe", Steuerung.startwaffe)
			var teile := String(wahl.get("resonanz", ":0")).split(":")
			Steuerung.startwaffe = kennung
			Steuerung.ausruestung[kennung] = {"aufsaetze": Array(String(wahl.get("aufsaetze", "")).split(",", false)),
				"resonanz": teile[0], "stufe": int(teile[1]) if teile.size() > 1 else 1}
			(szene as Hauptmenue).editor_oeffnen()
		if wahl.has("skilltree"):
			# Skilltree-Seite mit Beispielstand (nur für das Foto, nicht gespeichert)
			Steuerung.skilltree.splitter = 12
			Steuerung.skilltree.stufen = {"ruhige_hand": 2, "schnellgriff": 1, "zaeh": 3, "kernsinn": 1}
			var seite := Skillmenue.new()
			seite.menue = szene
			szene.add_child(seite)
		var bis := Time.get_ticks_msec() + int(float(wahl.get("warten", "1.0")) * 1000.0)
		while Time.get_ticks_msec() < bis:
			await process_frame
		get_root().get_texture().get_image().save_png("%s/menue.png" % ordner)
		print("Foto: %s/menue.png" % ordner)
		quit()
		return
	if szene is Bunker and not wahl.has("welle"):
		(szene as Bunker).regie.set_physics_process(false)   # ohne Zombies, damit niemand stört
	var spieler: Spieler = szene.find_children("*", "Spieler", true, false)[0]
	if wahl.has("welle") or wahl.has("boss"):
		spieler.gesundheit.wert = 1.0e9   # fürs Foto unverwundbar (gleich zu Beginn: langsame Bilder lassen viel Spielzeit vergehen)
	for i in 10:
		await process_frame
	if wahl.has("strom") and szene is Bunker:
		(szene as Bunker).licht.strom_an()
	if wahl.has("welle") and szene is Bunker:
		(szene as Bunker).regie._pause = 0.0
	if szene is Bunker and (szene as Bunker).regie is RunRegie:
		var run := (szene as Bunker).regie as RunRegie
		if wahl.has("karten"):
			run.ziel_erfuellt()
		if wahl.has("boss"):
			run.boss_wecken()
			run.boss.festnieten(1000.0)   # fürs Foto an Ort und Stelle (kein Ansturm)
			run.reaktorwesen.process_mode = Node.PROCESS_MODE_DISABLED
	if wahl.has("aufsaetze"):
		for id in String(wahl.aufsaetze).split(","):
			spieler.waffe.aufsatz_anbringen(id)
	if wahl.has("zielen"):
		spieler.waffe.zielen = 1.0
		spieler.waffe.set_process(false)
		spieler.waffe.position = spieler.waffe.position_visier()
		spieler.kamera.fov = spieler.waffe.werte.fov_visier
	var ende := Time.get_ticks_msec() + int(float(wahl.get("warten", "1.0")) * 1000.0)
	while Time.get_ticks_msec() < ende:
		await process_frame
	for i in int(wahl.get("schuesse", "0")):
		spieler.waffe._abklingen = 0.0
		spieler.waffe.schiessen()
		for j in 3:
			await process_frame
	var ansichten: PackedStringArray = String(wahl.get("ansichten", "start")).split(";")
	for ansicht in ansichten:
		var t := ansicht.split(":")
		if t.size() >= 4:
			spieler.global_position = Vector3(float(t[1]), 0.05, float(t[2]))
			spieler.velocity = Vector3.ZERO
			spieler.reset_physics_interpolation()
			spieler._blick = Vector2(float(t[3]), float(t[4]) if t.size() > 4 else 0.0)
		for i in 4:
			await process_frame
		var ziel := "%s/%s.png" % [ordner, t[0]]
		get_root().get_texture().get_image().save_png(ziel)
		print("Foto: ", ziel)
	quit()
