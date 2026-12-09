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
	teste_waffen()
	teste_aufsaetze()
	teste_resonanz()
	teste_ausruestung()
	teste_fortschritt_und_sonderwaffen()
	teste_spezialgegner()
	teste_run()
	teste_runkarten()
	teste_wellen(pistole)
	teste_konto()
	teste_wertung()
	teste_gesundheit()
	teste_tarnung()
	teste_atlas()
	await teste_blockmaenner()
	for methode in get_method_list():
		if String(methode.name).begins_with("teste_szene_"):
			call(methode.name, pistole)
	await teste_schuss_im_testraum()
	if fehler == 0:
		print("Alle Tests bestanden (%d Prüfungen)" % anzahl)
	else:
		printerr("%d von %d Prüfungen fehlgeschlagen" % [fehler, anzahl])
	quit(1 if fehler else 0)


func teste_waffen() -> void:
	var namen := {}
	for kennung in Arsenal.ALLE:
		var d := Arsenal.daten(kennung)
		pruefe(d != null and Arsenal.kennung(d) == kennung, "Waffe %s lädt" % kennung)
		if d == null:
			continue
		pruefe(not namen.has(d.name), "Name %s ist eindeutig" % d.name)
		namen[d.name] = true
		pruefe(ResourceLoader.exists(d.modell), "Modell von %s liegt in assets/waffen" % d.name)
		var modell := Waffe.modell_bauen(d)
		var netze := modell.find_children("*", "MeshInstance3D", true, false)
		pruefe(netze.size() == 1, "%s hat ein gemeinsames Waffennetz" % d.name)
		if netze.size() == 1:
			var netz := netze[0] as MeshInstance3D
			pruefe(netz.mesh.get_surface_count() == 1, "%s braucht eine Materialfläche" % d.name)
			var stoff := netz.get_active_material(0) as BaseMaterial3D
			pruefe(stoff != null and stoff.albedo_texture != null and stoff.roughness_texture != null
				and stoff.roughness_texture == stoff.metallic_texture, "%s lädt Farbe und gepackte Materialkarte" % d.name)
		modell.free()
		pruefe(d.magazin > 0 and d.reserve >= d.magazin * 3 and d.feuerrate > 0.5 and d.schaden > 0.0, "Werte von %s sind sinnvoll" % d.name)
		pruefe(d.reichweite_null > d.reichweite_voll and d.min_faktor > 0.0 and d.min_faktor <= 1.0, "Reichweite von %s" % d.name)
		pruefe(d.preis >= 300 and d.preis % 50 == 0, "Preis von %s (%d)" % [d.name, d.preis])
		pruefe(d.art in ["pistole", "schrot", "mp", "gewehr"], "Art von %s (%s)" % [d.name, d.art])
		pruefe(Klang.SCHUSS.has(d.klang), "Schussklang von %s (%s)" % [d.name, d.klang])
		pruefe(d.beschreibung != "", "Beschreibung von %s" % d.name)
		pruefe(d.ist_schrot() == (d.art == "schrot"), "nur Schrotflinten verschießen Schrot (%s)" % d.name)
		pruefe(d.skala > 0.05 and d.skala < 0.2, "Größe in der Hand von %s" % d.name)
	pruefe(Arsenal.ALLE[0] == Arsenal.START, "Dienstpistole ist die Standard-Startwaffe")
	pruefe(Arsenal.daten("gibt_es_nicht").name == "Dienstpistole", "unbekannte Startwaffe: Dienstpistole")
	var pump := Arsenal.daten("pumpgun")
	var flinte := Arsenal.daten("doppelflinte")
	var ak := Arsenal.daten("sturmgewehr")
	var pistole := Arsenal.daten("dienstpistole")
	var nah := pump.schrot * Schaden.berechne(pump, &"koerper", 3.0)
	pruefe(nah >= Wellen.leben(5, Wellen.Stufe.NORMAL), "Pumpgun legt aus 3 m einen Zombie aus Welle 5 um (%.0f)" % nah)
	pruefe(flinte.schrot * Schaden.berechne(flinte, &"koerper", 3.0) >= nah, "Doppelflinte ist nah noch stärker")
	var weit := pump.schrot * Schaden.berechne(pump, &"koerper", 30.0)
	pruefe(weit < Schaden.berechne(ak, &"koerper", 30.0) * 2.0, "auf 30 m ist die Pumpgun schwach (%.0f)" % weit)
	pruefe(not ak.halbautomatisch and ak.feuerrate >= 8.0 and ak.magazin == 30, "Sturmgewehr: Dauerfeuer mit 30 Schuss")
	pruefe(ak.schaden * ak.feuerrate > pistole.schaden * pistole.feuerrate * 1.5, "Sturmgewehr macht deutlich mehr Schaden pro Sekunde")
	pruefe(pump.einzeln_laden and pump.repetieren and not flinte.einzeln_laden, "Pumpgun lädt Patrone für Patrone, die Doppelflinte beide Läufe auf einmal")
	pruefe(Wandkauf.munitionspreis(1200) == 600 and Wandkauf.munitionspreis(750) == 400 and Wandkauf.munitionspreis(100) == 50,
		"Munition an der Wand kostet die Hälfte, auf 50 gerundet")
	# zwei Plätze: frei, sonst ersetzt die neue Waffe die in der Hand; vorhandene behalten ihren Platz
	pruefe(Arsenal.platz_fuer([], -1, "pumpgun") == 0, "erste Waffe in Platz 1")
	pruefe(Arsenal.platz_fuer(["dienstpistole"], 0, "pumpgun") == 1, "zweite Waffe in den freien Platz")
	pruefe(Arsenal.platz_fuer(["dienstpistole", "pumpgun"], 1, "sturmgewehr") == 1, "dritte Waffe ersetzt die in der Hand (Platz 2)")
	pruefe(Arsenal.platz_fuer(["dienstpistole", "pumpgun"], 0, "sturmgewehr") == 0, "dritte Waffe ersetzt die in der Hand (Platz 1)")
	pruefe(Arsenal.platz_fuer(["dienstpistole", "pumpgun"], 0, "pumpgun") == 1, "vorhandene Waffe behält ihren Platz")
	# Patrone für Patrone
	var m := Magazin.new(pump)
	m.inhalt = 4
	m.reserve = 1
	pruefe(m.nachladen_eine() and m.inhalt == 5 and m.reserve == 0, "eine Patrone rutscht ins Magazin")
	pruefe(not m.nachladen_eine() and m.inhalt == 5, "ohne Reserve keine Patrone")
	m.inhalt = 6
	m.reserve = 10
	pruefe(not m.nachladen_eine() and m.reserve == 10, "volles Röhrenmagazin nimmt nichts")
	# Streukegel: alle Richtungen liegen im Kegel
	var im_kegel := true
	for i in 200:
		var r := Waffe.streuen(Vector3.FORWARD, 5.0, Vector3.RIGHT, Vector3.UP)
		im_kegel = im_kegel and rad_to_deg(r.angle_to(Vector3.FORWARD)) <= 5.0001 and absf(r.length() - 1.0) < 0.001
	pruefe(im_kegel, "Schrotkugeln bleiben im Streukegel")


