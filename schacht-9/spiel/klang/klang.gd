class_name Klang
extends RefCounted
## Klänge: Waffe, Treffer und Zombiestimmen werden prozedural als AudioStreamWAV erzeugt,
## Geräusche der Umgebung kommen aus den Kenney-Paketen in assets/klang/ (CC0).
## Ergebnisse werden zwischengespeichert, jeder Klang wird nur einmal berechnet bzw. geladen.

const RATE := 44100
const ORDNER := "res://assets/klang/"
const STIMMEN := 4   ## Varianten je Zombie-Laut
## Schussklänge je Waffenart: Druck (Hz), Abklingen von Knall und Körper, Länge des Ausklangs (s), Körper, Lautstärke, Saat.
const SCHUSS := {
	"pistole": {"druck": 90.0, "knall": 55.0, "koerper": 14.0, "dauer": 0.9, "tief": 3.0, "laut": 0.75, "saat": 9},
	"revolver": {"druck": 62.0, "knall": 38.0, "koerper": 9.0, "dauer": 1.3, "tief": 4.2, "laut": 0.85, "saat": 21},
	"schrot": {"druck": 48.0, "knall": 26.0, "koerper": 7.0, "dauer": 1.4, "tief": 5.5, "laut": 0.9, "saat": 33},
	"mp": {"druck": 120.0, "knall": 75.0, "koerper": 22.0, "dauer": 0.5, "tief": 2.4, "laut": 0.62, "saat": 44},
	"gedaempft": {"druck": 150.0, "knall": 140.0, "koerper": 45.0, "dauer": 0.3, "tief": 1.4, "laut": 0.38, "saat": 71},
	"resonanz": {"druck": 55.0, "knall": 30.0, "koerper": 6.0, "dauer": 1.5, "tief": 5.0, "laut": 0.85, "saat": 99},
	"gewehr": {"druck": 75.0, "knall": 48.0, "koerper": 16.0, "dauer": 0.75, "tief": 3.4, "laut": 0.72, "saat": 57},
	"wachpistole": {"druck": 78, "knall": 47, "koerper": 12, "dauer": 0.98, "tief": 3.3, "laut": 0.76, "saat": 84},
	"schnellfeuerpistole": {"druck": 139, "knall": 91, "koerper": 27, "dauer": 0.42, "tief": 2.1, "laut": 0.64, "saat": 15},
	"doppelflinte": {"druck": 43, "knall": 31, "koerper": 6.5, "dauer": 1.52, "tief": 5.6, "laut": 0.88, "saat": 46},
	"zerleger": {"druck": 96, "knall": 51, "koerper": 13, "dauer": 0.83, "tief": 3.8, "laut": 0.74, "saat": 58},
	"nietkanone": {"druck": 173, "knall": 83, "koerper": 19, "dauer": 0.52, "tief": 2.7, "laut": 0.74, "saat": 96},
	"bohrkopf": {"druck": 38, "knall": 33, "koerper": 8, "dauer": 1.21, "tief": 5.2, "laut": 0.82, "saat": 80},
}

static var _cache := {}


## Erzeugt alle Klänge vorab, damit der erste Schuss nicht ruckelt.
static func vorbereiten() -> void:
	for k in [klick(), treffer(), kopfschuss(), kill(), magazin_raus(), magazin_rein(), schlitten(), einschlag(),
			kaufen(), absage(), pumpe(), patrone()]:
		pass
	for art in SCHUSS:
		schuss(art)
	for i in STIMMEN:
		_hole(StringName("stimme%d" % i), func(): return _knurren(0.9 + 0.15 * i, 85.0 + 12.0 * i, 40 + i, 0.0))
		_hole(StringName("angriff%d" % i), func(): return _knurren(0.5, 120.0 + 10.0 * i, 60 + i, 0.6))
		_hole(StringName("tod%d" % i), func(): return _knurren(1.2, 95.0 + 8.0 * i, 80 + i, -0.5))


## Bus „Raum“ mit Hall für alle Geräusche in einer Map (Schritte der Zombies, Schotte, Tropfen …). Einmal anlegen genügt.
static func raum_hall() -> void:
	if AudioServer.get_bus_index(&"Raum") >= 0:
		return
	AudioServer.add_bus()
	var i := AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, &"Raum")
	AudioServer.set_bus_send(i, &"Master")
	var hall := AudioEffectReverb.new()
	hall.room_size = 0.7
	hall.damping = 0.45
	hall.wet = 0.28
	hall.dry = 0.9
	hall.spread = 0.8
	hall.predelay_msec = 30.0
	AudioServer.add_bus_effect(i, hall)


