class_name Blockmaler
extends RefCounted
@warning_ignore_start("integer_division")
## Malt die Pixeltexturen der Blockmänner: Haut, Kleidung, Gesicht, Blut und Dreck – Pixel für Pixel aus Code, ohne Vorlagen.
## Jede Kastenseite hat ihr eigenes Rechteck im Atlas (siehe ZombieKoerper.bau_fuer). Leuchtende Augen kommen zusätzlich
## ins Leucht-Bild. Seiten: vorne, hinten, links (linke Körperseite), rechts, oben, unten; im Bild ist y=0 immer oben.

const BLUT := Color(0.36, 0.035, 0.03)
const BLUT_ALT := Color(0.2, 0.03, 0.02)
const DRECK := Color(0.2, 0.17, 0.12)
const DUNKEL := Color(0.05, 0.035, 0.03)
## Grundfarbe der Oberteile (beim Overall die Hosenfarbe der Sorte, darunter ein graues T-Shirt)
const OBERTEILE := {
	"kittel": Color(0.7, 0.71, 0.67),
	"uniform": Color(0.13, 0.16, 0.26),
	"hemd": Color(0.33, 0.35, 0.24),
	"unterhemd": Color(0.64, 0.61, 0.52),
}
const T_SHIRT := Color(0.4, 0.4, 0.42)


class Leinwand:
	var w: int
	var h: int
	var pixel := PackedColorArray()
	var glanz := {}

	func _init(breite: int, hoehe: int) -> void:
		w = breite
		h = hoehe
		pixel.resize(w * h)

	func setze(x: int, y: int, c: Color) -> void:
		if x >= 0 and y >= 0 and x < w and y < h:
			pixel[y * w + x] = c

	func hole(x: int, y: int) -> Color:
		return pixel[clampi(y, 0, h - 1) * w + clampi(x, 0, w - 1)]

	func rechteck(x: int, y: int, bw: int, bh: int, c: Color) -> void:
		for yy in range(y, y + bh):
			for xx in range(x, x + bw):
				setze(xx, yy, c)

	func abdunkeln(x: int, y: int, faktor: float) -> void:
		if x >= 0 and y >= 0 and x < w and y < h:
			var c := hole(x, y)
			setze(x, y, Color(c.r * faktor, c.g * faktor, c.b * faktor))

	func leuchte(x: int, y: int, c: Color) -> void:
		if x >= 0 and y >= 0 and x < w and y < h:
			setze(x, y, c)
			glanz[y * w + x] = c


## Malt eine Kastenseite in „bild“ (und Leuchtendes in „leucht“) an die Stelle „r“.
static func flaeche(bild: Image, leucht: Image, r: Rect2i, sorte: Dictionary, teil: Dictionary, seite: String,
		z: RandomNumberGenerator) -> void:
	var l := Leinwand.new(r.size.x, r.size.y)
	var art: String = teil.art
	var aussen := "links" if teil.get("seite_lr", "") == "L" else "rechts"
	match art:
		"kopf":
			_kopf(l, sorte, seite, z)
		"helm", "muetze", "schirm":
			_kappe(l, sorte, art, seite, z)
		"stumpf":
			_stumpf(l, seite, z)
		"brust":
			_brust(l, sorte, seite, z)
		"bauch":
			_bauch(l, sorte, seite, z)
		"becken":
			_becken(l, sorte, seite, z)
		"arm_o", "arm_u":
			_arm(l, sorte, art, seite, z)
		"bein_o", "bein_u":
			_bein(l, sorte, art, seite, seite == aussen, z)
		"schuh":
			_schuh(l, sorte, seite, z)
	_flecken(l, art, seite, z)
	if art == "brust" and seite == "vorne" and "kern" in sorte.get("extras", []):
		_kern(l, sorte)
	for y in l.h:
		for x in l.w:
			var c := l.pixel[y * l.w + x]
			c.a = 1.0
			bild.set_pixel(r.position.x + x, r.position.y + y, c)
	for i: int in l.glanz:
		var c: Color = l.glanz[i]
		c.a = 1.0
		leucht.set_pixel(r.position.x + i % l.w, r.position.y + i / l.w, c)
	_rand(bild, r)
	_rand(leucht, r)


