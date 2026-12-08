class_name Kaufpunkt
extends Node3D
## Etwas, das man mit E benutzen kann: Schott öffnen, Munition kaufen, Hebel ziehen, Waffe von der Wand kaufen.
## Der Spieler sucht in der Gruppe „kaufpunkte“ den Punkt, auf den er schaut und der nah genug ist.

signal benutzt(spieler: Spieler)

const GRUPPE := &"kaufpunkte"

var text := ""
var kosten := 0
var reichweite := 2.4
var aktiv := true
var konto: Konto
## Optional: gibt einen Grund zurück, warum es gerade nicht geht (z. B. „Munition ist voll“), sonst "".
var pruefung: Callable


func _ready() -> void:
	add_to_group(GRUPPE)


func einrichten(beschriftung: String, preis: int, punkte: Konto, weite := 2.4) -> Kaufpunkt:
	text = beschriftung
	kosten = preis
	konto = punkte
	reichweite = weite
	return self


## Wird vor jeder Prüfung aufgerufen; Unterklassen (Wandkauf) passen hier Text und Preis an den Spieler an.
func vorbereiten(_spieler: Spieler) -> void:
	pass


func hindernis(spieler: Spieler) -> String:
	vorbereiten(spieler)
	if not aktiv:
		return "-"
	if pruefung.is_valid():
		var grund: String = pruefung.call(spieler)
		if grund != "":
			return grund
	if konto and not konto.kann(kosten):
		return "Zu wenig Punkte"
	return ""


## Bucht ab und löst aus. Gibt false zurück, wenn es nicht geht (dann spielt der Spieler den Absage-Ton).
func benutzen(spieler: Spieler) -> bool:
	if hindernis(spieler) != "":
		return false
	if konto and not konto.ausgeben(kosten):
		return false
	benutzt.emit(spieler)
	return true
