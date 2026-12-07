class_name Klang
extends RefCounted
## Erzeugt alle Klänge prozedural als AudioStreamWAV (kein fremdes Audio nötig).
## Ergebnisse werden zwischengespeichert, jeder Klang wird nur einmal berechnet.

const RATE := 44100

static var _cache := {}


## Erzeugt alle Klänge vorab, damit der erste Schuss nicht ruckelt.
static func vorbereiten() -> void:
	for k in [schuss(), klick(), treffer(), kopfschuss(), kill(), magazin_raus(), magazin_rein(), schlitten(), einschlag()]:
		pass


static func schuss() -> AudioStreamWAV:
	return _hole(&"schuss", func(): return _schuss())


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


## Pistolenschuss: scharfer Knall (Rauschen), tiefer Druck (Sinus) und Hall-Ausklang.
static func _schuss() -> AudioStreamWAV:
	var z := RandomNumberGenerator.new()
	z.seed = 9
	var n := int(RATE * 0.9)
	var p := PackedFloat32Array()
	p.resize(n)
	var tief := 0.0
	var hall := 0.0
	for i in n:
		var t := float(i) / RATE
		var r := z.randf_range(-1.0, 1.0)
		var knall := r * exp(-t * 55.0)
		tief += (r - tief) * 0.08  # Tiefpass für den Körper
		var koerper := tief * 3.0 * exp(-t * 14.0)
		var druck := sin(TAU * (90.0 - 50.0 * t) * t) * exp(-t * 18.0) * 0.9
		hall += (r - hall) * 0.03
		var ausklang := hall * 1.6 * exp(-t * 4.5) * smoothstep(0.0, 0.03, t)
		p[i] = (knall * 0.9 + koerper + druck + ausklang) * 0.75
	return _zu_wav(_weich(p))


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


## Weiches Ein- und Ausblenden gegen Knackser.
static func _weich(p: PackedFloat32Array) -> PackedFloat32Array:
	var rand := mini(200, p.size() / 4)
	for i in rand:
		p[p.size() - 1 - i] *= float(i) / rand
	return p