# --- Körperteile ---------------------------------------------------------------------------------

static func _kopf(l: Leinwand, s: Dictionary, seite: String, z: RandomNumberGenerator) -> void:
	var haut: Color = s.haut
	var glatze: bool = s.get("glatze", false)
	var haare: Color = s.get("haare", Color.BLACK)
	_grund(l, haut, z, 0.06)
	match seite:
		"oben":
			if glatze:
				_tupfen(l, haut * Color(0.8, 0.78, 0.72), z, 4)
			else:
				_grund(l, haare, z, 0.14)
				for i in 3:   # lichte Stellen
					l.setze(z.randi_range(0, l.w - 1), z.randi_range(0, l.h - 1), haut * 0.85)
		"hinten":
			if not glatze:
				for x in l.w:
					var bis := int(l.h * 0.62) + z.randi_range(-1, 1)
					for y in bis:
						l.setze(x, y, _rauschen(haare, z, 0.14))
		"links", "rechts":
			if not glatze:
				for x in l.w:
					var hinten := x > l.w * 0.55 if seite == "links" else x < l.w * 0.45
					var bis := int(l.h * (0.58 if hinten else 0.28)) + z.randi_range(-1, 0)
					for y in bis:
						l.setze(x, y, _rauschen(haare, z, 0.14))
			# Ohr
			l.rechteck(l.w / 2 - 1, int(l.h * 0.42), 2, 3, haut * 0.72)
			l.setze(l.w / 2 - 1, int(l.h * 0.42) + 1, haut * 0.45)
		"vorne":
			_gesicht(l, s, z)
		"unten":
			_grund(l, haut * 0.62, z, 0.05)
	if "naht" in s.get("extras", []) and (seite == "oben" or seite == "vorne"):
		var y := 1 if seite == "vorne" else l.h / 2
		for x in range(1, l.w - 1):
			var yy := y + (1 if x % 5 == 0 else 0)
			l.setze(x, yy, Color(0.18, 0.06, 0.07))
			if x % 2 == 0:
				l.setze(x, yy - 1, Color(0.08, 0.06, 0.05))
				l.setze(x, yy + 1, Color(0.08, 0.06, 0.05))


static func _gesicht(l: Leinwand, s: Dictionary, z: RandomNumberGenerator) -> void:
	var haut: Color = s.haut
	var augen: Color = s.augen
	var glatze: bool = s.get("glatze", false)
	if not glatze:
		var haare: Color = s.get("haare", Color.BLACK)
		for x in l.w:
			l.setze(x, 0, _rauschen(haare, z, 0.12))
			if z.randf() < 0.55:
				l.setze(x, 1, _rauschen(haare, z, 0.12))
	var ay := int(l.h * 0.4)
	var bw := maxi(2, int(l.w * 0.22))
	var links_x := int(l.w * 0.17)
	var rechts_x := l.w - links_x - bw
	var haengt := z.randi_range(0, 1)
	for i in 2:
		var x0 := links_x if i == 0 else rechts_x
		var y0 := ay + (1 if i == haengt else 0)
		l.rechteck(x0 - 1, y0 - 1, bw + 2, 1, haut * 0.58)            # Braue / Schatten
		l.rechteck(x0, y0, bw, 2, DUNKEL)                                # Augenhöhle
		l.leuchte(x0 + (bw - 1 if i == 0 else 0), y0, augen)             # glühende Pupille, nach innen gerückt
		l.setze(x0 + (bw - 1 if i == 0 else 0), y0 + 1, augen * 0.35)
		l.rechteck(x0, y0 + 2, bw, 1, haut * Color(0.78, 0.68, 0.82))    # Augenringe
		if "brille" in s.get("extras", []):
			var rahmen := Color(0.1, 0.1, 0.11)
			for x in range(x0 - 1, x0 + bw + 1):
				l.setze(x, y0 - 2, rahmen)
				l.setze(x, y0 + 2, rahmen)
			l.setze(x0 - 1, y0 - 1, rahmen)
			l.setze(x0 - 1, y0, rahmen)
			l.setze(x0 - 1, y0 + 1, rahmen)
			l.setze(x0 + bw, y0 - 1, rahmen)
			l.setze(x0 + bw, y0, rahmen)
			l.setze(x0 + bw, y0 + 1, rahmen)
			if i == 1:   # Sprung im Glas
				l.setze(x0, y0, Color(0.62, 0.66, 0.7))
	if "brille" in s.get("extras", []):
		for x in range(links_x + bw + 1, rechts_x - 1):
			l.setze(x, ay - 1, Color(0.1, 0.1, 0.11))
	# Nase
	var nx := l.w / 2
	l.setze(nx - 1, ay + 3, haut * 0.5)
	l.setze(nx, ay + 3, haut * 0.5)
	l.setze(nx - 1, ay + 2, haut * 0.8)
	# Mund mit Zähnen und Blut
	var my := int(l.h * 0.7)
	var mb := maxi(3, int(l.w * 0.48))
	var mx := (l.w - mb) / 2 + z.randi_range(-1, 1)
	l.rechteck(mx, my, mb, 2, Color(0.1, 0.02, 0.02))
	for x in range(mx, mx + mb):
		if (x + my) % 2 == 0 and z.randf() < 0.8:
			l.setze(x, my, Color(0.72, 0.67, 0.48))
	l.rechteck(mx, my + 2, mb, 1, haut * 0.68)
	var tropfen := mx + (mb - 1 if z.randf() < 0.5 else 0)
	for y in range(my + 1, mini(l.h, my + 2 + z.randi_range(1, 3))):
		l.setze(tropfen, y, BLUT)
	# Bluterguss auf einer Wange
	var bx := 1 if z.randf() < 0.5 else l.w - 3
	l.rechteck(bx, ay + 3, 2, 2, haut * Color(0.8, 0.66, 0.86))