func teste_aufsaetze() -> void:
	var plaetze := {}
	for id: String in Aufsaetze.ALLE:
		var a: Dictionary = Aufsaetze.ALLE[id]
		pruefe(a.platz in Aufsaetze.PLAETZE, "%s hat einen Platz" % id)
		pruefe(int(a.preis) >= 300 and int(a.preis) % 50 == 0, "Preis von %s" % id)
		plaetze[a.platz] = true
		var m := Aufsaetze.modell(id)
		pruefe(m.find_children("*", "MeshInstance3D", true, false).size() > 0, "%s hat ein Modell" % id)
		m.free()
	pruefe(plaetze.size() == Aufsaetze.PLAETZE.size(), "jeder Platz hat Aufsätze")
	# Umbauen: MP wird zum Gewehr, Sturmgewehr fast zur MP
	var mp_gewehr := Aufsaetze.werte(Arsenal.daten("maschinenpistole"), ["schwerer_lauf", "praezisionsschaft", "feinabzug", "praezisionslauf"].slice(0, 3))
	var ak_roh := Arsenal.daten("sturmgewehr")
	pruefe(mp_gewehr.schaden >= ak_roh.schaden and mp_gewehr.halbautomatisch, "MP mit schwerem Lauf und Feinabzug trifft wie ein Gewehr (%.0f)" % mp_gewehr.schaden)
	var ak_mp := Aufsaetze.werte(ak_roh, ["kurzlauf", "klappschaft", "schnellabzug"])
	pruefe(ak_mp.feuerrate >= Arsenal.daten("maschinenpistole").feuerrate and ak_mp.streuung_huefte < ak_roh.streuung_huefte * 0.7,
		"Sturmgewehr mit Kurzlauf, Klappschaft und Schnellabzug feuert wie eine MP (%.1f)" % ak_mp.feuerrate)
	pruefe(Aufsaetze.werte(Arsenal.daten("maschinenpistole"), ["trommel"]).magazin == 75, "Trommel: 75 Schuss in der MP")
	pruefe(Aufsaetze.werte(ak_roh, ["gurt"]).magazin == 100, "Gurt: 100 Schuss")
	var reihen := Werkbank.verteilen(Aufsaetze.ALLE.keys())
	pruefe(reihen[0].size() + reihen[1].size() == Aufsaetze.ALLE.size() and absi(reihen[0].size() - reihen[1].size()) <= 4, "Werkbank: zwei ähnlich lange Reihen (%d/%d)" % [reihen[0].size(), reihen[1].size()])
	var mp := Arsenal.daten("maschinenpistole")
	var ak := Arsenal.daten("sturmgewehr")
	var pistole := Arsenal.daten("dienstpistole")
	var flinte := Arsenal.daten("doppelflinte")
	# ein Aufsatz pro Platz: der neue ersetzt den alten
	var liste := Aufsaetze.einsetzen([], "rotpunkt")
	liste = Aufsaetze.einsetzen(liste, "griff")
	liste = Aufsaetze.einsetzen(liste, "holo")
	pruefe(liste == ["griff", "holo"], "Holo ersetzt das Rotpunktvisier (%s)" % [liste])
	# Werte ändern nur die Kopie
	var w := Aufsaetze.werte(mp, ["griff", "magazin_gross", "schalldaempfer"])
	pruefe(mp.magazin == 30 and mp.klang == "mp", "Daten der Waffe bleiben unverändert")
	pruefe(w.magazin == 45 and w.reserve > mp.reserve, "großes Magazin: 45 Schuss (%d)" % w.magazin)
	pruefe(w.rueckstoss_hoch < mp.rueckstoss_hoch * 0.7, "Griff mindert den Rückstoß")
	pruefe(w.klang == "gedaempft" and Klang.SCHUSS.has(w.klang) and w.schaden < mp.schaden, "Schalldämpfer: leiser, etwas weniger Schaden")
	pruefe(Aufsaetze.hoerweite(["schalldaempfer"]) < Tarnung.LAERM_SCHUSS / 3.0 and Aufsaetze.hoerweite([]) == Tarnung.LAERM_SCHUSS,
		"gedämpfte Schüsse hört man viel weniger weit")
	pruefe(Aufsaetze.werte(mp, ["laser"]).streuung_huefte < mp.streuung_huefte * 0.6, "Laser: genauer aus der Hüfte")
	var fern := Aufsaetze.werte(ak, ["zielfernrohr"])
	pruefe(fern.fov_visier < 20.0 and fern.streuung_visier < ak.streuung_visier * 0.2, "Zielfernrohr vergrößert und ist genau")
	pruefe(Schaden.berechne(Aufsaetze.werte(ak, ["langer_lauf"]), &"koerper", 30.0) > Schaden.berechne(ak, &"koerper", 30.0) * 1.2,
		"langer Lauf: mehr Schaden auf 30 m")
	pruefe(Aufsaetze.grosses_magazin(6) == 9 and Aufsaetze.grosses_magazin(2) == 4, "großes Magazin rundet auf")
	# was wohin passt
	pruefe(Aufsaetze.passt("zielfernrohr", ak) == "" and Aufsaetze.passt("zielfernrohr", pistole) != "", "Zielfernrohr nur ans Gewehr")
	pruefe(Aufsaetze.passt("griff", pistole) != "" and Aufsaetze.passt("griff", mp) == "", "Griff nicht an Pistolen")
	pruefe(Aufsaetze.passt("magazin_gross", flinte) != "" and Aufsaetze.passt("schalldaempfer", flinte) != "", "Doppelflinte nimmt kein Magazin und keinen Dämpfer")
	for kennung in Arsenal.ALLE:
		var anzahl := 0
		for id: String in Aufsaetze.ALLE:
			if Aufsaetze.passt(id, Arsenal.daten(kennung)) == "":
				anzahl += 1
		pruefe(anzahl >= 4, "an %s passen mindestens vier Aufsätze (%d)" % [kennung, anzahl])


## Ausrüstung aus dem Waffeneditor: nur Passendes bleibt, Blättern mit „nichts“, Speicherform.
func teste_ausruestung() -> void:
	var e := Ausruestung.bereinigen("dienstpistole", {"aufsaetze": ["rotpunkt", "holo", "griff", "gibt_es_nicht", "laser", 7],
		"resonanz": "echo", "stufe": 9})
	pruefe(e.aufsaetze == ["holo", "laser"], "Editor: eine Optik, kein Griff an der Pistole (%s)" % [e.aufsaetze])
	pruefe(e.resonanz == "echo" and e.stufe == Resonanz.STUFEN, "Editor: Stufe wird begrenzt")
	pruefe(Ausruestung.bereinigen("pumpgun", "Unsinn") == {"aufsaetze": [], "resonanz": "", "stufe": 0}, "Editor: kaputter Eintrag wird leer")
	pruefe(Ausruestung.bereinigen("pumpgun", {"resonanz": "zauber", "stufe": 2}).resonanz == "", "Editor: unbekannte Resonanz fällt weg")
	pruefe(Ausruestung.bereinigen("pumpgun", {"resonanz": "echo", "stufe": 0}).resonanz == "", "Editor: Resonanz braucht Stufe")
	var mp := Arsenal.daten("maschinenpistole")
	pruefe(Ausruestung.auswahl("magazin", mp) == ["magazin_gross", "trommel", "schnellwechsel", "gurt"], "Editor: alle Magazine für die MP")
	pruefe(Ausruestung.auswahl("schaft", Arsenal.daten("dienstpistole")).is_empty(), "Editor: kein Schaft für Pistolen")
	for kennung: String in Arsenal.ALLE:
		var d := Arsenal.daten(kennung)
		if d.get("sonder"):
			continue   # Sonderwaffen (Rohrpost) nehmen keine Aufsätze
		var zahl := 0
		for platz: String in Aufsaetze.PLAETZE:
			zahl += Ausruestung.auswahl(platz, d).size()
		pruefe(zahl > 0, "Editor: %s hat Aufsätze zur Wahl" % d.name)
	pruefe(Ausruestung.blaettern(["a", "b"], "", 1) == "a" and Ausruestung.blaettern(["a", "b"], "b", 1) == "", "Editor: Blättern vorwärts mit „nichts“")
	pruefe(Ausruestung.blaettern(["a", "b"], "", -1) == "b", "Editor: Blättern rückwärts")
	var liste := Ausruestung.belegen(["rotpunkt", "griff"], "optik", "holo")
	pruefe(liste.has("holo") and not liste.has("rotpunkt") and liste.has("griff"), "Editor: Platz neu belegen")
	pruefe(Ausruestung.belegen(liste, "unterlauf", "") == ["holo"], "Editor: Aufsatz abnehmen")
	pruefe(Ausruestung.am_platz(liste, "unterlauf") == "griff" and Ausruestung.am_platz(liste, "schaft") == "", "Editor: Aufsatz am Platz")
	pruefe(Ausruestung.zusammenfassung({"aufsaetze": ["rotpunkt"], "resonanz": "zeitriss", "stufe": 2}) == "Rotpunktvisier · Zeitriss II",
		"Editor: Kurzfassung fürs Menü")
	# Speicherform: übersteht ConfigFile
	var cfg := ConfigFile.new()
	cfg.set_value("editor", "ausruestung", {"sturmgewehr": e})
	var wieder := ConfigFile.new()
	wieder.parse(cfg.encode_to_text())
	var zurueck: Variant = wieder.get_value("editor", "ausruestung", {})
	pruefe(zurueck is Dictionary and Ausruestung.bereinigen("sturmgewehr", zurueck.sturmgewehr).resonanz == "echo", "Editor: Ausrüstung lässt sich speichern")


