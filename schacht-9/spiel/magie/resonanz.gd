class_name Resonanz
extends RefCounted
## Resonanzen: magische Aufladung einer Waffe aus der Resonanzkammer (oder frei im Waffeneditor des Hauptmenüs).
## Eine Waffe trägt höchstens eine Resonanz in Stufe 1 bis 3. Jede Stufe macht die Waffe stärker (Schaden, Magazin)
## und den Effekt kräftiger; Stufe 3 bekommt einen eigenen Schussklang. Die Effekte selbst baut Wirkung (magie/wirkung.gd).
## Hier steht nur Rechenlogik ohne Szene, damit sie headless getestet werden kann.

const GRUPPE_ZIELE := &"resonanz_ziele"   ## alles, was Resonanz-Effekte treffen können (Zombies, Übungsziele)
const STUFEN := 3
const PREISE := [5000, 15000, 30000]       ## Resonanzkammer: Preis für Stufe 1, 2, 3
const ROEMISCH := ["", "I", "II", "III"]

## Reihenfolge = Reihenfolge in der Kammer und im Waffeneditor.
const ARTEN := {
	"singularitaet": {"name": "Singularität", "farbe": Color(0.62, 0.3, 1.0), "info": "reißt schwarze Löcher auf, die Zombies ansaugen"},
	"ueberspannung": {"name": "Überspannung", "farbe": Color(0.25, 0.9, 1.0), "info": "lädt Zombies auf, bis ein Energiebogen überspringt"},
	"echo": {"name": "Echo", "farbe": Color(0.75, 0.85, 1.0), "info": "jeder Treffer kommt als Geisterschuss zurück"},
	"kristallsaat": {"name": "Kristallsaat", "farbe": Color(0.3, 1.0, 0.45), "info": "Kristalle wachsen aus der Wunde und platzen"},
	"seelenfaden": {"name": "Seelenfaden", "farbe": Color(1.0, 0.18, 0.22), "info": "Kills ziehen Lebenskraft zu dir zurück"},
	"zeitriss": {"name": "Zeitriss", "farbe": Color(1.0, 0.78, 0.25), "info": "eine Blase, in der Zombies in Zeitlupe laufen"},
}


static func name_von(art: String) -> String:
	return ARTEN[art].name if ARTEN.has(art) else ""


static func farbe_von(art: String) -> Color:
	return ARTEN[art].farbe if ARTEN.has(art) else Color.WHITE


static func preis(stufe: int) -> int:
	return PREISE[clampi(stufe, 1, STUFEN) - 1]


## Name der aufgeladenen Waffe, z. B. „Sturmgewehr · Singularität II“.
static func waffen_name(waffe: String, art: String, stufe: int) -> String:
	if not ARTEN.has(art) or stufe <= 0:
		return waffe
	return "%s · %s %s" % [waffe, name_von(art), ROEMISCH[clampi(stufe, 1, STUFEN)]]


## Was die Kammer anbietet: dieselbe Resonanz eine Stufe höher, eine andere wieder ab Stufe 1. 0 = nichts mehr (Stufe 3).
static func naechste_stufe(art_jetzt: String, stufe_jetzt: int, art_neu: String) -> int:
	if art_jetzt != art_neu or stufe_jetzt <= 0:
		return 1
	return stufe_jetzt + 1 if stufe_jetzt < STUFEN else 0


## Stärkt die Werte (Kopie aus Aufsaetze.werte) je nach Stufe: Schaden ×2 / ×2,5 / ×3, mehr Magazin und Reserve.
static func verstaerken(w: WaffenDaten, art: String, stufe: int) -> void:
	if not ARTEN.has(art) or stufe <= 0:
		return
	w.schaden *= [2.0, 2.5, 3.0][stufe - 1]
	if w.magazin > 2:
		w.magazin = ceili(w.magazin * (1.25 + 0.1 * stufe))
	w.reserve = ceili(w.reserve * (1.5 + 0.5 * stufe))
	if stufe >= STUFEN:
		w.klang = "resonanz"


# --- Werte der Effekte je Stufe (Schaden als Vielfaches des Waffenschadens) ----------------------------

## Singularität: Chance pro Treffer, Sog-Radius, Dauer, Schaden pro Takt im Kern.
static func singularitaet(stufe: int) -> Dictionary:
	return {"chance": [0.12, 0.2, 0.3][stufe - 1], "radius": [3.5, 4.5, 5.5][stufe - 1], "dauer": [1.4, 1.8, 2.3][stufe - 1],
		"schaden": [0.5, 0.7, 1.0][stufe - 1], "pause": 1.6}


## Überspannung: so viele Treffer bis zur Entladung, Reichweite des Bogens, wie viele er trifft, Schaden.
static func ueberspannung(stufe: int) -> Dictionary:
	return {"ladung": [6, 5, 4][stufe - 1], "radius": [5.0, 6.5, 8.0][stufe - 1], "ziele": [3, 5, 8][stufe - 1],
		"schaden": [3.0, 4.0, 5.5][stufe - 1]}


## Echo: Anteil des Treffers, der als Geisterschuss zurückkommt, und nach wie vielen Sekunden.
static func echo(stufe: int) -> Dictionary:
	return {"anteil": [0.4, 0.6, 0.85][stufe - 1], "verzug": 0.35}


## Kristallsaat: Chance pro Treffer, Zeit bis zum Platzen, Splitter-Radius, Schaden.
static func kristallsaat(stufe: int) -> Dictionary:
	return {"chance": [0.25, 0.35, 0.5][stufe - 1], "zeit": 1.2, "radius": [3.0, 3.6, 4.2][stufe - 1],
		"schaden": [4.0, 5.5, 7.5][stufe - 1]}


## Seelenfaden: Heilung pro Kill, Anteil des Schadens, der bei Treffern zurückfließt.
static func seelenfaden(stufe: int) -> Dictionary:
	return {"heilung": [8.0, 14.0, 22.0][stufe - 1], "raub": [0.0, 0.03, 0.06][stufe - 1]}


## Zeitriss: Chance pro Treffer, Radius der Blase, Dauer, Tempo-Faktor darin.
static func zeitriss(stufe: int) -> Dictionary:
	return {"chance": [0.1, 0.16, 0.24][stufe - 1], "radius": [4.0, 5.0, 6.0][stufe - 1], "dauer": [3.0, 4.0, 5.0][stufe - 1],
		"faktor": [0.4, 0.28, 0.15][stufe - 1], "pause": 3.0}


## Überspannung: zählt die Ladung eines Ziels hoch; true, wenn sie sich jetzt entlädt (Ladung beginnt dann bei 0).
static func aufladen(ladung: int, stufe: int) -> Array:
	var neu := ladung + 1
	if neu >= int(ueberspannung(stufe).ladung):
		return [0, true]
	return [neu, false]
