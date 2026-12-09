class_name Modulkauf
extends Kaufpunkt
## Eine Vitrine der Anzugstation. E baut das Modul in den Anzug des Spielers ein (Spieler.modul_einsetzen).
## Ohne Konto ist es umsonst.

var modul := ""
var station: Anzugstation


func fuer_modul(id: String, punkte: Konto, s: Anzugstation) -> Modulkauf:
	modul = id
	station = s
	var daten: Array = Anzug.MODULE[id]
	einrichten(daten[0], daten[1] if punkte else 0, punkte, 2.2)
	pruefung = _pruefen
	benutzt.connect(_gekauft)
	return self


## Der Text sagt, was das Modul tut und wie voll der Anzug ist.
func vorbereiten(sp: Spieler) -> void:
	var daten: Array = Anzug.MODULE[modul]
	text = "%s einbauen (%s) [%d/%d]" % [daten[0], daten[2], sp.anzug.belegt.size() if sp else 0, sp.anzug.plaetze if sp else Anzug.PLAETZE]


func _pruefen(sp: Spieler) -> String:
	return sp.anzug.hindernis(modul) if sp else "-"


func _gekauft(sp: Spieler) -> void:
	sp.modul_einsetzen(modul)
	if station:
		station.verbinden(sp.anzug)
	if is_inside_tree():
		Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)
		Effekte.klang_bei(get_parent(), Klang.schlitten(), global_position, -8.0)
