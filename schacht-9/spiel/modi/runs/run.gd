class_name Run
extends RefCounted
## Zahlen und Texte des Run-Modus: Ein Run führt auf einer festen Strecke durch drei Abschnitte des Bunkers, jeder mit
## eigenem Ziel. Ist es erfüllt, zieht der Run drei Karten (Runkarten), eine nimmt man, und das Schott zum nächsten
## Abschnitt fährt hoch. Im Reaktor wartet das Reaktorwesen (gegner/boss/). Der Ablauf in der Szene steht in RunRegie.
## Reine Rechenlogik ohne Szene, headless getestet.

enum Ziel { HALTEN, BERGEN, BOSS }

## bereich: wo der Abschnitt spielt · von: Bereich davor (das Schott dazwischen öffnet der Run, kaufen geht nicht)
## ziel und menge: Wellen halten bzw. Proben bergen · auftrag: Ansage zu Beginn
const ABSCHNITTE := [
	{"name": "Lager", "bereich": BunkerPlan.LAGER, "von": BunkerPlan.EINGANG, "ziel": Ziel.HALTEN, "menge": 4,
		"auftrag": "Halte das Lager"},
	{"name": "Labor", "bereich": BunkerPlan.LABOR, "von": BunkerPlan.LAGER, "ziel": Ziel.BERGEN, "menge": 5,
		"auftrag": "Birg die Proben aus den Kühlschränken"},
	{"name": "Reaktorhalle", "bereich": BunkerPlan.REAKTOR, "von": BunkerPlan.LABOR, "ziel": Ziel.BOSS, "menge": 1,
		"auftrag": "Besiege das Reaktorwesen"},
]
## Schotte, die im ganzen Run zu bleiben (der Reaktor ist nur über das Labor zu erreichen). Kantine, Werkstatt und
## Generatorraum bleiben Nebenräume, die man wie im Wellen-Modus mit Punkten öffnet.
const ZU := [[BunkerPlan.GENERATOR, BunkerPlan.REAKTOR]]

const START_PAUSE := 3.0          ## Sekunden bis zum ersten Schott
const LABOR_WELLE := 5            ## Zombies im Labor sind so zäh wie in Welle 5, mit jeder Probe eine Welle mehr
const LABOR_RUHE := 25.0          ## so lange bleibt es ruhig, wenn man nicht ins Labor geht
const LABOR_ABSTAND := 1.6        ## Nachschub im Labor: Abstand wie in der Welle mal diesem Faktor
const PROBE_ALARM := 3            ## so viele Zombies lockt der Alarm beim Öffnen eines Kühlschranks zusätzlich an
const PROBE_LAERM := 28.0         ## so weit hört man den Alarm
const BOSS_WELLE := 9             ## Begleiter des Reaktorwesens
const BOSS_BEGLEITER := 4         ## so viele laufen neben ihm höchstens herum (ohne die Helfer, die er ruft)
const BOSS_ABSTAND := 5.0
const KARTEN := 3

const SPLITTER_ABSCHNITT := 10    ## Kernsplitter je geschafftem Abschnitt …
const SPLITTER_GESCHAFFT := 25    ## … und für den ganzen Run noch einmal so viele, dazu einer je acht Kills


static func anzahl() -> int:
	return ABSCHNITTE.size()


static func abschnitt(i: int) -> Dictionary:
	return ABSCHNITTE[clampi(i, 0, ABSCHNITTE.size() - 1)]


## Stärke der Zombies im Labor (wie in dieser Welle), je nach geborgenen Proben.
static func labor_welle(proben: int) -> int:
	return LABOR_WELLE + maxi(proben, 0)


## So viele Zombies laufen im Labor höchstens gleichzeitig herum.
static func labor_max(stufe: int) -> int:
	return Wellen.max_gleichzeitig(stufe) / 2


## Kernsplitter für einen Run, vor dem Bonus aus dem Skilltree (Skilltree.run_abrechnen).
static func splitter_roh(abschnitte: int, geschafft: bool, kills: int) -> int:
	var menge := clampi(abschnitte, 0, ABSCHNITTE.size()) * SPLITTER_ABSCHNITT + maxi(kills, 0) / 8
	return menge + (SPLITTER_GESCHAFFT if geschafft else 0)


## Was gerade zu tun ist (HUD). stand: geschaffte Wellen bzw. geborgene Proben.
static func ziel_text(i: int, stand: int) -> String:
	var a := abschnitt(i)
	var menge: int = a.menge
	match int(a.ziel):
		Ziel.HALTEN:
			return "%s · Welle %d von %d" % [a.auftrag, mini(stand + 1, menge), menge]
		Ziel.BERGEN:
			if stand >= menge:
				return "Proben geborgen · erledige die letzten Zombies"
			return "Birg die Proben · %d von %d" % [stand, menge]
	return a.auftrag


## Erste Zeile des Endbilds: wie weit der Run kam.
static func ende_zeile(statistik: Dictionary) -> String:
	var zeit := int(statistik.get("zeit", 0.0))
	if statistik.get("geschafft", false):
		return "Run geschafft in %d:%02d min" % [zeit / 60, zeit % 60]
	var i: int = statistik.get("abschnitt", 0)
	var a := abschnitt(i)
	var zeile := "Gefallen in Abschnitt %d von %d: %s" % [i + 1, anzahl(), a.name]
	if int(a.ziel) == Ziel.BERGEN:
		zeile += " (%d von %d Proben)" % [int(statistik.get("proben", 0)), int(a.menge)]
	return zeile