func teste_fortschritt_und_sonderwaffen() -> void:
	var baum := Skilltree.new()
	pruefe(Skilltree.splitter_fuer(1, 7) == 0 and Skilltree.splitter_fuer(4, 16) == 11 and Skilltree.splitter_fuer(4, 16, 0.2) == 13,
		"Kernsplitter: drei je überstandene Welle, einer je acht Kills, Bonus aus Kernsinn")
	pruefe(baum.partie_abrechnen(3, 8) == 7 and baum.splitter == 7 and baum.beste_welle == 3, "Partie bringt Kernsplitter")
	pruefe(baum.hindernis("schnellgriff").begins_with("Erst Ruhige Hand"), "Schnellgriff braucht erst Ruhige Hand")
	pruefe(baum.lernen("ruhige_hand") and baum.splitter == 4 and baum.stufe("ruhige_hand") == 1, "erste Stufe kostet 3")
	pruefe(baum.lernen("schnellgriff") and baum.splitter == 0, "danach geht Schnellgriff (4)")
	pruefe(baum.hindernis("ruhige_hand") == "Zu wenig Kernsplitter" and not baum.lernen("ruhige_hand"), "ohne Splitter keine Stufe")
	baum.splitter = 100
	for i in 5:
		baum.lernen("zaeh")
	pruefe(baum.stufe("zaeh") == 3 and baum.hindernis("zaeh") == "Ausgereizt", "Zäh hat höchstens drei Stufen")
	pruefe(baum.lernen("anzugtasche"), "Anzugtasche nach Zäh Stufe 2")
	var w := baum.wirkung()
	pruefe(is_equal_approx(w.leben, 45.0) and w.anzug_plaetze == 1 and is_equal_approx(w.kopfschuss, 0.1) and not w.has("sprint"),
		"Wirkungen summieren sich je Stufe (%s)" % w)
	for id: String in Skilltree.KNOTEN:
		var k: Dictionary = Skilltree.KNOTEN[id]
		var kosten: Array = k.kosten
		pruefe(k.zweig in Skilltree.ZWEIGE and kosten.size() == int(k.stufen) and k.get("braucht", "") in Skilltree.KNOTEN.keys() + [""],
			"Knoten %s ist vollständig" % id)
		for schluessel: String in k.wirkung:
			pruefe(Skilltree.WIRKUNGEN.has(schluessel), "Wirkung %s ist bekannt" % schluessel)
	var cfg := ConfigFile.new()
	baum.speichern(cfg)
	var geladen := Skilltree.new()
	geladen.laden(cfg)
	pruefe(geladen.stufen == baum.stufen and geladen.splitter == baum.splitter and geladen.beste_welle == 3, "Skilltree kann gespeichert werden")
	var gesamt := baum.splitter
	for id: String in baum.stufen:
		for s in int(baum.stufen[id]):
			gesamt += Skilltree.kosten(id, s)
	baum.zuruecksetzen()
	pruefe(baum.stufen.is_empty() and baum.splitter == gesamt, "Zurücksetzen gibt alle Splitter zurück")
	# erster Skilltree (Punkte, Knoten ausdauer/montage/vorrat) wird zu Kernsplittern
	var alt := ConfigFile.new()
	alt.set_value("skilltree", "punkte", 2)
	alt.set_value("skilltree", "freigeschaltet", ["ausdauer", "montage"])
	alt.set_value("skilltree", "beste_welle", 5)
	var umgezogen := Skilltree.new()
	umgezogen.laden(alt)
	pruefe(umgezogen.splitter == 5 * Skilltree.SPLITTER_JE_ALTEM_PUNKT and umgezogen.beste_welle == 5, "alte Skillpunkte werden zu Kernsplittern")
	umgezogen.speichern(alt)
	pruefe(not alt.has_section_key("skilltree", "punkte") and not alt.has_section_key("skilltree", "freigeschaltet"),
		"alte Einträge werden nur einmal umgerechnet")
	for id: String in Arsenal.SONDER:
		var d := Arsenal.daten(id)
		pruefe(id not in Arsenal.startwahl(false) and id in Arsenal.startwahl(true), "%s nur im Freien Modus als Startwaffe" % id)
		pruefe(Arsenal.kennung(d) == id and d.art == "sonder", "%s hat eigene Waffendaten" % id)
		pruefe(Ausruestung.auswahl("optik", d).is_empty(), "%s zeigt keine unpassenden Aufsätze" % id)
		var m := Waffe.modell_bauen(d)
		pruefe(not m.find_children("*", "MeshInstance3D", true, false).is_empty(), "%s hat ein eigenes Modell" % id)
		m.free()


func teste_resonanz() -> void:
	pruefe(Resonanz.ARTEN.size() == 6, "sechs Resonanzen")
	var farben := {}
	for art: String in Resonanz.ARTEN:
		farben[Resonanz.farbe_von(art).to_html()] = true
		pruefe(Resonanz.name_von(art) != "" and Resonanz.ARTEN[art].info != "", "%s hat Name und Beschreibung" % art)
	pruefe(farben.size() == 6, "jede Resonanz hat ihre eigene Farbe")
	pruefe(Resonanz.PREISE == [5000, 15000, 30000], "Stufen kosten 5000, 15000, 30000")
	pruefe(Resonanz.naechste_stufe("", 0, "echo") == 1 and Resonanz.naechste_stufe("echo", 1, "echo") == 2
		and Resonanz.naechste_stufe("echo", 3, "echo") == 0 and Resonanz.naechste_stufe("echo", 2, "zeitriss") == 1,
		"Kammer: gleiche Resonanz steigt, andere beginnt bei 1, nach 3 ist Schluss")
	pruefe(Resonanz.waffen_name("Sturmgewehr", "singularitaet", 2) == "Sturmgewehr · Singularität II", "Name der aufgeladenen Waffe")
	pruefe(Resonanz.waffen_name("Revolver", "", 0) == "Revolver", "ohne Resonanz bleibt der Name")
	var mp := Arsenal.daten("maschinenpistole")
	var w := Aufsaetze.werte(mp, [])
	Resonanz.verstaerken(w, "echo", 1)
	pruefe(is_equal_approx(w.schaden, mp.schaden * 2.0) and w.magazin > mp.magazin and w.reserve > mp.reserve, "Stufe 1: doppelter Schaden, mehr Munition")
	var w3 := Aufsaetze.werte(mp, [])
	Resonanz.verstaerken(w3, "echo", 3)
	pruefe(w3.schaden > w.schaden and w3.klang == "resonanz" and Klang.SCHUSS.has("resonanz"), "Stufe 3: stärker und eigener Schussklang")
	for stufe in [1, 2, 3]:
		pruefe(float(Resonanz.singularitaet(stufe).chance) > 0.0 and float(Resonanz.zeitriss(stufe).faktor) < 1.0, "Werte für Stufe %d" % stufe)
	pruefe(float(Resonanz.echo(3).anteil) > float(Resonanz.echo(1).anteil) and float(Resonanz.seelenfaden(3).heilung) > float(Resonanz.seelenfaden(1).heilung),
		"höhere Stufen wirken stärker")
	var l := Resonanz.aufladen(0, 1)
	for i in int(Resonanz.ueberspannung(1).ladung) - 2:
		l = Resonanz.aufladen(l[0], 1)
	pruefe(not l[1], "Überspannung lädt erst auf")
	l = Resonanz.aufladen(l[0], 1)
	pruefe(l[1] and l[0] == 0, "… und entlädt sich nach %d Treffern" % int(Resonanz.ueberspannung(1).ladung))
	for art in ["sog", "blitz", "echo", "splitter", "seele", "zeit", "implosion"]:
		pruefe(Klang.resonanz_klang(art).data.size() > 1000, "Klang %s" % art)
	for art: String in Resonanz.ARTEN:
		pruefe(Klang.resonanz_klang("schuss_" + art).data.size() > 1000, "%s hat eine eigene Klangschicht über dem Schuss" % art)
	pruefe(Schussspur.takt(13.0) == 3 and Schussspur.takt(10.0) == 3 and Schussspur.takt(6.0) == 2 and Schussspur.takt(4.2) == 1
		and Schussspur.takt(1.1) == 1, "Schussspur: MP und Sturmgewehr jeder dritte, schnelle Pistolen jeder zweite Schuss")
	var achse := Vector3(0.3, -0.2, -1.0).normalized()
	var basis := Schussspur.basis_zu(achse)
	pruefe(basis.y.is_equal_approx(achse) and absf(basis.x.dot(achse)) < 0.001 and absf(basis.z.dot(achse)) < 0.001, "Ringe stehen quer zur Schussrichtung")
	var zufall := RandomNumberGenerator.new()
	var zacken := Schussspur.zickzack(Vector3.ZERO, Vector3(0, 0, -5), 8, 0.1, zufall)
	pruefe(zacken.size() == 9 and zacken[0] == Vector3.ZERO and zacken[-1] == Vector3(0, 0, -5), "Blitz: Enden bleiben fest")
	var g := Gesundheit.new()
	g.schaden(50.0)
	g.heilen(20.0)
	pruefe(is_equal_approx(g.wert, 70.0), "Seelenfaden heilt sofort")
	g.heilen(500.0)
	pruefe(g.wert == Gesundheit.MAX, "nicht über das Maximum")


