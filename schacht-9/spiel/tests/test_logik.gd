extends SceneTree
## Headless-Tests der Spiellogik:
##   godot --headless --path schacht-9/spiel --script res://tests/test_logik.gd

var fehler := 0
var anzahl := 0


func pruefe(bedingung: bool, text: String) -> void:
	anzahl += 1
	if not bedingung:
		fehler += 1
		printerr("FEHLER: ", text)


func nahe(a: float, b: float, text: String) -> void:
	pruefe(absf(a - b) < 0.001, "%s (ist %s, erwartet %s)" % [text, a, b])


func _init() -> void:
	_alle.call_deferred()


func _alle() -> void:
	var pistole: WaffenDaten = load("res://daten/waffen/dienstpistole.tres")
	teste_schaden(pistole)
	teste_magazin(pistole)
	teste_rueckstoss(pistole)
	for methode in get_method_list():
		if String(methode.name).begins_with("teste_szene_"):
			call(methode.name, pistole)
	await teste_schuss_im_testraum()
	if fehler == 0:
		print("Alle Tests bestanden (%d Prüfungen)" % anzahl)
	else:
		printerr("%d von %d Prüfungen fehlgeschlagen" % [fehler, anzahl])
	quit(1 if fehler else 0)


func teste_schaden(p: WaffenDaten) -> void:
	nahe(Schaden.berechne(p, &"kopf", 5.0), 85.0, "Kopfschuss nah")
	nahe(Schaden.berechne(p, &"koerper", 5.0), 34.0, "Körper nah")
	nahe(Schaden.berechne(p, &"glied", 5.0), 25.5, "Glied nah")
	nahe(Schaden.berechne(p, &"koerper", 50.0), 34.0 * 0.6, "Körper weit")
	nahe(Schaden.berechne(p, &"koerper", 30.0), 34.0 * 0.8, "Körper mittlere Distanz")


func teste_magazin(p: WaffenDaten) -> void:
	var m := Magazin.new(p)
	pruefe(not m.kann_nachladen(), "volles Magazin kann nicht nachladen")
	for i in 15:
		pruefe(m.schiessen(), "Schuss %d" % (i + 1))
	pruefe(not m.schiessen(), "16. Schuss schlägt fehl")
	pruefe(m.kann_nachladen(), "leeres Magazin kann nachladen")
	m.nachladen()
	pruefe(m.inhalt == 15 and m.reserve == 75, "Nachladen füllt aus Reserve (%d/%d)" % [m.inhalt, m.reserve])
	m.inhalt = 3
	m.reserve = 5
	m.nachladen()
	pruefe(m.inhalt == 8 and m.reserve == 0, "Nachladen mit wenig Reserve (%d/%d)" % [m.inhalt, m.reserve])
	m.inhalt = 0
	pruefe(not m.kann_nachladen(), "ohne Reserve kein Nachladen")
	m.nachladen()
	pruefe(m.inhalt == 0 and m.reserve == 0, "Nachladen ohne Reserve ändert nichts")


func teste_rueckstoss(p: WaffenDaten) -> void:
	var r := Rueckstoss.new()
	r.zufall.seed = 7
	for i in 50:
		var k := r.schuss(p)
		pruefe(absf(k.x) <= p.rueckstoss_seite and k.y > 0.0, "Rückstoß im Rahmen")
	var v := Vector2(2.0, 3.0)
	var w := v
	for i in 200:
		w = Rueckstoss.erholen(w, 1.0 / 60.0, 10.0)
		pruefe(w.y >= 0.0 and w.x >= 0.0, "Erholen überschießt nicht")
	pruefe(w.length() < 0.01, "Erholen geht gegen null")
	# bildratenunabhängig: 1 Schritt à 0.1 s == 10 Schritte à 0.01 s
	var a := Rueckstoss.erholen(v, 0.1, 10.0)
	var b := v
	for i in 10:
		b = Rueckstoss.erholen(b, 0.01, 10.0)
	nahe(a.y, b.y, "Erholen bildratenunabhängig")


func teste_szene_klang(_p: WaffenDaten) -> void:
	var s := Klang.schuss()
	pruefe(s is AudioStreamWAV and s.data.size() > 1000 and s.mix_rate == 44100, "Schussklang wird erzeugt")
	pruefe(Klang.schuss() == s, "Klang wird zwischengespeichert")
	for k in [Klang.klick(), Klang.treffer(), Klang.kopfschuss(), Klang.kill(), Klang.magazin_raus(), Klang.magazin_rein(), Klang.schlitten(), Klang.einschlag()]:
		pruefe(k.data.size() > 100, "Klang hat Daten")


func teste_szene_zombie(p: WaffenDaten) -> void:
	var z := ZielZombie.new()
	z.modell = ""
	var zaehler := [0]
	z.getoetet.connect(func(): zaehler[0] += 1)
	z.leben = 100.0
	var kopf := Schaden.berechne(p, &"kopf", 5.0)
	pruefe(not z.nimm_schaden(kopf, &"kopf"), "erster Kopfschuss tötet nicht")
	pruefe(z.nimm_schaden(kopf, &"kopf"), "zweiter Kopfschuss tötet")
	pruefe(not z.nimm_schaden(kopf, &"kopf"), "Treffer auf Tote zählt nicht")
	pruefe(zaehler[0] == 1, "getoetet genau einmal (%d)" % zaehler[0])
	z.free()


## Ganzer Ablauf im Testraum: auf den Kopf des nächsten Zombies zielen, schießen, Schaden prüfen.
func teste_schuss_im_testraum() -> void:
	change_scene_to_file("res://szenen/haupt.tscn")
	for i in 20:
		await physics_frame
	var szene := current_scene
	var spieler: Spieler = szene.find_children("*", "Spieler", true, false)[0]
	var ziele := szene.find_children("*", "ZielZombie", true, false)
	pruefe(ziele.size() == 7, "sieben Zombie-Ziele im Testraum (%d)" % ziele.size())
	var naechster: ZielZombie = ziele[0]
	for z in ziele:
		if z.global_position.distance_to(spieler.global_position) < naechster.global_position.distance_to(spieler.global_position):
			naechster = z
	var kopf: Area3D = null
	for a in naechster.find_children("*", "Area3D", true, false):
		if a.get_meta("zone") == &"kopf":
			kopf = a
	pruefe(kopf != null, "Zombie hat eine Kopfzone")
	if kopf == null:
		return
	var ziel_punkt := (kopf.get_child(0) as Node3D).global_position
	var richtung := (ziel_punkt - spieler.kamera.global_position).normalized()
	spieler._blick = Vector2(rad_to_deg(atan2(-richtung.x, -richtung.z)), rad_to_deg(asin(richtung.y)))
	spieler.waffe.zielen = 1.0
	spieler.waffe.daten.streuung_visier = 0.0
	for i in 3:
		await process_frame
	var vorher := naechster.leben
	var zaehler := [0]
	spieler.waffe.getroffen.connect(func(art): zaehler[0] += 1)
	pruefe(spieler.waffe.schiessen(), "Schuss wird abgegeben")
	pruefe(spieler.waffe.magazin.inhalt == 14, "Magazin zählt runter (%d)" % spieler.waffe.magazin.inhalt)
	pruefe(naechster.leben < vorher, "Zombie nimmt Schaden (%s → %s)" % [vorher, naechster.leben])
	pruefe(zaehler[0] == 1, "Trefferanzeige meldet genau einen Treffer")
	pruefe(not spieler.waffe.schiessen(), "Feuerrate verhindert sofortigen zweiten Schuss")
	spieler.waffe.daten.streuung_visier = 0.25
