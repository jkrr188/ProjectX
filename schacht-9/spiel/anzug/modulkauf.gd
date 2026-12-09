class_name Modulkauf
extends Kaufpunkt
## Eine Vitrine der Anzugstation. E baut das Modul in den Anzug des Spielers ein (Anzug.einbauen).
## Ohne Konto ist es umsonst.

var modul := ""
var station: Anzugstation


func fuer_modul(id: String, punkte: Konto, s: Anzugstation) -> Modulkauf:
	modul = id
	station = s
	einrichten(Anzug.name_von(id), Anzug.preis_von(id) if punkte else 0, punkte, 2.2)
	pruefung = _pruefen
	benutzt.connect(_gekauft)
	return self


## Der Text sagt, was das Modul tut.
func vorbereiten(_sp: Spieler) -> void:
	text = "%s einbauen (%s)" % [Anzug.name_von(modul), Anzug.text_von(modul)]


func _pruefen(sp: Spieler) -> String:
	return sp.anzug.hindernis(modul) if sp else "-"


func _gekauft(sp: Spieler) -> void:
	sp.anzug.einbauen(modul)
	if station:
		station.verbinden(sp.anzug)
	if is_inside_tree():
		Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)
		Effekte.klang_bei(get_parent(), Klang.schlitten(), global_position, -8.0)