func teste_spezialgegner() -> void:
	pruefe(Spezialgegner.anteil(2) == 0.0 and Spezialgegner.anteil(3) > 0.0, "Spezialgegner ab Welle 3")
	nahe(Spezialgegner.anteil(200), Spezialgegner.ANTEIL_MAX, "höchstens ein Viertel Spezialgegner")
	pruefe(Spezialgegner.verfuegbar(5) == ["lampenschlaeger", "horcher", "nachtwache"], "bis Welle 5 drei Arten (%s)" % [Spezialgegner.verfuegbar(5)])
	for art: String in Spezialgegner.ARTEN:
		pruefe(ZombieKoerper.SORTEN.has(art), "%s hat ein Aussehen" % art)
		pruefe(not art in ZombieKoerper.VARIANTEN, "%s kommt nicht über den normalen Zufall" % art)
	var z := RandomNumberGenerator.new()
	z.seed = 11
	var zaehler := {}
	for i in 4000:
		var art := Spezialgegner.waehlen(10, z)
		zaehler[art] = int(zaehler.get(art, 0)) + 1
	var erwartet := 4000.0 * Spezialgegner.anteil(10)
	var spezial := 4000 - int(zaehler.get("", 0))
	pruefe(absf(spezial - erwartet) < erwartet * 0.25, "Welle 10: etwa %.0f Spezialgegner (%d)" % [erwartet, spezial])
	pruefe(zaehler.size() == Spezialgegner.ARTEN.size() + 1, "alle Arten kommen in Welle 10 vor")
	var frueh := 0
	for i in 2000:
		var art := Spezialgegner.waehlen(4, z)
		if art in ["nachtwache", "schreier", "zerfaller"]:
			frueh += 1
	pruefe(frueh == 0, "keine Art vor ihrer Welle")
	var basis := {"sorte": "laborant", "leben": 200.0, "tempo": 2.0, "schaden": 40.0}
	var h := Spezialgegner.werte("horcher", basis)
	pruefe(h.sorte == "horcher" and h.spezial == "horcher" and h.sicht == 0.0 and h.hoeren > 2.0, "Horcher: blind, hört weiter")
	nahe(h.leben, 200.0 * float(Spezialgegner.ARTEN.horcher.leben), "Horcher hat mehr Leben")
	pruefe(basis.sorte == "laborant", "die Grundwerte bleiben unverändert")
	pruefe(Spezialgegner.werte("", basis) == basis, "ohne Art bleibt alles gleich")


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


func teste_wertung() -> void:
	var w := Wertung.new()
	var serien: Array[int] = []
	w.serie_erreicht.connect(func(n: int): serien.append(n))
	pruefe(w.treffer_melden(&"koerper", false) == Wertung.TREFFER, "Treffer bringt %d" % Wertung.TREFFER)
	w.schuss()
	pruefe(w.schuesse == 1 and w.treffer == 1 and w.serie == 0, "Schuss mit Treffer gezählt")
	pruefe(w.treffer_melden(&"kopf", true) == Wertung.TREFFER + Wertung.KOPF_KILL, "erster Kopfschuss-Kill einfach")
	w.schuss()
	pruefe(w.serie == 1, "Treffer-Schuss beendet die Serie nicht")
	pruefe(w.treffer_melden(&"kopf", true) == Wertung.TREFFER + 2 * Wertung.KOPF_KILL, "zweiter Kopfschuss-Kill doppelt")
	w.schuss()
	pruefe(w.treffer_melden(&"kopf", true) == Wertung.TREFFER + 3 * Wertung.KOPF_KILL, "dritter dreifach")
	w.schuss()
	pruefe(serien == [3], "Serie 3 wird angesagt (%s)" % [serien])
	w.schuss()
	pruefe(w.serie == 0 and w.beste_serie == 3, "Fehlschuss beendet die Serie, beste bleibt")
	pruefe(w.treffer_melden(&"kopf", true) == Wertung.TREFFER + Wertung.KOPF_KILL, "neue Serie beginnt einfach")
	pruefe(w.treffer_melden(&"brust", true) == Wertung.TREFFER + Wertung.KILL, "Kill ohne Kopfschuss")
	pruefe(w.serie == 0, "Kill ohne Kopfschuss beendet die Serie")
	for i in 7:
		w.treffer_melden(&"kopf", true)
	pruefe(w.faktor() == Wertung.MAX_FAKTOR and w.serie == 7, "Vervielfacher höchstens %d" % Wertung.MAX_FAKTOR)
	pruefe(serien == [3, 3, 5], "Serien 3 und 5 angesagt (%s)" % [serien])
	pruefe(w.kills == 12 and w.kopfschuesse == 11, "Kills und Kopfschüsse gezählt (%d, %d)" % [w.kills, w.kopfschuesse])
	nahe(w.quote(), 1.0, "Trefferquote höchstens 1")
	var leer := Wertung.new()
	nahe(leer.quote(), 0.0, "ohne Schuss keine Quote")
	leer.schuss()
	leer.schuss()
	leer.treffer_melden(&"bein", false)
	leer.schuss()
	nahe(leer.quote(), 1.0 / 3.0, "ein Treffer bei drei Schüssen")
	var summe := [0]
	w.geaendert.connect(func(p: int, plus: int): summe[0] = p - plus)
	var vorher := w.punkte
	w.treffer_melden(&"arm", false)
	pruefe(summe[0] == vorher, "Signal meldet Stand und Änderung")


