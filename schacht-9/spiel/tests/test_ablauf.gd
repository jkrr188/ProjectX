extends SceneTree
## Ablauf im Bunker (headless): Grundriss, Kaufpunkte, Schotte und Wegfindung, eine Welle mit echtem Zombie,
## Munitionsschrank, Wandkauf und Waffenwechsel, Strom, Verstecken im Dunkeln (Licht, Sehen, Hören, Suchen) und das Ende
## der Partie. Ein ganzer Run (Lager, Karten, Labor mit Proben, Reaktorwesen). Danach Hauptmenü (Startwaffe) und Zombie-Grube (harmlose Zombies, Sperren, Wertung, Waffenwand).
##   godot --headless --path schacht-9/spiel --script res://tests/test_ablauf.gd

var fehler := 0
var anzahl := 0


func pruefe(bedingung: bool, text: String) -> void:
	anzahl += 1
	if not bedingung:
		fehler += 1
		printerr("FEHLER: ", text)


func _init() -> void:
	_alle.call_deferred()


func _alle() -> void:
	# Gespeicherte Ausrüstung aus dem Waffeneditor darf die Tests nicht stören (nicht speichern: Jonis Wahl bleibt)
	var ausruestung_vorher := Steuerung.ausruestung.duplicate(true)
	var frei_vorher := Steuerung.frei
	var skilltree_vorher := Steuerung.skilltree
	Steuerung.skilltree = Skilltree.new()
	Steuerung.ausruestung = {}
	teste_grundriss()
	teste_kaufpunkt()
	await teste_bunker()
	Engine.time_scale = 1.0
	await teste_run()
	Engine.time_scale = 1.0
	await teste_tarnung_im_testraum()
	Engine.time_scale = 1.0
	await teste_spezialgegner_im_testraum()
	Engine.time_scale = 1.0
	await teste_menue()
	Engine.time_scale = 1.0
	Steuerung.ausruestung = ausruestung_vorher
	Steuerung.frei = frei_vorher
	Steuerung.skilltree = skilltree_vorher
	Steuerung._speichern()
	# Szene abräumen und laufende Klänge ausklingen lassen, sonst meldet Godot beim Beenden belegte Ressourcen
	if current_scene:
		current_scene.queue_free()
	for i in 30:
		await process_frame
	if fehler == 0:
		print("Ablauf: alle Tests bestanden (%d Prüfungen)" % anzahl)
	else:
		printerr("Ablauf: %d von %d Prüfungen fehlgeschlagen" % [fehler, anzahl])
	quit(1 if fehler else 0)


func warte(sekunden: float) -> void:
	var ende := Time.get_ticks_msec() + int(sekunden * 1000.0 / Engine.time_scale)
	while Time.get_ticks_msec() < ende:
		await physics_frame


func warte_bis(bedingung: Callable, sekunden: float) -> bool:
	var ende := Time.get_ticks_msec() + int(sekunden * 1000.0 / Engine.time_scale)
	while Time.get_ticks_msec() < ende:
		if bedingung.call():
			return true
		await physics_frame
	return bedingung.call()


# --- Grundriss -----------------------------------------------------------------------------------

func teste_grundriss() -> void:
	var raeume := BunkerPlan.RAEUME
	pruefe(BunkerPlan.bereich_von(BunkerPlan.START) == BunkerPlan.EINGANG, "Start liegt in der Schachthalle")
	var bereiche := {}
	for r in raeume:
		bereiche[r.bereich] = true
	pruefe(bereiche.size() == BunkerPlan.NAMEN.size() and bereiche.size() == 7, "sieben Bereiche (%d)" % bereiche.size())
	# jede Render-Ebene gehört genau einem Bereich und keine der Zombies, Waffe oder Effekte
	var ebenen := 0
	for i in BunkerPlan.NAMEN.size():
		var e := Bunker.ebene_von(i)
		pruefe(e & ebenen == 0 and e & Beleuchtung.ALLGEMEIN == 0, "eigene Render-Ebene für %s" % BunkerPlan.NAMEN[i])
		ebenen |= e
	# freie Plätze für Upgrade-Maschine und Werkbank liegen in der Werkstatt
	for name in BunkerPlan.PLAETZE:
		var platz: Dictionary = BunkerPlan.PLAETZE[name]
		pruefe(BunkerPlan.bereich_von(platz.ort) == BunkerPlan.WERKSTATT, "Platz %s liegt in der Werkstatt" % name)
	for i in raeume.size():
		for j in range(i + 1, raeume.size()):
			var a: Rect2 = raeume[i].rechteck
			var b: Rect2 = raeume[j].rechteck
			pruefe(a.intersection(b).get_area() < 0.01, "Räume überlappen nicht (%s, %s)" % [raeume[i].name, raeume[j].name])
	# jeder Raum ist über Durchgänge von der Schachthalle aus erreichbar
	var erreicht := {0: true}
	var offen := [0]
	while not offen.is_empty():
		var i: int = offen.pop_back()
		for seite in BunkerPlan.seiten(raeume[i].rechteck):
			for d in BunkerPlan.durchgaenge(i, seite):
				if not erreicht.has(d.nachbar):
					erreicht[d.nachbar] = true
					offen.append(d.nachbar)
	pruefe(erreicht.size() == raeume.size(), "alle Räume hängen zusammen (%d von %d)" % [erreicht.size(), raeume.size()])
	for s in BunkerPlan.SCHOTTE:
		var lage := BunkerPlan.schott_lage(s.von, s.nach)
		pruefe(not lage.is_empty(), "Schott %s → %s hat einen Durchgang" % [BunkerPlan.NAMEN[s.von], BunkerPlan.NAMEN[s.nach]])
		if not lage.is_empty():
			pruefe(lage.breite >= 2.5 and lage.hoehe >= 2.5, "Schott-Öffnung groß genug (%.1f × %.1f)" % [lage.breite, lage.hoehe])
	for e in BunkerPlan.EINSTIEGE:
		var ausgang: Vector3 = e.ort if e.art == "gitter" else e.ort + e.blick * 1.4
		pruefe(BunkerPlan.bereich_von(ausgang) == e.bereich, "Einstieg bei %s führt in seinen Bereich" % [e.ort])
	pruefe(BunkerPlan.bereich_von(Vector3(100, 0, 100)) == -1, "außerhalb liegt kein Bereich")


func teste_kaufpunkt() -> void:
	var konto := Konto.new()
	var k := Kaufpunkt.new().einrichten("Schott öffnen", 750, konto)
	var zaehler := [0]
	k.benutzt.connect(func(_s): zaehler[0] += 1)
	pruefe(k.hindernis(null) == "Zu wenig Punkte", "500 Punkte reichen nicht für 750")
	pruefe(not k.benutzen(null) and konto.stand == 500 and zaehler[0] == 0, "Abgelehnter Kauf bucht nichts ab")
	konto.gutschrift(300)
	pruefe(k.benutzen(null) and konto.stand == 50 and zaehler[0] == 1, "Kauf bucht ab und löst einmal aus")
	k.aktiv = false
	pruefe(k.hindernis(null) == "-" and not k.benutzen(null), "Abgeschaltete Kaufpunkte gehen nicht")
	var gratis := Kaufpunkt.new().einrichten("Strom einschalten", 0, Konto.new())
	gratis.pruefung = func(_s): return "Schon an"
	pruefe(gratis.hindernis(null) == "Schon an", "Prüfung kann den Kauf verhindern")
	k.free()
	gratis.free()


# --- Bunker als Ganzes ---------------------------------------------------------------------------

func teste_bunker() -> void:
	Steuerung.startwaffe = Arsenal.START   # nicht speichern: die Wahl im Menü bleibt
	change_scene_to_file("res://maps/bunker/bunker.tscn")
	await warte_bis(func(): return current_scene is Bunker and current_scene.is_node_ready(), 20.0)
	var b := current_scene as Bunker
	pruefe(b != null, "Hauptszene ist der Bunker")
	if b == null:
		return
	pruefe(await warte_bis(b.navigation_bereit, 60.0), "Navigationsnetz wird gebacken")
	pruefe(b.schotte.size() == BunkerPlan.SCHOTTE.size(), "alle Schotte stehen (%d)" % b.schotte.size())
	pruefe(b.einstiege.size() == BunkerPlan.EINSTIEGE.size(), "alle Einstiege stehen (%d)" % b.einstiege.size())
	pruefe(b.konto.stand == Konto.START, "Partie beginnt mit 500 Punkten")
	pruefe(b.offen.keys() == [BunkerPlan.EINGANG], "am Anfang ist nur die Schachthalle offen")
	var sp := b.spieler
	pruefe(sp.global_position.distance_to(BunkerPlan.START) < 0.5, "Spieler startet in der Schleuse")
	# Zombies kommen am Anfang nur aus der Schleuse und nie direkt neben dem Spieler
	for i in 40:
		var e := b.regie.waehle_einstieg(sp.global_position, 0.0)
		pruefe(e != null and e.bereich == BunkerPlan.EINGANG, "Einstieg nur in offenen Bereichen")
		if e:
			pruefe(e.ausgang.distance_to(sp.global_position) >= Regie.MIN_ABSTAND, "Einstieg nicht zu nah am Spieler")
	await teste_schott(b)
	await teste_schachthalle(b)
	await teste_welle(b)
	await teste_munition(b)
	await teste_wandkauf(b)
	await teste_werkbank(b)
	await teste_resonanzkammer(b)
	await teste_resonanz_aussehen(b)
	await teste_strom(b)
	await teste_lampenschlaeger(b)
	await teste_verstecken(b)
	teste_skilltree_im_bunker(b)
	await teste_rohrpost_und_anzug(b)
	await teste_tod(b)


func _weg_erreicht(b: Bunker, von: Vector3, nach: Vector3) -> bool:
	var karte := b.get_world_3d().navigation_map
	var weg := NavigationServer3D.map_get_path(karte, von, nach, true)
	return weg.size() > 1 and weg[-1].distance_to(nach) < 1.0


func teste_schott(b: Bunker) -> void:
	var lager := BunkerPlan.strecken(Vector3(-24, 0, 3))
	await warte(0.3)
	pruefe(not _weg_erreicht(b, BunkerPlan.START, lager), "geschlossenes Schott versperrt den Weg ins Lager")
	var schott: Schott = null
	for s in b.schotte:
		if s.von == BunkerPlan.EINGANG and s.nach == BunkerPlan.LAGER:
			schott = s
	pruefe(schott != null, "Schott zum Lager gefunden")
	if schott == null:
		return
	pruefe(not schott.kaufpunkt.benutzen(b.spieler), "mit 500 Punkten geht das Schott (750) nicht auf")
	b.konto.gutschrift(500)
	pruefe(schott.kaufpunkt.benutzen(b.spieler), "Schott wird gekauft")
	pruefe(b.konto.stand == 250, "750 Punkte abgebucht (%d)" % b.konto.stand)
	pruefe(not schott.kaufpunkt.benutzen(b.spieler), "offenes Schott kann man nicht nochmal kaufen")
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return b.offen.get(BunkerPlan.LAGER, false), Schott.DAUER + 2.0), "Lager ist danach offen")
	Engine.time_scale = 1.0
	pruefe(await warte_bis(func(): return _weg_erreicht(b, BunkerPlan.START, lager), 30.0), "Zombies finden jetzt den Weg ins Lager")


## Förderkorb in der Mitte der Schachthalle und die Werkstatt hinter dem Nordschott.
func teste_schachthalle(b: Bunker) -> void:
	var raum := b.get_world_3d().direct_space_state
	var mitte := BunkerPlan.SCHACHT
	var quer := func(maske: int) -> Dictionary:
		return raum.intersect_ray(PhysicsRayQueryParameters3D.create(mitte + Vector3(-3, 1.4, 0), mitte + Vector3(3, 1.4, 0), maske))
	pruefe(quer.call(Waffe.MASKE_SCHUSS).is_empty(), "durch das Gitter des Förderkorbs kann man schießen")
	pruefe(not quer.call(Spieler.EBENE_SPERRE).is_empty(), "in den Förderkorb kommt der Spieler nicht hinein")
	var karte := b.get_world_3d().navigation_map
	pruefe(_weg_erreicht(b, mitte + Vector3(-3, 0, 0), mitte + Vector3(3, 0, 0)), "Ring um den Korb ist frei")
	var weg := NavigationServer3D.map_get_path(karte, mitte + Vector3(-3, 0, 0), mitte + Vector3(3, 0, 0), true)
	var laenge := 0.0
	for i in range(1, weg.size()):
		laenge += weg[i].distance_to(weg[i - 1])
	pruefe(laenge > 7.0, "Zombies laufen um den Korb herum statt hindurch (%.1f m)" % laenge)
	# Werkstatt: zu, bis das Schott gekauft ist; dann erreichbar, die freien Plätze stehen nicht zu
	var werkstatt := BunkerPlan.strecken(Vector3(0, 0, -9))
	pruefe(not _weg_erreicht(b, BunkerPlan.START, werkstatt), "Werkstatt ist am Anfang zu")
	var schott: Schott = null
	for s in b.schotte:
		if s.von == BunkerPlan.EINGANG and s.nach == BunkerPlan.WERKSTATT:
			schott = s
	pruefe(schott != null and schott.kosten == 1000, "Schott zur Werkstatt kostet 1000")
	if schott == null:
		return
	b.konto.gutschrift(1000)
	pruefe(schott.kaufpunkt.benutzen(b.spieler), "Schott zur Werkstatt wird gekauft")
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return b.offen.get(BunkerPlan.WERKSTATT, false), Schott.DAUER + 2.0), "Werkstatt ist danach offen")
	Engine.time_scale = 1.0
	pruefe(await warte_bis(func(): return _weg_erreicht(b, BunkerPlan.START, werkstatt), 30.0), "Weg in die Werkstatt ist frei")
	for name in BunkerPlan.PLAETZE:
		var platz: Dictionary = BunkerPlan.PLAETZE[name]
		var vorn: Vector3 = platz.ort + platz.blick * 1.6
		pruefe(_weg_erreicht(b, BunkerPlan.START, vorn), "vor dem Platz %s ist Boden frei (%s)" % [name, vorn])