static func _kappe(l: Leinwand, s: Dictionary, art: String, seite: String, z: RandomNumberGenerator) -> void:
	var extras: Array = s.get("extras", [])
	var helm := "helm" in extras
	var farbe := Color(0.86, 0.64, 0.09) if helm else Color(0.1, 0.12, 0.2)
	if art == "schirm" and not helm:
		farbe = Color(0.04, 0.04, 0.05)
	_grund(l, farbe, z, 0.07)
	for i in 4:   # Kratzer
		var c := farbe * (1.35 if z.randf() < 0.5 else 0.6)
		l.setze(z.randi_range(0, l.w - 1), z.randi_range(0, l.h - 1), c)
	if art == "helm" and seite == "oben":
		l.rechteck(l.w / 2, 0, 1, l.h, farbe * 0.78)
	if art == "muetze" and seite == "vorne":
		l.rechteck(l.w / 2 - 1, l.h / 2 - 1, 2, 2, Color(0.82, 0.66, 0.2))
	if art == "helm" and seite == "vorne":
		l.rechteck(l.w / 2 - 2, l.h / 2, 4, 1, Color(0.2, 0.18, 0.15))


static func _stumpf(l: Leinwand, seite: String, z: RandomNumberGenerator) -> void:
	_grund(l, BLUT, z, 0.18)
	_tupfen(l, BLUT_ALT, z, l.w)
	if seite == "oben":
		l.rechteck(l.w / 2 - 1, l.h / 2 - 1, 2, 2, Color(0.8, 0.77, 0.66))   # Wirbel
		l.setze(l.w / 2 - 2, l.h / 2, Color(0.5, 0.12, 0.1))