func teste_tarnung() -> void:
	# Sichtbarkeit aus Licht, Haltung und Bewegung
	var dunkel_geduckt := Tarnung.berechne(0.0, true, 0.0)
	var dunkel_stehend := Tarnung.berechne(0.0, false, 0.0)
	var hell_stehend := Tarnung.berechne(1.5, false, 0.0)
	var hell_laufend := Tarnung.berechne(1.5, false, Spieler.TEMPO_GEHEN)
	var hell_geduckt := Tarnung.berechne(1.5, true, 0.0)
	pruefe(dunkel_geduckt < dunkel_stehend and dunkel_stehend < hell_stehend, "im Dunkeln und geduckt ist man am schwersten zu sehen")
	pruefe(hell_geduckt < hell_stehend and hell_stehend < hell_laufend, "Ducken und Stillhalten helfen auch im Licht")
	pruefe(dunkel_geduckt > 0.0, "ganz unsichtbar ist niemand")
	pruefe(Tarnung.berechne(0.3, false, 0.0) < Tarnung.berechne(0.8, false, 0.0), "mehr Licht, besser zu sehen")
	nahe(Tarnung.TEMPO_BEZUG, Spieler.TEMPO_GEHEN, "Bezugstempo ist das Gehtempo")
	pruefe(Tarnung.stufe_von(dunkel_geduckt) == 0 and Tarnung.STUFEN[0] == "Versteckt", "dunkel und geduckt: Versteckt")
	pruefe(Tarnung.stufe_von(hell_laufend) == Tarnung.STUFEN.size() - 1, "im Licht laufend: Gut sichtbar")
	# Erkennungsweite: im Dunkeln geduckt nur aus nächster Nähe, im Licht von weit her
	pruefe(Tarnung.erkennungsweite(dunkel_geduckt) < 3.0, "versteckt bemerkt ein Zombie den Spieler erst unter 3 m (%.1f m)" % Tarnung.erkennungsweite(dunkel_geduckt))
	pruefe(Tarnung.erkennungsweite(hell_laufend) > 18.0, "im Licht sieht er ihn von weit her (%.1f m)" % Tarnung.erkennungsweite(hell_laufend))
	pruefe(Tarnung.erkennungsweite(hell_geduckt) < Tarnung.erkennungsweite(hell_stehend), "geduckt auch im Licht kürzere Erkennungsweite")
	# Aufmerksamkeit: direkt daneben sofort, am Rand langsam, außer Sicht nie
	pruefe(Tarnung.zunahme(1.0, 2.0) * 0.2 >= 1.0, "direkt neben dem Zombie: mit einem Blick entdeckt")
	pruefe(Tarnung.zunahme(19.0, 20.0) < 1.0, "am Rand der Sicht dauert es über eine Sekunde")
	pruefe(Tarnung.zunahme(5.0, 20.0) > Tarnung.zunahme(15.0, 20.0), "nah wächst die Aufmerksamkeit schneller")
	nahe(Tarnung.zunahme(21.0, 20.0), 0.0, "außerhalb der Erkennungsweite keine Aufmerksamkeit")
	# Meldungen der Zombies: Ring im HUD und Jagd
	var t := Tarnung.new()
	t.melden(0.4, false, 10.0)
	nahe(t.beachtet(10.1), 0.4, "Aufmerksamkeit wird gemeldet")
	t.melden(0.2, false, 10.2)
	nahe(t.beachtet(10.3), 0.4, "die größte Aufmerksamkeit zählt")
	nahe(t.beachtet(11.0), 0.0, "ohne neue Meldung erlischt sie")
	pruefe(not t.gejagt(11.0), "noch jagt niemand")
	t.melden(1.0, true, 12.0)
	pruefe(t.gejagt(12.3) and not t.gejagt(13.0), "Jagd gilt, solange Zombies sie melden")
	nahe(t.unentdeckt(12.0), 0.0, "Jagd setzt die Zeit unentdeckt zurück")
	# Verfolgung: wer jagt, behält den Spieler etwas weiter im Auge, einen versteckten aber nur aus der Nähe
	pruefe(Tarnung.halteweite(hell_laufend) > Tarnung.erkennungsweite(hell_laufend), "jagende Zombies halten Sichtkontakt etwas länger")
	pruefe(Tarnung.halteweite(dunkel_geduckt) < 4.0, "versteckt ist man ab 4 m aus den Augen (%.1f m)" % Tarnung.halteweite(dunkel_geduckt))
	# Anzeige: Jagd vor Geräusch vor Suche vor der Stufe
	var a := Tarnung.new()
	a.sichtbarkeit = dunkel_geduckt
	pruefe(a.anzeige(5.0) == "Versteckt", "ohne Zombies zeigt die Anzeige die Stufe")
	a.melden_spur(false, 5.0)
	pruefe(a.anzeige(5.1) == Tarnung.GESUCHT and a.anzeige(6.0) == "Versteckt", "„Gesucht“, solange ein Zombie die verlorene Spur absucht")
	a.melden_spur(true, 6.0)
	a.melden_spur(false, 6.0)
	pruefe(a.anzeige(6.1) == Tarnung.GEHOERT, "„Gehört“ geht vor „Gesucht“")
	a.melden(1.0, true, 6.0)
	pruefe(a.anzeige(6.1) == Tarnung.ENTDECKT, "„Entdeckt“ geht allem vor")
	# Witterung: Zombies ohne Spur streifen um den Spieler herum, nicht auf ihn zu, und erst spät enger
	nahe(Tarnung.witterung_radius(0.0), Tarnung.WITTERUNG_WEIT, "Witterung anfangs weit")
	pruefe(Tarnung.witterung_radius(60.0) > 11.0, "nach einer Minute unentdeckt noch weit (%.1f m)" % Tarnung.witterung_radius(60.0))
	nahe(Tarnung.witterung_radius(Tarnung.WITTERUNG_DAUER * 2.0), Tarnung.WITTERUNG_ENG, "nach langem Verstecken eng")
	var zufall := RandomNumberGenerator.new()
	zufall.seed = 7
	var mitte := Vector3(3, 0, 4)
	var weit := 0.0
	var innen := 100.0
	var eng := 0.0
	for i in 80:
		var d := t.witterung(mitte, 12.0, zufall).distance_to(mitte)
		weit = maxf(weit, d)
		innen = minf(innen, d)
		eng = maxf(eng, t.witterung(mitte, 12.0 + Tarnung.WITTERUNG_DAUER, zufall).distance_to(mitte))
	pruefe(weit <= Tarnung.WITTERUNG_WEIT + 0.01 and weit > Tarnung.WITTERUNG_WEIT - 2.0, "Witterung streut im weiten Umkreis (%.1f m)" % weit)
	pruefe(innen >= Tarnung.WITTERUNG_WEIT * Tarnung.WITTERUNG_INNEN - 0.01, "Ziele liegen nicht direkt beim Spieler (%.1f m)" % innen)
	pruefe(eng <= Tarnung.WITTERUNG_ENG + 0.01, "nach langem Verstecken nur noch dicht am Spieler (%.1f m)" % eng)
	t.uhr = 500.0
	t.neu_wittern()
	nahe(t.unentdeckt(500.0), 0.0, "neue Welle: Witterung beginnt wieder weit")
	# Licht wie in Godots Beleuchtung: Abklingen und Kegel
	nahe(Lichtmesser.abklingen(9.0, 9.0, 1.0), 0.0, "am Ende der Reichweite kein Licht")
	pruefe(Lichtmesser.abklingen(2.0, 9.0, 1.2) > Lichtmesser.abklingen(4.0, 9.0, 1.2), "Licht nimmt mit dem Abstand ab")
	nahe(Lichtmesser.kegel(1.0, 40.0, 1.0), 1.0, "Mitte des Lichtkegels voll hell")
	nahe(Lichtmesser.kegel(cos(deg_to_rad(45.0)), 40.0, 1.0), 0.0, "außerhalb des Kegels dunkel")
	pruefe(Lichtmesser.kegel(cos(deg_to_rad(20.0)), 40.0, 1.0) > 0.3, "im Kegel hell")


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
	pruefe(Klang.schuss() == s and Klang.schuss("pistole") == s, "Klang wird zwischengespeichert")
	var arten := {}
	for art in Klang.SCHUSS:
		var k := Klang.schuss(art)
		pruefe(k.data.size() > 1000, "Schussklang %s hat Daten" % art)
		arten[k.get_instance_id()] = true
	pruefe(arten.size() == Klang.SCHUSS.size(), "jede Waffenart klingt anders")
	pruefe(Klang.schuss("schrot").data.size() > Klang.schuss("mp").data.size(), "Schrot hallt länger als die MP")
	for k in [Klang.klick(), Klang.treffer(), Klang.kopfschuss(), Klang.kill(), Klang.magazin_raus(), Klang.magazin_rein(), Klang.schlitten(),
			Klang.einschlag(), Klang.pumpe(), Klang.patrone()]:
		pruefe(k.data.size() > 100, "Klang hat Daten")


