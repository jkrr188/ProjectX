class_name Einrichtung
extends RefCounted
## Einrichtung und Licht der sieben Bereiche und ihrer Gänge: Regale, Tanks, Generatoren, Reaktor,
## Tische, Betten, Rohre, Schilder und Lampen. Koordinaten passen zu BunkerPlan.RAEUME.

const FABRIK := "res://assets/fabrik/"
const STATION := "res://assets/station/"
const PROPS := "res://assets/props/"
const KLANG := "res://assets/klang/"

var bunker: Bunker
var bau: Bau
var licht: Beleuchtung
var _zufall := RandomNumberGenerator.new()
var _rohr_stoff: Material
var _stahl: Material


func _init(b: Bunker) -> void:
	bunker = b
	bau = b.bau
	licht = b.licht
	_zufall.seed = 9
	_rohr_stoff = Stoffe.metall(Color(0.3, 0.27, 0.22), 0.45)
	_stahl = Stoffe.metall(Color(0.32, 0.33, 0.33), 0.45, 0.85)


func alles() -> void:
	_bereich(BunkerPlan.EINGANG)
	_eingang()
	_bereich(BunkerPlan.LAGER)
	_gang_lager()
	_lager()
	_bereich(BunkerPlan.LABOR)
	_gang_labor()
	_labor()
	_bereich(BunkerPlan.REAKTOR)
	_gaenge_reaktor()
	_reaktor()
	_bereich(BunkerPlan.GENERATOR)
	_gang_generator()
	_generator()
	_bereich(BunkerPlan.KANTINE)
	_gang_kantine()
	_kantine()
	_bereich(BunkerPlan.WERKSTATT)
	_gang_werkstatt()
	_werkstatt()
	_geraeusche()


## Ort aus dem Rohmaß des Grundrisses in Spielkoordinaten (siehe BunkerPlan.strecken).
func _s(v: Vector3) -> Vector3:
	return BunkerPlan.strecken(v)


func _bereich(b: int) -> void:
	bau.ebene = Bunker.ebene_von(b)


# --- Schachthalle: x -7..7, z 0..12, Höhe 6, Förderschacht in der Mitte -------------------------
# Südlich hängt die Schleusenkammer an (x -3..3, z 12..16.5, Höhe 3.6), nördlich führt ein Schott in die Werkstatt.

func _eingang() -> void:
	var mitte := BunkerPlan.SCHACHT
	_foerderkorb(mitte)
	_schacht_oben(mitte)
	# Warnstreifen am Boden rund um den Schacht, Schienen von der Schleuse zum Korb
	var s := BunkerPlan.SCHACHT_GROESSE / 2.0 + 0.25
	for seite in [-1.0, 1.0]:
		bau.block(mitte + Vector3(0, 0.012, seite * s), Vector3(2.0 * s + 0.5, 0.02, 0.5), Stoffe.warnstreifen(), false, 0.0, false)
		bau.block(mitte + Vector3(seite * s, 0.012, 0), Vector3(0.5, 0.02, 2.0 * s - 0.5), Stoffe.warnstreifen(), false, 0.0, false)
	for x in [-0.55, 0.55]:
		bau.block(_s(Vector3(x, 0.03, 12.4)), Vector3(0.08, 0.06, 7.8 * BunkerPlan.SKALA), _stahl, false, 0.0, false)
	for z in range(9, 17):
		bau.block(_s(Vector3(0, 0.015, z + 0.2)), Vector3(1.5, 0.03, 0.18), Stoffe.metall(Color(0.2, 0.16, 0.12), 0.8, 0.2), false, 0.0, false)
	# Schilder: über dem Schott zur Werkstatt der Name, über den Durchgängen die Richtungen
	_schild("SCHACHT 9", _s(Vector3(0, 5.15, 0.03)), Vector3(0, 0, 1), 0.012, Color(0.85, 0.82, 0.72, 0.8))
	_schild("FORSCHUNGSBUNKER · EBENE -3", _s(Vector3(0, 4.45, 0.03)), Vector3(0, 0, 1), 0.005, Color(0.8, 0.78, 0.7, 0.7))
	_schild("← LAGER", _s(Vector3(-6.97, 3.75, 5.0)), Vector3(1, 0, 0), 0.006)
	_schild("KANTINE →", _s(Vector3(6.97, 3.75, 5.0)), Vector3(-1, 0, 0), 0.006)
	# Licht. Ohne Strom: Lichtsäule aus dem Schacht, Birne im Korb, ein Akku-Scheinwerfer, Notlicht.
	# Mit Strom: vier Hängelampen. Die Ecken bleiben dunkel, hinter Kisten und Spinden kann man sich ducken.
	licht.scheinwerfer(_s(Vector3(5.7, 0, 11.3)), _s(Vector3(-6.5, 1.0, 9.6)), 7.5)
	for x in [-4.4, 4.4]:
		for z in [3.0, 9.0]:
			licht.haengelampe(_s(Vector3(x, 4.4, z)), x < 0 and z > 5.0, x > 0 and z < 5.0, 6.0, 48.0)
	licht.notlampe(_s(Vector3(-6.93, 2.6, 2.2)), Vector3(1, 0, 0))
	licht.notlampe(_s(Vector3(6.93, 2.6, 7.8)), Vector3(-1, 0, 0), true)
	licht.notlampe(_s(Vector3(-4.2, 3.0, 11.93)), Vector3(0, 0, -1))
	# Deckung: Betonleitwand und Kabeltrommel im Ring um den Korb, Kisten und Spinde in den Ecken
	_leitwand(_s(Vector3(-4.4, 0, 5.2)), 90.0)
	_leitwand(_s(Vector3(3.2, 0, 10.6)), 8.0)
	_kabeltrommel(_s(Vector3(4.6, 0, 6.4)), 0.0)
	_kistenstapel(_s(Vector3(-6.2, 0, 0.9)))
	for x in [3.0, 3.75]:
		bau.modell(STATION + "container-tall.glb", _s(Vector3(x, 0, 0.55)), 180.0, 1.9)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(6.3, 0, 11.3)), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(5.6, 0, 11.5)), 40.0, 1.15)
	bau.modell(PROPS + "trashbag_1.gltf", _s(Vector3(-6.4, 0, 11.4)), 30.0, 1.2)
	bau.modell(PROPS + "blood_2.gltf", _s(Vector3(-2.4, 0.0, 8.8)), 30.0, 1.0, false)
	# Rohre unter der Decke und eine Leitung zum Schacht
	_rohr(_s(Vector3(-7, 5.5, 0.45)), _s(Vector3(7, 5.5, 0.45)), 0.14)
	_rohr(_s(Vector3(-7, 5.65, 0.85)), _s(Vector3(7, 5.65, 0.85)), 0.08)
	_rohr(_s(Vector3(-6.55, 5.3, 0)), _s(Vector3(-6.55, 5.3, 12)), 0.12)
	_rohr(_s(Vector3(6.55, 5.4, 0)), _s(Vector3(6.55, 5.4, 12)), 0.1)
	# Munitionsschrank an der Ostwand, erste Wandwaffe gegenüber im Licht des Scheinwerfers
	_munitionsschrank(_s(Vector3(7, 0, 9.6)), Vector3(-1, 0, 0))
	bunker.wandkauf("wachpistole", _s(Vector3(-7, 0, 9.6)), Vector3(1, 0, 0))
	_schleuse()


