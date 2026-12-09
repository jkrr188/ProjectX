class_name Anzug
extends RefCounted

const PLAETZE := 4
const MODULE := {
	"panzerplatte": ["Panzerplatte", 1200, "+30 maximales Leben"],
	"handschuh": ["Schnelllade-Handschuh", 1000, "25 % schneller nachladen"],
	"leisesohlen": ["Leisesohlen", 900, "75 % weniger Bewegungslärm"],
	"restlicht": ["Restlichtlinse", 1100, "Schwaches persönliches Restlicht"],
	"injektor": ["Notfallinjektor", 1800, "Fängt einmal einen tödlichen Treffer ab"],
	"rueckenhalfter": ["Rückenhalfter", 1500, "Dritter Waffenplatz"],
}

var plaetze := PLAETZE            ## der Skilltree (Anzugtasche) kann einen dazugeben
var belegt: Array[String] = []
var injektor_bereit := false


func hat(id: String) -> bool:
	return id in belegt


func hindernis(id: String) -> String:
	if not MODULE.has(id):
		return "Unbekanntes Modul"
	if hat(id):
		return "Bereits eingebaut"
	if belegt.size() >= plaetze:
		return "Alle %d Plätze belegt" % plaetze
	return ""


func einsetzen(id: String) -> bool:
	if hindernis(id) != "":
		return false
	belegt.append(id)
	if id == "injektor":
		injektor_bereit = true
	return true
