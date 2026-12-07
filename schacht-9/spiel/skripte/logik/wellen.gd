class_name Wellen
extends RefCounted
## Zahlen des Wellen-Modus: wie viele Zombies kommen, wie zäh und wie schnell sie sind, wie dicht sie nachrücken.
## Reine Rechenlogik ohne Szene, headless getestet.

enum Stufe { LEICHT, NORMAL, SCHWER }
enum Gang { SCHLURFEN, TRABEN, RENNEN }

const STUFEN_NAMEN := ["Leicht", "Normal", "Schwer"]
const LEBEN_FAKTOR := [0.7, 1.0, 1.3]          ## laut Bauplan: Gegnerleben je Stufe
const SCHADEN_FAKTOR := [0.5, 1.0, 1.5]        ## laut Bauplan: Gegnerschaden je Stufe
const TEMPO_VERSATZ := [-3, 0, 2]              ## Leicht beschleunigt drei Wellen später, Schwer zwei früher
const MAX_GLEICHZEITIG := [16, 20, 24]
const ANZAHL := [6, 8, 12, 16, 20, 24, 27, 30, 32, 35]
const SCHADEN_GRUND := 40.0                    ## ein Schlag auf Normal; 100 Leben = drei Schläge
const PAUSE_ERSTE := 6.0
const PAUSE := 10.0
## Bandbreite der Geschwindigkeit je Gangart in m/s (Spieler: gehen 4,5, sprinten 7)
const TEMPO := [Vector2(1.0, 1.45), Vector2(2.3, 2.8), Vector2(3.9, 4.5)]


static func anzahl(welle: int) -> int:
	if welle < 1:
		return 0
	if welle <= ANZAHL.size():
		return ANZAHL[welle - 1]
	return ANZAHL[-1] + 3 * (welle - ANZAHL.size())


## Leben eines normalen Zombies. Welle 1 und 2 fallen auf Normal mit einem Kopfschuss der Dienstpistole (85).
static func leben(welle: int, stufe: int) -> float:
	var w := maxi(welle, 1)
	var basis := 60.0 + 25.0 * (mini(w, 10) - 1)
	if w > 10:
		basis *= pow(1.08, w - 10)
	return roundf(basis * LEBEN_FAKTOR[stufe])


static func schaden(stufe: int) -> float:
	return SCHADEN_GRUND * SCHADEN_FAKTOR[stufe]


## Anteile der Gangarten (x schlurfen, y traben, z rennen), Summe 1.
static func anteile(welle: int, stufe: int = Stufe.NORMAL) -> Vector3:
	var w: int = welle + TEMPO_VERSATZ[stufe]
	if w <= 2:
		return Vector3(1, 0, 0)
	if w <= 5:
		return Vector3(0.7, 0.3, 0)
	if w <= 9:
		return Vector3(0.3, 0.55, 0.15)
	return Vector3(0.15, 0.35, 0.5)


## Gangart für einen Wurf zwischen 0 und 1.
static func gang(welle: int, stufe: int, wurf: float) -> int:
	var a := anteile(welle, stufe)
	if wurf < a.x:
		return Gang.SCHLURFEN
	if wurf < a.x + a.y:
		return Gang.TRABEN
	return Gang.RENNEN


static func tempo(gangart: int, wurf: float) -> float:
	var bereich: Vector2 = TEMPO[gangart]
	return lerpf(bereich.x, bereich.y, clampf(wurf, 0.0, 1.0))


## Sekunden zwischen zwei Zombies einer Welle.
static func abstand(welle: int) -> float:
	return maxf(0.5, 2.2 - 0.17 * (maxi(welle, 1) - 1))


static func max_gleichzeitig(stufe: int) -> int:
	return MAX_GLEICHZEITIG[stufe]