## Förderkorb: Stahlrahmen mit Gitterwänden, steckt unten im Schacht fest. Durch das Gitter sieht und schießt man
## hindurch, nur der Spieler kommt nicht hinein (Sperre auf Ebene 16); die Eckpfosten sind fest.
func _foerderkorb(mitte: Vector3) -> void:
	var b := 1.5
	var h := 3.1
	var rahmen := Stoffe.metall(Color(0.36, 0.3, 0.16), 0.6, 0.7)
	bau.block(mitte + Vector3(0, 0.07, 0), Vector3(2 * b, 0.14, 2 * b), Stoffe.metall(Color(0.2, 0.2, 0.2), 0.7, 0.6), false)
	for x in [-b, b]:
		for z in [-b, b]:
			bau.block(mitte + Vector3(x, h / 2.0, z), Vector3(0.16, h, 0.16), rahmen)
	bau.block(mitte + Vector3(0, h + 0.06, 0), Vector3(2 * b + 0.16, 0.12, 2 * b + 0.16), rahmen, false)
	for seite in [-1.0, 1.0]:
		for y in [0.1, 1.1, 2.2, h]:
			bau.block(mitte + Vector3(0, y, seite * b), Vector3(2 * b, 0.08, 0.08), rahmen, false, 0.0, false)
			bau.block(mitte + Vector3(seite * b, y, 0), Vector3(0.08, 0.08, 2 * b), rahmen, false, 0.0, false)
		bau.block(mitte + Vector3(0, h / 2.0, seite * b), Vector3(2 * b - 0.1, h - 0.1, 0.03), Stoffe.gitter(), false, 0.0, true)
		bau.block(mitte + Vector3(seite * b, h / 2.0, 0), Vector3(0.03, h - 0.1, 2 * b - 0.1), Stoffe.gitter(), false, 0.0, true)
	bau.kollision(Transform3D(Basis.IDENTITY, mitte + Vector3(0, 1.6, 0)), Vector3(2 * b + 0.1, 3.2, 2 * b + 0.1), Spieler.EBENE_SPERRE)
	# Tor nach Süden mit Kette, Schild „außer Betrieb“
	bau.block(mitte + Vector3(0, 1.3, b + 0.07), Vector3(0.08, 0.5, 0.06), Stoffe.metall(Color(0.12, 0.12, 0.12), 0.5), false, 0.0, false)
	bau.block(mitte + Vector3(0, 1.05, b + 0.09), Vector3(0.12, 0.14, 0.08), Stoffe.metall(Color(0.55, 0.45, 0.18), 0.4, 0.9), false, 0.0, false)
	_schild("FÖRDERKORB 2", mitte + Vector3(0, 2.75, b + 0.06), Vector3(0, 0, 1), 0.0024, Color(0.9, 0.82, 0.55, 0.9))
	_schild("AUSSER BETRIEB", mitte + Vector3(0, 1.55, b + 0.06), Vector3(0, 0, 1), 0.0019, Color(0.95, 0.35, 0.2, 0.9))
	# drinnen: Birne im Drahtkorb (flackert, Akku), umgestürzte Kiste, Blut
	licht.kaefiglampe(mitte + Vector3(0, h - 0.25, 0), 1.6, 5.5, true)
	bau.modell(FABRIK + "box-large.glb", mitte + Vector3(-0.7, 0.14, -0.6), 25.0, 0.9, false)
	bau.modell(PROPS + "blood_1.gltf", mitte + Vector3(0.4, 0.15, 0.3), 70.0, 0.7, false)


## Schacht über dem Korb: vier Wände bis 20 m, Führungsschienen, Seile, Querstreben und oben das Arbeitslicht.
func _schacht_oben(mitte: Vector3) -> void:
	var s := BunkerPlan.SCHACHT_GROESSE / 2.0
	var oben := 20.0
	var unten := 6.0
	var wand := Stoffe.beton(Color(0.27, 0.27, 0.26), 0.9, 0.3)
	var hoehe := oben - unten
	for seite in [-1.0, 1.0]:
		bau.block(mitte + Vector3(0, unten + hoehe / 2.0, seite * (s + 0.2)), Vector3(2 * s + 0.8, hoehe, 0.4), wand, false)
		bau.block(mitte + Vector3(seite * (s + 0.2), unten + hoehe / 2.0, 0), Vector3(0.4, hoehe, 2 * s), wand, false)
	bau.block(mitte + Vector3(0, oben + 0.25, 0), Vector3(2 * s + 0.8, 0.5, 2 * s + 0.8), wand, false)
	for x in [-1.0, 1.0]:
		bau.block(mitte + Vector3(x * (s - 0.12), oben / 2.0, 0), Vector3(0.14, oben, 0.22), _stahl, false)
		_rohr(mitte + Vector3(x * 0.45, 3.2, 0), mitte + Vector3(x * 0.45, oben - 0.5, 0), 0.045, Stoffe.metall(Color(0.1, 0.1, 0.1), 0.6, 0.6))
	for y in [8.5, 11.5, 14.5, 17.5]:
		bau.block(mitte + Vector3(0, y, -0.9), Vector3(2 * s, 0.18, 0.14), _stahl, false)
		bau.block(mitte + Vector3(0.9, y + 1.0, 0), Vector3(0.14, 0.18, 2 * s), _stahl, false)
	licht.schachtlicht(mitte + Vector3(0, oben - 1.2, 0), 18.0, 11.0)


## Schleusenkammer: Sackgasse vor dem verriegelten Außentor, fast dunkel. Wer sich hier versteckt, hat nur einen Ausweg.
func _schleuse() -> void:
	var tor := Stoffe.metall(Color(0.3, 0.31, 0.3), 0.5, 0.85)
	bau.block(_s(Vector3(0, 1.55, 16.36)), Vector3(4.6 * BunkerPlan.SKALA, 3.1, 0.28), tor)
	for x in [-2.45, 2.45]:
		bau.block(_s(Vector3(x, 1.6, 16.3)), Vector3(0.3, 3.2, 0.4), Stoffe.warnstreifen(), false)
	for y in [0.8, 1.7, 2.6]:
		bau.block(_s(Vector3(0, y, 16.18)), Vector3(4.4 * BunkerPlan.SKALA, 0.14, 0.1), Stoffe.metall(Color(0.18, 0.18, 0.18), 0.6), false)
	bau.zylinder(_s(Vector3(0, 1.6, 16.16)), 0.5, 0.12, Stoffe.metall(Color(0.22, 0.2, 0.17), 0.55), Vector3.BACK)
	_schild("SCHLEUSE VERRIEGELT", _s(Vector3(0, 3.3, 16.05)), Vector3(0, 0, -1), 0.0036, Color(0.95, 0.3, 0.2))
	_schild("DEKONTAMINATION", _s(Vector3(-2.97, 2.6, 14.2)), Vector3(1, 0, 0), 0.005, Color(0.85, 0.85, 0.75, 0.75))
	# Duschbogen der Dekontamination mit Düsen
	var rohr := Stoffe.metall(Color(0.55, 0.55, 0.5), 0.4, 0.8)
	for x in [-2.7, 2.7]:
		bau.block(_s(Vector3(x, 1.5, 13.6)), Vector3(0.12, 3.0, 0.12), rohr)
	_rohr(_s(Vector3(-2.7, 3.0, 13.6)), _s(Vector3(2.7, 3.0, 13.6)), 0.06, rohr)
	for x in [-1.8, -0.6, 0.6, 1.8]:
		bau.block(_s(Vector3(x, 2.88, 13.6)), Vector3(0.1, 0.14, 0.1), _stahl, false, 0.0, false)
	# Lore auf den Schienen als Deckung, Spinde an der Ostwand
	_lore(_s(Vector3(0, 0, 14.9)))
	for z in [14.9, 15.65]:
		bau.modell(STATION + "container-tall.glb", _s(Vector3(2.45, 0, z)), -90.0, 1.9)
	bau.modell(PROPS + "trashbag_2.gltf", _s(Vector3(-2.4, 0, 15.9)), 80.0, 1.1)
	licht.notlampe(_s(Vector3(-2.93, 2.3, 15.6)), Vector3(1, 0, 0), true, 1.2)
	licht.rundumlicht(_s(Vector3(0, 3.35, 15.9)), 6.0)
	licht.neonroehre(_s(Vector3(0, 3.35, 13.0)), true, false, true)


## Betonleitwand (New-Jersey-Profil aus zwei Stufen): hüfthohe Deckung.
func _leitwand(ort: Vector3, drehung: float) -> void:
	var beton := Stoffe.beton(Color(0.55, 0.54, 0.5), 0.9, 0.5)
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	bau.block(ort + Vector3(0, 0.2, 0), Vector3(2.4, 0.4, 0.62), beton, false, drehung)
	bau.block(ort + Vector3(0, 0.62, 0), Vector3(2.4, 0.46, 0.3), beton, false, drehung)
	bau.block(ort + b * Vector3(0, 0.32, 0.315), Vector3(2.4, 0.12, 0.01), Stoffe.warnstreifen(), false, drehung, false)
	bau.kollision(Transform3D(b, ort + Vector3(0, 0.45, 0)), Vector3(2.4, 0.9, 0.62))