func teste_welle(b: Bunker) -> void:
	var r := b.regie
	var sp := b.spieler
	Engine.time_scale = 4.0
	r._pause = 0.0
	pruefe(await warte_bis(func(): return r.welle == 1, 3.0), "Welle 1 beginnt")
	pruefe(r.zu_spawnen + r.lebend.size() == Wellen.anzahl(1), "Welle 1 hat %d Zombies" % Wellen.anzahl(1))
	pruefe(await warte_bis(func(): return not r.lebend.is_empty(), 12.0), "ein Zombie taucht auf")
	if r.lebend.is_empty():
		return
	var z: Zombie = r.lebend[0]
	pruefe(await warte_bis(func(): return z.zustand in [Zombie.Zustand.JAGEN, Zombie.Zustand.SUCHEN], 8.0), "Zombie kriecht heraus und sucht oder jagt")
	var start := z.global_position
	await warte(1.5)
	pruefe(z.global_position.distance_to(start) > 0.3 or z.global_position.distance_to(sp.global_position) < 2.0, "Zombie bewegt sich")
	# direkt vor den Spieler stellen: er muss zuschlagen
	var vorher := sp.gesundheit.wert
	var verletzt := [0]
	sp.verletzt.connect(func(_m, _v): verletzt[0] += 1)
	z.global_position = sp.global_position + Vector3(0, 0, -1.1)
	z.reset_physics_interpolation()
	pruefe(await warte_bis(func(): return sp.gesundheit.wert < vorher, 4.0), "Zombie schlägt zu (%.0f → %.0f)" % [vorher, sp.gesundheit.wert])
	pruefe(verletzt[0] >= 1, "Spieler meldet den Schlag")
	pruefe(not sp.tot, "ein Schlag tötet nicht")
	# erschießen: Punkte und Statistik
	var stand := b.konto.stand
	pruefe(z.treffer(10.0, &"koerper", z.global_position, Vector3.FORWARD) == false, "leichter Treffer tötet nicht")
	pruefe(b.konto.stand == stand + Konto.TREFFER, "Treffer bringt %d Punkte" % Konto.TREFFER)
	pruefe(z.treffer(1000.0, &"kopf", z.global_position, Vector3.FORWARD), "Kopfschuss tötet")
	pruefe(b.find_children("Kopf*", "RigidBody3D", false, false).size() == 1, "Kopfschuss schlägt den Blockkopf ab")
	pruefe(b.konto.stand == stand + Konto.TREFFER + Konto.KILL_KOPF, "Kopfschuss-Kill bringt %d Punkte" % Konto.KILL_KOPF)
	pruefe(not z.treffer(1000.0, &"kopf", z.global_position, Vector3.FORWARD), "Tote zählen nicht doppelt")
	pruefe(r.statistik.kills == 1 and r.statistik.kopfschuesse == 1, "Statistik zählt Kill und Kopfschuss")
	pruefe(not r.lebend.has(z), "Toter Zombie zählt nicht mehr als lebend")
	# festgesteckte Zombies werden zurückgezogen und später neu geschickt
	if not r.lebend.is_empty():
		var weg: Zombie = r.lebend[0]
		# Summe aus Wartenden und Lebenden bleibt gleich (dazwischen kann schon der nächste auftauchen)
		var summe := r.zu_spawnen + r.lebend.size()
		var kennung := weg.get_instance_id()
		weg.zurueckziehen()
		await process_frame
		await process_frame
		var raus := r.lebend.all(func(k: Zombie): return k.get_instance_id() != kennung)
		pruefe(raus and r.zu_spawnen + r.lebend.size() == summe, "zurückgezogener Zombie kommt später wieder")
	Engine.time_scale = 1.0


func teste_munition(b: Bunker) -> void:
	var schrank: Kaufpunkt = null
	for k in b.get_tree().get_nodes_in_group(Kaufpunkt.GRUPPE):
		if k.text == "Pistolenmunition":
			schrank = k
	pruefe(schrank != null, "Munitionsschrank in der Schleuse")
	if schrank == null:
		return
	var w := b.spieler.waffe
	pruefe(schrank.hindernis(b.spieler) == "Munition ist voll", "volle Munition: Schrank bietet nichts an")
	w.magazin.inhalt = 4
	w.magazin.reserve = 10
	b.konto.gutschrift(1000)
	var stand := b.konto.stand
	pruefe(schrank.benutzen(b.spieler), "Munition gekauft")
	pruefe(b.konto.stand == stand - Bunker.MUNITION_PREIS, "Munition kostet %d" % Bunker.MUNITION_PREIS)
	pruefe(w.munition_voll() and w.magazin.inhalt == 4, "Reserve aufgefüllt, Magazin unverändert (%d/%d)" % [w.magazin.inhalt, w.magazin.reserve])
	# der Spieler sieht den Kaufhinweis, wenn er davor steht und hinschaut
	var sp := b.spieler
	var ziel := schrank.global_position
	sp.global_position = Vector3(ziel.x - 1.4, 0.05, ziel.z)
	sp.reset_physics_interpolation()
	var r := (ziel - (sp.global_position + Vector3(0, Spieler.KOPF_STEHEN, 0))).normalized()
	sp._blick = Vector2(rad_to_deg(atan2(-r.x, -r.z)), rad_to_deg(asin(r.y)))
	pruefe(await warte_bis(func(): return sp.kaufpunkt == schrank, 2.0), "Kaufpunkt im Blick wird erkannt")
	sp._blick.x += 180.0
	pruefe(await warte_bis(func(): return sp.kaufpunkt == null, 2.0), "weggedreht: kein Kaufpunkt")


func _wandkauf(b: Bunker, waffe: String) -> Wandkauf:
	for w in b.wandkaeufe:
		if Arsenal.kennung(w.waffe) == waffe:
			return w
	return null


func teste_wandkauf(b: Bunker) -> void:
	pruefe(b.wandkaeufe.size() == Arsenal.ALLE.size() - 1, "jede Waffe außer der Dienstpistole hängt an einer Wand (%d)" % b.wandkaeufe.size())
	var karte := b.get_world_3d().navigation_map
	var im_eingang := 0
	for w in b.wandkaeufe:
		var bereich := BunkerPlan.bereich_von(w.global_position)
		pruefe(bereich >= 0, "%s hängt in einem Bereich" % w.waffe.name)
		if bereich == BunkerPlan.EINGANG:
			im_eingang += 1
		# vor der Tafel ist freier Boden (nichts verstellt sie)
		var vorn := w.global_position + w.global_basis.z * 1.0
		vorn.y = 0.0
		var nah := NavigationServer3D.map_get_closest_point(karte, vorn)
		pruefe(Vector2(nah.x - vorn.x, nah.z - vorn.z).length() < 0.3, "vor %s ist Platz (%s → %s)" % [w.waffe.name, vorn, nah])
		for andere in b.wandkaeufe:
			if andere != w:
				pruefe(andere.global_position.distance_to(w.global_position) > Wandkauf.BREITE, "Tafeln hängen nicht übereinander")
	pruefe(im_eingang == 1, "erste Wandwaffe in der Schachthalle")
	var sp := b.spieler
	var pump := _wandkauf(b, "pumpgun")
	var ak := _wandkauf(b, "sturmgewehr")
	if pump == null or ak == null:
		pruefe(false, "Pumpgun und Sturmgewehr hängen an der Wand")
		return
	b.konto.ausgeben(b.konto.stand)
	pruefe(pump.hindernis(sp) == "Zu wenig Punkte" and pump.text == "Pumpgun kaufen" and pump.kosten == 1200,
		"Pumpgun kostet 1200 (%s, %d)" % [pump.text, pump.kosten])
	pruefe(not pump.benutzen(sp) and sp.arsenal.waffen.size() == 1, "ohne Punkte keine Pumpgun")
	b.konto.gutschrift(6000)
	var stand := b.konto.stand
	pruefe(pump.benutzen(sp), "Pumpgun gekauft")
	pruefe(b.konto.stand == stand - 1200, "1200 Punkte abgebucht")
	pruefe(sp.arsenal.namen() == ["dienstpistole", "pumpgun"] and sp.waffe.daten.name == "Pumpgun", "Pumpgun in der Hand, Pistole im zweiten Platz")
	pruefe(b.hud.waffe == sp.waffe and b.hud._waffen_name.text == "Pumpgun", "HUD zeigt die gekaufte Waffe")
	# Munition an derselben Wand: halber Preis, nur wenn etwas fehlt
	pruefe(pump.hindernis(sp) == "Munition ist voll" and pump.text == "Munition: Pumpgun", "volle Pumpgun: Wand bietet nichts an")
	sp.waffe.magazin.inhalt = 1
	sp.waffe.magazin.reserve = 0
	stand = b.konto.stand
	pruefe(pump.benutzen(sp) and b.konto.stand == stand - 600, "Munition für die Pumpgun kostet 600")
	pruefe(sp.waffe.magazin.inhalt == 6 and sp.waffe.magazin.reserve == 36, "Pumpgun ist wieder voll (%d/%d)" % [sp.waffe.magazin.inhalt, sp.waffe.magazin.reserve])
	# Munitionsschrank in der Schleuse: nur Pistolen
	for k in b.get_tree().get_nodes_in_group(Kaufpunkt.GRUPPE):
		if k.text == "Pistolenmunition":
			pruefe(k.hindernis(sp) == "Nur für Pistolen", "Munitionsschrank füllt keine Pumpgun")
	# wechseln: frisch gezogen schießt die Waffe erst nach dem Ziehen
	pruefe(sp.arsenal.wechseln(0) and sp.waffe.daten.name == "Dienstpistole", "Wechsel zur Pistole")
	pruefe(not sp.waffe.kann_schiessen(), "frisch gezogen schießt sie noch nicht")
	pruefe(await warte_bis(func(): return sp.waffe.ist_bereit(), 2.0), "nach dem Ziehen ist sie bereit")
	pruefe(sp.arsenal.naechste() and sp.waffe.daten.name == "Pumpgun", "nächste Waffe (Mausrad)")
	sp.arsenal.wechseln(0)
	# dritte Waffe ersetzt die in der Hand
	pruefe(ak.benutzen(sp), "Sturmgewehr gekauft")
	pruefe(sp.arsenal.namen() == ["sturmgewehr", "pumpgun"], "Sturmgewehr ersetzt die Pistole in der Hand (%s)" % [sp.arsenal.namen()])
	await process_frame
	pruefe(sp.arsenal.get_child_count() == 2, "abgegebene Pistole ist weg (%d)" % sp.arsenal.get_child_count())
	pruefe(b.hud._zweitwaffe.text.contains("Pumpgun"), "HUD zeigt die zweite Waffe")
	# eine Waffe, die man trägt, nochmal kaufen: Munition und in die Hand
	var w := sp.arsenal.waffe_mit(pump.waffe)
	w.magazin.reserve = 3
	pruefe(pump.benutzen(sp) and sp.waffe == w and w.magazin.reserve == 36, "Munition für die zweite Waffe nimmt sie in die Hand")
	pruefe(await warte_bis(func(): return sp.waffe.ist_bereit(), 2.0), "Pumpgun bereit")
	# Dauerfeuer: das Sturmgewehr schießt, solange man drückt, die Pistole nur einmal pro Klick
	pruefe(not Arsenal.daten("sturmgewehr").halbautomatisch, "Sturmgewehr hat Dauerfeuer")


func _aufsatzkauf(b: Bunker, id: String) -> Aufsatzkauf:
	for k in b.werkbank.kaeufe:
		if k.aufsatz == id:
			return k
	return null


