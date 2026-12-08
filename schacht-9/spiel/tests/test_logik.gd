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
	var pistole: WaffenDaten = load("res://waffen/daten/dienstpistole.tres")
	teste_schaden(pistole)
	teste_magazin(pistole)
	teste_rueckstoss(pistole)
	teste_wellen(pistole)
	teste_konto()
	teste_gesundheit()
	for methode in get_method_list():
		if String(methode.name).begins_with("teste_szene_"):
			call(methode.name, pistole)
	await teste_schuss_im_testraum()
	if fehler == 0:
		print("Alle Tests bestanden (%d Prüfungen)" % anzahl)
	else:
		printerr("%d von %d Prüfungen fehlgeschlagen" % [fehler, anzahl])
	quit(1 if fehler else 0)


func teste_wellen(p: WaffenDaten) -> void:
	pruefe(Wellen.anzahl(1) == 6 and Wellen.anzahl(10) == 35, "Zombies pro Welle laut Tabelle")
	pruefe(Wellen.anzahl(11) == 38 and Wellen.anzahl(20) == 65, "ab Welle 11 drei mehr pro Welle")
	pruefe(Wellen.anzahl(0) == 0, "Welle 0 hat keine Zombies")
	var kopfschuss := Schaden.berechne(p, &"kopf", 10.0)
	for stufe in Wellen.Stufe.values():
		pruefe(Wellen.leben(1, stufe) <= kopfschuss, "Welle 1 fällt mit einem Kopfschuss (%s)" % Wellen.STUFEN_NAMEN[stufe])
	pruefe(Wellen.leben(2, Wellen.Stufe.NORMAL) <= kopfschuss, "Welle 2 auf Normal: ein Kopfschuss reicht noch")
	pruefe(Wellen.leben(3, Wellen.Stufe.NORMAL) > kopfschuss, "ab Welle 3 braucht es mehr als einen Kopfschuss")
	var vorher := 0.0
	for w in range(1, 31):
		var l := Wellen.leben(w, Wellen.Stufe.NORMAL)
		pruefe(l > vorher, "Leben steigt mit jeder Welle (Welle %d)" % w)
		vorher = l
	pruefe(Wellen.leben(5, Wellen.Stufe.LEICHT) < Wellen.leben(5, Wellen.Stufe.NORMAL), "Leicht hat weniger Leben")
	pruefe(Wellen.leben(5, Wellen.Stufe.SCHWER) > Wellen.leben(5, Wellen.Stufe.NORMAL), "Schwer hat mehr Leben")
	nahe(Wellen.schaden(Wellen.Stufe.LEICHT), 20.0, "Leicht: halber Schaden")
	nahe(Wellen.schaden(Wellen.Stufe.SCHWER), 60.0, "Schwer: anderthalbfacher Schaden")
	for w in range(1, 25):
		for stufe in Wellen.Stufe.values():
			var a := Wellen.anteile(w, stufe)
			nahe(a.x + a.y + a.z, 1.0, "Anteile der Gangarten ergeben 1 (Welle %d)" % w)
	pruefe(Wellen.gang(1, Wellen.Stufe.NORMAL, 0.99) == Wellen.Gang.SCHLURFEN, "Welle 1: alle schlurfen")
	pruefe(Wellen.gang(12, Wellen.Stufe.NORMAL, 0.99) == Wellen.Gang.RENNEN, "Welle 12: es wird gerannt")
	pruefe(Wellen.gang(5, Wellen.Stufe.LEICHT, 0.99) == Wellen.Gang.SCHLURFEN, "Leicht: Welle 5 noch gemütlich")
	pruefe(Wellen.tempo(Wellen.Gang.RENNEN, 1.0) < Spieler.TEMPO_SPRINT, "Rennende sind langsamer als der sprintende Spieler")
	pruefe(Wellen.tempo(Wellen.Gang.SCHLURFEN, 0.0) > 0.5, "Schlurfer bewegen sich")
	pruefe(Wellen.abstand(1) > Wellen.abstand(8) and Wellen.abstand(40) >= 0.5, "Zombies rücken mit den Wellen dichter nach")
	pruefe(Wellen.max_gleichzeitig(Wellen.Stufe.LEICHT) < Wellen.max_gleichzeitig(Wellen.Stufe.SCHWER), "Schwer: mehr gleichzeitig")


func teste_konto() -> void:
	var k := Konto.new()
	pruefe(k.stand == 500, "Start mit 500 Punkten")
	pruefe(Konto.wert(&"koerper", false) == 10, "Treffer bringt 10")
	pruefe(Konto.wert(&"kopf", true) == 100, "Kopfschuss-Kill bringt 100")
	pruefe(Konto.wert(&"koerper", true) == 60, "Kill bringt 60")
	pruefe(Konto.wert(&"glied", true) == 50, "Kill über Arm oder Bein bringt 50")
	var meldungen := []
	k.geaendert.connect(func(stand, aenderung): meldungen.append([stand, aenderung]))
	k.fuer_treffer(&"kopf", true)
	pruefe(k.stand == 600 and k.verdient == 100, "Gutschrift landet auf dem Konto")
	pruefe(not k.ausgeben(750), "Zu teuer wird abgelehnt")
	pruefe(k.stand == 600, "Abgelehnter Kauf ändert nichts")
	pruefe(k.ausgeben(250) and k.stand == 350, "Kauf bucht ab")
	pruefe(k.ausgeben(0) and k.stand == 350, "Kostenloses geht immer")
	pruefe(not k.ausgeben(-5), "Negative Kosten gibt es nicht")
	k.gutschrift(0)
	pruefe(meldungen.size() == 2 and meldungen[1] == [350, -250], "Änderungen werden gemeldet (%s)" % [meldungen])


func teste_gesundheit() -> void:
	var g := Gesundheit.new()
	pruefe(not g.schaden(Wellen.schaden(Wellen.Stufe.NORMAL)), "Ein Schlag tötet nicht")
	nahe(g.wert, 60.0, "Schlag zieht 40 ab")
	g.tick(Gesundheit.VERZOEGERUNG - 0.1)
	nahe(g.wert, 60.0, "Keine Heilung direkt nach dem Schlag")
	for i in 120:
		g.tick(1.0 / 60.0)
	pruefe(g.wert > 60.0, "Danach heilt es")
	for i in 600:
		g.tick(1.0 / 60.0)
	nahe(g.wert, Gesundheit.MAX, "Heilt bis voll, nicht darüber")
	g.schaden(40.0)
	g.schaden(40.0)
	pruefe(g.schaden(40.0) and g.tot, "Drei Schläge auf Normal töten")
	pruefe(not g.schaden(40.0), "Tote sterben nicht zweimal")
	g.tick(10.0)
	nahe(g.wert, 0.0, "Tote heilen nicht")
	var leicht := Gesundheit.new()
	for i in 4:
		leicht.schaden(Wellen.schaden(Wellen.Stufe.LEICHT))
	pruefe(not leicht.tot, "Auf Leicht überlebt man vier Schläge am Stück")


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
	change_scene_to_file("res://maps/schiessstand/schiessstand.tscn")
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