## Große Kabeltrommel aus Holz auf der Seite liegend.
func _kabeltrommel(ort: Vector3, drehung: float) -> void:
	var holz := Stoffe.farbe(Color(0.36, 0.25, 0.15), 0.9)
	var achse := Basis(Vector3.UP, deg_to_rad(drehung))
	for seite in [-0.45, 0.45]:
		var scheibe := bau.zylinder(ort + achse * Vector3(seite, 0.85, 0), 0.85, 0.08, holz, Vector3.RIGHT, false, 18)
		scheibe.rotation_degrees.y = drehung
	var kern := bau.zylinder(ort + Vector3(0, 0.85, 0), 0.55, 0.82, Stoffe.metall(Color(0.08, 0.08, 0.08), 0.7, 0.3), Vector3.RIGHT, false, 18)
	kern.rotation_degrees.y = drehung
	bau.kollision(Transform3D(achse, ort + Vector3(0, 0.85, 0)), Vector3(1.0, 1.7, 1.6))


## Kisten auf Paletten in einer Ecke: dahinter ist es dunkel.
func _kistenstapel(ort: Vector3) -> void:
	_palette(ort, 8.0)
	bau.modell(FABRIK + "box-large.glb", ort + Vector3(1.2, 0, 0.3), -15.0, 1.1)
	bau.modell(FABRIK + "box-large.glb", ort + Vector3(1.1, 0.55, 0.2), 20.0, 1.0)
	bau.modell(FABRIK + "box-wide.glb", ort + Vector3(0.2, 0, 1.4), 80.0, 1.0)


## Förderwagen (Lore) mit Schutt.
func _lore(ort: Vector3) -> void:
	var rost := Stoffe.metall(Color(0.32, 0.22, 0.14), 0.75, 0.6)
	bau.block(ort + Vector3(0, 0.75, 0), Vector3(1.1, 0.8, 1.7), rost, false)
	bau.block(ort + Vector3(0, 1.12, 0), Vector3(0.95, 0.06, 1.55), Stoffe.beton(Color(0.3, 0.29, 0.27), 0.95, 0.8), false, 0.0, false)
	for z in [-0.55, 0.55]:
		for x in [-0.55, 0.55]:
			bau.zylinder(ort + Vector3(x, 0.22, z), 0.2, 0.08, Stoffe.metall(Color(0.12, 0.12, 0.12), 0.6), Vector3.RIGHT)
	bau.kollision(Transform3D(Basis.IDENTITY, ort + Vector3(0, 0.6, 0)), Vector3(1.1, 1.2, 1.7))


# --- Werkstatt: x -11..11, z -15..-3, Höhe 5.5, Schott von der Schachthalle aus -----------------
# Platz für die Upgrade-Maschine (Versuchsstand an der Nordwand) und die Werkbank (Lochwand im Westen),
# siehe BunkerPlan.PLAETZE. Zwei Pfeiler zum Umkreisen, Maschinen und Regale als Deckung.

func _gang_werkstatt() -> void:
	licht.neonroehre(_s(Vector3(0, 3.0, -1.5)), true, false, true)
	licht.notlampe(_s(Vector3(-1.43, 2.4, -1.5)), Vector3(1, 0, 0))
	_rohr(_s(Vector3(1.1, 2.85, -3)), _s(Vector3(1.1, 2.85, 0)), 0.1)


func _werkstatt() -> void:
	_versuchsstand(BunkerPlan.PLAETZE.upgrade_maschine.ort)
	_werkbankplatz(BunkerPlan.PLAETZE.werkbank.ort)
	# Pfeiler mit Warnanstrich unten
	for x in [-4.6, 4.6]:
		bau.block(_s(Vector3(x, 2.75, -9.0)), Vector3(0.8, 5.5, 0.8), Stoffe.beton(Color(0.48, 0.47, 0.44), 0.85, 0.4))
		bau.block(_s(Vector3(x, 0.6, -9.0)), Vector3(0.84, 1.2, 0.84), Stoffe.warnstreifen(), false, 0.0, false)
	# Maschinen und Regale als Deckung
	bau.modell(FABRIK + "machine-bed.glb", _s(Vector3(-7.4, 0, -4.4)), 90.0, 1.6, true, 0.55)
	bau.modell(FABRIK + "piston-round.glb", _s(Vector3(9.7, 0, -12.6)), 0.0, 1.6, true, 0.55)
	bau.modell(FABRIK + "machine-window.glb", _s(Vector3(4.6, 0, -13.6)), 0.0, 1.7, true, 0.55)
	_regal(_s(Vector3(9.8, 0, -4.9)))
	_regal(_s(Vector3(-7.2, 0, -13.6)))
	_palette(_s(Vector3(-2.6, 0, -6.6)), 20.0)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(10.2, 0, -7.0)), 0.0, 1.15)
	bau.modell(PROPS + "wheels_stack.gltf", _s(Vector3(-10.1, 0, -3.8)), 0.0, 1.4)
	bau.modell(PROPS + "blood_3.gltf", _s(Vector3(1.8, 0.0, -8.0)), 140.0, 1.0, false)
	# Laufkran über dem Versuchsstand
	var gelb := Stoffe.farbe(Color(0.72, 0.56, 0.1), 0.6)
	for z in [-12.0, -13.4]:
		bau.block(_s(Vector3(0, 5.05, z)), Vector3(22.0 * BunkerPlan.SKALA, 0.3, 0.22), _stahl, false)
	bau.block(_s(Vector3(0, 4.75, -12.7)), Vector3(0.6, 0.35, 1.7), gelb, false)
	_rohr(_s(Vector3(0, 4.6, -12.7)), _s(Vector3(0, 3.4, -12.7)), 0.025, Stoffe.metall(Color(0.1, 0.1, 0.1), 0.6))
	bau.block(_s(Vector3(0, 3.3, -12.7)), Vector3(0.3, 0.22, 0.18), gelb, false)
	# Schilder
	_schild("WERKSTATT", _s(Vector3(0, 4.3, -3.03)), Vector3(0, 0, -1), 0.011, Color(0.85, 0.82, 0.72, 0.75))
	_schild("SCHACHTHALLE ↓", _s(Vector3(0, 3.65, -3.03)), Vector3(0, 0, -1), 0.005)
	# Licht: Hängelampen am Netz, ein Akku-Scheinwerfer auf den Versuchsstand, Notlicht
	for x in [-6.0, 6.0]:
		for z in [-6.2, -11.8]:
			licht.haengelampe(_s(Vector3(x, 4.2, z)), x > 0 and z < -9.0, x < 0 and z < -9.0, 6.5)
	licht.scheinwerfer(_s(Vector3(-2.6, 0, -4.4)), _s(Vector3(0, 0.6, -13.4)), 7.0, false)
	licht.notlampe(_s(Vector3(-10.93, 2.8, -6.0)), Vector3(1, 0, 0))
	licht.notlampe(_s(Vector3(10.93, 2.8, -11.0)), Vector3(-1, 0, 0), true)
	licht.notlampe(_s(Vector3(3.5, 2.8, -3.07)), Vector3(0, 0, -1))
	_rohr(_s(Vector3(-11, 5.0, -14.5)), _s(Vector3(11, 5.0, -14.5)), 0.16)
	_rohr(_s(Vector3(10.5, 4.7, -15)), _s(Vector3(10.5, 4.7, -3)), 0.12)
	# Wandwaffe an der Ostwand; daneben ist Platz für weitere Tafeln
	bunker.wandkauf("schnellfeuerpistole", _s(Vector3(11, 0, -9.0)), Vector3(-1, 0, 0))