func teste_werkbank(b: Bunker) -> void:
	pruefe(b.werkbank != null and b.werkbank.kaeufe.size() == Aufsaetze.ALLE.size(), "Werkbank bietet alle Aufsätze an")
	if b.werkbank == null:
		return
	var platz: Dictionary = BunkerPlan.PLAETZE.werkbank
	pruefe(BunkerPlan.bereich_von(b.werkbank.global_position + platz.blick * 1.0) == BunkerPlan.WERKSTATT, "Werkbank steht in der Werkstatt")
	var karte := b.get_world_3d().navigation_map
	var vorn: Vector3 = b.werkbank.global_position + platz.blick * 1.2
	var nah := NavigationServer3D.map_get_closest_point(karte, vorn)
	pruefe(Vector2(nah.x - vorn.x, nah.z - vorn.z).length() < 0.3, "vor der Werkbank ist Platz")
	var sp := b.spieler
	# Spieler vor die Bank, Blick auf den Schalldämpfer: Kaufpunkt wird gefunden
	var daempfer := _aufsatzkauf(b, "schalldaempfer")
	sp.global_position = vorn + Vector3(0, 0.05, 0)
	sp.velocity = Vector3.ZERO
	sp.reset_physics_interpolation()
	await warte(0.2)
	var weg := daempfer.global_position - sp.kamera.global_position
	sp._blick = Vector2(rad_to_deg(atan2(-weg.x, -weg.z)), rad_to_deg(asin(weg.normalized().y)))
	await warte(0.1)
	sp._kaufpunkt_suchen()
	pruefe(sp.kaufpunkt == daempfer, "Blick auf den Schalldämpfer wählt ihn aus (%s)" % [sp.kaufpunkt.text if sp.kaufpunkt else "nichts"])
	sp.arsenal.wechseln(0)
	var w := sp.waffe
	pruefe(w.daten.name == "Sturmgewehr", "Sturmgewehr in der Hand")
	b.konto.ausgeben(b.konto.stand)
	pruefe(daempfer.hindernis(sp) == "Zu wenig Punkte" and daempfer.text == "Schalldämpfer für Sturmgewehr", "Text nennt die Waffe (%s)" % daempfer.text)
	b.konto.gutschrift(5000)
	pruefe(daempfer.benutzen(sp) and b.konto.stand == 5000 - 750, "Schalldämpfer gekauft (750)")
	pruefe(w.gedaempft() and w.werte.klang == "gedaempft", "Sturmgewehr ist gedämpft")
	pruefe(daempfer.hindernis(sp) == "Schon angebaut", "zweimal geht nicht")
	# ein gedämpfter Schuss weckt einen Zombie in 15 m nicht, ein lauter schon
	var z := _sucher(b, sp, sp.global_position + Vector3(15, 0, 0))
	if z:
		w._abklingen = 0.0
		w._zieh = 0.0
		var vorher := z.zustand
		pruefe(w.schiessen(), "gedämpft geschossen")
		pruefe(z.zustand == vorher and z.aufmerksamkeit < 0.3, "Zombie in 15 m hört den gedämpften Schuss nicht")
		Tarnung.laerm(b.get_tree(), sp.global_position, Tarnung.LAERM_SCHUSS)
		pruefe(z.zustand != vorher or z.aufmerksamkeit >= 0.3, "einen lauten Schuss hört er")
		z.queue_free()
	# Magazin wächst, Laser und Zielfernrohr
	var magazin := _aufsatzkauf(b, "magazin_gross")
	pruefe(magazin.benutzen(sp) and w.magazin.groesse == 45, "großes Magazin: 45 Schuss (%d)" % w.magazin.groesse)
	pruefe(_aufsatzkauf(b, "zielfernrohr").benutzen(sp) and w.werte.fov_visier < 20.0, "Zielfernrohr am Sturmgewehr")
	w.set_process(false)   # sonst nimmt die Waffe das Zielen ohne gedrückte Taste gleich zurück
	w.zielen = 1.0
	pruefe(w.durchs_zielfernrohr(), "beim Zielen sieht man durchs Fernrohr")
	await process_frame
	await process_frame
	pruefe(b.hud._fernrohr.visible, "HUD zeigt den Blick durchs Fernrohr")
	w.zielen = 0.0
	w.set_process(true)
	pruefe(_aufsatzkauf(b, "rotpunkt").benutzen(sp) and not w.hat_aufsatz("zielfernrohr"), "Rotpunkt ersetzt das Fernrohr")
	pruefe(w._anbau.get_child_count() >= 3, "Aufsätze sitzen sichtbar an der Waffe")
	# Pistole: kein Griff, kein Fernrohr
	sp.arsenal.wechseln(1)
	pruefe(not sp.waffe.hat_aufsatz("rotpunkt"), "jede Waffe hat ihre eigenen Aufsätze")
	pruefe(_aufsatzkauf(b, "zielfernrohr").hindernis(sp) == "Nur für Gewehr und Revolver", "kein Zielfernrohr an der Pumpgun")
	# Aufsätze bleiben beim Munitionskauf an der Wand
	sp.arsenal.wechseln(0)
	sp.arsenal.geben(Arsenal.daten("sturmgewehr"))
	pruefe(sp.waffe.hat_aufsatz("schalldaempfer") and sp.waffe.magazin.groesse == 45, "Munition kaufen behält die Aufsätze")


func teste_resonanzkammer(b: Bunker) -> void:
	var k := b.resonanzkammer
	pruefe(k != null and k.wahlen.size() == Resonanz.ARTEN.size(), "Resonanzkammer bietet alle Resonanzen an")
	if k == null:
		return
	pruefe(BunkerPlan.bereich_von(k.global_position) == BunkerPlan.WERKSTATT, "Kammer steht in der Werkstatt")
	var sp := b.spieler
	sp.arsenal.wechseln(0)
	await warte_bis(func(): return sp.waffe.ist_bereit(), 2.0)
	var w := sp.waffe
	var wahl: Resonanzwahl = k.wahlen[0]
	b.konto.gutschrift(60000)
	pruefe(b.licht.strom or wahl.hindernis(sp) == "Kein Strom", "ohne Strom läuft die Kammer nicht (%s)" % wahl.hindernis(sp))
	var strom := k.strom_da
	k.strom_da = func() -> bool: return true   # Strom erst später in teste_strom
	pruefe(wahl.hindernis(sp) == "" and wahl.kosten == 5000 and wahl.text.begins_with("Singularität I für"), "Singularität I kostet 5000 (%s)" % wahl.text)
	var stand := b.konto.stand
	var schaden := w.werte.schaden
	pruefe(wahl.benutzen(sp) and b.konto.stand == stand - 5000, "Singularität gekauft")
	pruefe(w.in_kammer and not w.kann_schiessen(), "Waffe liegt in der Kammer und schießt nicht")
	pruefe(wahl.hindernis(sp) == "Die Kammer arbeitet", "währenddessen kein zweiter Auftrag")
	pruefe(await warte_bis(func(): return not w.in_kammer, Resonanzkammer.DAUER + 2.0), "Waffe kommt zurück")
	pruefe(w.resonanz == "singularitaet" and w.resonanz_stufe == 1 and w.werte.schaden >= schaden * 1.9, "aufgeladen: Singularität I, doppelter Schaden")
	await process_frame
	await process_frame
	pruefe(w.anzeige_name().ends_with("Singularität I") and b.hud._waffen_name.text == w.anzeige_name(), "HUD zeigt den neuen Namen")
	pruefe(w.hat_aufsatz("schalldaempfer"), "Aufsätze bleiben bei der Resonanz")
	wahl.hindernis(sp)
	pruefe(wahl.kosten == 15000 and wahl.text.begins_with("Singularität II"), "danach wird Stufe II angeboten (%s)" % wahl.text)
	# Effekte im Spiel: jede Resonanz an einem Zombie auslösen, ohne Fehler
	var z := _sucher(b, sp, sp.global_position + Vector3(3, 0, 0))
	z.leben = 1.0e7
	var kills_vorher: int = b.regie.statistik.kills   # Blitze und Kristalle können auch einen Zombie der Welle erwischen
	var treffer := {}
	z.verletzt.connect(func(_z, _zone, _m, _t): treffer[w.resonanz] = treffer.get(w.resonanz, 0) + 1)
	Wirkung.immer = true
	for art: String in ["singularitaet", "ueberspannung", "echo", "kristallsaat"]:
		w.resonanz_setzen(art, 3)
		for i in 8:
			w.set_meta(Wirkung.PAUSE_META, 0)
			Wirkung.ausloesen(w, z, 10.0, &"koerper", z.global_position + Vector3(0, 1, 0), Vector3.RIGHT, false)
		await warte(1.6)
		pruefe(treffer.get(art, 0) > 0, "%s macht Schaden (%d Treffer)" % [art, treffer.get(art, 0)])
	Wirkung.immer = false
	w.resonanz_setzen("zeitriss", 3)
	Wirkung.zeitriss(current_scene, z.global_position, Resonanz.zeitriss(3), Color.GOLD)
	await warte(0.5)
	pruefe(float(z.get_meta(Wirkung.ZEITLUPE_META, 1.0)) < 0.5, "im Zeitriss läuft der Zombie langsam")
	z.zeitfeld_setzen(-1, 0.7)
	pruefe(float(z.get_meta(Wirkung.ZEITLUPE_META, 1.0)) < 0.5, "überlappende Felder behalten die stärkere Wirkung")
	z.zeitfeld_setzen(-1, 1.0)
	pruefe(float(z.get_meta(Wirkung.ZEITLUPE_META, 1.0)) < 0.5, "das Ende eines Feldes löscht kein anderes")
	sp.gesundheit.schaden(40.0)
	var vorher := sp.gesundheit.wert
	Wirkung.seelenfaden(current_scene, z.global_position, sp, 14.0, Color.RED)
	pruefe(sp.gesundheit.wert > vorher, "Seelenfaden heilt")
	await warte(Resonanz.zeitriss(3).dauer + 0.5)
	pruefe(not is_instance_valid(z) or not z.has_meta(Wirkung.ZEITLUPE_META), "nach dem Zeitriss wieder normal")
	if is_instance_valid(z):
		z.queue_free()
	w.resonanz_setzen("", 0)
	pruefe(w.anzeige_name() == w.daten.name, "Resonanz lässt sich entfernen")
	b.regie.statistik.kills = kills_vorher   # die Statistik am Ende zählt nur den Kill aus teste_welle
	k.strom_da = strom


func teste_strom(b: Bunker) -> void:
	var hebel: Kaufpunkt = null
	for k in b.get_tree().get_nodes_in_group(Kaufpunkt.GRUPPE):
		if k.text == "Strom einschalten":
			hebel = k
	pruefe(hebel != null and hebel.kosten == 0, "Stromhebel im Generatorraum, kostenlos")
	if hebel == null:
		return
	pruefe(not b.licht.strom, "am Anfang kein Strom")
	var an := [false]
	b.licht.strom_ist_an.connect(func(): an[0] = true)
	pruefe(hebel.benutzen(b.spieler), "Hebel lässt sich ziehen")
	pruefe(b.licht.strom and not hebel.aktiv, "Strom an, Hebel danach aus")
	# im Zeitraffer keine Angriffe (die Welle ist inzwischen mit Spezialgegnern gemischt)
	b.regie.set_physics_process(false)
	for k: Zombie in b.regie.lebend.duplicate():
		k.zurueckziehen()
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return an[0], 6.0), "alle Lampen sind angesprungen")
	Engine.time_scale = 1.0
	b.regie.set_physics_process(true)


## Zombie für die Tarnung: ohne Schaden, schon aus dem Einstieg heraus. Er sucht nach der Witterung.
## Bauteil, Schussspur, Treffer und Tod jeder Resonanz (magie/resonanzoptik.gd, schussspur.gd, resonanztreffer.gd, resonanztod.gd).
func teste_resonanz_aussehen(b: Bunker) -> void:
	var sp := b.spieler
	var w := sp.waffe
	for art: String in Resonanz.ARTEN:
		for stufe in [1, 3]:
			w.resonanz_setzen(art, stufe)
			pruefe(w._optik != null and w._optik.art == art and w._optik.stufe == stufe and w._optik.get_child_count() > 1,
				"%s %d: eigenes Bauteil an der Waffe" % [art, stufe])
			pruefe((w._optik._licht != null) == (stufe == 3), "%s %d: Lichtschein nur auf Stufe III" % [art, stufe])
	await process_frame
	await process_frame
	# Schussspur: jede Resonanz legt Knoten in die Welt, die nach kurzer Zeit wieder weg sind
	var welt := current_scene
	for art: String in Resonanz.ARTEN:
		var vorher := welt.get_child_count()
		Schussspur.zeichnen(welt, art, 3, sp.global_position + Vector3(0, 1.5, 0), sp.global_position + Vector3(0, 1.5, -12), Color.WHITE)
		pruefe(welt.get_child_count() > vorher, "%s zeichnet eine Schussspur" % art)
	# Treffer leuchtet den Zombie auf, tödliche Treffer starten den eigenen Tod
	Wirkung.immer = true
	var kills_vorher: int = b.regie.statistik.kills
	var liegen: Array[Zombie] = []
	for art: String in Resonanz.ARTEN:
		w.resonanz_setzen(art, 3)
		var z := _sucher(b, sp, sp.global_position + Vector3(2.5, 0, 2.5))
		liegen.append(z)
		z.set_physics_process(false)
		await process_frame
		var punkt := z.global_position + Vector3(0, 1, 0)
		Wirkung.ausloesen(w, z, 1.0, &"koerper", punkt, Vector3.RIGHT, false)
		pruefe(z._figur.koerper.material_overlay != null, "%s: Treffer lässt den Zombie aufleuchten" % art)
		z.leben = 1.0
		var tot := z.treffer(10.0, &"koerper", punkt, Vector3.RIGHT)
		Wirkung.ausloesen(w, z, 10.0, &"koerper", punkt, Vector3.RIGHT, tot)
		pruefe(z.has_meta(Resonanztod.TOD_META) and Resonanztod.laufende() > 0, "%s: eigener Tod läuft" % art)
		if art in ["singularitaet", "kristallsaat", "zeitriss"]:
			pruefe(z.is_queued_for_deletion(), "%s: der Zombie wird zur Statue und verschwindet" % art)
		elif art in ["ueberspannung", "seelenfaden"]:
			pruefe(z._figur.koerper.material_override != null, "%s: der Körper verwandelt sich" % art)
	await warte(2.2)
	pruefe(Resonanztod.laufende() == 0, "alle Resonanz-Tode sind nach zwei Sekunden vorbei")
	for z in liegen:
		if is_instance_valid(z):
			z.queue_free()
	Wirkung.immer = false
	w.resonanz_setzen("", 0)
	pruefe(w._optik == null, "ohne Resonanz kein Bauteil")
	b.regie.statistik.kills = kills_vorher


