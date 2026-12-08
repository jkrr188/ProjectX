extends SceneTree
## Ablauf im Bunker (headless): Grundriss, Kaufpunkte, Schotte und Wegfindung, eine Welle mit echtem Zombie,
## Munitionsschrank, Strom und das Ende der Partie.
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
	teste_grundriss()
	teste_kaufpunkt()
	await teste_bunker()
	Engine.time_scale = 1.0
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
	pruefe(BunkerPlan.bereich_von(BunkerPlan.START) == BunkerPlan.EINGANG, "Start liegt in der Eingangsschleuse")
	var bereiche := {}
	for r in raeume:
		bereiche[r.bereich] = true
	pruefe(bereiche.size() == 6, "sechs Bereiche (%d)" % bereiche.size())
	for i in raeume.size():
		for j in range(i + 1, raeume.size()):
			var a: Rect2 = raeume[i].rechteck
			var b: Rect2 = raeume[j].rechteck
			pruefe(a.intersection(b).get_area() < 0.01, "Räume überlappen nicht (%s, %s)" % [raeume[i].name, raeume[j].name])
	# jeder Raum ist über Durchgänge von der Eingangsschleuse aus erreichbar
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
	pruefe(b.offen.keys() == [BunkerPlan.EINGANG], "am Anfang ist nur die Eingangsschleuse offen")
	var sp := b.spieler
	pruefe(sp.global_position.distance_to(BunkerPlan.START) < 0.5, "Spieler startet in der Schleuse")
	# Zombies kommen am Anfang nur aus der Schleuse und nie direkt neben dem Spieler
	for i in 40:
		var e := b.regie.waehle_einstieg(sp.global_position, 0.0)
		pruefe(e != null and e.bereich == BunkerPlan.EINGANG, "Einstieg nur in offenen Bereichen")
		if e:
			pruefe(e.ausgang.distance_to(sp.global_position) >= Regie.MIN_ABSTAND, "Einstieg nicht zu nah am Spieler")
	await teste_schott(b)
	await teste_welle(b)
	await teste_munition(b)
	await teste_strom(b)
	await teste_tod(b)


func _weg_erreicht(b: Bunker, von: Vector3, nach: Vector3) -> bool:
	var karte := b.get_world_3d().navigation_map
	var weg := NavigationServer3D.map_get_path(karte, von, nach, true)
	return weg.size() > 1 and weg[-1].distance_to(nach) < 1.0


func teste_schott(b: Bunker) -> void:
	var lager := Vector3(-24, 0, 3)
	await warte(0.3)
	pruefe(not _weg_erreicht(b, Vector3(0, 0, 6), lager), "geschlossenes Schott versperrt den Weg ins Lager")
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
	pruefe(await warte_bis(func(): return _weg_erreicht(b, Vector3(0, 0, 6), lager), 30.0), "Zombies finden jetzt den Weg ins Lager")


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
	pruefe(await warte_bis(func(): return z.zustand == Zombie.Zustand.JAGEN, 8.0), "Zombie kriecht heraus und jagt")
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
		var offen := r.zu_spawnen
		weg.zurueckziehen()
		await process_frame
		await process_frame
		pruefe(r.zu_spawnen == offen + 1, "zurückgezogener Zombie kommt später wieder")
	Engine.time_scale = 1.0


func teste_munition(b: Bunker) -> void:
	var schrank: Kaufpunkt = null
	for k in b.get_tree().get_nodes_in_group(Kaufpunkt.GRUPPE):
		if k.text.begins_with("Munition"):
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
	Engine.time_scale = 4.0
	pruefe(await warte_bis(func(): return an[0], 6.0), "alle Lampen sind angesprungen")
	Engine.time_scale = 1.0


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
	await warte(0.5)
	pruefe(b.hud._ende.visible, "Endbildschirm erscheint")