## Versuchsstand: markierte Fläche mit Anschlusskasten und Kabeln, auf der später die Upgrade-Maschine steht.
## Ein Strahler darüber geht mit dem Strom an.
func _versuchsstand(ort: Vector3) -> void:
	bau.block(ort + Vector3(0, 0.01, -0.3), Vector3(4.2, 0.02, 3.2), Stoffe.beton(Color(0.24, 0.24, 0.24), 0.8, 0.6), false, 0.0, false)
	for seite in [-1.0, 1.0]:
		bau.block(ort + Vector3(seite * 2.1, 0.015, -0.3), Vector3(0.22, 0.03, 3.4), Stoffe.warnstreifen(), false, 0.0, false)
		bau.block(ort + Vector3(0, 0.015, -0.3 + seite * 1.6), Vector3(4.4, 0.03, 0.22), Stoffe.warnstreifen(), false, 0.0, false)
	var wand := Vector3(ort.x, 0, -15.0 * BunkerPlan.SKALA)
	var kasten := Stoffe.metall(Color(0.26, 0.29, 0.27), 0.5, 0.7)
	bau.block(wand + Vector3(0, 1.6, 0.3), Vector3(1.8, 2.2, 0.6), kasten)
	bau.block(wand + Vector3(0, 1.6, 0.61), Vector3(1.6, 2.0, 0.03), Stoffe.metall(Color(0.16, 0.17, 0.16), 0.5), false)
	var anzeige := Stoffe.leucht(Color(1.0, 0.25, 0.1), 2.5)
	for i in 3:
		bau.block(wand + Vector3(-0.4 + i * 0.4, 2.4, 0.64), Vector3(0.18, 0.1, 0.02), anzeige, false, 0.0, false)
	for x in [-0.5, 0.0, 0.5]:
		_rohr(wand + Vector3(x, 0.08, 0.6), ort + Vector3(x, 0.08, -0.4), 0.07, Stoffe.metall(Color(0.08, 0.08, 0.08), 0.7, 0.3))
	_schild("VERSUCHSSTAND 9", wand + Vector3(0, 3.6, 0.03), Vector3(0, 0, 1), 0.01, Color(0.85, 0.85, 0.8, 0.8))
	_schild("ANSCHLUSS 400 V · NUR MIT STROM", wand + Vector3(0, 3.05, 0.03), Vector3(0, 0, 1), 0.0045, Color(0.95, 0.75, 0.15, 0.85))
	var strahler := SpotLight3D.new()
	strahler.position = ort + Vector3(0, 5.2, -0.3)
	strahler.rotation_degrees = Vector3(-90, 0, 0)
	strahler.light_color = Color(0.7, 0.85, 1.0)
	strahler.light_energy = 9.0
	strahler.spot_range = 8.0
	strahler.spot_angle = 26.0
	strahler.light_volumetric_fog_energy = 2.5
	strahler.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(strahler)
	bau.wurzel.add_child(strahler)
	licht.am_netz(strahler)


## Platz für die Werkbank: Lochwand mit Werkzeug an der Wand, Markierung am Boden, Lampe darüber.
## Werkbank mit Lochwand an der Westwand (Aufsätze, kaufen/werkbank.gd); ort = Platz davor, aus BunkerPlan.PLAETZE.
func _werkbankplatz(ort: Vector3) -> void:
	var blick: Vector3 = BunkerPlan.PLAETZE.werkbank.blick
	var wand := BunkerPlan.wand_hinter(ort, blick)
	bunker.werkbank_aufstellen(wand, blick)
	for seite in [-1.0, 1.0]:
		bau.block(ort + Vector3(0, 0.012, seite * 1.4), Vector3(1.6, 0.02, 0.1), Stoffe.farbe(Color(0.75, 0.6, 0.12)), false, 0.0, false)
	bau.block(ort + Vector3(0.8, 0.012, 0), Vector3(0.1, 0.02, 2.9), Stoffe.farbe(Color(0.75, 0.6, 0.12)), false, 0.0, false)
	_schild("WERKBANK", wand + blick * 0.03 + Vector3(0, 3.1, 0), blick, 0.008, Color(0.85, 0.82, 0.72, 0.75))
	licht.haengelampe(Vector3(ort.x + 0.6, 3.6, ort.z), false, false, 4.0, 40.0)


# --- Lager: x -34..-14, z -6..12, Höhe 6 -------------------------------------------------------

func _gang_lager() -> void:
	licht.neonroehre(_s(Vector3(-10.5, 3.0, 5.0)), true)
	licht.notlampe(_s(Vector3(-11.8, 2.4, 3.55)), Vector3(0, 0, 1), true)
	_rohr(_s(Vector3(-14, 2.85, 6.15)), _s(Vector3(-7, 2.85, 6.15)), 0.1)
	_rohr(_s(Vector3(-14, 2.95, 5.85)), _s(Vector3(-7, 2.95, 5.85)), 0.06)
	bau.modell(PROPS + "trashbag_2.gltf", _s(Vector3(-12.6, 0, 6.05)), 80.0, 1.1)


func _lager() -> void:
	for x in [-29.5, -25.0, -20.5]:
		for z in [-1.75, 0.75, 3.25, 5.75]:
			_regal(_s(Vector3(x, 0, z)))
	bau.modell(PROPS + "container_red.gltf", _s(Vector3(-32.3, 0, -2.6)), 90.0, 1.0)
	bau.modell(PROPS + "container_green.gltf", _s(Vector3(-19.6, 0, 10.6)), 0.0, 1.0)
	_palette(_s(Vector3(-16.2, 0, -4.4)), 70.0)
	_palette(_s(Vector3(-27.3, 0, 9.6)), 5.0)
	bau.modell(PROPS + "wheels_stack.gltf", _s(Vector3(-33.1, 0, 10.8)), 0.0, 1.6)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(-15.0, 0, 11.1)), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(-15.1, 0, 10.2)), 60.0, 1.15)
	bau.modell(PROPS + "pallet_broken.gltf", _s(Vector3(-23.0, 0, -4.6)), 25.0, 1.3, false)
	bau.modell(PROPS + "blood_3.gltf", _s(Vector3(-22.8, 0.0, 2.0)), 80.0, 1.0, false)
	_schild("LAGER B-2", _s(Vector3(-24.0, 4.6, -5.97)), Vector3(0, 0, 1), 0.012, Color(0.85, 0.82, 0.72, 0.75))
	_schild("LABOR ↑", _s(Vector3(-27.2, 3.4, -5.97)), Vector3(0, 0, 1), 0.006)
	for x in [-27.25, -22.75]:
		for z in [-2.5, 4.5]:
			licht.haengelampe(_s(Vector3(x, 4.9, z)), x < -25 and z < 0, x > -25 and z > 0)
	licht.haengelampe(_s(Vector3(-17.0, 4.9, 1.0)), true)
	licht.haengelampe(_s(Vector3(-17.0, 4.9, 7.5)))
	licht.notlampe(_s(Vector3(-33.93, 3.0, 8.0)), Vector3(1, 0, 0))
	licht.notlampe(_s(Vector3(-14.07, 3.0, -2.5)), Vector3(-1, 0, 0))
	licht.notlampe(_s(Vector3(-30.0, 3.0, -5.93)), Vector3(0, 0, 1), true)
	licht.notlampe(_s(Vector3(-24.0, 3.0, 11.93)), Vector3(0, 0, -1))
	licht.scheinwerfer(_s(Vector3(-15.6, 0, 1.2)), _s(Vector3(-24.0, 1.0, 4.0)), 7.0, false)
	_rohr(_s(Vector3(-34, 5.5, -5.5)), _s(Vector3(-14, 5.5, -5.5)), 0.18)
	# Wandwaffen: Pumpgun an der Südwand, Doppelflinte an der Ostwand neben dem Gang
	bunker.wandkauf("pumpgun", _s(Vector3(-25.0, 0, 12)), Vector3(0, 0, -1))
	bunker.wandkauf("doppelflinte", _s(Vector3(-14, 0, 8.4)), Vector3(-1, 0, 0))
	# Rohrpost an der Westwand zwischen den Regalreihen (hier liegt die Kapsel zu Beginn)
	bunker.rohrpost_station(_s(Vector3(-34, 0, 2.5)), Vector3(1, 0, 0), 6.0)
	_rohr(_s(Vector3(-33.5, 5.4, -6)), _s(Vector3(-33.5, 5.4, 12)), 0.14)


# --- Labor: x -34..-16, z -32..-14, Höhe 4.5 ---------------------------------------------------

func _gang_labor() -> void:
	licht.neonroehre(_s(Vector3(-24.5, 3.0, -8.0)))
	licht.neonroehre(_s(Vector3(-24.5, 3.0, -12.0)), false, false, true)
	licht.notlampe(_s(Vector3(-25.95, 2.4, -10.0)), Vector3(1, 0, 0))
	_rohr(_s(Vector3(-25.6, 2.85, -14)), _s(Vector3(-25.6, 2.85, -6)), 0.1)
	_rohr(_s(Vector3(-23.4, 2.9, -14)), _s(Vector3(-23.4, 2.9, -6)), 0.06)


