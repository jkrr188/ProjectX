class_name Anzug
extends RefCounted
## Schutzanzug des Spielers mit Steckplätzen für Module. Module kauft man an der Anzugstation im Bunker;
## jedes wirkt, solange es steckt. Ausbauen geht nicht, die Wahl gilt für die ganze Partie. Nur der
## Notfallinjektor verbraucht sich beim ersten tödlichen Schlag und macht seinen Platz wieder frei.
## Was die Module am Spieler ändern, übernimmt Spieler.ausstattung_anwenden().

signal geaendert

const PLAETZE := 4
## Reihenfolge = Reihenfolge an der Station
const MODULE := {
	"panzerplatte": {"name": "Panzerplatte", "preis": 1500, "text": "175 statt 100 Leben"},
	"handschuh": {"name": "Schnelllade-Handschuh", "preis": 1500, "text": "Nachladen ein Drittel schneller"},
	"leisesohlen": {"name": "Leisesohlen", "preis": 1000, "text": "Schritte kaum zu hören"},
	"restlichtlinse": {"name": "Restlichtlinse", "preis": 1000, "text": "Sicht im Dunkeln, ohne gesehen zu werden"},
	"injektor": {"name": "Notfallinjektor", "preis": 2000, "text": "Einmal aufstehen mit halbem Leben"},
	"halfter": {"name": "Rückenhalfter", "preis": 2500, "text": "Eine dritte Waffe tragen"},
}
const LEBEN := 100.0
const LEBEN_PANZER := 175.0
const LADEN_HANDSCHUH := 1.5      ## Tempo des Nachladens
const LAERM_SOHLEN := 0.4         ## Anteil des Schrittlärms
const INJEKTOR_ANTEIL := 0.5      ## so viel Leben nach dem Aufstehen
const WAFFEN := 2
const WAFFEN_HALFTER := 3

var plaetze := PLAETZE
var module: Array[String] = []


static func name_von(id: String) -> String:
	var m: Dictionary = MODULE.get(id, {})
	return m.get("name", id)


static func preis_von(id: String) -> int:
	var m: Dictionary = MODULE.get(id, {})
	return m.get("preis", 0)


static func text_von(id: String) -> String:
	var m: Dictionary = MODULE.get(id, {})
	return m.get("text", "")


func hat(id: String) -> bool:
	return module.has(id)


func frei() -> int:
	return maxi(plaetze - module.size(), 0)


## Grund, warum das Modul nicht eingebaut werden kann, sonst "".
func hindernis(id: String) -> String:
	if not MODULE.has(id):
		return "Unbekanntes Modul"
	if hat(id):
		return "Schon eingebaut"
	if frei() <= 0:
		return "Anzug voll (%d Plätze)" % plaetze
	return ""


func einbauen(id: String) -> bool:
	if hindernis(id) != "":
		return false
	module.append(id)
	geaendert.emit()
	return true


## Der Injektor rettet einmal vor dem Tod. Gibt true zurück, wenn er gerade benutzt wurde.
func injektor_nutzen() -> bool:
	if not hat("injektor"):
		return false
	module.erase("injektor")
	geaendert.emit()
	return true


func max_leben() -> float:
	return LEBEN_PANZER if hat("panzerplatte") else LEBEN


func lade_tempo() -> float:
	return LADEN_HANDSCHUH if hat("handschuh") else 1.0


func schritt_laerm() -> float:
	return LAERM_SOHLEN if hat("leisesohlen") else 1.0


func waffen_plaetze() -> int:
	return WAFFEN_HALFTER if hat("halfter") else WAFFEN


## Kurzer Text fürs HUD, z. B. „Anzug 2/4: Panzerplatte · Leisesohlen“ ("" ohne Module).
func beschreibung() -> String:
	if module.is_empty():
		return ""
	return "Anzug %d/%d: %s" % [module.size(), plaetze, " · ".join(module.map(func(id: String) -> String: return name_von(id)))]