static func _brust(l: Leinwand, s: Dictionary, seite: String, z: RandomNumberGenerator) -> void:
	var oben: String = s.oben
	var haut: Color = s.haut
	var stoff := _oberteil(s)
	_grund(l, stoff, z, 0.06)
	var cx := l.w / 2
	match oben:
		"kittel":
			if seite == "vorne":
				var v_tief := maxi(1, int(l.h * 0.45))
				for y in l.h:
					var halb := int((1.0 - float(y) / v_tief) * l.w * 0.2) if y < v_tief else -1
					for x in l.w:
						if absi(x - cx) <= halb:
							l.setze(x, y, _rauschen(Color(0.45, 0.5, 0.58), z, 0.05))   # Hemd
						elif absi(x - cx) == halb + 1 or (halb < 0 and x == cx):
							l.setze(x, y, stoff * 0.72)                                  # Kante des Kittels
					if y < v_tief + 2:
						l.setze(cx, y, Color(0.32, 0.07, 0.07))                          # Krawatte
				for y in range(v_tief + 2, l.h, 3):
					l.setze(cx + 1, y, Color(0.25, 0.25, 0.27))                          # Knöpfe
				var tx := int(l.w * 0.64)
				var ty := int(l.h * 0.55)
				l.rechteck(tx, ty, maxi(3, int(l.w * 0.2)), 1, stoff * 0.75)             # Brusttasche
				l.setze(tx + 1, ty - 1, Color(0.15, 0.25, 0.55))                          # Kuli
			elif seite == "hinten":
				l.rechteck(cx, l.h / 2, 1, l.h - l.h / 2, stoff * 0.75)
		"overall":
			if seite == "vorne" or seite == "hinten":
				for y in 2:
					l.rechteck(int(l.w * 0.3), y, l.w - 2 * int(l.w * 0.3), 1, _rauschen(T_SHIRT, z, 0.05))
				for x0: int in [int(l.w * 0.22), l.w - int(l.w * 0.22) - 2]:
					l.rechteck(x0, 0, 2, int(l.h * 0.5), stoff * 0.72)                    # Träger
					l.setze(x0, int(l.h * 0.5), Color(0.6, 0.6, 0.62))                    # Schnalle
				if seite == "vorne":
					l.rechteck(cx - 2, int(l.h * 0.3), 4, 1, stoff * 0.7)                 # Latztasche
			if seite != "oben" and seite != "unten":
				l.rechteck(0, int(l.h * 0.66), l.w, 2, _rauschen(Color(0.82, 0.82, 0.74), z, 0.04))   # Leuchtstreifen
		"uniform":
			var weste := Color(0.06, 0.065, 0.07)
			if seite == "vorne" or seite == "hinten":
				l.rechteck(int(l.w * 0.12), int(l.h * 0.14), l.w - 2 * int(l.w * 0.12), l.h, weste)
				_grund_bereich(l, weste, z, 0.08, int(l.w * 0.12), int(l.h * 0.14), l.w - 2 * int(l.w * 0.12), l.h)
				if seite == "vorne":
					l.rechteck(int(l.w * 0.66), int(l.h * 0.26), 2, 2, Color(0.82, 0.66, 0.2))   # Dienstmarke
					for x0: int in [int(l.w * 0.2), int(l.w * 0.58)]:
						l.rechteck(x0, int(l.h * 0.62), maxi(3, int(l.w * 0.22)), 1, Color(0.15, 0.15, 0.16))
				else:
					for x in range(int(l.w * 0.25), int(l.w * 0.75), 2):
						l.setze(x, int(l.h * 0.32), Color(0.7, 0.7, 0.68))                # Aufdruck
			elif seite == "links" or seite == "rechts":
				l.rechteck(0, int(l.h * 0.3), l.w, l.h, weste)
		"hemd":
			if seite == "vorne":
				for y in range(2, l.h, 3):
					l.setze(cx, y, Color(0.6, 0.58, 0.5))
				for x0: int in [int(l.w * 0.15), int(l.w * 0.6)]:
					var tw := maxi(3, int(l.w * 0.25))
					l.rechteck(x0, int(l.h * 0.25), tw, 1, stoff * 0.7)
					l.rechteck(x0, int(l.h * 0.25) + 1, 1, 3, stoff * 0.82)
					l.rechteck(x0 + tw - 1, int(l.h * 0.25) + 1, 1, 3, stoff * 0.82)
				l.rechteck(int(l.w * 0.15), int(l.h * 0.25) - 2, 3, 1, Color(0.78, 0.77, 0.7))   # Namensschild
		"unterhemd":
			for y in l.h:
				for x in l.w:
					var schulter := (seite == "vorne" or seite == "hinten") and y < l.h * 0.3 and (x < l.w * 0.24 or x >= l.w * 0.76)
					var ausschnitt := seite == "vorne" and y < l.h * 0.18 and absi(x - cx) < l.w * 0.18
					var seitlich := (seite == "links" or seite == "rechts") and y < l.h * 0.35
					var oben_aussen := seite == "oben" and (x < l.w * 0.24 or x >= l.w * 0.76)
					if schulter or ausschnitt or seitlich or oben_aussen:
						l.setze(x, y, _rauschen(haut, z, 0.06))
			if seite == "vorne":
				for i in 2:   # Risse
					var rx := z.randi_range(1, l.w - 4)
					var ry := z.randi_range(int(l.h * 0.4), l.h - 3)
					l.rechteck(rx, ry, 3, 2, haut * 0.9)
					l.setze(rx + 1, ry, BLUT_ALT)
			_tupfen(l, Color(0.55, 0.5, 0.3), z, 3)   # Schweißflecken