func _labor() -> void:
	var farben := [Color(0.25, 1.0, 0.45), Color(0.2, 0.85, 1.0), Color(0.6, 1.0, 0.2), Color(0.2, 0.85, 1.0)]
	var tanks := [_s(Vector3(-31.0, 0, -29.8)), _s(Vector3(-31.0, 0, -26.8)), _s(Vector3(-31.0, 0, -16.5)), _s(Vector3(-28.0, 0, -16.5))]
	for i in tanks.size():
		_tank(tanks[i], farben[i])
	# Glaswand vor den beiden hinteren Tanks
	var glaswand := _s(Vector3(-28.9, 0, -28.4))
	for z in [-2.8, -1.2, 0.4, 2.0]:
		bau.block(glaswand + Vector3(0, 1.4, z + 0.8), Vector3(0.04, 2.8, 1.5), Stoffe.glas(), true, 0.0, false)
		bau.block(glaswand + Vector3(0, 1.45, z), Vector3(0.1, 2.9, 0.1), _stahl, true)
	bau.block(glaswand + Vector3(0, 2.9, 0), Vector3(0.12, 0.1, 6.0), _stahl, false)
	# Labortische mit Rechnern
	_labortisch(_s(Vector3(-23.0, 0, -18.4)), 0.0)
	_labortisch(_s(Vector3(-23.0, 0, -27.0)), 0.0)
	bau.modell(FABRIK + "scanner-high.glb", _s(Vector3(-17.4, 0, -29.0)), -90.0, 1.7)
	bau.modell(FABRIK + "robot-arm-a.glb", _s(Vector3(-27.6, 0, -22.8)), 30.0, 0.9)
	for x in [-31.0, -19.0]:
		bau.modell(FABRIK + "screen-panel-wide.glb", _s(Vector3(x, 1.3, -31.75)), 0.0, 1.0, false)
	_schild("LABOR 3 · BIOCHEMIE", _s(Vector3(-25.0, 3.6, -31.97)), Vector3(0, 0, 1), 0.008, Color(0.85, 0.88, 0.9, 0.8))
	_schild("ZUTRITT NUR MIT SCHUTZANZUG", _s(Vector3(-25.0, 3.15, -31.97)), Vector3(0, 0, 1), 0.004, Color(0.95, 0.4, 0.2, 0.85))
	bau.modell(PROPS + "blood_1.gltf", _s(Vector3(-21.5, 0.0, -23.0)), 10.0, 0.7, false)
	for x in [-30.5, -25.0, -19.5]:
		for z in [-17.5, -23.0, -28.5]:
			if x == -30.5 and z == -17.5:
				continue
			licht.neonroehre(_s(Vector3(x, 4.25, z)), false, x == -25.0 and z == -23.0, x == -19.5 and z == -28.5, true,
				Color(0.82, 0.92, 1.0), 2.4, 10.5)
	licht.notlampe(_s(Vector3(-33.93, 2.8, -24.0)), Vector3(1, 0, 0))
	licht.notlampe(_s(Vector3(-16.07, 2.8, -19.0)), Vector3(-1, 0, 0), true)
	licht.notlampe(_s(Vector3(-22.0, 2.8, -31.93)), Vector3(0, 0, 1))
	_rohr(_s(Vector3(-34, 4.1, -31.6)), _s(Vector3(-16, 4.1, -31.6)), 0.1)
	# Sturmgewehr an der Südwand neben dem Gang zum Lager
	bunker.wandkauf("sturmgewehr", _s(Vector3(-19.5, 0, -14)), Vector3(0, 0, -1))
	bunker.rohrpost_station(_s(Vector3(-16, 0, -23.5)), Vector3(-1, 0, 0), 4.5)


func _tank(fuss: Vector3, farbe: Color) -> void:
	var r := 0.7
	bau.zylinder(fuss + Vector3(0, 0.2, 0), r + 0.15, 0.4, _stahl, Vector3.UP, true)
	bau.zylinder(fuss + Vector3(0, 3.05, 0), r + 0.15, 0.3, _stahl)
	var fluessig := Stoffe.fluessigkeit(farbe, 1.8)
	var inhalt := bau.zylinder(fuss + Vector3(0, 1.55, 0), r - 0.06, 2.3, fluessig)
	inhalt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var huelle := bau.zylinder(fuss + Vector3(0, 1.8, 0), r, 2.8, Stoffe.glas(Color(0.7, 0.85, 0.85, 0.12)), Vector3.UP, true)
	huelle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for w in [0.0, 120.0, 240.0]:
		var o := Basis(Vector3.UP, deg_to_rad(w)) * Vector3(r + 0.02, 0, 0)
		bau.block(fuss + o + Vector3(0, 1.8, 0), Vector3(0.06, 2.8, 0.06), _stahl, false, w)
	_rohr(fuss + Vector3(0, 3.2, 0), fuss + Vector3(0, 4.5, 0), 0.12)
	var l := OmniLight3D.new()
	l.position = fuss + Vector3(0, 1.6, 0) + Vector3(1.0, 0, 0).rotated(Vector3.UP, 0.0)
	l.light_color = farbe
	l.light_energy = 1.6
	l.omni_range = 5.0
	l.light_volumetric_fog_energy = 1.5
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(l)
	bau.wurzel.add_child(l)
	licht.am_netz(l, fluessig, 0.3)


func _labortisch(ort: Vector3, drehung: float) -> void:
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	bau.block(ort + b * Vector3(0, 0.88, 0), Vector3(3.2, 0.06, 1.0), Stoffe.metall(Color(0.6, 0.62, 0.62), 0.3, 0.7), false, drehung)
	bau.block(ort + b * Vector3(0, 0.45, 0), Vector3(3.0, 0.85, 0.9), Stoffe.farbe(Color(0.75, 0.77, 0.76), 0.6), false, drehung)
	bau.kollision(Transform3D(b, ort + Vector3(0, 0.46, 0)), Vector3(3.2, 0.92, 1.0))
	bau.modell(STATION + "computer-screen.glb", ort + b * Vector3(-0.8, 0.91, 0.1), drehung + 180.0, 1.6, false)
	bau.modell(STATION + "computer-wide.glb", ort + b * Vector3(0.7, 0.91, 0.0), drehung + 180.0, 1.6, false)
	var schirm := OmniLight3D.new()
	schirm.position = ort + b * Vector3(-0.8, 1.4, -0.6)
	schirm.light_color = Color(0.4, 0.75, 1.0)
	schirm.light_energy = 0.6
	schirm.omni_range = 2.5
	schirm.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(schirm)
	bau.wurzel.add_child(schirm)
	licht.am_netz(schirm)


# --- Reaktorhalle: x -12..12, z -46..-16, Höhe 10 -----------------------------------------------

func _gaenge_reaktor() -> void:
	licht.neonroehre(_s(Vector3(-14.0, 3.0, -24.5)), true)
	licht.notlampe(_s(Vector3(-14.0, 2.4, -25.95)), Vector3(0, 0, 1))
	licht.neonroehre(_s(Vector3(14.0, 3.0, -24.5)), true, false, true)
	licht.notlampe(_s(Vector3(14.0, 2.4, -25.95)), Vector3(0, 0, 1))
	_rohr(_s(Vector3(-16, 2.85, -23.4)), _s(Vector3(-12, 2.85, -23.4)), 0.1)
	_rohr(_s(Vector3(12, 2.85, -23.4)), _s(Vector3(16, 2.85, -23.4)), 0.1)


