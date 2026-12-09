class_name Fortschritt
extends RefCounted
## Was über Partien hinweg bleibt: Kernsplitter und gelernte Stufen im Skilltree (Fertigkeiten).
## Liegt in user://fortschritt.cfg (~/.local/share/schacht-9/). Tests setzen datei auf eine eigene Datei.

const DATEI := "user://fortschritt.cfg"

static var datei := DATEI
static var splitter := 0
static var stufen := {}          ## Knoten → gelernte Stufen
static var _geladen := false


static func laden() -> void:
	_geladen = true
	splitter = 0
	stufen = {}
	var cfg := ConfigFile.new()
	if cfg.load(datei) != OK:
		return
	splitter = int(cfg.get_value("fortschritt", "splitter", 0))
	var gespeichert: Variant = cfg.get_value("fortschritt", "stufen", {})
	if gespeichert is Dictionary:
		for id: String in gespeichert:
			if Fertigkeiten.KNOTEN.has(id):
				stufen[id] = clampi(int(gespeichert[id]), 0, Fertigkeiten.max_stufe(id))


static func speichern() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("fortschritt", "splitter", splitter)
	cfg.set_value("fortschritt", "stufen", stufen)
	cfg.save(datei)


static func _sicher_geladen() -> void:
	if not _geladen:
		laden()


static func stand() -> int:
	_sicher_geladen()
	return splitter


static func stufe(id: String) -> int:
	_sicher_geladen()
	return stufen.get(id, 0)


static func wirkung() -> Dictionary:
	_sicher_geladen()
	return Fertigkeiten.wirkung(stufen)


static func hindernis(id: String) -> String:
	_sicher_geladen()
	return Fertigkeiten.hindernis(id, stufen, splitter)


## Lernt die nächste Stufe und speichert. Gibt false zurück, wenn es nicht geht.
static func lernen(id: String) -> bool:
	if hindernis(id) != "":
		return false
	var hat: int = stufen.get(id, 0)
	splitter -= Fertigkeiten.kosten(id, hat)
	stufen[id] = hat + 1
	speichern()
	return true


static func gutschreiben(menge: int) -> void:
	_sicher_geladen()
	splitter += maxi(menge, 0)
	speichern()


## Alles verlernen, die Kernsplitter kommen vollständig zurück.
static func zuruecksetzen() -> void:
	_sicher_geladen()
	for id: String in stufen:
		for s in int(stufen[id]):
			splitter += Fertigkeiten.kosten(id, s)
	stufen = {}
	speichern()