func _sucher(welt: Node3D, sp: Spieler, ort: Vector3) -> Zombie:
	var z := Zombie.new().einrichten({"sorte": ZombieKoerper.VARIANTEN[0], "leben": 500.0, "tempo": 1.6,
		"gang": Wellen.Gang.SCHLURFEN, "schaden": 0.0, "ziel": sp})
	welt.add_child(z)
	z.global_position = ort
	z.reset_physics_interpolation()
	z._aufgetaucht()
	return z


func _spieler_hin(sp: Spieler, ort: Vector3, sichtbarkeit: float, geduckt: bool) -> void:
	sp.global_position = ort
	sp.velocity = Vector3.ZERO
	sp.reset_physics_interpolation()
	sp.kopf.global_position = ort + Vector3(0, Spieler.KOPF_DUCKEN if geduckt else Spieler.KOPF_STEHEN, 0)
	sp.tarnung.sichtbarkeit = sichtbarkeit
	sp.tarnung.duckt = geduckt


func teste_verstecken(b: Bunker) -> void:
	var r := b.regie
	var sp := b.spieler
	r.vorbei = true   # die Regie ruht, damit keine anderen Zombies dazwischenkommen
	for k: Zombie in r.lebend.duplicate():
		k.zurueckziehen()
	await process_frame
	pruefe(b.hud.versteck != null and b.hud.versteck.visible, "HUD zeigt die Tarnung")
	if b.hud.versteck:
		pruefe(b.hud.versteck.size == b.hud.versteck.get_viewport_rect().size, "Tarnungsanzeige füllt das Bild (%s)" % b.hud.versteck.size)
	# Licht im Bunker: unter den Hängelampen der Schachthalle hell, hinten im Lager dunkel
	sp.global_position = BunkerPlan.strecken(Vector3(-4.4, 0.05, 9.0))
	sp.reset_physics_interpolation()
	await warte(0.4)
	var hell := sp.tarnung.licht
	var s_hell := sp.tarnung.sichtbarkeit
	sp.global_position = BunkerPlan.strecken(Vector3(-33.0, 0.05, -5.0))
	sp.reset_physics_interpolation()
	await warte(0.4)
	pruefe(hell > 0.5 and sp.tarnung.licht < hell * 0.2, "Schachthalle hell, Ecke im Lager dunkel (%.2f / %.2f)" % [hell, sp.tarnung.licht])
	pruefe(sp.tarnung.sichtbarkeit < s_hell, "im Dunkeln ist der Spieler schlechter zu sehen")
	# Lichtmesser: eigene Lampe weit außerhalb des Bunkers, eine Wand wirft Schatten
	var lampe := OmniLight3D.new()
	lampe.omni_range = 9.0
	lampe.light_energy = 2.4
	lampe.omni_attenuation = 1.2
	b.add_child(lampe)
	lampe.global_position = Vector3(100, 3, 100)
	var wand := StaticBody3D.new()
	var form := CollisionShape3D.new()
	var kasten := BoxShape3D.new()
	kasten.size = Vector3(6, 4, 0.3)
	form.shape = kasten
	wand.add_child(form)
	b.add_child(wand)
	wand.global_position = Vector3(100, 2, 103)
	await physics_frame
	await physics_frame
	var lm := sp.lichtmesser
	lm.neu_suchen()
	var hoehen := func(x: float, z: float) -> Array[Vector3]:
		return [Vector3(x, 0.5, z), Vector3(x, 1.6, z)]
	var unter := lm.messen(hoehen.call(100.0, 100.0))
	var frei := lm.messen(hoehen.call(100.0, 95.5))
	var schatten := lm.messen(hoehen.call(100.0, 104.5))
	pruefe(unter > frei and frei > 0.05, "unter der Lampe am hellsten (%.2f / %.2f)" % [unter, frei])
	pruefe(schatten < frei * 0.3, "hinter der Wand ist es dunkel (%.2f / %.2f)" % [schatten, frei])
	pruefe(lm.messen(hoehen.call(100.0, 120.0)) == 0.0, "außer Reichweite kein Licht")
	lampe.queue_free()
	wand.queue_free()
	r.vorbei = false
	await process_frame


## Testraum für die Tarnung: ebener Boden (30 × 30 m), eine Mauer (4 m breit, 3 m hoch, bei z = 0), Wegfindung und
## ein Spieler. Unabhängig vom Bunker, damit Umbauten der Map diese Tests nicht berühren.
func _testraum() -> Node3D:
	var raum := Node3D.new()
	raum.name = "Testraum"
	var quelle := NavigationMeshSourceGeometryData3D.new()
	for teil: Array in [[Vector3(0, -0.25, 0), Vector3(30, 0.5, 30)], [Vector3(0, 1.5, 0), Vector3(4, 3, 0.4)]]:
		var ort: Vector3 = teil[0]
		var groesse: Vector3 = teil[1]
		var koerper := StaticBody3D.new()
		var form := CollisionShape3D.new()
		var kasten := BoxShape3D.new()
		kasten.size = groesse
		form.shape = kasten
		koerper.add_child(form)
		koerper.position = ort
		raum.add_child(koerper)
		quelle.add_faces(Bau.quader_flaechen(groesse), Transform3D(Basis.IDENTITY, ort))
	var netz := NavigationMesh.new()
	netz.agent_radius = 0.5
	netz.agent_height = 1.75
	netz.agent_max_climb = 0.25
	netz.cell_size = 0.25
	netz.cell_height = 0.25
	NavigationServer3D.bake_from_source_geometry_data(netz, quelle)
	var region := NavigationRegion3D.new()
	region.navigation_mesh = netz
	raum.add_child(region)
	var sp := Spieler.new()
	sp.name = "Spieler"
	sp.position = Vector3(0, 0.05, 8)
	raum.add_child(sp)
	return raum


func _jagt(z: Zombie) -> bool:
	return z.zustand == Zombie.Zustand.JAGEN or z.zustand == Zombie.Zustand.ANGRIFF


func teste_tarnung_im_testraum() -> void:
	if current_scene:
		current_scene.queue_free()
	for i in 3:
		await process_frame
	var raum := _testraum()
	root.add_child(raum)
	current_scene = raum
	for i in 6:
		await physics_frame
	var sp: Spieler = raum.get_node("Spieler")
	var t := sp.tarnung
	var karte := raum.get_world_3d().navigation_map
	pruefe(NavigationServer3D.map_get_path(karte, Vector3(-8, 0, 3), Vector3(8, 0, -3), true).size() > 1, "Testraum hat Wegfindung")
	# der Test steuert die Sichtbarkeit selbst (headless lässt sich Strg nicht drücken)
	sp.set_process(false)
	Engine.time_scale = 3.0
	var versteckt := Tarnung.berechne(0.0, true, 0.0)
	var sichtbar := Tarnung.berechne(2.0, false, Spieler.TEMPO_GEHEN)
	# 1) Witterung: ein neuer Zombie ohne Spur streift im weiten Umkreis, nicht direkt zum Spieler
	_spieler_hin(sp, Vector3(3.0, 0.05, 8.0), versteckt, true)
	t.neu_wittern()
	var w := _sucher(raum, sp, Vector3(-10.0, 0.05, -10.0))
	pruefe(w.zustand == Zombie.Zustand.SUCHEN and w.such_grund == Zombie.Grund.WITTERUNG, "ohne Sicht auf den Spieler streift der Zombie herum")
	pruefe(w.spur.distance_to(sp.global_position) >= Tarnung.WITTERUNG_WEIT * Tarnung.WITTERUNG_INNEN - 0.1,
		"die Witterung führt nicht direkt zum Spieler (%.1f m)" % w.spur.distance_to(sp.global_position))
	pruefe(t.anzeige(t.uhr) == "Versteckt", "herumstreifende Zombies verraten nichts: Anzeige „Versteckt“")
	w.zurueckziehen()
	# 2) versteckt: ein suchender Zombie läuft in 2,5 m Abstand vorbei
	_spieler_hin(sp, Vector3(3.0, 0.05, 6.0), versteckt, true)
	var z := _sucher(raum, sp, Vector3(-8.0, 0.05, 3.5))
	z.suchen_bei(Vector3(8.0, 0, 3.5), 0)
	pruefe(await warte_bis(func(): return z.global_position.x > 6.5, 30.0), "Zombie läuft an der Stelle vorbei (x = %.1f)" % z.global_position.x)
	pruefe(z.zustand == Zombie.Zustand.SUCHEN and z.aufmerksamkeit < 1.0, "versteckt im Dunkeln: Zombie läuft weiter")
	pruefe(not t.gejagt(t.uhr), "Anzeige zeigt nicht „Entdeckt“")
	# 3) im Licht und in Bewegung: derselbe Zombie entdeckt ihn, sobald er in die Richtung sieht
	t.sichtbarkeit = sichtbar
	z.suchen_bei(z.global_position, 0)   # stehen bleiben …
	await warte(0.3)
	z.rotation.y = atan2(sp.global_position.x - z.global_position.x, sp.global_position.z - z.global_position.z)   # … und hinsehen
	pruefe(await warte_bis(func(): return _jagt(z), 4.0), "sichtbar: Zombie entdeckt den Spieler")
	pruefe(t.anzeige(t.uhr) == Tarnung.ENTDECKT, "Anzeige „Entdeckt“")
	# 4) wieder versteckt und weiter weg: er verliert die Spur, sucht an der letzten Stelle, Anzeige „Gesucht“
	var letzte := sp.global_position
	_spieler_hin(sp, Vector3(-9.0, 0.05, 10.0), versteckt, true)
	pruefe(await warte_bis(func(): return z.zustand == Zombie.Zustand.SUCHEN, Tarnung.VERLIEREN + 3.0), "versteckt: Zombie verliert den Spieler")
	pruefe(z.such_grund == Zombie.Grund.VERLOREN and z.spur.distance_to(letzte) < 6.0, "er sucht dort, wo er ihn zuletzt gesehen hat")
	pruefe(await warte_bis(func(): return t.anzeige(t.uhr) == Tarnung.GESUCHT, 1.0), "Anzeige „Gesucht“ (%s)" % t.anzeige(t.uhr))
	z.zurueckziehen()
	# 5) hinter einer Mauer verliert ein jagender Zombie den Spieler, auch aus der Nähe und wenn der gut zu sehen wäre
	_spieler_hin(sp, Vector3(0.0, 0.05, -1.5), sichtbar, false)
	var m := _sucher(raum, sp, Vector3(0.0, 0.05, 2.0))
	m.entdecken(false)
	m.spur = m.global_position
	pruefe(_jagt(m), "Zombie vor der Mauer jagt")
	pruefe(not m.sieht_frei(m.global_position + Vector3(0, Zombie.AUGEN, 0)), "die Mauer verdeckt den Spieler")
	pruefe(await warte_bis(func(): return m.zustand == Zombie.Zustand.SUCHEN, Tarnung.VERLIEREN + 2.0), "ohne freie Sicht verliert er die Spur (3,5 m durch die Mauer)")
	m.zurueckziehen()
	# 6) direkt daneben hilft kein Schatten, durch die Mauer aber schon
	_spieler_hin(sp, Vector3(-6.0, 0.05, 6.0), versteckt, true)
	var nah := _sucher(raum, sp, Vector3(-6.0, 0.05, 7.4))
	nah.suchen_bei(Vector3(-6.0, 0, 3.0), 0)   # läuft direkt auf das Versteck zu
	pruefe(await warte_bis(func(): return _jagt(nah), 2.0), "direkt neben dem Zombie wird man entdeckt, auch im Dunkeln")
	nah.zurueckziehen()
	_spieler_hin(sp, Vector3(0.0, 0.05, -0.55), versteckt, false)
	var wand := _sucher(raum, sp, Vector3(0.0, 0.05, 0.55))
	wand.suchen_bei(wand.global_position, 0)
	await warte(1.5)
	pruefe(not _jagt(wand), "durch die Mauer bemerkt er niemanden, auch nicht aus 1 m")
	wand.zurueckziehen()
	# 7) wer entdeckt, knurrt: Zombies in der Nähe kommen nachsehen, jagen aber nicht blind mit
	_spieler_hin(sp, Vector3(6.0, 0.05, 9.0), versteckt, true)
	var a := _sucher(raum, sp, Vector3(6.0, 0.05, 5.0))
	var b := _sucher(raum, sp, Vector3(2.0, 0.05, 3.0))
	b.suchen_bei(Vector3(-2.0, 0, 1.0), 0)
	a.entdecken()
	pruefe(_jagt(a), "der erste Zombie jagt")
	pruefe(b.zustand == Zombie.Zustand.SUCHEN and b.alarmiert and b.such_grund == Zombie.Grund.GERAEUSCH, "der zweite hört das Knurren und kommt nachsehen")
	pruefe(b.spur.distance_to(sp.global_position) < 1.0, "er läuft dorthin, wo der erste den Spieler sieht")
	a.zurueckziehen()
	b.zurueckziehen()
	# 8) Lärm: ein Schuss lockt Zombies in Hörweite an, nahe wissen genau Bescheid
	_spieler_hin(sp, Vector3(5.0, 0.05, 9.0), versteckt, true)
	var fern := _sucher(raum, sp, Vector3(-5.5, 0.05, 1.5))
	fern.suchen_bei(Vector3(-6.0, 0, 1.0), 0)
	var dicht := _sucher(raum, sp, Vector3(3.0, 0.05, 6.5))
	dicht.suchen_bei(Vector3(3.0, 0, 4.0), 0)
	await warte(0.3)
	pruefe(fern.zustand == Zombie.Zustand.SUCHEN and dicht.zustand == Zombie.Zustand.SUCHEN, "vor dem Schuss suchen beide")
	Tarnung.laerm(raum.get_tree(), sp.global_position, Tarnung.LAERM_SCHUSS)
	pruefe(_jagt(dicht), "naher Zombie hört genau, wo der Schuss fiel")
	pruefe(fern.zustand == Zombie.Zustand.SUCHEN and fern.alarmiert and fern.spur.distance_to(sp.global_position) < 2.0,
		"fernerer Zombie läuft zum Lärm (%s)" % fern.spur)
	dicht.zurueckziehen()
	pruefe(await warte_bis(func(): return t.anzeige(t.uhr) == Tarnung.GEHOERT, 1.0), "Anzeige „Gehört“ (%s)" % t.anzeige(t.uhr))
	# 9) ein Treffer verrät den Schützen
	fern.suchen_bei(Vector3(-6.0, 0, 1.0), 0)
	fern.treffer(5.0, &"koerper", fern.global_position, Vector3.FORWARD)
	pruefe(_jagt(fern), "getroffen: Zombie weiß, wo der Spieler ist")
	fern.zurueckziehen()
	Engine.time_scale = 1.0
	# Testraum ganz abräumen (samt Wegfindung), bevor das Hauptmenü kommt
	raum.queue_free()
	current_scene = null
	for i in 6:
		await physics_frame


