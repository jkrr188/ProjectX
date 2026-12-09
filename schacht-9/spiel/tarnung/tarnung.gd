class_name Tarnung
extends RefCounted
## Verstecken im Dunkeln. Wie gut der Spieler gerade zu sehen ist (Licht am Platz, Haltung, Bewegung), wie weit ein
## Zombie ihn dann erkennt und wie schnell er aufmerksam wird. Dazu Lärm (Schüsse, Schritte), auf den Zombies hören,
## und die Witterung: Zombies ohne Spur streifen im weiten Umkreis des Spielers herum, erst nach langer Zeit enger.
## Grundsatz: Ein Zombie weiß nur, was er selbst sieht oder hört. Ohne Sicht und ohne Geräusch verliert er die Spur.
## Reine Rechenlogik plus der Zustand des Spielers; das Licht misst der Lichtmesser.

const GRUPPE_HOERER := &"hoerer"     ## Zombies, die sehen, hören und suchen (harmlose nicht)

# --- Sichtbarkeit -------------------------------------------------------------------------------
const KNIE := 0.3                    ## Helligkeit L wird zum Anteil L / (L + KNIE)
const GRUND := 0.06                  ## so viel sehen Zombies auch im Stockdunkeln
const HALTUNG_DUCKEN := 0.5
const BEWEGUNG_STILL := 0.75         ## im Stillstand; beim Gehen 1.0, beim Sprinten etwas mehr
const TEMPO_BEZUG := 4.5             ## Gehtempo des Spielers

# --- Sehen -------------------------------------------------------------------------------------
const SICHT_WEITE := 26.0            ## so weit erkennt ein Zombie einen voll sichtbaren Spieler
const NAHSINN := 1.2                 ## direkt daneben bemerkt er ihn immer, auch von hinten (aber nicht durch Wände)
const BLICKKEGEL := 0.4              ## Kosinus des halben Blickwinkels (etwa 66°)
const ABNAHME := 0.3                 ## Aufmerksamkeit pro Sekunde, wenn er nichts mehr sieht
const HALTEN := 1.4                  ## wer jagt, behält den Spieler bis HALTEN × Erkennungsweite + 1 m im Auge (nur mit freier Sicht)
const VERLIEREN := 2.5               ## so lange ohne Sicht und Geräusch, bis ein jagender Zombie die Spur verliert
const ALARM_UMKREIS := 8.0           ## wer entdeckt, knurrt: Zombies in diesem Umkreis kommen nachsehen

# --- Hören (Hörweite in Metern) ------------------------------------------------------------------
const LAERM_SCHUSS := 30.0
const LAERM_GEDAEMPFT := 6.0          ## Schuss mit Schalldämpfer (Werkbank)
const LAERM_SPRINT := 10.0
const LAERM_GEHEN := 5.0
const LAERM_LANDUNG := 7.0
const GENAU_ANTEIL := 0.35           ## wer näher als dieser Teil der Hörweite ist, weiß genau, wo der Spieler steht

# --- Witterung ---------------------------------------------------------------------------------
const WITTERUNG_WEIT := 14.0         ## Umkreis um den Spieler, in dem Zombies ohne Spur herumstreifen …
const WITTERUNG_ENG := 2.5           ## … und wie eng er nach WITTERUNG_DAUER Sekunden unentdeckt geworden ist
const WITTERUNG_DAUER := 150.0       ## wird erst gegen Ende spürbar enger (quadratisch)
const WITTERUNG_INNEN := 0.6         ## Ziele liegen nicht näher als dieser Anteil des Umkreises: vorbei, nicht hin

## Stufen für die Anzeige im HUD (nach Sichtbarkeit)
const STUFEN := ["Versteckt", "Im Schatten", "Sichtbar", "Gut sichtbar"]
const STUFEN_GRENZEN := [0.08, 0.2, 0.45]
## Was die Zombies gerade tun (Anzeige, geht der Stufe vor)
const ENTDECKT := "Entdeckt"         ## einer jagt den Spieler
const GEHOERT := "Gehört"            ## einer hat ein Geräusch gehört und kommt nachsehen
const GESUCHT := "Gesucht"           ## einer hat die Spur verloren und sucht, wo er ihn zuletzt gesehen hat

var uhr := 0.0                       ## Spielzeit in Sekunden (der Spieler stellt sie weiter; steht in der Pause)
var licht := 0.0                     ## gemessene Helligkeit am Spieler
var sichtbarkeit := 1.0              ## 0 = unsichtbar, 1 = hell beleuchtet und in Bewegung
var duckt := false
var _gejagt_bis := -1.0
var _gehoert_bis := -1.0
var _gesucht_bis := -1.0
var _unentdeckt_seit := -1.0         ## ab dem ersten Suchen, der letzten Jagd oder dem Beginn der Welle
var _beachtet := 0.0
var _beachtet_bis := -1.0


## Licht am Platz als Anteil 0..1, nie unter GRUND.
static func licht_anteil(l: float) -> float:
	return maxf(l / (maxf(l, 0.0) + KNIE), GRUND)