static func schuss(art := "pistole") -> AudioStreamWAV:
	var werte: Dictionary = SCHUSS.get(art, SCHUSS["pistole"])
	if art == "resonanz":
		# Stufe 3 der Resonanzkammer: Knall mit singendem Nachhall darüber
		return _hole(&"schuss_resonanz", func(): return _mischen(_schuss(werte), _gleiten(1.2, 1400.0, 300.0, 0.35)))
	return _hole(StringName("schuss_" + art), func(): return _schuss(werte))


## Klänge der Resonanzen: sog, blitz, echo, splitter, seele, zeit, implosion und schuss_<art> (Schicht über dem Schuss).
static func resonanz_klang(art: String) -> AudioStreamWAV:
	return _hole(StringName("resonanz_" + art), func():
		match art:
			"sog":
				return _gleiten(1.4, 90.0, 40.0, 0.6)
			"blitz":
				return _mischen(_klick(0.25, 2400.0, 0.8), _gleiten(0.35, 3000.0, 600.0, 0.3))
			"echo":
				return _gleiten(0.25, 900.0, 1500.0, 0.25)
			"splitter":
				return _mischen(_klick(0.3, 3200.0, 0.9), _gleiten(0.4, 2200.0, 1200.0, 0.25))
			"seele":
				return _gleiten(0.6, 300.0, 700.0, 0.3)
			"zeit":
				return _gleiten(1.2, 500.0, 120.0, 0.4)
			"implosion":
				return _mischen(_gleiten(0.55, 70.0, 260.0, 0.6), _zweimal(_gleiten(0.4, 120.0, 40.0, 0.01), _klick(0.25, 700.0, 0.9), 0.4))
			# Klangschicht über dem Schuss einer Resonanzwaffe (ResonanzOptik)
			"schuss_singularitaet":
				return _mischen(_gleiten(0.35, 170.0, 45.0, 0.55), _gleiten(0.25, 900.0, 200.0, 0.12))
			"schuss_ueberspannung":
				return _mischen(_klick(0.12, 2600.0, 0.6), _gleiten(0.2, 2800.0, 900.0, 0.25))
			"schuss_echo":
				return _zweimal(_gleiten(0.16, 1300.0, 1050.0, 0.22), _gleiten(0.16, 1300.0, 1050.0, 0.1), 0.09)
			"schuss_kristallsaat":
				return _mischen(_ton(0.35, 2900.0, 0.3, 12.0), _ton(0.35, 4350.0, 0.16, 16.0))
			"schuss_seelenfaden":
				return _mischen(_gleiten(0.32, 230.0, 140.0, 0.4), _ton(0.25, 520.0, 0.12, 9.0))
			"schuss_zeitriss":
				return _mischen(_zweimal(_klick(0.05, 1800.0, 0.45), _klick(0.05, 1350.0, 0.35), 0.11), _gleiten(0.4, 700.0, 480.0, 0.14))
		return _ton(0.3, 600.0, 0.3, 8.0))


## Gleitender Ton von f1 nach f2 (Hz) mit leichtem Schimmer, weich ein- und ausgeblendet.
static func _gleiten(dauer: float, f1: float, f2: float, staerke: float) -> AudioStreamWAV:
	var n := int(RATE * dauer)
	var p := PackedFloat32Array()
	p.resize(n)
	var phase := 0.0
	for i in n:
		var t := float(i) / RATE
		var f := lerpf(f1, f2, t / dauer)
		phase += TAU * f / RATE
		var huelle := smoothstep(0.0, 0.02, t) * (1.0 - smoothstep(dauer * 0.5, dauer, t))
		p[i] = (sin(phase) * 0.7 + sin(phase * 2.01) * 0.2 + sin(phase * 0.5) * 0.25) * huelle * staerke
	return _zu_wav(_weich(p))


## Zwei Klänge übereinander.
static func _mischen(a: AudioStreamWAV, b: AudioStreamWAV) -> AudioStreamWAV:
	var na := a.data.size() / 2
	var nb := b.data.size() / 2
	var p := PackedFloat32Array()
	p.resize(maxi(na, nb))
	for i in na:
		p[i] += a.data.decode_s16(i * 2) / 32767.0
	for i in nb:
		p[i] += b.data.decode_s16(i * 2) / 32767.0
	return _zu_wav(p)