## Glühender Kern mitten in der Brust (Reaktorwesen): ein leuchtendes Quadrat, aus dessen Ecken Risse strahlen.
static func _kern(l: Leinwand, s: Dictionary) -> void:
	var farbe: Color = s.get("kern", s.augen)
	var cx := l.w / 2
	var cy := int(l.h * 0.42)
	var r := maxi(2, l.w / 7)
	for y in range(cy - r, cy + r + 1):
		for x in range(cx - r, cx + r + 1):
			var rand := absi(x - cx) == r or absi(y - cy) == r
			l.leuchte(x, y, farbe * (0.6 if rand else 1.0))
	for ecke: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]:
		for i in range(1, r + 3):
			var x := cx + ecke.x * (r + i)
			var y := cy + ecke.y * (r + i / 2)
			l.leuchte(x, y, farbe * (0.5 - 0.08 * i))


static func _bauch(l: Leinwand, s: Dictionary, seite: String, z: RandomNumberGenerator) -> void:
	var haut: Color = s.haut
	_grund(l, haut, z, 0.06)
	if seite == "oben":
		_grund(l, _oberteil(s), z, 0.06)
		return
	if seite != "unten":
		for x in l.w:
			var bis := int(l.h * 0.35) + z.randi_range(-1, 1)
			for y in bis:
				l.setze(x, y, _rauschen(_oberteil(s), z, 0.06))
	else:
		_grund(l, haut * 0.7, z, 0.05)
	if seite == "vorne":
		l.setze(l.w / 2, int(l.h * 0.72), haut * 0.45)                 # Nabel
		for x in range(int(l.w * 0.2), int(l.w * 0.55)):                 # genähte Wunde
			var y := int(l.h * 0.55) + (x % 3) / 2
			l.setze(x, y, Color(0.3, 0.05, 0.05))
			if x % 2 == 0:
				l.setze(x, y - 1, Color(0.1, 0.08, 0.06))
		_tupfen(l, haut * Color(0.7, 0.75, 0.6), z, 5)                  # Haare und Flecken


static func _becken(l: Leinwand, s: Dictionary, seite: String, z: RandomNumberGenerator) -> void:
	var oben: String = s.oben
	var extras: Array = s.get("extras", [])
	var hose: Color = s.hose
	if oben == "kittel":
		var stoff := _oberteil(s)
		_grund(l, stoff, z, 0.06)
		if seite == "vorne":
			l.rechteck(l.w / 2, 0, 1, l.h, stoff * 0.68)
			l.rechteck(l.w / 2 + 1, 2, 1, l.h - 2, _rauschen(hose, z, 0.05))
		if seite != "oben" and seite != "unten":
			l.rechteck(0, l.h - 1, l.w, 1, stoff * 0.82)
		return
	_grund(l, hose, z, 0.07)
	if seite == "oben" or seite == "unten":
		return
	if "guertel" in extras:
		l.rechteck(0, 0, l.w, 2, Color(0.05, 0.05, 0.05))
		if seite == "vorne":
			l.rechteck(l.w / 2 - 1, 0, 2, 2, Color(0.66, 0.66, 0.7))
	elif "werkzeuggurt" in extras:
		l.rechteck(0, 0, l.w, 2, Color(0.3, 0.2, 0.1))
		if seite == "links" or seite == "rechts":
			l.rechteck(1, 2, 3, 3, Color(0.22, 0.14, 0.07))                    # Tasche
			l.rechteck(2, 1, 1, 2, Color(0.82, 0.66, 0.1) if seite == "links" else Color(0.5, 0.52, 0.55))
	elif oben != "overall":
		l.rechteck(0, 0, l.w, 1, hose * 0.55)
	if seite == "vorne" and oben != "overall":
		l.rechteck(l.w / 2, 3, 1, l.h - 3, hose * 0.75)                         # Hosenschlitz