## Skilltree im Bunker: gelernte Stufen kommen bei Leben, Nachladen, Kopfschuss, Sprint, Anzug, Startpunkten und Rohrpost an.
func teste_skilltree_im_bunker(b: Bunker) -> void:
	var sp := b.spieler
	var maximum := sp.gesundheit.maximum
	var laden := sp.nachlade_faktor
	var stand := b.konto.stand
	pruefe(sp.kopfschuss_faktor == 1.0 and sp.sprint_faktor == 1.0 and sp.anzug.plaetze == Anzug.PLAETZE
		and b.rohrpost.sonder_chance == Rohrpost.SONDER_CHANCE, "ohne Skilltree alles wie vorher")
	var baum := Steuerung.skilltree
	baum.stufen = {"zaeh": 2, "ruhige_hand": 3, "schnellgriff": 1, "kriegskasse": 1, "lange_beine": 1, "anzugtasche": 1, "glueckskapsel": 2}
	b._skilltree_anwenden()
	pruefe(is_equal_approx(sp.gesundheit.maximum, maximum + 30.0) and sp.gesundheit.wert == sp.gesundheit.maximum, "Zäh: mehr Leben")
	pruefe(is_equal_approx(sp.nachlade_faktor, laden / 1.08), "Schnellgriff: schneller nachladen")
	pruefe(is_equal_approx(sp.kopfschuss_faktor, 1.3) and is_equal_approx(sp.sprint_faktor, 1.06), "Ruhige Hand und Lange Beine wirken")
	pruefe(sp.anzug.plaetze == Anzug.PLAETZE + 1 and b.konto.stand == stand + 250, "Anzugtasche und Kriegskasse wirken")
	pruefe(is_equal_approx(b.rohrpost.sonder_chance, Rohrpost.SONDER_CHANCE * 1.7), "Glückskapsel: öfter Sonderwaffen")
	baum.stufen = {}
	sp.gesundheit.maximum = maximum
	sp.gesundheit.wert = minf(sp.gesundheit.wert, maximum)
	sp.nachlade_faktor = laden
	sp.kopfschuss_faktor = 1.0
	sp.sprint_faktor = 1.0
	sp.anzug.plaetze = Anzug.PLAETZE
	b.konto.stand = stand
	b.rohrpost.sonder_chance = Rohrpost.SONDER_CHANCE


func teste_rohrpost_und_anzug(b: Bunker) -> void:
	var sp := b.spieler
	var rohr := b.rohrpost
	var station := rohr.stationen[rohr.aktiv]
	pruefe(rohr.stationen.size() >= 3, "Rohrpost hat mehrere Stationen")
	pruefe(station.aktiv and not rohr.stationen[1].aktiv, "eine einzige Station ist aktiv")
	pruefe(BunkerPlan.bereich_von(station.global_position) == station.bereich, "Startstation liegt in der Schachthalle")
	for i in 12:
		pruefe(Rohrpost.ziehen(0.0, i) in Arsenal.SONDER and Rohrpost.ziehen(0.8, i) in Arsenal.ALLE, "Rohrpost zieht aus beiden Pools")
	for i in 12:
		pruefe(Rohrpost.ziehen(0.3, i, 0.5) in Arsenal.SONDER, "höhere Sonderchance (Glückskapsel) greift")
	b.konto.gutschrift(10000)
	var vorher := b.konto.stand
	rohr.zuege = 0
	pruefe(station.benutzen(sp), "Rohrpost zieht gegen Punkte")
	pruefe(not station.benutzen(sp), "laufende Rohrpost nimmt keinen zweiten Auftrag")
	pruefe(await warte_bis(func(): return rohr.angebot != "", 4.0), "Kapsel bietet eine Waffe an")
	var geliefert := rohr.angebot
	pruefe(station.benutzen(sp) and sp.arsenal.hat(Arsenal.daten(geliefert)), "angebotene Waffe kann genommen werden")
	pruefe(b.konto.stand == vorher - Rohrpost.PREIS, "Rohrpost bucht den Preis genau einmal")
	pruefe(rohr.aktiv == 0 and station.aktiv, "nach einem Zug bleibt die Kapsel an ihrer Station")
	# Am Ende ihrer Züge ist die Leitung gestört: Punkte zurück, keine Waffe, Umzug in einen offenen Bereich
	var waffen := sp.arsenal.waffen.size()
	vorher = b.konto.stand
	rohr.zuege = rohr.bleibt - 1
	pruefe(station.benutzen(sp), "letzter Zug an dieser Station startet")
	pruefe(await warte_bis(func(): return rohr.aktiv != 0, Rohrpost.STOERUNG_DAUER + 3.0), "gestörte Kapsel zieht um")
	pruefe(b.konto.stand == vorher, "Störung erstattet den Preis (%d statt %d)" % [b.konto.stand, vorher])
	pruefe(rohr.angebot == "" and sp.arsenal.waffen.size() == waffen, "bei einer Störung kommt keine Waffe")
	pruefe(b.offen.get(rohr.stationen[rohr.aktiv].bereich, false) and not station.aktiv,
		"Kapsel zieht nach mehreren Zügen in einen geöffneten Bereich um")
	var st := b.anzugstation
	pruefe(st != null and st.kaeufe.size() == Anzug.MODULE.size(), "Anzugstation zeigt alle Module in Vitrinen")
	if st == null:
		return
	var vorn := st.global_position + st.global_basis.z * 1.2
	vorn.y = 0.0
	pruefe(BunkerPlan.bereich_von(vorn) == BunkerPlan.GENERATOR, "Anzugstation steht im Generatorraum")
	var nah := NavigationServer3D.map_get_closest_point(b.get_world_3d().navigation_map, vorn)
	pruefe(Vector2(nah.x - vorn.x, nah.z - vorn.z).length() < 0.3, "vor der Anzugstation ist Platz")
	var modul: Modulkauf
	for k in st.kaeufe:
		if k.modul == "rueckenhalfter":
			modul = k
	var stand := b.konto.stand
	pruefe(modul != null and modul.benutzen(sp), "Rückenhalfter an der Vitrine gekauft")
	pruefe(b.konto.stand == stand - int(Anzug.MODULE["rueckenhalfter"][1]), "Vitrine bucht den Modulpreis ab")
	pruefe(modul != null and not modul.benutzen(sp), "Modul kann nur einmal gekauft werden")
	var lampe: StandardMaterial3D = st._lampen["rueckenhalfter"]
	pruefe(lampe.albedo_color.g > 0.9 and lampe.albedo_color.r < 0.5, "Lämpchen der Vitrine zeigt grün")
	for id in Arsenal.SONDER:
		sp.arsenal.geben(Arsenal.daten(id), false)
	sp.arsenal.wechseln(0)
	pruefe(sp.arsenal.waffen.size() == 3 and sp.arsenal.wechseln(2), "drei Waffen können getragen und gewechselt werden")
	sp.modul_einsetzen("panzerplatte")
	pruefe(sp.gesundheit.maximum == Gesundheit.MAX + 30.0, "Panzerplatte vergrößert den Lebensvorrat")
	sp.modul_einsetzen("handschuh")
	pruefe(is_equal_approx(sp.nachlade_faktor, 0.75), "Handschuh verkürzt Nachladen")
	sp.modul_einsetzen("injektor")
	pruefe(sp.anzug.hindernis("restlicht") != "", "vier Module belegen alle Plätze")
	sp.schaden_nehmen(1000.0, sp.global_position)
	pruefe(not sp.tot and not sp.anzug.injektor_bereit and sp.gesundheit.wert > 0.0, "Injektor fängt genau einen tödlichen Treffer ab")


## Lampenschläger im Bunker: schlägt in der Schachthalle eine Lampe kaputt, solange er den Spieler nicht sieht.
func teste_lampenschlaeger(b: Bunker) -> void:
	var sp := b.spieler
	b.regie.set_physics_process(false)
	for k: Zombie in b.regie.lebend.duplicate():
		k.zurueckziehen()
	var halle := Bunker.ebene_von(BunkerPlan.EINGANG)
	var lampe: Light3D = null
	for e in b.licht._netz:
		var l: Light3D = e.licht
		if l.visible and l.light_cull_mask & halle != 0 and BunkerPlan.bereich_von(l.global_position) == BunkerPlan.EINGANG:
			lampe = l
			break
	pruefe(lampe != null, "in der Schachthalle brennt eine Lampe")
	if lampe == null:
		b.regie.set_physics_process(true)
		return
	# Spieler weit weg im Generatorraum, der Lampenschläger ein paar Meter neben der Lampe
	var zurueck := sp.global_position
	sp.global_position = BunkerPlan.strecken(Vector3(24.0, 0.05, -22.0))
	sp.reset_physics_interpolation()
	var karte := b.get_world_3d().navigation_map
	var unter := Vector3(lampe.global_position.x, 0.0, lampe.global_position.z)
	var start := NavigationServer3D.map_get_closest_point(karte, unter + Vector3(4.0, 0, 0))
	var werte := Spezialgegner.werte("lampenschlaeger", {"leben": 500.0, "tempo": 2.0, "gang": Wellen.Gang.TRABEN,
		"schaden": 0.0, "ziel": sp, "sorte": "laborant"})
	var z := Zombie.new().einrichten(werte)
	Spezialgegner.ausstatten(z)
	b.add_child(z)
	z.global_position = start
	z.reset_physics_interpolation()
	z._aufgetaucht()
	var v: Spezialverhalten = z.get_node("Spezial")
	pruefe(v != null and z.spezial == "lampenschlaeger", "Lampenschläger hat sein Verhalten")
	Engine.time_scale = 3.0
	var aus := await warte_bis(func(): return not lampe.visible, 15.0)
	Engine.time_scale = 1.0
	pruefe(aus and v.zerschlagen >= 1, "der Lampenschläger schlägt die Lampe kaputt (Abstand %.1f m)" % Vector2(z.global_position.x - unter.x, z.global_position.z - unter.z).length())
	pruefe(b.licht.lampe_bei(unter, 0.5) != lampe, "eine kaputte Lampe zählt nicht mehr")
	z.zurueckziehen()
	sp.global_position = zurueck
	sp.reset_physics_interpolation()
	b.regie.set_physics_process(true)