func teste_szene_zombie(p: WaffenDaten) -> void:
	var z := ZielZombie.new()
	z.sorte = ""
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
	Steuerung.startwaffe = Arsenal.START   # nicht speichern: die Wahl im Menü bleibt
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
	# zweiter Kopfschuss tötet: der Blockkopf fliegt davon und ist nach dem Aufstehen wieder dran
	spieler.waffe._abklingen = 0.0
	pruefe(spieler.waffe.schiessen(), "zweiter Schuss wird abgegeben")
	pruefe(naechster.tot, "zweiter Kopfschuss tötet das Ziel")
	pruefe(not naechster._figur.hat_kopf(), "Kopf ist abgeschlagen")
	pruefe(szene.find_children("Kopf*", "RigidBody3D", false, false).size() == 1, "Kopf fliegt als Klotz durch den Raum")
	naechster.aufstehen()
	pruefe(naechster._figur.hat_kopf() and not naechster.tot, "nach dem Aufstehen ist der Kopf wieder dran")
	spieler.waffe.daten.streuung_visier = 0.25
	await teste_pumpgun_im_testraum(szene, spieler, naechster)
	var bohrer := spieler.arsenal.geben(Arsenal.daten("bohrkopf"), false)
	bohrer.werte.streuung_huefte = 0.0
	naechster.leben = 1000.0
	# Aus fester Position durch zwei Ziele bohren, unabhängig von deren Animation.
	var vorne := _bohrziel(szene, Vector3(110, 1, 0))
	var hinten := _bohrziel(szene, Vector3(110, 1, -3))
	await physics_frame
	var projektil := Bohrgeschoss.new()
	szene.add_child(projektil)
	projektil.starten(bohrer, Vector3(110, 1, 2), Vector3.FORWARD)
	pruefe(await warte_bis(func(): return hinten.leben < 1000.0, 3.0), "Bohrer trifft zwei Ziele hintereinander")
	pruefe(vorne.leben < hinten.leben and vorne.leben >= 1000.0 - bohrer.werte.schaden, "Bohrer trifft jedes Ziel einmal und verliert Wirkung")


func _bohrziel(szene: Node, ort: Vector3) -> ZielZombie:
	var z := ZielZombie.new()
	z.sorte = ""
	z.max_leben = 1000.0
	z.position = ort
	szene.add_child(z)
	var zone := Area3D.new()
	zone.collision_layer = 4
	zone.collision_mask = 0
	zone.set_meta("zone", &"koerper")
	zone.set_meta("besitzer", z)
	z.add_child(zone)
	var form := CollisionShape3D.new()
	form.shape = SphereShape3D.new()
	zone.add_child(form)
	return z


func warte_bis(bedingung: Callable, sekunden: float) -> bool:
	var ende := Time.get_ticks_msec() + int(sekunden * 1000.0)
	while Time.get_ticks_msec() < ende:
		if bedingung.call():
			return true
		await process_frame
	return bedingung.call()


## Waffenwand im Testraum: Pumpgun nehmen, ein Schrotschuss trifft mit allen Kugeln und zählt als ein Treffer,
## Patrone für Patrone nachladen und abbrechen, zurück zur Pistole wechseln.
func teste_pumpgun_im_testraum(szene: Node, spieler: Spieler, ziel: ZielZombie) -> void:
	var wand := szene.get_tree().get_nodes_in_group(Wandkauf.GRUPPE_WAND)
	pruefe(wand.size() == Arsenal.ALLE.size(), "Waffenwand mit allen Waffen (%d)" % wand.size())
	var tafel: Wandkauf = null
	for w in wand:
		if Arsenal.kennung((w as Wandkauf).waffe) == "pumpgun":
			tafel = w
	if tafel == null:
		pruefe(false, "Pumpgun hängt an der Waffenwand")
		return
	pruefe(tafel.hindernis(spieler) == "" and tafel.kosten == 0 and tafel.text == "Pumpgun nehmen", "Waffenwand ist umsonst (%s)" % tafel.text)
	pruefe(tafel.benutzen(spieler), "Pumpgun von der Wand genommen")
	pruefe(spieler.arsenal.namen() == ["dienstpistole", "pumpgun"], "Pistole bleibt im ersten Platz (%s)" % [spieler.arsenal.namen()])
	var w := spieler.waffe
	pruefe(w.daten.name == "Pumpgun", "Pumpgun ist in der Hand")
	pruefe(not w.kann_schiessen(), "beim Ziehen wird noch nicht geschossen")
	pruefe(await warte_bis(w.ist_bereit, 2.0), "nach dem Ziehen ist die Pumpgun bereit")
	var hud: Hud = szene.find_children("*", "Hud", false, false)[0]
	pruefe(hud.waffe == w and hud._waffen_name.text == "Pumpgun", "HUD zeigt die Pumpgun")
	pruefe(hud._zweitwaffe.text.contains("Dienstpistole"), "HUD zeigt die zweite Waffe (%s)" % hud._zweitwaffe.text)
	# auf die Brust zielen, Streuung aus: alle acht Kugeln treffen denselben Zombie
	var brust: Area3D = null
	for a in ziel.find_children("*", "Area3D", true, false):
		if a.get_meta("zone") == &"koerper" and (brust == null or (a.get_child(0) as Node3D).global_position.y > (brust.get_child(0) as Node3D).global_position.y):
			brust = a
	var punkt := (brust.get_child(0) as Node3D).global_position
	var richtung := (punkt - spieler.kamera.global_position).normalized()
	spieler._blick = Vector2(rad_to_deg(atan2(-richtung.x, -richtung.z)), rad_to_deg(asin(richtung.y)))
	var streu := [w.werte.streuung_visier, w.werte.schrot_streuung]
	w.werte.streuung_visier = 0.0
	w.werte.schrot_streuung = 0.3
	w.zielen = 1.0
	for i in 3:
		await process_frame
	ziel.leben = 1000.0
	var zaehler := [0]
	w.getroffen.connect(func(_art): zaehler[0] += 1)
	pruefe(w.schiessen(), "Pumpgun schießt")
	var erwartet := w.daten.schrot * Schaden.berechne(w.daten, &"koerper", spieler.kamera.global_position.distance_to(punkt))
	pruefe(absf((1000.0 - ziel.leben) - erwartet) < erwartet * 0.1, "alle Kugeln treffen (%.0f von %.0f)" % [1000.0 - ziel.leben, erwartet])
	pruefe(zaehler[0] == 1, "eine Ladung Schrot ist ein Treffer (%d)" % zaehler[0])
	pruefe(w.magazin.inhalt == 5, "eine Patrone verbraucht (%d)" % w.magazin.inhalt)
	w.werte.streuung_visier = streu[0]
	w.werte.schrot_streuung = streu[1]
	# nachladen Patrone für Patrone, Schießen bricht ab
	w._abklingen = 0.0
	w.magazin.inhalt = 2
	w.nachladen()
	pruefe(w.laedt_nach and w.magazin.inhalt == 2, "Nachladen beginnt")
	pruefe(await warte_bis(func(): return w.magazin.inhalt >= 3, 2.0), "eine Patrone nach der anderen (%d)" % w.magazin.inhalt)
	pruefe(w.magazin.inhalt < 6, "nicht alles auf einmal")
	w.nachladen_abbrechen()
	var drin := w.magazin.inhalt
	pruefe(not w.laedt_nach and w.kann_schiessen(), "Abbrechen: sofort wieder schussbereit")
	await warte_bis(func(): return false, 0.8)
	pruefe(w.magazin.inhalt == drin, "nach dem Abbruch kommen keine Patronen mehr dazu")
	w.nachladen()
	pruefe(await warte_bis(func(): return not w.laedt_nach, 6.0) and w.magazin.inhalt == 6, "ganz nachgeladen (%d)" % w.magazin.inhalt)
	# zurück zur Pistole
	pruefe(spieler.arsenal.wechseln(0) and spieler.waffe.daten.name == "Dienstpistole", "Wechsel zurück zur Pistole")
	pruefe(not w.visible and spieler.waffe.visible, "nur die Waffe in der Hand ist zu sehen")
	pruefe(hud.waffe == spieler.waffe and hud._zweitwaffe.text.contains("Pumpgun"), "HUD folgt dem Wechsel")
	pruefe(not spieler.arsenal.wechseln(0), "Wechsel auf dieselbe Waffe tut nichts")


