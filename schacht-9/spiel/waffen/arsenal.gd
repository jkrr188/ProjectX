class_name Arsenal
extends Node3D
## Die Waffen, die der Spieler trägt: höchstens zwei (drei mit Rückenhalfter im Anzug), eine davon in der Hand. Hängt an der Kamera.
## Wechseln mit Mausrad oder 1/2/3. Eine neue Waffe (Wandkauf, Waffenwand) kommt in einen freien Platz,
## sonst ersetzt sie die Waffe in der Hand; eine Waffe, die man schon hat, bekommt volle Munition.
## Dazu die Liste aller Waffen fürs Menü (Startwaffe) und die Waffenwand.

signal gewechselt(waffe: Waffe)

const PLAETZE := 2
const ORDNER := "res://waffen/daten/"
## Alle Waffen in der Reihenfolge fürs Menü: erst Pistolen, dann Schrot, dann Dauerfeuer, zuletzt die Sonderwaffen.
const ALLE := ["dienstpistole", "wachpistole", "schnellfeuerpistole", "revolver", "pumpgun", "doppelflinte",
	"maschinenpistole", "sturmgewehr", "zerleger", "nietkanone", "bohrkopf"]
## Sonderwaffen: im Bunker nur aus der Rohrpost, im Menü und an den Waffenwänden frei (Sonderwaffen).
const SONDER := ["zerleger", "nietkanone", "bohrkopf"]
const START := "dienstpistole"

var plaetze := PLAETZE              ## wächst mit dem Rückenhalfter (Anzug)
var waffen: Array[Waffe] = []
var aktiv := -1
var spieler: Spieler
var kamera: Camera3D


static func daten(name: String) -> WaffenDaten:
	var pfad := ORDNER + name + ".tres"
	if not ResourceLoader.exists(pfad):
		pfad = ORDNER + START + ".tres"
	return load(pfad) as WaffenDaten


## Kennung einer Waffe (Dateiname ohne Endung), z. B. „pumpgun“.
static func kennung(d: WaffenDaten) -> String:
	return d.resource_path.get_file().get_basename() if d else ""


## In welchen Platz eine neue Waffe kommt: dieselbe Waffe → ihr Platz, sonst ein freier, sonst der aktive.
static func platz_fuer(belegt: Array, aktiver: int, neu: String, anzahl := PLAETZE) -> int:
	var schon := belegt.find(neu)
	if schon >= 0:
		return schon
	if belegt.size() < anzahl:
		return belegt.size()
	return clampi(aktiver, 0, anzahl - 1)


func einrichten(besitzer: Spieler, cam: Camera3D) -> void:
	spieler = besitzer
	kamera = cam


func namen() -> Array:
	return waffen.map(func(w: Waffe): return kennung(w.daten))


func hat(d: WaffenDaten) -> bool:
	return namen().has(kennung(d))


func waffe_mit(d: WaffenDaten) -> Waffe:
	var i := namen().find(kennung(d))
	return waffen[i] if i >= 0 else null


func in_der_hand() -> Waffe:
	return waffen[aktiv] if aktiv >= 0 and aktiv < waffen.size() else null


## Gibt dem Spieler eine Waffe (oder füllt ihre Munition auf, wenn er sie schon hat) und nimmt sie in die Hand.
## ziehen = false: ohne Ziehen-Bewegung (Startwaffe).
func geben(d: WaffenDaten, ziehen := true) -> Waffe:
	var platz := platz_fuer(namen(), aktiv, kennung(d), plaetze)
	if platz < waffen.size() and kennung(waffen[platz].daten) == kennung(d):
		var da := waffen[platz]
		da.nachladen_abbrechen()
		da.magazin.inhalt = da.magazin.groesse
		da.munition_auffuellen()
		if platz != aktiv:
			wechseln(platz)
		return da
	var w := Waffe.new()
	add_child(w)
	w.einrichten(d, spieler, kamera)
	if platz < waffen.size():
		var alt := waffen[platz]
		waffen[platz] = w
		alt.nachladen_abbrechen()
		alt.queue_free()
		aktiv = -1
	else:
		waffen.append(w)
	_zeigen(platz, ziehen)
	return w


## Nimmt die Waffe in Platz i in die Hand. Gibt false zurück, wenn es nichts zu wechseln gibt.
func wechseln(i: int) -> bool:
	if i < 0 or i >= waffen.size() or i == aktiv:
		return false
	var alt := in_der_hand()
	if alt:
		alt.nachladen_abbrechen()
	_zeigen(i, true)
	return true


func naechste(schritt := 1) -> bool:
	if waffen.size() < 2:
		return false
	return wechseln(posmod(aktiv + schritt, waffen.size()))


func _zeigen(i: int, ziehen: bool) -> void:
	aktiv = i
	for j in waffen.size():
		var an := j == i
		waffen[j].visible = an and not spieler.tot
		waffen[j].set_process(an)
		waffen[j].set_process_unhandled_input(an)
	if ziehen:
		waffen[i].ziehen()
	gewechselt.emit(waffen[i])


func _unhandled_input(event: InputEvent) -> void:
	if spieler == null or spieler.tot or not Steuerung.ist_gefangen():
		return
	if event.is_action_pressed("waffe_1"):
		wechseln(0)
	elif event.is_action_pressed("waffe_2"):
		wechseln(1)
	elif event.is_action_pressed("waffe_3"):
		wechseln(2)
	elif event.is_action_pressed("waffe_weiter"):
		naechste(1)
	elif event.is_action_pressed("waffe_zurueck"):
		naechste(-1)