func _reaktor() -> void:
	var mitte := _s(Vector3(0, 0, -32))
	var dunkel := Stoffe.metall(Color(0.16, 0.17, 0.18), 0.45, 0.9)
	bau.zylinder(mitte + Vector3(0, 0.2, 0), 4.2, 0.4, Stoffe.beton(Color(0.28, 0.28, 0.28), 0.8, 0.3), Vector3.UP, true, 32)
	bau.zylinder(mitte + Vector3(0, 4.6, 0), 2.4, 8.4, dunkel, Vector3.UP, true, 32)
	var kern := Stoffe.leucht(Color(0.3, 0.85, 1.0), 6.0)
	for y in [1.6, 3.4, 5.2, 7.0]:
		var ring := bau.zylinder(mitte + Vector3(0, y, 0), 2.46, 0.22, kern, Vector3.UP, false, 32)
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bau.zylinder(mitte + Vector3(0, 9.0, 0), 2.9, 0.6, _stahl, Vector3.UP, false, 32)
	for w in [45.0, 135.0, 225.0, 315.0]:
		var o := Basis(Vector3.UP, deg_to_rad(w)) * Vector3(2.0, 0, 0)
		_rohr(mitte + o + Vector3(0, 8.6, 0), mitte + o * 2.2 + Vector3(0, 10.0, 0), 0.32)
	# Geländer rund um den Sockel mit Lücke vorne
	for i in 20:
		var w := TAU * i / 20.0
		var o := Vector3(cos(w), 0, sin(w)) * 5.2
		bau.zylinder(mitte + o + Vector3(0, 0.55, 0), 0.04, 1.1, Stoffe.warnstreifen())
	var gelaender := 5.2
	for i in 20:
		var w1 := TAU * i / 20.0
		var w2 := TAU * (i + 1) / 20.0
		var a := mitte + Vector3(cos(w1), 0, sin(w1)) * gelaender + Vector3(0, 1.08, 0)
		var b := mitte + Vector3(cos(w2), 0, sin(w2)) * gelaender + Vector3(0, 1.08, 0)
		_rohr(a, b, 0.035, Stoffe.farbe(Color(0.72, 0.58, 0.12), 0.5))
	bau.kollision(Transform3D(Basis.IDENTITY, mitte + Vector3(0, 0.6, 0)), _s(Vector3(10.0, 1.2, 10.0)))
	var kernlicht := OmniLight3D.new()
	kernlicht.position = mitte + Vector3(0, 5.0, 0)
	kernlicht.light_color = Color(0.3, 0.85, 1.0)
	kernlicht.light_energy = 4.0
	kernlicht.omni_range = 18.0
	kernlicht.omni_attenuation = 1.3
	kernlicht.light_volumetric_fog_energy = 1.2
	kernlicht.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(kernlicht, 34.0)
	bau.wurzel.add_child(kernlicht)
	licht.am_netz(kernlicht, kern, 0.12)
	var summen := AudioStreamPlayer3D.new()
	summen.position = mitte + Vector3(0, 3.0, 0)
	summen.stream = Klang.schleife(KLANG + "forceField_000.ogg")
	summen.volume_db = -10.0
	summen.unit_size = 6.0
	summen.max_distance = 36.0
	summen.bus = &"Raum"
	bunker.add_child(summen)
	licht.strom_ist_an.connect(func(): summen.play())
	# Deckung und Kisten
	bau.modell(PROPS + "container_green.gltf", _s(Vector3(8.2, 0, -28.0)), 90.0, 1.0)
	for o in [_s(Vector3(-7.5, 0, -39.5)), _s(Vector3(-6.3, 0, -40.1)), _s(Vector3(-7.0, 0.55, -39.8))]:
		bau.modell(FABRIK + "box-large.glb", o, _zufall.randf_range(-20, 20), 1.1)
	_palette(_s(Vector3(6.5, 0, -41.5)), 30.0)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(-10.8, 0, -18.0)), 0.0, 1.15)
	bau.modell(PROPS + "barrel.gltf", _s(Vector3(-10.9, 0, -19.0)), 50.0, 1.15)
	bunker.rohrpost_station(_s(Vector3(-8, 0, -46)), Vector3(0, 0, 1), 10.0)
	_schild("REAKTORHALLE", _s(Vector3(0, 7.5, -45.97)), Vector3(0, 0, 1), 0.02, Color(0.85, 0.85, 0.8, 0.75))
	_schild("ACHTUNG STRAHLUNG", _s(Vector3(0, 6.4, -45.97)), Vector3(0, 0, 1), 0.008, Color(0.95, 0.75, 0.15, 0.85))
	# Flutlichter oben an den Wänden, aufs Zentrum gerichtet
	for ort in [_s(Vector3(-11.3, 8.5, -19.0)), _s(Vector3(11.3, 8.5, -19.0)), _s(Vector3(-11.3, 8.5, -44.5)), _s(Vector3(11.3, 8.5, -44.5))]:
		_flutlicht(ort, mitte + Vector3(0, 1.0, 0), ort.z > -30.0)
	licht.notlampe(_s(Vector3(-11.93, 3.0, -30.0)), Vector3(1, 0, 0), true)
	licht.notlampe(_s(Vector3(11.93, 3.0, -34.0)), Vector3(-1, 0, 0))
	licht.notlampe(_s(Vector3(-4.0, 3.0, -45.93)), Vector3(0, 0, 1))
	licht.notlampe(_s(Vector3(4.0, 3.0, -16.07)), Vector3(0, 0, -1))
	licht.rundumlicht(_s(Vector3(0, 9.6, -16.6)), 9.0)


func _flutlicht(ort: Vector3, ziel: Vector3, schatten: bool) -> void:
	var kopf := Node3D.new()
	kopf.position = ort
	bau.wurzel.add_child(kopf)
	kopf.look_at(ziel, Vector3.UP)
	var gehaeuse := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(0.7, 0.5, 0.4)
	box.material = Stoffe.metall(Color(0.2, 0.2, 0.2), 0.5)
	gehaeuse.mesh = box
	gehaeuse.layers = bau.ebene
	kopf.add_child(gehaeuse)
	var stoff := Stoffe.leucht(Beleuchtung.WEISS, 8.0)
	var scheibe := MeshInstance3D.new()
	var flaeche := BoxMesh.new()
	flaeche.size = Vector3(0.62, 0.42, 0.02)
	flaeche.material = stoff
	scheibe.mesh = flaeche
	scheibe.position.z = -0.21
	scheibe.layers = bau.ebene
	kopf.add_child(scheibe)
	var l := SpotLight3D.new()
	l.position.z = -0.25
	l.light_color = Color(0.9, 0.95, 1.0)
	l.light_energy = 14.0
	l.spot_range = 32.0
	l.spot_angle = 32.0
	l.spot_attenuation = 0.8
	l.light_volumetric_fog_energy = 2.5
	l.shadow_enabled = schatten
	if schatten:
		l.add_to_group(Grafik.GRUPPE_SCHATTEN)
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(l, 40.0)
	kopf.add_child(l)
	licht.am_netz(l, stoff)


# --- Generatorraum: x 16..32, z -32..-14, Höhe 6 -----------------------------------------------

func _gang_generator() -> void:
	licht.neonroehre(_s(Vector3(24.5, 3.0, -8.0)))
	licht.neonroehre(_s(Vector3(24.5, 3.0, -12.0)))
	licht.notlampe(_s(Vector3(25.95, 2.4, -10.0)), Vector3(-1, 0, 0), true)
	_rohr(_s(Vector3(23.4, 2.85, -14)), _s(Vector3(23.4, 2.85, -6)), 0.12)