static func berechne(l: float, ist_geduckt: bool, tempo: float) -> float:
	var haltung := HALTUNG_DUCKEN if ist_geduckt else 1.0
	var bewegung := BEWEGUNG_STILL + (1.0 - BEWEGUNG_STILL) * clampf(tempo / TEMPO_BEZUG, 0.0, 1.6)
	return clampf(licht_anteil(l) * haltung * bewegung, 0.0, 1.0)


## Bis zu diesem Abstand kann ein Zombie den Spieler bemerken (im Blickfeld und mit freier Sicht).
static func erkennungsweite(s: float) -> float:
	return NAHSINN + SICHT_WEITE * clampf(s, 0.0, 1.0)


## Bis zu diesem Abstand behält ein jagender Zombie den Spieler im Auge (freie Sicht vorausgesetzt).
static func halteweite(s: float) -> float:
	return erkennungsweite(s) * HALTEN + 1.0


## Zuwachs der Aufmerksamkeit pro Sekunde: am Rand der Erkennungsweite langsam, nah sehr schnell, im Nahsinn sofort.
static func zunahme(abstand: float, weite: float) -> float:
	if abstand < NAHSINN:
		return 20.0
	if abstand >= weite:
		return 0.0
	var naehe := 1.0 - abstand / weite
	return 0.6 + 5.4 * naehe * naehe


static func witterung_radius(unentdeckt: float) -> float:
	var t := clampf(unentdeckt / WITTERUNG_DAUER, 0.0, 1.0)
	return lerpf(WITTERUNG_WEIT, WITTERUNG_ENG, t * t)


static func stufe_von(s: float) -> int:
	for i in STUFEN_GRENZEN.size():
		if s < STUFEN_GRENZEN[i]:
			return i
	return STUFEN_GRENZEN.size()


## Lärm am Ort: jeder Zombie in Hörweite horcht auf; wer sehr nah ist, weiß genau Bescheid.
static func laerm(baum: SceneTree, ort: Vector3, weite: float) -> void:
	if baum == null:
		return
	for z in baum.get_nodes_in_group(GRUPPE_HOERER):
		var d: float = (z as Node3D).global_position.distance_to(ort)
		var w := weite * ((z as Zombie).hoer_faktor if z is Zombie else 1.0)   # Horcher hören weiter
		if d < w:
			z.hoeren(ort, d < w * GENAU_ANTEIL)


func aktualisieren(l: float, ist_geduckt: bool, tempo: float) -> void:
	licht = l
	duckt = ist_geduckt
	sichtbarkeit = berechne(l, ist_geduckt, tempo)


func stufe() -> int:
	return stufe_von(sichtbarkeit)


## Zombies melden hier, wie aufmerksam sie gerade sind (0..1) und ob sie den Spieler jagen.
func melden(wert: float, jagt: bool, jetzt: float) -> void:
	if jagt:
		_gejagt_bis = jetzt + 0.6
		_unentdeckt_seit = jetzt
	if wert >= _beachtet or jetzt > _beachtet_bis:
		_beachtet = wert
		_beachtet_bis = jetzt + 0.4


## Ein Zombie folgt einer Spur: gehoert = einem Geräusch, sonst der Stelle, an der er den Spieler zuletzt sah.
func melden_spur(gehoert_: bool, jetzt: float) -> void:
	if gehoert_:
		_gehoert_bis = jetzt + 0.6
	else:
		_gesucht_bis = jetzt + 0.6


func gejagt(jetzt: float) -> bool:
	return jetzt <= _gejagt_bis


func gehoert(jetzt: float) -> bool:
	return jetzt <= _gehoert_bis


func gesucht(jetzt: float) -> bool:
	return jetzt <= _gesucht_bis


## Text für die Anzeige: was die Zombies tun (Entdeckt, Gehört, Gesucht), sonst die Stufe der Sichtbarkeit.
func anzeige(jetzt: float) -> String:
	if gejagt(jetzt):
		return ENTDECKT
	if gehoert(jetzt):
		return GEHOERT
	if gesucht(jetzt):
		return GESUCHT
	return STUFEN[stufe()]


## Größte Aufmerksamkeit eines Zombies, der den Spieler noch nicht jagt (für den Ring um das Auge im HUD).
func beachtet(jetzt: float) -> float:
	return _beachtet if jetzt <= _beachtet_bis else 0.0


func unentdeckt(jetzt: float) -> float:
	if _unentdeckt_seit < 0.0:
		_unentdeckt_seit = jetzt
	return maxf(jetzt - _unentdeckt_seit, 0.0)


## Neue Welle: die Witterung beginnt wieder weit.
func neu_wittern() -> void:
	_unentdeckt_seit = uhr


## Punkt, zu dem ein Zombie ohne Spur streift: auf einem Ring um den Spieler (vorbei, nicht direkt hin), mit der Zeit enger.
func witterung(ort: Vector3, jetzt: float, zufall: RandomNumberGenerator) -> Vector3:
	var r := witterung_radius(unentdeckt(jetzt))
	var winkel := zufall.randf() * TAU
	var weite := zufall.randf_range(r * WITTERUNG_INNEN, r)
	return ort + Vector3(cos(winkel), 0.0, sin(winkel)) * weite