static func _arm(l: Leinwand, s: Dictionary, art: String, seite: String, z: RandomNumberGenerator) -> void:
	var haut: Color = s.haut
	var aermel: String = s.aermel
	var stoff := T_SHIRT if s.oben == "overall" else _oberteil(s)
	var bis_stoff := 0.0   # Anteil der Länge (von oben), den der Ärmel bedeckt
	if art == "arm_o":
		bis_stoff = 1.01 if aermel == "lang" else (0.55 if aermel == "kurz" else 0.0)
	else:
		bis_stoff = 0.58 if aermel == "lang" else 0.0
	if seite == "oben":
		_grund(l, stoff if bis_stoff > 0.0 else haut, z, 0.06)
		return
	if seite == "unten":
		_grund(l, stoff if bis_stoff > 1.0 else haut * 0.8, z, 0.06)
		return
	var grenze := int(l.h * bis_stoff)
	for y in l.h:
		for x in l.w:
			l.setze(x, y, _rauschen(stoff if y < grenze else haut, z, 0.06))
	if grenze > 0 and grenze < l.h:
		l.rechteck(0, grenze, l.w, 1, stoff * (1.15 if aermel == "kurz" else 0.75))   # Bündchen bzw. Umschlag
	if art == "arm_u":
		for y in range(l.h - 3, l.h):   # Finger
			for x in range(1, l.w, 2):
				l.abdunkeln(x, y, 0.72)
	if aermel == "keine" and art == "arm_o":
		for i in 3:   # Adern
			l.setze(z.randi_range(0, l.w - 1), z.randi_range(2, l.h - 2), haut * Color(0.7, 0.75, 0.9))


static func _bein(l: Leinwand, s: Dictionary, art: String, seite: String, aussen: bool, z: RandomNumberGenerator) -> void:
	var oben: String = s.oben
	var hose: Color = s.hose
	var haut: Color = s.haut
	_grund(l, hose, z, 0.07)
	if seite == "oben" or seite == "unten":
		return
	if oben == "kittel" and art == "bein_o":
		for x in l.w:   # Kittelschoß über den Oberschenkeln
			var bis := int(l.h * 0.45) + z.randi_range(0, 1)
			for y in bis:
				l.setze(x, y, _rauschen(_oberteil(s), z, 0.06))
	if oben == "overall" and art == "bein_u":
		l.rechteck(0, int(l.h * 0.45), l.w, 2, _rauschen(Color(0.82, 0.82, 0.74), z, 0.04))
	if oben == "uniform" and aussen:
		l.rechteck(l.w / 2, 0, 1, l.h, Color(0.3, 0.32, 0.38))
	if oben == "hemd" and art == "bein_o" and aussen:
		var tx := maxi(0, l.w / 2 - 2)
		l.rechteck(tx, int(l.h * 0.45), 4, 1, hose * 0.62)
		l.rechteck(tx, int(l.h * 0.45) + 1, 1, 4, hose * 0.75)
		l.rechteck(tx + 3, int(l.h * 0.45) + 1, 1, 4, hose * 0.75)
	if seite == "vorne" and z.randf() < 0.4:   # aufgerissenes Knie
		var ky := l.h - 2 if art == "bein_o" else 0
		l.rechteck(l.w / 2 - 1, ky, 3, 2, haut * 0.9)
	if oben == "unterhemd" and art == "bein_u":
		for x in l.w:   # zerfetzter Saum
			for y in range(l.h - z.randi_range(0, 3), l.h):
				l.setze(x, y, _rauschen(haut, z, 0.06))