func _generator() -> void:
	licht.generator = _s(Vector3(24.0, 1.5, -28.0))
	bau.modell(FABRIK + "machine-fortified.glb", _s(Vector3(19.6, 0, -28.4)), 0.0, 2.2, true, 0.55)
	bau.modell(FABRIK + "machine-fortified.glb", _s(Vector3(26.2, 0, -28.4)), 0.0, 2.2, true, 0.55)
	bau.modell(FABRIK + "machine.glb", _s(Vector3(30.2, 0, -25.6)), -90.0, 2.0, true, 0.55)
	bau.modell(FABRIK + "hopper-high-round.glb", _s(Vector3(30.4, 0, -15.6)), 0.0, 1.7, true, 0.45)
	bau.modell(FABRIK + "hopper-high-round.glb", _s(Vector3(28.0, 0, -15.6)), 0.0, 1.7, true, 0.45)
	for x in [19.6, 26.2]:
		_rohr(_s(Vector3(x, 3.1, -28.4)), _s(Vector3(x, 6.0, -28.4)), 0.3)
		var lampe := Stoffe.leucht(Color(1.0, 0.5, 0.1), 3.0)
		bau.block(_s(Vector3(x - 0.6, 2.4, -26.6)), Vector3(0.12, 0.12, 0.04), lampe, false, 0.0, false)
	_rohr(_s(Vector3(16, 4.8, -31.4)), _s(Vector3(32, 4.8, -31.4)), 0.25)
	_rohr(_s(Vector3(31.4, 4.4, -32)), _s(Vector3(31.4, 4.4, -14)), 0.2)
	# Schaltpult mit Hebel an der Nordwand
	var pult := _s(Vector3(22.9, 0, -31.35))
	bau.block(pult + Vector3(0, 0.6, 0), Vector3(1.8, 1.2, 0.7), Stoffe.metall(Color(0.28, 0.3, 0.29), 0.5, 0.7))
	bau.block(pult + Vector3(0, 1.22, 0.1), Vector3(1.8, 0.06, 0.5), Stoffe.metall(Color(0.15, 0.15, 0.15), 0.5), false)
	bau.block(pult + Vector3(0, 2.1, -0.3), Vector3(1.6, 1.0, 0.1), Stoffe.metall(Color(0.2, 0.21, 0.2), 0.5), false)
	var anzeige := Stoffe.leucht(Color(1.0, 0.25, 0.1), 2.5)
	for i in 4:
		bau.block(pult + Vector3(-0.6 + i * 0.4, 2.2, -0.24), Vector3(0.22, 0.16, 0.02), anzeige, false, 0.0, false)
	bau.modell(FABRIK + "lever-single.glb", pult + Vector3(0, 1.25, 0.12), 180.0, 2.0, false, 0.4)
	_schild("HAUPTSTROM", pult + Vector3(0, 2.75, -0.24), Vector3(0, 0, 1), 0.007, Color(0.95, 0.85, 0.3))
	var hebel := Kaufpunkt.new()
	hebel.position = pult + Vector3(0, 1.3, 0.5)
	bunker.add_child(hebel)
	bunker.stromhebel(hebel)
	licht.rundumlicht(_s(Vector3(22.9, 3.4, -31.5)), 7.0)
	for x in [20.0, 28.0]:
		for z in [-24.0, -18.0]:
			licht.haengelampe(_s(Vector3(x, 4.9, z)), x < 24.0 and z < -20.0, x > 24.0 and z > -20.0, 8.0)
	licht.notlampe(_s(Vector3(16.07, 3.0, -18.0)), Vector3(1, 0, 0))
	licht.notlampe(_s(Vector3(31.93, 3.0, -29.0)), Vector3(-1, 0, 0), true)
	licht.notlampe(_s(Vector3(18.0, 3.0, -14.07)), Vector3(0, 0, -1))
	_schild("GENERATOR 2", _s(Vector3(31.97, 3.6, -22.0)), Vector3(-1, 0, 0), 0.01, Color(0.85, 0.82, 0.72, 0.75))
	bunker.wandkauf("revolver", _s(Vector3(16, 0, -20.6)), Vector3(1, 0, 0))
	# Anzugstation an der Südwand, westlich vom Gang zur Kantine
	bunker.anzugstation_aufstellen(_s(Vector3(19.4, 0, -14)), Vector3(0, 0, -1))
	# Brummen der Generatoren, sobald der Strom läuft
	var brummen := AudioStreamPlayer3D.new()
	brummen.position = licht.generator
	brummen.stream = Klang.schleife(KLANG + "spaceEngineLow_000.ogg")
	brummen.volume_db = -6.0
	brummen.unit_size = 5.0
	brummen.max_distance = 40.0
	brummen.bus = &"Raum"
	bunker.add_child(brummen)
	licht.strom_ist_an.connect(func(): brummen.play())


# --- Kantine und Quartiere: x 14..34, z -6..12, Höhe 4 -----------------------------------------

func _gang_kantine() -> void:
	licht.neonroehre(_s(Vector3(10.5, 3.0, 5.0)), true)
	licht.notlampe(_s(Vector3(9.5, 2.4, 3.55)), Vector3(0, 0, 1))
	_rohr(_s(Vector3(7, 2.85, 6.15)), _s(Vector3(14, 2.85, 6.15)), 0.1)


func _kantine() -> void:
	# Essensausgabe an der Nordwand
	bau.block(_s(Vector3(30.3, 0.48, -4.9)), Vector3(5.2, 0.96, 1.0), Stoffe.fliesen(Color(0.6, 0.62, 0.56), 0.25))
	bau.block(_s(Vector3(30.3, 0.99, -4.9)), Vector3(5.3, 0.05, 1.1), Stoffe.metall(Color(0.6, 0.62, 0.62), 0.3, 0.8), false)
	for x in [28.5, 30.0, 31.5]:
		bau.modell(FABRIK + "box-small.glb", _s(Vector3(x, 1.01, -5.2)), _zufall.randf_range(-10, 10), 0.7, false)
	_schild("AUSGABE", _s(Vector3(30.3, 2.6, -5.97)), Vector3(0, 0, 1), 0.008, Color(0.9, 0.85, 0.7, 0.8))
	# Tische mit Stühlen
	for x in [18.5, 24.0, 29.5]:
		for z in [-1.0, 4.0]:
			_esstisch(_s(Vector3(x, 0, z)))
	# Quartiere im Süden: Stockbetten, Spinde, Sofa
	for x in [17.0, 21.0, 25.0]:
		_stockbett(_s(Vector3(x, 0, 10.6)))
	for z in [7.3, 8.5, 9.7, 10.9]:
		bau.modell(STATION + "container-tall.glb", _s(Vector3(33.45, 0, z)), -90.0, 1.95)
	bau.modell(PROPS + "couch.gltf", _s(Vector3(31.0, 0, 5.8)), -90.0, 1.0)
	bau.modell(PROPS + "trashbag_1.gltf", _s(Vector3(14.6, 0, -5.4)), 0.0, 1.2)
	bau.modell(PROPS + "blood_2.gltf", _s(Vector3(26.5, 0.0, 1.6)), 120.0, 1.1, false)
	_schild("KANTINE", _s(Vector3(14.03, 2.9, -1.0)), Vector3(1, 0, 0), 0.012, Color(0.85, 0.82, 0.72, 0.75))
	_schild("QUARTIERE", _s(Vector3(14.03, 2.9, 9.0)), Vector3(1, 0, 0), 0.008, Color(0.85, 0.82, 0.72, 0.7))
	for x in [18.5, 29.5]:
		for z in [-2.5, 3.0, 8.5]:
			licht.neonroehre(_s(Vector3(x, 3.75, z)), false, x < 20 and z == 3.0, x > 20 and z == -2.5, true, Beleuchtung.WEISS, 2.4, 10.5)
	licht.neonroehre(_s(Vector3(24.0, 3.75, 0.5)), false, false, false, true, Beleuchtung.WEISS, 2.4, 10.5)
	licht.neonroehre(_s(Vector3(24.0, 3.75, 6.5)), false, false, false, true, Beleuchtung.WEISS, 2.4, 10.5)
	licht.notlampe(_s(Vector3(33.93, 2.6, -3.0)), Vector3(-1, 0, 0))
	licht.notlampe(_s(Vector3(19.0, 2.6, 11.93)), Vector3(0, 0, -1), true)
	licht.notlampe(_s(Vector3(20.0, 2.6, -5.93)), Vector3(0, 0, 1))
	_rohr(_s(Vector3(14, 3.6, 11.55)), _s(Vector3(34, 3.6, 11.55)), 0.1)
	# Wandwaffe: Maschinenpistole an der Westwand (die Schnellfeuerpistole hängt jetzt in der Werkstatt)
	bunker.wandkauf("maschinenpistole", _s(Vector3(14, 0, 1.2)), Vector3(1, 0, 0))
	bunker.rohrpost_station(_s(Vector3(24.5, 0, -6)), Vector3(0, 0, 1), 4.0)


func _esstisch(ort: Vector3) -> void:
	bau.modell(STATION + "table-large.glb", ort, 0.0, 1.85)
	for x in [-0.8, 0.8]:
		for seite in [-1.0, 1.0]:
			var stuhl := ort + Vector3(x + _zufall.randf_range(-0.1, 0.1), 0, seite * 1.15)
			var umgekippt := _zufall.randf() < 0.15
			var m := bau.modell(STATION + "chair.glb", stuhl, (0.0 if seite < 0 else 180.0) + _zufall.randf_range(-20, 20), 1.7, false)
			if m and umgekippt:
				m.rotation.x = deg_to_rad(-80.0)
				m.position.y = 0.2


func _stockbett(ort: Vector3) -> void:
	var rahmen := Stoffe.metall(Color(0.25, 0.3, 0.27), 0.55, 0.7)
	for x in [-0.55, 0.55]:
		for z in [-1.0, 1.0]:
			bau.block(ort + Vector3(x, 0.95, z), Vector3(0.06, 1.9, 0.06), rahmen, false)
	for y in [0.0, 1.05]:
		bau.modell(STATION + "bed-single.glb", ort + Vector3(0, y, 0), 0.0, 2.0, false)
	bau.kollision(Transform3D(Basis.IDENTITY, ort + Vector3(0, 0.95, 0)), Vector3(1.2, 1.9, 2.1))


