class_name Aufsatzkauf
extends Kaufpunkt
## Ein Aufsatz an der Lochwand der Werkbank. E baut ihn an die Waffe in der Hand (ersetzt den Aufsatz im selben Platz).
## Ohne Konto ist er umsonst.

var aufsatz := ""


func fuer_aufsatz(id: String, punkte: Konto) -> Aufsatzkauf:
	aufsatz = id
	einrichten(Aufsaetze.name_von(id), Aufsaetze.preis_von(id) if punkte else 0, punkte, 2.2)
	pruefung = _pruefen
	benutzt.connect(_gekauft)
	return self


## Der Text nennt die Waffe in der Hand, damit klar ist, woran der Aufsatz kommt.
func vorbereiten(sp: Spieler) -> void:
	var w := sp.waffe if sp else null
	text = "%s für %s" % [Aufsaetze.name_von(aufsatz), w.daten.name] if w else Aufsaetze.name_von(aufsatz)


func _pruefen(sp: Spieler) -> String:
	if sp == null or sp.waffe == null:
		return "Keine Waffe in der Hand"
	if sp.waffe.hat_aufsatz(aufsatz):
		return "Schon angebaut"
	return Aufsaetze.passt(aufsatz, sp.waffe.daten)


func _gekauft(sp: Spieler) -> void:
	sp.waffe.aufsatz_anbringen(aufsatz)
	if is_inside_tree():
		Effekte.klang_bei(get_parent(), Klang.kaufen(), global_position, -4.0)
		Effekte.klang_bei(get_parent(), Klang.schlitten(), global_position, -6.0)
