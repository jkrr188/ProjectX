class_name WaffenDaten
extends Resource
## Werte einer Waffe. Winkel in Grad, Distanzen in Metern.

@export var name: String = "Waffe"
@export var beschreibung: String = ""        ## eine Zeile fürs Menü und die Waffenwand
@export var art: String = "pistole"          ## pistole, schrot, mp, gewehr (Munitionsschrank in der Schleuse: nur Pistolen)
@export var schaden: float = 30.0           ## pro Kugel (bei Schrot pro Schrotkugel)
@export var kopf_faktor: float = 2.0
@export var feuerrate: float = 6.0          ## Schuss pro Sekunde
@export var magazin: int = 15
@export var reserve: int = 90
@export var nachladezeit: float = 1.5       ## bei einzeln_laden: Zeit pro Patrone
@export var reichweite_voll: float = 15.0   ## bis hier voller Schaden
@export var reichweite_null: float = 45.0   ## ab hier nur noch min_faktor
@export var min_faktor: float = 0.6
@export var streuung_huefte: float = 1.6
@export var streuung_visier: float = 0.25
@export var rueckstoss_hoch: float = 1.4
@export var rueckstoss_seite: float = 0.5
@export var halbautomatisch: bool = true
@export var schrot: int = 1                 ## Kugeln pro Schuss (Schrotflinten: mehrere)
@export var schrot_streuung: float = 0.0    ## Streukegel der Schrotkugeln um die Schussrichtung (Grad)
@export var einzeln_laden: bool = false     ## Patrone für Patrone nachladen; Schießen bricht das Nachladen ab
@export var repetieren: bool = false        ## nach jedem Schuss durchladen (Pumpgun)
@export var preis: int = 500                ## Wandkauf
@export var klang: String = "pistole"       ## Schussklang: pistole, revolver, schrot, mp, gewehr
@export var modell: String = ""             ## Pfad zum Modell
@export var skala: float = 0.108            ## Größe des Modells in der Hand
@export var halten: Vector3 = Vector3.ZERO  ## Verschiebung in der Hand (lange Waffen tiefer und weiter rechts)
@export var visier_abstand: float = 0.24     ## beim Zielen: Griff so weit vor dem Auge (lange Waffen: Schaft unter der Wange)
@export var fov_visier: float = 46.0         ## Sichtfeld beim Zielen (Optiken der Werkbank vergrößern)
@export var sonder: String = ""             ## Sonderwaffe aus der Rohrpost (zerleger, nietkanone, bohrkopf): eigener Schuss und Modell aus Code


func ist_schrot() -> bool:
	return schrot > 1