# --- Bausteine ---------------------------------------------------------------------------------

## Schwerlastregal 2,5 m mit drei Böden, darauf Kisten und Fässer.
func _regal(ort: Vector3) -> void:
	var blau := Stoffe.metall(Color(0.12, 0.2, 0.36), 0.55, 0.6)
	var orange := Stoffe.metall(Color(0.65, 0.32, 0.08), 0.55, 0.6)
	for x in [-0.45, 0.45]:
		for z in [-1.2, 1.2]:
			bau.block(ort + Vector3(x, 1.8, z), Vector3(0.08, 3.6, 0.08), blau, false)
	for y in [0.15, 1.3, 2.45, 3.55]:
		bau.block(ort + Vector3(0, y, 0), Vector3(1.0, 0.06, 2.5), Stoffe.metall(Color(0.3, 0.3, 0.29), 0.6, 0.6), false)
		for x in [-0.47, 0.47]:
			bau.block(ort + Vector3(x, y - 0.06, 0), Vector3(0.06, 0.1, 2.5), orange, false)
	bau.kollision(Transform3D(Basis.IDENTITY, ort + Vector3(0, 1.8, 0)), Vector3(1.0, 3.6, 2.5))
	var kisten := ["box-large.glb", "box-long.glb", "box-small.glb", "box-wide.glb"]
	for y in [0.18, 1.33, 2.48]:
		var z := -1.05
		while z < 1.0:
			if _zufall.randf() < 0.75:
				var k: String = kisten[_zufall.randi() % kisten.size()]
				if _zufall.randf() < 0.18:
					bau.modell(PROPS + "barrel.gltf", ort + Vector3(_zufall.randf_range(-0.1, 0.1), y, z + 0.3), _zufall.randf_range(0, 90), 0.85, false)
				else:
					bau.modell(FABRIK + k, ort + Vector3(_zufall.randf_range(-0.12, 0.12), y, z + 0.3), 90.0 + _zufall.randf_range(-8, 8), 0.82, false)
			z += 0.68


func _palette(ort: Vector3, drehung: float) -> void:
	bau.modell(PROPS + "pallet.gltf", ort, drehung, 1.2, false)
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	bau.modell(FABRIK + "box-large.glb", ort + Vector3(0, 0.17, 0) + b * Vector3(-0.1, 0, -0.2), drehung + 5.0, 0.95, false)
	bau.modell(FABRIK + "box-small.glb", ort + Vector3(0, 0.17, 0) + b * Vector3(0.2, 0, 0.45), drehung - 12.0, 0.95, false)
	if _zufall.randf() < 0.6:
		bau.modell(FABRIK + "box-wide.glb", ort + Vector3(0, 0.7, 0) + b * Vector3(-0.1, 0, -0.1), drehung + 80.0, 0.9, false)
	bau.kollision(Transform3D(b, ort + Vector3(0, 0.6, 0)), Vector3(1.1, 1.2, 1.5))


func _tisch(ort: Vector3, drehung: float, geraete: Array) -> void:
	bau.modell(STATION + "table-large.glb", ort, drehung, 1.85)
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	for i in geraete.size():
		bau.modell(geraete[i], ort + Vector3(0, 0.74, 0) + b * Vector3(-0.5 + i * 1.0, 0, 0), drehung + 180.0, 1.6, false)


func _munitionsschrank(wand: Vector3, normale: Vector3) -> void:
	var dreh := rad_to_deg(atan2(normale.x, normale.z))
	var b := Basis(Vector3.UP, deg_to_rad(dreh))
	var ort := wand + Vector3(0, 0, 0)
	bau.block(ort + b * Vector3(0, 1.45, 0.18), Vector3(1.3, 1.5, 0.34), Stoffe.farbe(Color(0.22, 0.3, 0.2), 0.6), true, dreh)
	bau.block(ort + b * Vector3(0, 1.45, 0.36), Vector3(1.16, 1.36, 0.03), Stoffe.metall(Color(0.12, 0.13, 0.12), 0.5), false, dreh)
	bau.block(ort + b * Vector3(0, 1.05, 0.42), Vector3(1.1, 0.04, 0.16), Stoffe.metall(Color(0.3, 0.3, 0.3), 0.5), false, dreh)
	for i in 3:
		bau.modell(FABRIK + "box-small.glb", ort + b * Vector3(-0.35 + i * 0.35, 1.08, 0.42), dreh + 90.0, 0.4, false)
	var waffe := bau.modell("res://assets/waffen/dienstpistole.glb", ort + b * Vector3(0, 1.62, 0.4), dreh + 90.0, 0.32, false, -1.0)
	if waffe:
		waffe.rotation_degrees.z = 0.0
	_schild("PISTOLENMUNITION · 250", ort + b * Vector3(0, 2.38, 0.38), normale, 0.0052, Color(0.85, 0.95, 0.75))
	var l := OmniLight3D.new()
	l.position = ort + b * Vector3(0, 2.0, 0.8)
	l.light_color = Color(0.75, 1.0, 0.7)
	l.light_energy = 0.7
	l.omni_range = 2.2
	l.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	bau.wurzel.add_child(l)
	bunker.munitionsschrank(ort, normale)


## Gerades Rohr von a nach b.
func _rohr(a: Vector3, b: Vector3, radius: float, stoff: Material = null) -> void:
	var richtung := b - a
	var netz := bau.zylinder((a + b) / 2.0, radius, richtung.length(), stoff if stoff else _rohr_stoff, Vector3.UP, false, 12)
	var y := richtung.normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.dot(Vector3.FORWARD)) < 0.9 else Vector3.RIGHT).normalized()
	var z := x.cross(y)
	netz.transform = Transform3D(Basis(x, y, z), (a + b) / 2.0)
	netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if radius > 0.09 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Schrift an der Wand; normale zeigt aus der Wand in den Raum.
func _schild(text: String, ort: Vector3, normale: Vector3, groesse := 0.006, farbe := Color(0.9, 0.86, 0.7, 0.85)) -> void:
	var s := Label3D.new()
	s.text = text
	s.font_size = 96
	s.pixel_size = groesse
	s.modulate = farbe
	s.outline_size = 0
	s.position = ort
	s.rotation.y = atan2(normale.x, normale.z)
	s.layers = bau.ebene
	s.shaded = true
	s.double_sided = false
	bau.wurzel.add_child(s)


# --- Geräusche -------------------------------------------------------------------------------

func _geraeusche() -> void:
	var tropfen := []
	for n in ["drip1", "drip2", "drip3", "drip4"]:
		tropfen.append(load(KLANG + n + ".ogg"))
	bunker.umgebungsgeraeusch(tropfen, [_s(Vector3(-5, 5, 5)), _s(Vector3(5, 5, 2)), _s(Vector3(0, 12, 6)), _s(Vector3(-6, 4, -10)), _s(Vector3(6, 4, -6)), _s(Vector3(-28, 5, 6)), _s(Vector3(-17, 5, -2)),
		_s(Vector3(-24.5, 3, -10)), _s(Vector3(24.5, 3, -10)), _s(Vector3(20, 5, -20)), _s(Vector3(-8, 9, -40)), _s(Vector3(8, 9, -22))], Vector2(2.0, 6.0), -10.0)
	var poltern := [load(KLANG + "impactMetal_heavy_000.ogg"), load(KLANG + "impactMetal_heavy_001.ogg"),
		load(KLANG + "impactPlate_heavy_000.ogg"), load(KLANG + "platesHit1.ogg")]
	bunker.umgebungsgeraeusch(poltern, [_s(Vector3(-30, 3, 10)), _s(Vector3(30, 3, 10)), _s(Vector3(-30, 3, -30)), _s(Vector3(28, 3, -30)),
		_s(Vector3(0, 6, -44)), _s(Vector3(-10, 2, 5)), _s(Vector3(10, 2, 5)), _s(Vector3(0, 16, 6)), _s(Vector3(0, 3, 16))], Vector2(10.0, 26.0), -16.0)
	var rechner := [load(KLANG + "computerNoise_000.ogg"), load(KLANG + "computerNoise_001.ogg")]
	bunker.umgebungsgeraeusch(rechner, [_s(Vector3(-23, 1.2, -18.4)), _s(Vector3(-23, 1.2, -27))], Vector2(3.0, 8.0), -18.0, true)