static func _schuh(l: Leinwand, s: Dictionary, seite: String, z: RandomNumberGenerator) -> void:
	var farbe: Color = s.schuhe
	_grund(l, farbe, z, 0.08)
	var sohle := Color(0.035, 0.03, 0.03)
	if seite == "unten":
		_grund(l, sohle, z, 0.05)
		return
	if seite != "oben":
		l.rechteck(0, l.h - 1, l.w, 1, sohle)
	if seite == "oben" and s.oben in ["kittel", "hemd"]:
		for y in range(l.h / 2, l.h - 1, 2):
			l.setze(l.w / 2, y, Color(0.6, 0.58, 0.52))   # Schnürsenkel
	if seite == "vorne":
		l.setze(z.randi_range(0, l.w - 1), z.randi_range(0, l.h - 2), farbe * 1.6)   # abgewetzte Kappe


# --- Allgemeines ---------------------------------------------------------------------------------

static func _oberteil(s: Dictionary) -> Color:
	if s.oben == "overall":
		return s.hose
	return OBERTEILE.get(s.oben, Color(0.4, 0.4, 0.4))


static func _rauschen(c: Color, z: RandomNumberGenerator, staerke: float) -> Color:
	var f := 1.0 + z.randf_range(-staerke, staerke)
	return Color(clampf(c.r * f, 0.0, 1.0), clampf(c.g * f, 0.0, 1.0), clampf(c.b * f, 0.0, 1.0))


static func _grund(l: Leinwand, c: Color, z: RandomNumberGenerator, staerke: float) -> void:
	_grund_bereich(l, c, z, staerke, 0, 0, l.w, l.h)


static func _grund_bereich(l: Leinwand, c: Color, z: RandomNumberGenerator, staerke: float, x0: int, y0: int, bw: int, bh: int) -> void:
	for y in range(y0, mini(l.h, y0 + bh)):
		for x in range(x0, mini(l.w, x0 + bw)):
			l.setze(x, y, _rauschen(c, z, staerke))


static func _tupfen(l: Leinwand, c: Color, z: RandomNumberGenerator, anzahl: int) -> void:
	for i in anzahl:
		l.setze(z.randi_range(0, l.w - 1), z.randi_range(0, l.h - 1), _rauschen(c, z, 0.08))


## Blutspritzer, Tropfspuren und Dreck, je nach Körperteil mehr oder weniger.
static func _flecken(l: Leinwand, art: String, seite: String, z: RandomNumberGenerator) -> void:
	var faktor := 0.8
	match art:
		"brust":
			faktor = 1.7 if seite == "vorne" else 0.9
		"arm_u":
			faktor = 1.4
		"kopf", "helm", "muetze", "schirm":
			faktor = 0.25
		"stumpf":
			faktor = 0.0
		"schuh", "bein_u":
			faktor = 0.9
	var anzahl := int(l.w * l.h / 60.0 * faktor + z.randf())
	var dreckig := art == "schuh" or art == "bein_u"
	for i in anzahl:
		var c := DRECK if z.randf() < (0.7 if dreckig else 0.25) else (BLUT if z.randf() < 0.6 else BLUT_ALT)
		var x := z.randi_range(0, l.w - 1)
		var y := z.randi_range(0, l.h - 1)
		for _schritt in z.randi_range(2, 5):
			l.setze(x, y, _rauschen(c, z, 0.15))
			x += z.randi_range(-1, 1)
			y += z.randi_range(-1, 1)
		if c != DRECK and z.randf() < 0.35:   # Tropfspur nach unten
			for d in z.randi_range(1, 3):
				l.setze(x, y + d, BLUT_ALT)


## Zieht die Randpixel einer Fläche einen Pixel nach außen, damit beim Verkleinern nichts Fremdes durchscheint.
static func _rand(bild: Image, r: Rect2i) -> void:
	var x0 := r.position.x
	var y0 := r.position.y
	var x1 := r.end.x - 1
	var y1 := r.end.y - 1
	for x in range(x0, x1 + 1):
		bild.set_pixel(x, y0 - 1, bild.get_pixel(x, y0))
		bild.set_pixel(x, y1 + 1, bild.get_pixel(x, y1))
	for y in range(y0 - 1, y1 + 2):
		bild.set_pixel(x0 - 1, y, bild.get_pixel(x0, y))
		bild.set_pixel(x1 + 1, y, bild.get_pixel(x1, y))