## Spezialgegner im Testraum: Horcher (blind, hört weit), Schreier (alarmiert weit), Nachtwache (Lampe), Zerfaller.
func teste_spezialgegner_im_testraum() -> void:
	if current_scene:
		current_scene.queue_free()
	for i in 3:
		await process_frame
	var raum := _testraum()
	root.add_child(raum)
	current_scene = raum
	for i in 6:
		await physics_frame
	var sp: Spieler = raum.get_node("Spieler")
	sp.set_process(false)   # die Sichtbarkeit setzt der Test selbst
	sp.tarnung.sichtbarkeit = 1.0
	# 1) Horcher sieht nichts, ein normaler Zombie daneben schon
	var horcher := _spezial(raum, sp, "horcher", Vector3(5, 0.05, 8))
	var normal := _spezial(raum, sp, "", Vector3(-5, 0.05, 8))
	# beide stehen still und schauen zum Spieler; zwei Sekunden lang Blicke werfen
	await physics_frame
	for i in 10:
		for z in [horcher, normal]:
			z.rotation.y = atan2(sp.global_position.x - z.global_position.x, sp.global_position.z - z.global_position.z)
			if not _jagt(z):
				z._wahrnehmung(Zombie.WAHRNEHMEN_TAKT)
	pruefe(_jagt(normal), "ein normaler Zombie sieht den Spieler in 5 m")
	pruefe(not _jagt(horcher) and horcher.aufmerksamkeit == 0.0, "der Horcher ist blind")
	# … hört aber Schritte aus doppelter Entfernung
	var leise := _spezial(raum, sp, "", Vector3(10, 0.05, -8))
	var ohr := _spezial(raum, sp, "horcher", Vector3(-10, 0.05, -8))
	Tarnung.laerm(self, Vector3(0, 0, -8), Tarnung.LAERM_GEHEN)
	pruefe(ohr.alarmiert and ohr.such_grund == Zombie.Grund.GERAEUSCH, "der Horcher hört Schritte in 10 m")
	pruefe(not leise.alarmiert, "ein normaler Zombie hört sie dort nicht")
	for z in [horcher, normal, leise, ohr]:
		z.zurueckziehen()
	# 2) Schreier: wer ihn hört, kommt aus 25 m nachsehen
	sp.tarnung.sichtbarkeit = 0.0
	var fern := _spezial(raum, sp, "", Vector3(-12, 0.05, -12))
	var knurrer := _spezial(raum, sp, "", Vector3(12, 0.05, 10))
	knurrer.entdecken()
	pruefe(not fern.alarmiert, "normales Knurren reicht keine 25 m weit")
	var schreier := _spezial(raum, sp, "schreier", Vector3(12, 0.05, 9))
	schreier.entdecken()
	pruefe(fern.alarmiert, "den Schreier hört man auch in 25 m")
	await warte(0.4)
	pruefe(schreier._stimme.pitch_scale > 1.5, "der Schreier schreit")
	for z in [fern, knurrer, schreier]:
		z.zurueckziehen()
	# 3) Nachtwache: ihre Lampe macht den Spieler sichtbar
	var messpunkte: Array[Vector3] = [sp.global_position + Vector3(0, 0.5, 0), sp.global_position + Vector3(0, 1.5, 0)]
	sp.lichtmesser.neu_suchen()
	var dunkel := sp.lichtmesser.messen(messpunkte)
	var wache := _spezial(raum, sp, "nachtwache", Vector3(0, 0.05, 13))
	wache.rotation.y = PI
	await warte(0.4)
	var v: Spezialverhalten = wache.get_node("Spezial")
	pruefe(v.lampe != null and v.lampe.visible, "die Nachtwache trägt eine Lampe")
	sp.lichtmesser.neu_suchen()
	var hell := sp.lichtmesser.messen(messpunkte)
	pruefe(hell > dunkel + 0.05, "im Lichtkegel ist der Spieler heller (%.2f → %.2f)" % [dunkel, hell])
	wache.zurueckziehen()
	# 4) Zerfaller: zerfällt in drei kleine, die sofort jagen
	var dick := _spezial(raum, sp, "zerfaller", Vector3(0, 0.05, 3.5))
	pruefe(dick.groesse > 1.0, "der Zerfaller ist größer")
	var kinder: Array[Zombie] = []
	dick.nachwuchs.connect(func(k: Zombie): kinder.append(k))
	dick.treffer(10000.0, &"koerper", dick.global_position, Vector3.FORWARD)
	await warte(0.3)
	pruefe(kinder.size() == Spezialgegner.SPLITTER, "der Zerfaller zerfällt in %d (%d)" % [Spezialgegner.SPLITTER, kinder.size()])
	pruefe(kinder.all(func(k: Zombie): return is_instance_valid(k) and k.sorte == "splitter" and k.groesse < 1.0 and _jagt(k)),
		"die Splitter sind klein und jagen sofort")
	for k in kinder:
		if is_instance_valid(k):
			k.zurueckziehen()
	await warte(0.3)
	raum.queue_free()
	current_scene = null
	for i in 6:
		await physics_frame


## Zombie einer Art (oder normal) ohne Schaden, schon aus dem Einstieg heraus; er bewegt sich erst, wenn der Test es will.
func _spezial(welt: Node3D, sp: Spieler, art: String, ort: Vector3) -> Zombie:
	var werte := {"sorte": ZombieKoerper.VARIANTEN[0], "leben": 200.0, "tempo": 1.0, "gang": Wellen.Gang.SCHLURFEN,
		"schaden": 0.0, "ziel": sp}
	if art != "":
		werte = Spezialgegner.werte(art, werte)
	var z := Zombie.new().einrichten(werte)
	Spezialgegner.ausstatten(z)
	welt.add_child(z)
	z.global_position = ort
	z.reset_physics_interpolation()
	z._aufgetaucht()
	z.set_physics_process(false)
	return z


func teste_tod(b: Bunker) -> void:
	var ende := [{}]
	b.regie.partie_vorbei.connect(func(s): ende[0] = s)
	b.spieler.schaden_nehmen(1000.0, b.spieler.global_position + Vector3.FORWARD)
	pruefe(b.spieler.tot, "Spieler stirbt")
	pruefe(b.regie.vorbei and not ende[0].is_empty(), "Partie ist vorbei")
	pruefe(ende[0].get("welle", 0) == 1 and ende[0].get("kills", 0) == 1, "Statistik am Ende (%s)" % [ende[0]])
	pruefe(not b.spieler.waffe.schiessen(), "Tote schießen nicht")
	b.spieler.schaden_nehmen(10.0, Vector3.ZERO)
	pruefe(b.spieler.gesundheit.wert == 0.0, "Tote nehmen keinen Schaden mehr")
	pruefe(ende[0].has("splitter") and Steuerung.skilltree.beste_welle == 1, "Partie wird für den Skilltree abgerechnet")
	await warte(0.5)
	pruefe(b.hud._ende.visible, "Endbildschirm erscheint")
	pruefe(b.hud._ende_text.text.contains("Kernsplitter"), "Endbildschirm nennt die Kernsplitter")


# --- Hauptmenü und Zombie-Grube ------------------------------------------------------------------

func teste_menue() -> void:
	pruefe(ProjectSettings.get_setting("application/run/main_scene") == Steuerung.MENUE, "Spiel startet im Hauptmenü")
	Steuerung.zum_menue()
	await warte_bis(func(): return current_scene is Hauptmenue and current_scene.is_node_ready(), 10.0)
	var m := current_scene as Hauptmenue
	pruefe(m != null, "Hauptmenü lädt")
	if m == null:
		return
	pruefe(not paused, "im Menü ist nichts pausiert")
	pruefe(Steuerung.im_menue(), "Steuerung erkennt das Menü")
	pruefe(m.eintraege.size() == 4, "Bunker, Run, Grube und Schießstand zur Wahl")
	pruefe(m.figur != null and m.figur.anim != null and m.figur.anim.is_playing(), "Blockmann im Menü bewegt sich")
	# Skilltree-Seite: drei Spalten mit allen Knoten, Klick lernt die nächste Stufe
	var seite := Skillmenue.new()
	seite.menue = m
	m.add_child(seite)
	await process_frame
	pruefe(seite.knoepfe.size() == Skilltree.KNOTEN.size(), "Skilltree-Seite zeigt alle Knoten")
	Steuerung.skilltree.splitter = 3
	pruefe(seite.lernen("ruhige_hand") and Steuerung.skilltree.stufe("ruhige_hand") == 1, "Klick auf einen Knoten lernt eine Stufe")
	pruefe(not seite.lernen("ruhige_hand") and seite._stand.text.contains("0"), "ohne Splitter geht nichts mehr")
	seite.queue_free()
	Steuerung.skilltree.zuruecksetzen()
	var vorher := Steuerung.schwierigkeit
	m.stufen[2].pressed.emit()
	pruefe(Steuerung.schwierigkeit == 2, "Schwierigkeit im Menü wählbar")
	Steuerung.setze_schwierigkeit(vorher)
	# Startwaffe: Knöpfe blättern durch alle Waffen; die Wahl gilt in jeder Map
	var waffe_vorher := Steuerung.startwaffe
	Steuerung.startwaffe = Arsenal.START
	m.waffe_waehlen(0)
	pruefe(m.startwahl.text == "Dienstpistole", "Menü zeigt die Startwaffe")
	m.startwahl.pressed.emit()
	pruefe(Steuerung.startwaffe == Arsenal.ALLE[1] and m.startwahl.text == Arsenal.daten(Arsenal.ALLE[1]).name, "Klick nimmt die nächste Waffe")
	m.waffe_waehlen(-2)
	var startwaffen := Arsenal.startwahl(Steuerung.frei)
	pruefe(Steuerung.startwaffe == startwaffen[-1], "vor der ersten kommt die letzte Waffe")
	var gesehen := {}
	for i in startwaffen.size():
		m.waffe_waehlen(1)
		gesehen[Steuerung.startwaffe] = true
	pruefe(gesehen.size() == startwaffen.size(), "alle Waffen des Modus sind als Startwaffe wählbar")
	await teste_waffeneditor(m)
	while Steuerung.startwaffe != "pumpgun":
		m.waffe_waehlen(1)
	Steuerung.modus = Steuerung.RUN
	m.eintraege[2].pressed.emit()
	pruefe(Steuerung.modus == Steuerung.WELLEN, "Maps außer dem Run setzen den Modus zurück")
	await warte_bis(func(): return current_scene is Grube and current_scene.is_node_ready(), 20.0)
	var g := current_scene as Grube
	pruefe(g != null, "Knopf startet die Zombie-Grube")
	if g:
		pruefe(not Steuerung.im_menue(), "in der Grube gilt wieder die Spielsteuerung")
		pruefe(g.spieler.waffe.daten.name == "Pumpgun", "Startwaffe aus dem Menü (%s)" % g.spieler.waffe.daten.name)
		var w := g.spieler.waffe
		pruefe(w.hat_aufsatz("griff") and w.hat_aufsatz("schalldaempfer") and w.resonanz == "seelenfaden" and w.resonanz_stufe == 2,
			"freier Modus: Pumpgun spawnt mit Ausrüstung aus dem Editor (%s, %s %d)" % [w.aufsaetze, w.resonanz, w.resonanz_stufe])
		pruefe(w.magazin.inhalt == w.magazin.groesse and w.werte.schaden > w.daten.schaden, "freier Modus: voll geladen und verstärkt")
		pruefe(g.hud._waffen_name.text.contains("Seelenfaden"), "HUD zeigt die Resonanz der Startwaffe")
		await teste_grube(g)
	Steuerung.setze_startwaffe(waffe_vorher)