func teste_atlas() -> void:
	var z := RandomNumberGenerator.new()
	z.seed = 5
	var groessen: Array[Vector2i] = []
	for i in 90:
		groessen.append(Vector2i(z.randi_range(2, 30), z.randi_range(2, 30)))
	var atlas := ZombieKoerper.packen(groessen, 128)
	var orte: Array[Vector2i] = atlas.orte
	var format: Vector2i = atlas.groesse
	pruefe(format.x == 128 and format.y >= 32 and (format.y & (format.y - 1)) == 0, "Atlas ist eine Zweierpotenz hoch (%s)" % format)
	var ok_innen := true
	var ok_frei := true
	for i in groessen.size():
		var a := Rect2i(orte[i] - Vector2i.ONE, groessen[i] + Vector2i(2, 2))
		ok_innen = ok_innen and a.position.x >= 0 and a.position.y >= 0 and a.end.x <= format.x and a.end.y <= format.y
		for j in range(i + 1, groessen.size()):
			var b := Rect2i(orte[j] - Vector2i.ONE, groessen[j] + Vector2i(2, 2))
			ok_frei = ok_frei and not a.intersects(b)
	pruefe(ok_innen, "alle Flächen samt Rand liegen im Atlas")
	pruefe(ok_frei, "keine Fläche überdeckt eine andere")
	var zaehler := {}
	for i in 3000:
		var sorte := ZombieKoerper.zufall(z)
		zaehler[sorte] = zaehler.get(sorte, 0) + 1
	pruefe(zaehler.size() == ZombieKoerper.VARIANTEN.size(), "Zufall liefert alle Sorten")
	pruefe(zaehler.get("koloss", 0) < zaehler.get("laborant", 0), "der Koloss kommt seltener")


## Blockmänner: Kästen, Netze, Texturen, Trefferzonen und der abfliegende Kopf.
func teste_blockmaenner() -> void:
	var welt := Node3D.new()
	root.add_child(welt)
	for sorte: String in ZombieKoerper.SORTEN:   # auch die Spezialgegner
		var f := ZombieKoerper.laden(welt, sorte)
		pruefe(f.skelett != null and f.anim != null, "%s: Skelett und Animationen" % sorte)
		if f.skelett == null or f.anim == null:
			continue
		for a in ["Idle", "Walk", "Run", "Run_Arms", "Crawl", "Punch", "HitReact", "Death"]:
			pruefe(f.anim.has_animation(a), "%s: Animation %s vorhanden" % [sorte, a])
		var netze := f.skelett.find_children("*", "MeshInstance3D", false, false)
		pruefe(netze.size() == 2, "%s: nur Körper- und Kopfnetz, die Vorlage ist weg (%d)" % [sorte, netze.size()])
		var bau := ZombieKoerper.bau_fuer(sorte, f.skelett)
		var skala: float = bau.skala
		var teile: Array = bau.teile
		var arten := {}
		var zonen := {}
		var mitten := {}
		var gut := true
		for t: Dictionary in teile:
			arten[t.art] = arten.get(t.art, 0) + 1
			zonen[t.zone] = true
			var g: Vector3 = t.groesse
			gut = gut and g.x > 0.01 and g.y > 0.01 and g.z > 0.01 and f.skelett.find_bone(t.knochen) >= 0
			mitten[t.art + String(t.seite_lr) + str(arten[t.art])] = ZombieKoerper._ruhe(f.skelett, t.knochen) * (t.lage as Transform3D).origin
		pruefe(gut, "%s: alle Kästen haben Maße und hängen an echten Knochen" % sorte)
		pruefe(arten.get("kopf", 0) == 1 and arten.get("brust", 0) == 1 and arten.get("becken", 0) == 1, "%s: ein Kopf, eine Brust, ein Becken" % sorte)
		for glied in ["arm_o", "arm_u", "bein_o", "bein_u", "schuh"]:
			pruefe(arten.get(glied, 0) == 2, "%s: zwei Teile %s" % [sorte, glied])
		pruefe(zonen.has(&"kopf") and zonen.has(&"koerper") and zonen.has(&"glied"), "%s: Kopf-, Körper- und Gliedzonen" % sorte)
		var stumpf: Dictionary = teile.filter(func(t: Dictionary) -> bool: return t.art == "stumpf")[0]
		var kopf_teil: Dictionary = teile.filter(func(t: Dictionary) -> bool: return t.art == "kopf")[0]
		var im_kopf := AABB(-(kopf_teil.groesse as Vector3) * 0.5, kopf_teil.groesse).grow(0.001)
		var stumpf_im_kopf := (kopf_teil.lage as Transform3D).affine_inverse() * (stumpf.lage as Transform3D)
		var drin := true
		for ecke in 8:
			var e := Vector3(1 if ecke & 1 else -1, 1 if ecke & 2 else -1, 1 if ecke & 4 else -1) * (stumpf.groesse as Vector3) * 0.5
			drin = drin and im_kopf.has_point(stumpf_im_kopf * e)
		pruefe(drin and stumpf.knochen == kopf_teil.knochen, "%s: Halsstumpf steckt unsichtbar im Kopf" % sorte)
		var kopf: Vector3 = mitten["kopf1"]
		pruefe(kopf.y > (mitten["brust1"] as Vector3).y and kopf.y > (mitten["becken1"] as Vector3).y, "%s: Kopf sitzt über dem Rumpf" % sorte)
		pruefe(kopf.y * skala > 1.1 and kopf.y * skala < 2.2, "%s: Kopfhöhe passt zum Spieler (%.2f m)" % [sorte, kopf.y * skala])
		for art in ["arm_o", "bein_u", "schuh"]:
			var l: Vector3 = mitten[art + "L" + "1"]
			var r: Vector3 = mitten[art + "R" + "2"]
			pruefe(l.x > 0.0 and absf(l.x + r.x) < 0.02 and absf(l.y - r.y) < 0.02, "%s: %s links und rechts spiegelbildlich" % [sorte, art])
		for t: Dictionary in teile:
			if t.art == "schuh":
				var unten := (mitten["schuh" + String(t.seite_lr) + ("1" if t.seite_lr == "L" else "2")] as Vector3).y - (t.groesse as Vector3).y * 0.5
				pruefe(unten > -0.03 and unten < 0.05, "%s: Schuh steht auf dem Boden (%.3f)" % [sorte, unten])
		var stoff: ShaderMaterial = bau.stoff
		var atlas: Texture2D = stoff.get_shader_parameter("atlas")
		pruefe(atlas != null and Vector2i(atlas.get_size()) == bau.atlas, "%s: Pixeltextur im Atlasformat" % sorte)
		var leucht: Texture2D = stoff.get_shader_parameter("leucht")
		var bild := leucht.get_image()
		bild.clear_mipmaps()
		var helle := 0
		for y in bild.get_height():
			for x in bild.get_width():
				if bild.get_pixel(x, y).r > 0.3:
					helle += 1
		pruefe(helle >= 2 and helle < 40, "%s: nur die Augen leuchten (%d Pixel samt Rand)" % [sorte, helle])
		var besitzer := RefCounted.new()
		var z := f.zonen(besitzer)
		var mit_zone := teile.filter(func(t: Dictionary) -> bool: return t.zone != &"")
		pruefe(z.size() == mit_zone.size() and z.size() == teile.size() - 1, "%s: eine Trefferzone pro Kasten, nur der Halsstumpf ohne" % sorte)
		var richtig := true
		for flaeche in z:
			richtig = richtig and flaeche.collision_layer == 4 and flaeche.get_meta("besitzer") == besitzer and flaeche.get_meta("zone") in [&"kopf", &"koerper", &"glied"]
		pruefe(richtig, "%s: Zonen auf Ebene 4 mit Zone und Besitzer" % sorte)
		await process_frame
		var kopf_zone: Area3D = null
		for flaeche in z:
			if flaeche.get_meta("teil") == "kopf":
				kopf_zone = flaeche
		var klotz := f.kopf_ab(welt, Vector3(0, 0, -1))
		pruefe(klotz != null and not f.hat_kopf() and klotz.get_parent() == welt, "%s: Kopf fliegt ab" % sorte)
		if klotz and kopf_zone:
			var abstand := klotz.global_position.distance_to((kopf_zone.get_child(0) as Node3D).global_position)
			pruefe(abstand < 0.05, "%s: abgeflogener Kopf startet am Hals (%.3f)" % [sorte, abstand])
			pruefe(klotz.linear_velocity.y > 0.0 and klotz.linear_velocity.z < 0.0, "%s: Kopf fliegt hoch und in Schussrichtung" % sorte)
			pruefe(klotz.collision_layer == 0, "%s: abgeflogener Kopf hält keine Schüsse auf" % sorte)
		pruefe(f.kopf_ab(welt, Vector3.FORWARD) == null, "%s: ohne Kopf fliegt nichts mehr" % sorte)
		f.kopf_wieder()
		pruefe(f.hat_kopf(), "%s: Kopf wieder dran" % sorte)
	welt.queue_free()
	await process_frame