## Pumpgun durchladen: Vorderschaft zurück und wieder vor.
static func pumpe() -> AudioStreamWAV:
	return _hole(&"pumpe", func(): return _zweimal(_klick(0.09, 700.0, 0.65), _klick(0.1, 1100.0, 0.7), 0.13))


## Eine Schrotpatrone rutscht ins Röhrenmagazin.
static func patrone() -> AudioStreamWAV:
	return _hole(&"patrone", func(): return _klick(0.07, 1650.0, 0.45))


static func klick() -> AudioStreamWAV:
	return _hole(&"klick", func(): return _klick(0.035, 3200.0, 0.5))


static func treffer() -> AudioStreamWAV:
	return _hole(&"treffer", func(): return _ton(0.06, 1900.0, 0.35, 70.0))


static func kopfschuss() -> AudioStreamWAV:
	return _hole(&"kopfschuss", func(): return _kopfschuss())


static func kill() -> AudioStreamWAV:
	return _hole(&"kill", func(): return _ton(0.16, 220.0, 0.55, 18.0))


static func magazin_raus() -> AudioStreamWAV:
	return _hole(&"magazin_raus", func(): return _klick(0.08, 1400.0, 0.45))


static func magazin_rein() -> AudioStreamWAV:
	return _hole(&"magazin_rein", func(): return _klick(0.1, 900.0, 0.7))


static func schlitten() -> AudioStreamWAV:
	return _hole(&"schlitten", func(): return _klick(0.14, 2400.0, 0.6))


static func einschlag() -> AudioStreamWAV:
	return _hole(&"einschlag", func(): return _einschlag())


## Zombie stöhnt (zufällige Variante).
static func zombie_stimme() -> AudioStreamWAV:
	var i := randi() % STIMMEN
	return _hole(StringName("stimme%d" % i), func(): return _knurren(0.9 + 0.15 * i, 85.0 + 12.0 * i, 40 + i, 0.0))


## Kurzer, heller Schrei vor dem Schlag.
static func zombie_angriff() -> AudioStreamWAV:
	var i := randi() % STIMMEN
	return _hole(StringName("angriff%d" % i), func(): return _knurren(0.5, 120.0 + 10.0 * i, 60 + i, 0.6))


## Absterbendes Röcheln.
static func zombie_tod() -> AudioStreamWAV:
	var i := randi() % STIMMEN
	return _hole(StringName("tod%d" % i), func(): return _knurren(1.2, 95.0 + 8.0 * i, 80 + i, -0.5))


## Kaufen hat geklappt: zwei helle Töne nacheinander.
static func kaufen() -> AudioStreamWAV:
	return _hole(&"kaufen", func(): return _zweiklang(880.0, 1320.0))


## Geht nicht (zu wenig Punkte): tiefes Brummen.
static func absage() -> AudioStreamWAV:
	return _hole(&"absage", func(): return _ton(0.22, 110.0, 0.45, 9.0))


## Spieler wird getroffen.
static func spieler_treffer() -> AudioStream:
	return datei(["impactPunch_heavy_000.ogg", "impactPunch_heavy_001.ogg", "impactPunch_medium_000.ogg"][randi() % 3])


## Kugel schlägt in einen Körper ein.
static func fleisch() -> AudioStream:
	return datei("impactSoft_heavy_00%d.ogg" % (randi() % 2))


## Arm eines Zombies saust durch die Luft.
static func hieb() -> AudioStream:
	return datei("woosh%d.ogg" % (1 + randi() % 3))


## Etwas zwängt sich aus einem Rohr (schleimig) bzw. durch Blech (Schacht, Gitter).
static func einstieg(art: String) -> AudioStream:
	if art == "rohr":
		return datei("slime_00%d.ogg" % (randi() % 2))
	return datei("impactMetal_000.ogg")


## Schott rastet oben ein.
static func schott_ende() -> AudioStream:
	return datei("doorClose_000.ogg")


static func schritt() -> AudioStream:
	return datei("footstep_concrete_00%d.ogg" % (randi() % 5))


## Panzerschott fährt hoch: schweres Schleifen.
static func schott() -> AudioStream:
	return datei("stoneDrag1.ogg")