## Waffeneditor: Waffe wählen, Plätze und Resonanz durchblättern, Vorschau zeigt alles, Modus-Schalter.
func teste_waffeneditor(m: Hauptmenue) -> void:
	pruefe(m.frei_knopf.button_pressed == Steuerung.frei and m.normal_knopf.button_pressed != Steuerung.frei, "Schalter Frei/Normal zeigt den Modus")
	m.anpassen.pressed.emit()
	await process_frame
	var ed := m.editor
	pruefe(ed != null and ed.is_inside_tree(), "„Anpassen“ öffnet den Waffeneditor")
	if ed == null:
		return
	pruefe(ed.get_index() < m._schalter.get_index(), "Schalter bleibt über dem Editor sichtbar")
	pruefe(ed.vorschau != null and ed.vorschau.daten.name == Steuerung.startwaffe_daten().name, "Editor zeigt die Startwaffe in 3D")
	# alle Waffen aus Arsenal.ALLE (neue kommen von selbst dazu)
	var gesehen := {}
	var startwaffen := Arsenal.startwahl(Steuerung.frei)
	for i in startwaffen.size():
		ed.waffe_waehlen(1)
		gesehen[ed.kennung] = true
		pruefe(Steuerung.startwaffe == ed.kennung and ed.waffen_name.text == ed.vorschau.daten.name, "Editor: Waffe %s wird Startwaffe" % ed.kennung)
	pruefe(gesehen.size() == startwaffen.size(), "Editor blättert durch alle Waffen")
	m.frei_knopf.pressed.emit()
	for i in Arsenal.startwahl(true).size():
		if ed.kennung == "bohrkopf":
			break
		ed.waffe_waehlen(1)
	pruefe(not ed._aufsatzgruppe.visible and ed.vorschau.daten.name == "Bohrkopf", "Sonderwaffe im Freien Modus mit eigener Vorschau")
	m.normal_knopf.pressed.emit()
	pruefe(ed.kennung == Arsenal.START and Steuerung.startwaffe == Arsenal.START, "Normal-Modus ersetzt die ausgewählte Sonderwaffe")
	m.frei_knopf.pressed.emit()
	while ed.kennung != "pumpgun":
		ed.waffe_waehlen(1)
	ed.alles_abnehmen()
	pruefe(ed.reihen.optik.disabled and ed.reihen.optik.text == "passt nicht" or not ed.reihen.optik.disabled, "Editor: Platz ohne Auswahl ist gesperrt")
	pruefe(ed.reihen.schaft.text == "—", "Editor: leerer Platz zeigt einen Strich")
	ed.reihen.unterlauf.pressed.emit()
	pruefe(ed.reihen.unterlauf.text == "Griff" and ed.vorschau.hat_aufsatz("griff"), "Editor: Griff an der Vorschau")
	(ed.reihen.lauf.get_parent().get_child(3) as Button).pressed.emit()
	pruefe(ed.vorschau.hat_aufsatz("schalldaempfer") and ed.vorschau.gedaempft(), "Editor: Schalldämpfer an der Vorschau")
	pruefe(ed.vorschau._anbau.get_child_count() >= 2, "Editor: Aufsätze sind an der Vorschau zu sehen")
	ed.resonanz_waehlen(-1)
	pruefe(ed.eintrag.resonanz == Resonanz.ARTEN.keys()[-1] and ed.eintrag.stufe == 1, "Editor: Resonanz rückwärts, Stufe I")
	while ed.eintrag.resonanz != "seelenfaden":
		ed.resonanz_waehlen(1)
	ed.stufen[1].pressed.emit()
	pruefe(ed.vorschau.resonanz == "seelenfaden" and ed.vorschau.resonanz_stufe == 2 and ed.stufen[1].button_pressed, "Editor: Seelenfaden II an der Vorschau")
	pruefe(ed.resonanz_knopf.text == "Seelenfaden", "Editor: Name der Resonanz")
	pruefe(ed._werte_zeilen.schaden[1].text.begins_with("+"), "Editor: Werte zeigen den Gewinn an Schaden")
	var e := Steuerung.ausruestung_von("pumpgun")
	pruefe(e.aufsaetze.has("griff") and e.resonanz == "seelenfaden" and e.stufe == 2, "Editor: Ausrüstung ist gespeichert")
	# Modus: Normal blendet einen Hinweis ein, Frei nicht
	m.normal_knopf.pressed.emit()
	pruefe(not Steuerung.frei and ed._modus_hinweis.visible and m.normal_knopf.button_pressed and not m.frei_knopf.button_pressed, "Schalter auf Normal")
	m.frei_knopf.pressed.emit()
	pruefe(Steuerung.frei and not ed._modus_hinweis.visible, "Schalter auf Frei")
	ed.fertig.pressed.emit()
	await process_frame
	pruefe(m.editor == null and m.startwahl.text == "Pumpgun", "Fertig schließt den Editor, Menü zeigt die Waffe")
	pruefe(m._ausruestung_text.text.contains("Griff") and m._ausruestung_text.text.contains("Seelenfaden II"), "Menü zeigt die Ausrüstung")
	# Normal: nackte Waffe beim Spawn
	Steuerung.frei = false
	var sp := Spieler.new()
	sp.start_waffe = Arsenal.daten("pumpgun")
	root.add_child(sp)
	pruefe(sp.waffe.aufsaetze.is_empty() and sp.waffe.resonanz == "", "Normal: Pumpgun spawnt nackt")
	sp.free()
	Steuerung.frei = true


func teste_grube(g: Grube) -> void:
	pruefe(await warte_bis(g.navigation_bereit, 60.0), "Navigationsnetz der Grube wird gebacken")
	pruefe(g.einstiege.size() == 10, "zehn Einstiege in der Grube (%d)" % g.einstiege.size())
	var sp := g.spieler
	pruefe(sp.global_position.distance_to(Grube.START) < 0.5, "Spieler startet auf der Galerie")
	# Galerie, Steg und Kanzel liegen für die Wegfindung außer Reichweite
	var karte := g.get_world_3d().navigation_map
	await warte_bis(func(): return NavigationServer3D.map_get_closest_point(karte, Grube.START) != Vector3.ZERO, 10.0)
	for ort in [Grube.START, Vector3(0, 0, -10), Vector3(0, 0, -19)]:
		var nah := NavigationServer3D.map_get_closest_point(karte, ort)
		pruefe(nah.y < -Grube.TIEFE + 1.0, "Zombies kommen nicht nach oben (%s → %s)" % [ort, nah])
	# Geländer: hält den Spieler, lässt Schüsse durch
	await physics_frame
	var raum := g.get_world_3d().direct_space_state
	var quer := PhysicsRayQueryParameters3D.create(Vector3(5, 1.2, 2.5), Vector3(5, 1.2, -1.0), Spieler.EBENE_SPERRE)
	pruefe(not raum.intersect_ray(quer).is_empty(), "unsichtbare Sperre am Geländer")
	var schuss := PhysicsRayQueryParameters3D.create(Vector3(5, 1.2, 2.5), Vector3(5, -2.0, -4.0), Waffe.MASKE_SCHUSS)
	schuss.collide_with_areas = true
	pruefe(raum.intersect_ray(schuss).is_empty(), "Schüsse gehen über das Geländer in die Grube")
	pruefe(sp.test_move(Transform3D(Basis.IDENTITY, Vector3(5, 0.05, 2.0)), Vector3(0, 0, -2.0)), "Spieler kann nicht in die Grube fallen")
	pruefe(sp.test_move(Transform3D(Basis.IDENTITY, Vector3(0, 0.05, -10.0)), Vector3(2.0, 0, 0)), "Steg hat Sperren an der Seite")
	pruefe(not sp.test_move(Transform3D(Basis.IDENTITY, Vector3(0, 0.05, 2.0)), Vector3(0, 0, -6.0)), "über den Steg geht es zur Kanzel")
	# Zombies tauchen auf, sind harmlos und bleiben unten
	var b := g.bude
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return b.lebend.size() >= 2, 15.0), "Zombies kommen in die Grube (%d)" % b.lebend.size())
	if b.lebend.is_empty():
		Engine.time_scale = 1.0
		return
	var erster: Zombie = b.lebend[0]
	pruefe(erster.harmlos and erster.schaden == 0.0, "Zombies in der Grube sind harmlos")
	pruefe(await warte_bis(func(): return b.lebend.size() >= Schiessbude.START_ANZAHL, 30.0),
		"%d Zombies gleichzeitig in der Grube (%d)" % [Schiessbude.START_ANZAHL, b.lebend.size()])
	# sie laufen bis ein paar Meter vor den Spieler und bleiben dort stehen
	var nah_genug := Zombie.HALT_HARMLOS.y + 2.0
	var vorne := func() -> Zombie:
		for k in b.lebend:
			var weg := Vector2(k.global_position.x - sp.global_position.x, k.global_position.z - sp.global_position.z)
			if k.zustand == Zombie.Zustand.JAGEN and weg.length() < nah_genug:
				return k
		return null
	pruefe(await warte_bis(func(): return vorne.call() != null and b.lebend.size() >= 3, 45.0), "Zombies kommen vor den Spieler")
	var z: Zombie = vorne.call()
	if z == null:
		Engine.time_scale = 1.0
		return
	pruefe(await warte_bis(func(): return z._steht, 10.0), "vorne bleibt er stehen und greift ins Leere")
	pruefe(b.lebend.all(func(k: Zombie): return k.global_position.y < -Grube.TIEFE + 0.5), "alle Zombies bleiben unten in der Grube")
	# selbst direkt neben dem Spieler schlägt er nicht zu
	var leben := sp.gesundheit.wert
	z.global_position = sp.global_position + Vector3(0, 0, -1.0)
	z.reset_physics_interpolation()
	await warte(3.0)
	pruefe(sp.gesundheit.wert == leben and z.zustand != Zombie.Zustand.ANGRIFF, "kein Körperkontakt: Spieler bleibt unverletzt")
	Engine.time_scale = 1.0
	# Wertung: Treffer, Kopfschuss-Kill, Kopf fliegt
	var w := b.wertung
	pruefe(z.treffer(5.0, &"brust", z.global_position, Vector3.FORWARD) == false, "leichter Treffer")
	pruefe(z.treffer(1000.0, &"kopf", z.global_position, Vector3.FORWARD), "Kopfschuss tötet")
	pruefe(w.kills == 1 and w.kopfschuesse == 1 and w.serie == 1, "Wertung zählt Kill und Kopfschuss")
	pruefe(w.punkte == 2 * Wertung.TREFFER + Wertung.KOPF_KILL, "Punkte für Treffer und Kopfschuss (%d)" % w.punkte)
	pruefe(g.find_children("Kopf*", "RigidBody3D", false, false).size() == 1, "Kopf fliegt in der Grube")
	pruefe(not b.lebend.has(z), "toter Zombie zählt nicht mehr")
	# ein echter Schuss in die Decke: zählt als Fehlschuss, Munition geht nie aus
	w.schuss()   # die Treffer oben gehörten zu einem Schuss
	pruefe(w.serie == 1, "Schuss mit Treffer hält die Serie")
	sp.waffe.kamera.global_rotation = Vector3(deg_to_rad(80.0), 0, 0)
	var schuesse := w.schuesse
	pruefe(sp.waffe.schiessen(), "Waffe schießt")
	pruefe(w.schuesse == schuesse + 1 and w.serie == 0, "Fehlschuss zählt und beendet die Serie")
	sp.waffe.magazin.reserve = 0
	await warte(0.2)
	pruefe(sp.waffe.munition_voll(), "Munition geht in der Grube nie aus (%d)" % sp.waffe.magazin.reserve)
	# mit der Zeit kommen mehr Zombies auf einmal
	var anfang := b.soll_anzahl()
	b.zeit += Schiessbude.MEHR_ALLE * 3.0
	pruefe(b.soll_anzahl() == anfang + 3, "nach einer Minute drei Zombies mehr")
	b.zeit = 1.0e6
	pruefe(b.soll_anzahl() == Schiessbude.MAX_ANZAHL, "höchstens %d auf einmal" % Schiessbude.MAX_ANZAHL)
	pruefe(g.hud._statistik.visible and g.hud._punkte.visible, "HUD zeigt Punkte und Statistik")
	# Waffenwand hinter dem Start: alles umsonst, Munition geht bei keiner Waffe aus
	pruefe(g.waffenwand.size() == Arsenal.ALLE.size(), "Waffenwand mit allen Waffen (%d)" % g.waffenwand.size())
	var ak: Wandkauf = null
	for t in g.waffenwand:
		pruefe(absf(t.global_position.z - Grube.HINTEN) < 0.2 and absf(t.global_position.x) < Grube.BREITE / 2.0 - 1.0, "%s hängt an der Rückwand" % t.waffe.name)
		if Arsenal.kennung(t.waffe) == "sturmgewehr":
			ak = t
	if ak:
		pruefe(ak.kosten == 0 and ak.benutzen(sp), "Sturmgewehr von der Waffenwand genommen")
		pruefe(sp.arsenal.waffen.size() == 2 and sp.waffe.daten.name == "Sturmgewehr", "Sturmgewehr in der Hand, Pumpgun im zweiten Platz")
		for x in sp.arsenal.waffen:
			x.magazin.reserve = 0
		await warte(0.2)
		pruefe(sp.arsenal.waffen.all(func(x: Waffe): return x.munition_voll()), "Munition geht bei beiden Waffen nie aus")
		var vorher_schuesse := w.schuesse
		await warte_bis(func(): return sp.waffe.ist_bereit(), 2.0)
		pruefe(sp.waffe.schiessen() and w.schuesse == vorher_schuesse + 1, "Schüsse der neuen Waffe zählen in der Wertung")


# --- Run-Modus -------------------------------------------------------------------------------------