# --- Run-Modus -------------------------------------------------------------------------------------

func teste_run() -> void:
	pruefe(Run.anzahl() == 3, "ein Run hat drei Abschnitte")
	var namen := []
	for i in Run.anzahl():
		var a := Run.abschnitt(i)
		namen.append(a.name)
		pruefe(not BunkerPlan.schott_lage(a.von, a.bereich).is_empty(), "Schott vor %s steht im Grundriss" % a.name)
		if i > 0:
			pruefe(int(a.von) == int(Run.abschnitt(i - 1).bereich), "%s schließt an den Abschnitt davor an" % a.name)
	pruefe(namen == ["Lager", "Labor", "Reaktorhalle"], "Lager, Labor, Reaktorhalle (%s)" % [namen])
	pruefe(int(Run.abschnitt(0).von) == BunkerPlan.EINGANG, "der Run beginnt in der Schachthalle")
	pruefe(Run.abschnitt(99).name == "Reaktorhalle" and Run.abschnitt(-1).name == "Lager", "Abschnitt außerhalb wird begrenzt")
	# Kernsplitter: jeder Abschnitt zählt, ein ganzer Run deutlich mehr als eine gute Partie im Wellen-Modus
	pruefe(Run.splitter_roh(0, false, 0) == 0, "ohne Abschnitt keine Splitter")
	pruefe(Run.splitter_roh(1, false, 16) == Run.SPLITTER_ABSCHNITT + 2, "ein Abschnitt und 16 Kills")
	var ganz := Run.splitter_roh(3, true, 160)
	pruefe(ganz > Run.splitter_roh(2, false, 160) + Run.SPLITTER_ABSCHNITT, "der ganze Run bringt einen Bonus")
	pruefe(ganz > Skilltree.splitter_fuer(10, 160) * 1.5, "ganzer Run bringt deutlich mehr als Welle 10 (%d)" % ganz)
	var baum := Skilltree.new()
	pruefe(baum.run_abrechnen(20) == 20 and baum.splitter == 20, "Run wird im Skilltree gutgeschrieben")
	baum.stufen = {"kernsinn": 2}
	pruefe(baum.run_abrechnen(20) == 24, "Kernsinn gibt auch im Run mehr Splitter")
	pruefe(baum.beste_welle == 0, "ein Run ändert die beste Welle nicht")
	# Labor wird mit jeder Probe härter, Texte
	pruefe(Run.labor_welle(0) == Run.LABOR_WELLE and Run.labor_welle(3) == Run.LABOR_WELLE + 3, "jede Probe macht das Labor härter")
	pruefe(Run.labor_max(Wellen.Stufe.NORMAL) < Wellen.max_gleichzeitig(Wellen.Stufe.NORMAL), "im Labor weniger gleichzeitig als in einer Welle")
	pruefe(Run.ziel_text(0, 1) == "Halte das Lager · Welle 2 von 4", "Ziel im Lager (%s)" % Run.ziel_text(0, 1))
	pruefe(Run.ziel_text(1, 2) == "Birg die Proben · 2 von 5", "Ziel im Labor (%s)" % Run.ziel_text(1, 2))
	pruefe(Run.ziel_text(1, 5).begins_with("Proben geborgen"), "alle Proben: aufräumen")
	pruefe(Run.ende_zeile({"geschafft": true, "zeit": 1394.0}) == "Run geschafft in 23:14 min", "Endzeile geschafft")
	var zeile := Run.ende_zeile({"abschnitt": 1, "proben": 3})
	pruefe(zeile == "Gefallen in Abschnitt 2 von 3: Labor (3 von 5 Proben)", "Endzeile gefallen (%s)" % zeile)
	# Endboss
	pruefe(ZombieKoerper.SORTEN.has(Reaktorwesen.SORTE) and Reaktorwesen.SORTE not in ZombieKoerper.VARIANTEN, "Reaktorwesen hat ein eigenes Aussehen")
	pruefe("kern" in ZombieKoerper.SORTEN[Reaktorwesen.SORTE].extras, "Reaktorwesen hat einen glühenden Kern")
	var leicht := Reaktorwesen.werte(Wellen.Stufe.LEICHT, null)
	var schwer := Reaktorwesen.werte(Wellen.Stufe.SCHWER, null)
	pruefe(leicht.leben < Reaktorwesen.LEBEN and schwer.leben > Reaktorwesen.LEBEN and schwer.schaden > leicht.schaden, "Reaktorwesen folgt der Schwierigkeit")
	pruefe(1.75 * Reaktorwesen.GROESSE < 3.2, "Reaktorwesen passt durch die Schotte")
	pruefe(Reaktorwesen.HELFER_BEI[0] > Reaktorwesen.HELFER_BEI[1], "Helfer bei zwei Dritteln, dann bei einem Drittel")


func teste_runkarten() -> void:
	var z := RandomNumberGenerator.new()
	z.seed = 5
	var mp := Arsenal.daten("maschinenpistole")
	var lage := {"waffe": mp, "aufsaetze": ["rotpunkt"], "resonanz": "", "resonanz_stufe": 0, "module": [], "plaetze": 4, "abschnitt": 1}
	var arten := {}
	var ids := {}
	for i in 300:
		var zug := Runkarten.ziehen(z, lage, [], 3)
		pruefe(zug.size() == 3, "drei Karten pro Zug")
		var im_zug := {}
		var selten := 0
		for k in zug:
			im_zug[k.id] = true
			arten[k.art] = true
			ids[k.id] = true
			if k.selten:
				selten += 1
			pruefe(String(k.text) != "", "Karte %s hat einen Text" % k.id)
			if k.art == "aufsatz":
				pruefe(Aufsaetze.passt(k.wert, mp) == "" and k.wert != "rotpunkt", "Aufsatz %s passt an die MP" % k.wert)
				pruefe(Aufsaetze.platz_von(k.wert) != "optik", "zuerst Aufsätze für leere Plätze (%s)" % k.wert)
			if k.art == "punkte":
				pruefe(k.wert == Runkarten.KRIEGSKASSE[1], "Kriegskasse nach Abschnitt 2")
			if k.art == "resonanz":
				pruefe(Resonanz.ARTEN.has(k.wert[0]) and k.wert[1] == 1, "Resonanz beginnt bei Stufe I")
		pruefe(im_zug.size() == zug.size(), "keine Karte doppelt im Zug")
		pruefe(selten <= 1, "höchstens eine seltene Karte im Zug")
		if fehler > 0:
			break
	pruefe(arten.size() == Runkarten.ART_NAMEN.size(), "alle Arten kommen vor (%s)" % [arten.keys()])
	pruefe(ids.size() == Runkarten.KARTEN.size(), "jede Karte kommt vor (%d von %d)" % [ids.size(), Runkarten.KARTEN.size()])
	# was nichts bringt, kommt nicht
	var voll := {"waffe": mp, "aufsaetze": [], "resonanz": "echo", "resonanz_stufe": 3, "module": ["panzerplatte", "handschuh", "leisesohlen", "injektor"],
		"plaetze": 4, "abschnitt": 0}
	var kraefte: Array = []
	for id: String in Runkarten.KARTEN:
		if Runkarten.KARTEN[id].art == "kraft":
			kraefte.append(id)
	for i in 100:
		for k in Runkarten.ziehen(z, voll, kraefte, 3):
			pruefe(k.art in ["aufsatz", "punkte"], "voller Anzug, Resonanz III, alle Kräfte genommen: nur Aufsatz oder Punkte (%s)" % k.id)
	var zerleger := {"waffe": Arsenal.daten("zerleger"), "aufsaetze": [], "resonanz": "zeitriss", "resonanz_stufe": 1, "module": [],
		"plaetze": 4, "abschnitt": 2}
	for i in 100:
		for k in Runkarten.ziehen(z, zerleger, [], 3):
			pruefe(k.art != "aufsatz", "Sonderwaffen bekommen keine Aufsätze")
			if k.art == "resonanz":
				pruefe(k.wert[0] == "zeitriss" and k.wert[1] == 2, "Resonanz: dieselbe eine Stufe höher")
	pruefe(Runkarten.ziehen(z, {}, kraefte, 3).size() <= 3, "ohne Waffe geht es auch")