## Hauptschalter: tiefer Schlag, wenn der Strom anspringt.
static func strom() -> AudioStream:
	return datei("lowFrequency_explosion_000.ogg")


## Ogg aus assets/klang/ (zwischengespeichert).
static func datei(name: String) -> AudioStream:
	var pfad := ORDNER + name
	if not _cache.has(pfad):
		_cache[pfad] = load(pfad) if ResourceLoader.exists(pfad) else null
	return _cache[pfad]


## Ogg als Endlosschleife (eigene Kopie, damit die Vorlage nicht mitläuft).
static func schleife(pfad: String) -> AudioStream:
	var schluessel := "schleife:" + pfad
	if not _cache.has(schluessel):
		var strom := load(pfad) as AudioStream
		if strom:
			strom = strom.duplicate()
			if "loop" in strom:
				strom.set("loop", true)
		_cache[schluessel] = strom
	return _cache[schluessel]


static func _hole(name: StringName, macher: Callable) -> AudioStreamWAV:
	if not _cache.has(name):
		_cache[name] = macher.call()
	return _cache[name]


static func _zu_wav(proben: PackedFloat32Array) -> AudioStreamWAV:
	var daten := PackedByteArray()
	daten.resize(proben.size() * 2)
	for i in proben.size():
		daten.encode_s16(i * 2, int(clampf(proben[i], -1.0, 1.0) * 32767.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.stereo = false
	wav.data = daten
	return wav


## Schuss: scharfer Knall (Rauschen), tiefer Druck (Sinus) und Hall-Ausklang. Die Werte je Waffenart stehen in SCHUSS.
static func _schuss(w: Dictionary) -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = int(w.saat)
	var dauer: float = w.dauer
	var n := int(RATE * dauer)
	var p := PackedFloat32Array()
	p.resize(n)
	var tief := 0.0
	var hall := 0.0
	var knall_ab: float = w.knall
	var koerper_ab: float = w.koerper
	var druck_hz: float = w.druck
	var tief_stark: float = w.tief
	var laut: float = w.laut
	var ausklang_ab := 4.0 / dauer
	# Kurzer mechanischer Anschlag hinter dem Knall, zeitlich an die Klangfamilie gekoppelt.
	var anschlag_start := 3.8 / druck_hz
	for i in n:
		var t := float(i) / RATE
		var r := z.randf_range(-1.0, 1.0)
		var knall := r * exp(-t * knall_ab)
		tief += (r - tief) * 0.08  # Tiefpass für den Körper
		var koerper := tief * tief_stark * exp(-t * koerper_ab)
		var druck := sin(TAU * (druck_hz - druck_hz * 0.55 * t) * t) * exp(-t * 18.0) * 0.9
		hall += (r - hall) * 0.03
		var ausklang := hall * 1.6 * exp(-t * ausklang_ab) * smoothstep(0.0, 0.03, t)
		var anschlag := 0.0
		var alter := t - anschlag_start
		if alter >= 0.0 and alter < 0.06:
			var metall := sin(TAU * druck_hz * 17.0 * alter)
			anschlag = (0.32 * metall + 0.23 * r) * exp(-alter * 125.0) * smoothstep(0.0, 0.001, alter)
		p[i] = (knall * 0.9 + koerper + druck + ausklang + anschlag) * laut
	return _zu_wav(_weich(p))


## Zwei Klänge nacheinander (mit Pause in Sekunden) zu einem zusammengesetzt.
static func _zweimal(a: AudioStreamWAV, b: AudioStreamWAV, pause: float) -> AudioStreamWAV:
	var na := a.data.size() / 2
	var nb := b.data.size() / 2
	var versatz := int(RATE * pause)
	var p := PackedFloat32Array()
	p.resize(maxi(na, versatz + nb))
	for i in na:
		p[i] += a.data.decode_s16(i * 2) / 32767.0
	for i in nb:
		p[versatz + i] += b.data.decode_s16(i * 2) / 32767.0
	return _zu_wav(p)


## Kurzes metallisches Klicken (Abzug leer, Magazin, Schlitten).
static func _klick(dauer: float, frequenz: float, staerke: float) -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = int(frequenz)
	var n := int(RATE * dauer)
	var p := PackedFloat32Array()
	p.resize(n)
	for i in n:
		var t := float(i) / RATE
		var huelle := exp(-t * 90.0)
		var nach := exp(-maxf(t - dauer * 0.45, 0.0) * 120.0) * (1.0 if t > dauer * 0.45 else 0.0)
		var ton := sin(TAU * frequenz * t) * 0.5 + sin(TAU * frequenz * 1.53 * t) * 0.3
		p[i] = (ton * huelle + z.randf_range(-1, 1) * huelle * 0.6 + ton * nach * 0.5) * staerke
	return _zu_wav(p)


## Gedämpfter Ton mit Abklingen (Trefferanzeige, Kill).
static func _ton(dauer: float, frequenz: float, staerke: float, abklingen: float) -> AudioStreamWAV:
	var n := int(RATE * dauer)
	var p := PackedFloat32Array()
	p.resize(n)
	for i in n:
		var t := float(i) / RATE
		var f := frequenz * (1.0 - 0.3 * t / dauer)
		p[i] = sin(TAU * f * t) * exp(-t * abklingen) * staerke * smoothstep(0.0, 0.002, t)
	return _zu_wav(p)


## Kopfschuss: heller „Ping“ plus knackiger Aufprall – soll sich belohnend anhören.
static func _kopfschuss() -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = 3
	var n := int(RATE * 0.35)
	var p := PackedFloat32Array()
	p.resize(n)
	for i in n:
		var t := float(i) / RATE
		var ping := (sin(TAU * 2600.0 * t) + 0.5 * sin(TAU * 3900.0 * t)) * exp(-t * 16.0) * 0.35
		var knack := z.randf_range(-1, 1) * exp(-t * 80.0) * 0.6
		var dumpf := sin(TAU * 140.0 * t) * exp(-t * 25.0) * 0.5
		p[i] = ping + knack + dumpf
	return _zu_wav(p)


static func _einschlag() -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = 5
	var n := int(RATE * 0.18)
	var p := PackedFloat32Array()
	p.resize(n)
	var tp := 0.0
	for i in n:
		var t := float(i) / RATE
		var r := z.randf_range(-1, 1)
		tp += (r - tp) * 0.25
		p[i] = tp * exp(-t * 40.0) * 0.8
	return _zu_wav(p)


## Zombie-Laut: Sägezahn mit zitternder Tonhöhe, durch Rauschen „verschleimt“, Formant über einen
## wandernden Tiefpass. gleiten > 0 lässt die Stimme ansteigen (Schrei), < 0 abfallen (Tod).
static func _knurren(dauer: float, grund: float, saat: int, gleiten: float) -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = saat
	var n := int(RATE * dauer)
	var p := PackedFloat32Array()
	p.resize(n)
	var phase := 0.0
	var tp := 0.0
	var tp2 := 0.0
	var zittern := z.randf_range(5.0, 9.0)
	for i in n:
		var t := float(i) / RATE
		var u := t / dauer
		var f := grund * (1.0 + gleiten * u) * (1.0 + 0.06 * sin(TAU * zittern * t) + 0.03 * z.randf_range(-1, 1))
		phase = fmod(phase + f / RATE, 1.0)
		var saege := phase * 2.0 - 1.0
		var roh := saege * 0.7 + z.randf_range(-1, 1) * 0.45
		var offen := 0.05 + 0.12 * (0.5 + 0.5 * sin(TAU * (1.3 + saat % 3) * t))
		tp += (roh - tp) * offen
		tp2 += (tp - tp2) * offen
		var huelle := smoothstep(0.0, 0.08, t) * (1.0 - smoothstep(dauer * 0.6, dauer, t))
		p[i] = tp2 * huelle * 1.6
	return _zu_wav(_weich(p))


static func _zweiklang(a: float, b: float) -> AudioStreamWAV:
	var n := int(RATE * 0.32)
	var p := PackedFloat32Array()
	p.resize(n)
	for i in n:
		var t := float(i) / RATE
		var f := a if t < 0.09 else b
		var t0 := t if t < 0.09 else t - 0.09
		p[i] = (sin(TAU * f * t) + 0.3 * sin(TAU * f * 2.0 * t)) * exp(-t0 * 14.0) * 0.3 * smoothstep(0.0, 0.003, t0)
	return _zu_wav(_weich(p))


## Weiches Ein- und Ausblenden gegen Knackser.
static func _weich(p: PackedFloat32Array) -> PackedFloat32Array:
	var rand := mini(200, p.size() / 4)
	for i in rand:
		p[p.size() - 1 - i] *= float(i) / rand
	return p
