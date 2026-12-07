class_name WaffenDaten
extends Resource
## Werte einer Waffe. Winkel in Grad, Distanzen in Metern.

@export var name: String = "Waffe"
@export var schaden: float = 30.0
@export var kopf_faktor: float = 2.0
@export var feuerrate: float = 6.0          ## Schuss pro Sekunde
@export var magazin: int = 15
@export var reserve: int = 90
@export var nachladezeit: float = 1.5
@export var reichweite_voll: float = 15.0   ## bis hier voller Schaden
@export var reichweite_null: float = 45.0   ## ab hier nur noch min_faktor
@export var min_faktor: float = 0.6
@export var streuung_huefte: float = 1.6
@export var streuung_visier: float = 0.25
@export var rueckstoss_hoch: float = 1.4
@export var rueckstoss_seite: float = 0.5
@export var halbautomatisch: bool = true
@export var modell: String = ""             ## Pfad zum Modell