## Ein Run im Zeitraffer: gesperrte Schotte, Lager halten, Kartenwahl, Proben im Labor, Kräfte der Karten, Munitionskiste,
## das Reaktorwesen (Stampfer, Ansturm, Helfer) und der Sieg mit Kernsplittern.
func teste_run() -> void:
	Steuerung.modus = Steuerung.RUN
	change_scene_to_file("res://maps/bunker/bunker.tscn")
	await warte_bis(func(): return current_scene is Bunker and current_scene.is_node_ready(), 20.0)
	Steuerung.modus = Steuerung.WELLEN
	var b := current_scene as Bunker
	pruefe(b != null and b.regie is RunRegie, "Run startet den Bunker mit der Run-Regie")
	if b == null or not b.regie is RunRegie:
		return
	var r := b.regie as RunRegie
	var sp := b.spieler
	sp.gesundheit.maximum = 1.0e9   # unverwundbar: im Zeitraffer laufen Zombies schneller heran
	sp.gesundheit.wert = 1.0e9
	pruefe(await warte_bis(b.navigation_bereit, 60.0), "Navigationsnetz im Run")
	pruefe(not b.hud._welle.visible and b.hud.find_children("*", "RunAnzeige", true, false).size() == 1, "HUD zeigt Abschnitte statt Welle")
	# Schotte: der Weg öffnet sich nur durch den Run, Nebenräume kann man kaufen
	b.konto.gutschrift(5000)
	var labor := r._schott(BunkerPlan.LAGER, BunkerPlan.LABOR)
	pruefe(labor != null and not labor.kaufpunkt.benutzen(sp), "Schott ins Labor lässt sich nicht kaufen")
	pruefe(labor.kaufpunkt.hindernis(sp).contains("Lager"), "Kaufhinweis sagt, wann es aufgeht (%s)" % labor.kaufpunkt.hindernis(sp))
	pruefe(not r._schott(BunkerPlan.GENERATOR, BunkerPlan.REAKTOR).kaufpunkt.benutzen(sp), "Schott vom Generator zum Reaktor bleibt zu")
	pruefe(r._schott(BunkerPlan.EINGANG, BunkerPlan.KANTINE).kaufpunkt.hindernis(sp) == "", "Nebenräume kann man weiter kaufen")
	# Kühlschränke im Labor
	var volle := r.schraenke.filter(func(s: Probenschrank) -> bool: return s.voll)
	pruefe(r.schraenke.size() == RunRegie.SCHRAENKE_ROH.size() and volle.size() == int(Run.abschnitt(1).menge), "%d Kühlschränke, %d mit Probe" % [r.schraenke.size(), volle.size()])
	for s in r.schraenke:
		pruefe(BunkerPlan.bereich_von(s.global_position) == BunkerPlan.LABOR, "Kühlschrank steht im Labor (%s)" % [s.global_position])
	# Start: das Schott zum Lager fährt von selbst hoch, dann Wellen
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return b.offen.get(BunkerPlan.LAGER, false), Run.START_PAUSE + Schott.DAUER + 3.0), "Schott zum Lager öffnet sich von selbst")
	pruefe(r.phase == RunRegie.Phase.LAGER and r.abschnitt == 0, "Abschnitt 1: Lager")
	r._pause = 0.0
	r.welle = int(Run.abschnitt(0).menge) - 1   # gleich zur letzten Welle
	pruefe(await warte_bis(func(): return r.welle == int(Run.abschnitt(0).menge) and r.laeuft, 3.0), "letzte Welle im Lager beginnt")
	pruefe(r.ziel_text().contains("Welle 4 von 4"), "Ziel zeigt die Welle (%s)" % r.ziel_text())
	pruefe(await warte_bis(func(): return not r.lebend.is_empty(), 10.0), "Zombies kommen im Lager")
	await _alle_erledigen(r)
	pruefe(await warte_bis(func(): return r.phase == RunRegie.Phase.KARTEN, 5.0), "Lager gehalten: Kartenwahl")
	pruefe(r.abschnitte_geschafft == 1 and r.kartenwahl != null and r.kartenwahl.knoepfe.size() == Run.KARTEN, "drei Karten zur Wahl")
	pruefe(not r.laeuft and r.lebend.is_empty(), "während der Wahl kommt kein Zombie")
	sp.waffe.magazin.reserve = 0
	await _karte_nehmen(b, r, 0)
	pruefe(sp.waffe.magazin.reserve > 0, "nach der Karte sind alle Waffen voll")
	pruefe(r.phase == RunRegie.Phase.LABOR and r.abschnitt == 1, "Abschnitt 2: Labor")
	pruefe(await warte_bis(func(): return b.offen.get(BunkerPlan.LABOR, false), Schott.DAUER + 2.0), "Schott ins Labor öffnet sich")
	# Labor: im Labor rücken Zombies ohne Pause nach
	sp.global_position = BunkerPlan.strecken(Vector3(-25, 0.05, -23))
	sp.reset_physics_interpolation()
	pruefe(await warte_bis(func(): return not r.lebend.is_empty(), 6.0), "im Labor rücken Zombies nach")
	# Kräfte der Karten wirken bei Treffern und Kills
	await teste_run_kraefte(b, r)
	# Proben bergen
	volle = r.schraenke.filter(func(s: Probenschrank) -> bool: return s.voll)
	var erster: Probenschrank = volle[0]
	var extra := r._extra
	pruefe(erster.benutzen(sp), "Probe lässt sich bergen")
	pruefe(r.proben == 1 and r.welle == Run.labor_welle(1) and r._extra == extra + Run.PROBE_ALARM, "Probe zählt, Labor wird härter, Alarm lockt mehr an")
	pruefe(not erster.benutzen(sp) and not erster.voll, "leerer Kühlschrank gibt nichts mehr")
	for s: Probenschrank in volle.slice(1):
		s.benutzen(sp)
	pruefe(r.proben == int(Run.abschnitt(1).menge) and r.phase == RunRegie.Phase.AUFRAEUMEN, "alle Proben geborgen: aufräumen")
	pruefe(r._extra == 0, "danach kommt kein Nachschub mehr")
	await _alle_erledigen(r)
	pruefe(await warte_bis(func(): return r.phase == RunRegie.Phase.KARTEN, 5.0), "Labor geschafft: Kartenwahl")
	await _karte_nehmen(b, r, 1)
	pruefe(r.phase == RunRegie.Phase.REAKTOR and r.abschnitt == 2 and r.munitionskiste.aktiv, "Abschnitt 3: Reaktorhalle")
	pruefe(await warte_bis(func(): return b.offen.get(BunkerPlan.REAKTOR, false), Schott.DAUER + 2.0), "Schott zum Reaktor öffnet sich")
	await warte(1.0)
	pruefe(r.boss == null and r.lebend.is_empty(), "vor der Halle ist es ruhig")
	# Munitionskiste in der Halle
	sp.waffe.magazin.reserve = 0
	pruefe(r.munitionskiste.benutzen(sp) and sp.waffe.magazin.reserve > 0, "Munitionskiste füllt auf")
	sp.waffe.magazin.reserve = 0
	pruefe(not r.munitionskiste.benutzen(sp) and r.munitionskiste.hindernis(sp).contains("bereit"), "Munitionskiste braucht eine Pause")
	await teste_reaktorwesen(b, r)
	Engine.time_scale = 1.0


func _alle_erledigen(r: Regie) -> void:
	r.zu_spawnen = 0
	for i in 3:
		for z: Zombie in r.lebend.duplicate():
			if is_instance_valid(z) and not z.ist_tot():
				z.treffer(z.leben + 1.0, &"koerper", z.global_position, Vector3.FORWARD)
		await physics_frame


## Nimmt die Karte i und prüft, dass sie wirkt.
func _karte_nehmen(b: Bunker, r: RunRegie, i: int) -> void:
	var sp := b.spieler
	var k: Dictionary = r.karten[i]
	var stand := b.konto.stand
	var kopf := sp.kopfschuss_faktor
	r.kartenwahl.waehlen(i)
	await process_frame
	var wirkt := false
	match String(k.art):
		"kraft":
			wirkt = r.kraefte.has(k.id) and (k.id != "kopfjaeger" or sp.kopfschuss_faktor > kopf)
		"aufsatz":
			wirkt = sp.waffe.hat_aufsatz(k.wert)
		"modul":
			wirkt = sp.anzug.hat(k.wert)
		"resonanz":
			wirkt = sp.waffe.resonanz == k.wert[0] and sp.waffe.resonanz_stufe == k.wert[1]
		"punkte":
			wirkt = b.konto.stand == stand + int(k.wert)
	pruefe(wirkt, "Karte %s wirkt (%s)" % [k.name, k.text])
	pruefe(r.kartenwahl == null and not is_instance_valid(b.find_child("Kartenwahl*", false, false)), "Kartenwahl ist wieder zu")


## Kopfgeld, Blutdurst und Kettenreaktion an echten Zombies im Labor.
func teste_run_kraefte(b: Bunker, r: RunRegie) -> void:
	for id in ["kopfgeld", "blutdurst", "kettenreaktion"]:
		if not r.kraefte.has(id):
			r.karte_anwenden({"id": id, "art": "kraft", "name": Runkarten.KARTEN[id].name, "text": ""})
	r._extra = 2
	pruefe(await warte_bis(func(): return r.lebend.size() >= 2, 8.0), "zwei Zombies im Labor")
	if r.lebend.size() < 2:
		return
	var z1: Zombie = r.lebend[0]
	var z2: Zombie = r.lebend[1]
	z2.global_position = z1.global_position + Vector3(1.2, 0, 0)
	var leben2 := z2.leben
	var stand := b.konto.stand
	b.spieler.gesundheit.wert = 1.0e9 - 50.0
	z1.treffer(z1.leben + 1.0, &"koerper", z1.global_position, Vector3.FORWARD)
	pruefe(b.konto.stand == stand + roundi(Konto.KILL * (1.0 + Runkarten.KOPFGELD)), "Kopfgeld: anderthalbfache Punkte (%d)" % (b.konto.stand - stand))
	pruefe(b.spieler.gesundheit.wert > 1.0e9 - 50.0, "Blutdurst: der Kill heilt")
	await process_frame
	await process_frame
	pruefe(z2.ist_tot() or z2.leben < leben2, "Kettenreaktion: der Nachbar bekommt etwas ab")


## Das Reaktorwesen: erwacht beim Betreten der Halle, Stampfer, Ansturm, Helfer, Tod und Sieg.
func teste_reaktorwesen(b: Bunker, r: RunRegie) -> void:
	var sp := b.spieler
	sp.global_position = BunkerPlan.strecken(Vector3(-8, 0.05, -24))
	sp.reset_physics_interpolation()
	pruefe(await warte_bis(func(): return r.boss != null, 3.0), "in der Halle erwacht das Reaktorwesen")
	if r.boss == null:
		return
	var boss := r.boss
	var rw := r.reaktorwesen
	pruefe(boss.sorte == Reaktorwesen.SORTE and rw != null and rw.zombie == boss, "Reaktorwesen hat sein Verhalten")
	nahe_genug(boss.max_leben, Reaktorwesen.LEBEN * Wellen.LEBEN_FAKTOR[r.stufe], "Leben des Reaktorwesens")
	pruefe(BunkerPlan.bereich_von(boss.global_position) == BunkerPlan.REAKTOR, "Reaktorwesen steht in der Halle")
	pruefe(_weg_erreicht(b, boss.global_position, sp.global_position), "Reaktorwesen findet den Weg zum Spieler")
	pruefe(await warte_bis(func(): return boss.zustand in [Zombie.Zustand.JAGEN, Zombie.Zustand.ANGRIFF], 3.0), "Reaktorwesen jagt sofort")
	pruefe(b.hud.find_children("*", "RunAnzeige", true, false)[0]._boss_name.visible, "HUD zeigt den Balken des Reaktorwesens")
	# Stampfer trifft im Umkreis, nicht weiter weg
	sp.global_position = boss.global_position + Vector3(2.0, 0, 0)
	var vorher := sp.gesundheit.wert
	rw.stampfen()
	pruefe(sp.gesundheit.wert < vorher, "Stampfer trifft den Spieler daneben")
	sp.global_position = boss.global_position + Vector3(Reaktorwesen.STAMPF_WEITE + 2.0, 0, 0)
	vorher = sp.gesundheit.wert
	rw.stampfen()
	pruefe(sp.gesundheit.wert == vorher, "Stampfer reicht nicht weiter als %.1f m" % Reaktorwesen.STAMPF_WEITE)
	# Ansturm: Spieler weiter weg in freier Sicht
	sp.global_position = boss.global_position + Vector3(0, 0, 11.0)
	sp.reset_physics_interpolation()
	rw._bis_ansturm = 0.0
	rw._bis_stampf = 99.0
	pruefe(await warte_bis(func(): return rw.zug == Reaktorwesen.Zug.ANSTURM, 4.0), "Reaktorwesen holt aus und rennt los")
	pruefe(await warte_bis(func(): return rw.zug == Reaktorwesen.Zug.NICHTS, 4.0), "Ansturm endet")
	# Helfer bei zwei Dritteln
	var extra := r._extra
	boss.treffer(boss.max_leben * 0.4, &"koerper", boss.global_position, Vector3.FORWARD)
	await physics_frame
	await physics_frame
	pruefe(rw.gerufen == 1 and r._extra + r.lebend.size() >= extra + Reaktorwesen.HELFER, "Reaktorwesen ruft Helfer")
	pruefe(await warte_bis(func(): return r.lebend.size() >= 2, 6.0), "Helfer kommen")
	# Sieg
	var ende := [{}]
	r.partie_vorbei.connect(func(s): ende[0] = s)
	var splitter := Steuerung.skilltree.splitter
	boss.treffer(boss.leben + 1.0, &"kopf", boss.global_position, Vector3.FORWARD)
	pruefe(r.phase == RunRegie.Phase.GESCHAFFT, "Reaktorwesen besiegt")
	await physics_frame
	pruefe(r.lebend.all(func(z: Zombie) -> bool: return not is_instance_valid(z) or z.ist_tot()), "der sterbende Kern reißt alle Zombies mit")
	pruefe(await warte_bis(func(): return not ende[0].is_empty(), 8.0), "Run endet nach dem Sieg")
	var s: Dictionary = ende[0]
	pruefe(s.get("geschafft", false) and s.get("abschnitte", 0) == 3, "Statistik: Run geschafft (%s)" % [s])
	pruefe(int(s.get("splitter", 0)) >= Run.splitter_roh(3, true, 0) and Steuerung.skilltree.splitter > splitter, "Sieg bringt Kernsplitter")
	await warte(0.6)
	pruefe(b.hud._ende.visible and b.hud._ende_titel.text == "Run geschafft", "Endbild: Run geschafft")
	pruefe(b.hud._ende_text.text.contains("Run geschafft in"), "Endbild nennt die Zeit")
	b.hud._ende_aktualisieren({"run": true, "abschnitt": 1, "proben": 2, "kills": 30})
	pruefe(b.hud._ende_titel.text == "Du bist gefallen" and b.hud._ende_text.text.contains("Labor (2 von 5 Proben)"), "Endbild nach dem Tod im Labor")


func nahe_genug(a: float, b: float, text: String) -> void:
	pruefe(absf(a - b) < 0.01, "%s (ist %s, erwartet %s)" % [text, a, b])

