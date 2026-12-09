class_name Probenschrank
extends Kaufpunkt
## Kühlschrank im Labor (Run-Modus, Abschnitt Labor): hinter der Glastür leuchtet eine Probe. E nimmt sie heraus, dann
## springt die Lampe auf Rot, der Schrank piept Alarm und lockt Zombies an (RunRegie zählt die Proben).
## Leere Schränke stehen nur als Kulisse da.

signal geborgen(schrank: Probenschrank)

const BREITE := 0.8
const HOEHE := 1.9
const TIEFE := 0.65
const PROBE := Color(0.35, 1.0, 0.55)
const LEER := Color(1.0, 0.15, 0.08)

var voll := false

var _probe: MeshInstance3D
var _lampe: StandardMaterial3D
var _licht: OmniLight3D


func _ready() -> void:
	super._ready()
	benutzt.connect(func(_sp): bergen())


## Stellt den Schrank mit dem Rücken an die Wand. wand: Punkt auf der Wand (Boden), blick: in den Raum.
## mit_probe: leuchtet und lässt sich benutzen.
func aufstellen(bau: Bau, wand: Vector3, blick: Vector3, mit_probe: bool) -> void:
	einrichten("Probe bergen", 0, null, 2.2)
	voll = mit_probe
	aktiv = mit_probe
	var drehung := rad_to_deg(atan2(blick.x, blick.z))
	var b := Basis(Vector3.UP, deg_to_rad(drehung))
	var mitte := wand + blick * (TIEFE / 2.0 + 0.03)
	var weiss := Stoffe.metall(Color(0.78, 0.8, 0.8), 0.35, 0.5)
	var dunkel := Stoffe.metall(Color(0.12, 0.13, 0.14), 0.5, 0.8)
	# Gehäuse (fest), Sockel, Glastür mit Rahmen und Griff, Regalböden innen
	bau.block(mitte + Vector3(0, HOEHE / 2.0, 0), Vector3(BREITE, HOEHE, TIEFE), weiss, true, drehung)
	bau.block(mitte + Vector3(0, 0.06, 0) + b * Vector3(0, 0, 0.02), Vector3(BREITE + 0.02, 0.12, TIEFE), dunkel, false, drehung)
	var vorne := b * Vector3(0, 0, TIEFE / 2.0 + 0.01)
	bau.block(mitte + vorne + Vector3(0, 1.08, 0), Vector3(BREITE - 0.12, 1.45, 0.02), Stoffe.dunkel(), false, drehung, false)
	bau.block(mitte + vorne + b * Vector3(0, 0, 0.012) + Vector3(0, 1.08, 0), Vector3(BREITE - 0.14, 1.42, 0.01),
		Stoffe.glas(Color(0.7, 0.9, 0.85, 0.22)), false, drehung, false)
	bau.block(mitte + vorne + b * Vector3(BREITE / 2.0 - 0.1, 0, 0.03) + Vector3(0, 1.1, 0), Vector3(0.03, 0.5, 0.04), dunkel, false, drehung)
	for y in [0.62, 1.12, 1.55]:
		bau.block(mitte + vorne - b * Vector3(0, 0, 0.12) + Vector3(0, y, 0), Vector3(BREITE - 0.16, 0.02, 0.2),
			Stoffe.metall(Color(0.6, 0.62, 0.62), 0.3, 0.7), false, drehung, false)
	# die Probe: ein leuchtendes Röhrchen im Ständer auf dem mittleren Boden
	_probe = bau.zylinder(mitte + vorne - b * Vector3(0, 0, 0.12) + Vector3(0, 1.25, 0), 0.045, 0.24, Stoffe.leucht(PROBE, 4.0))
	_probe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_probe.visible = mit_probe
	# Statuslampe oben auf dem Schrank: grün mit Probe, rot leer
	_lampe = Stoffe.leucht(PROBE if mit_probe else LEER, 3.0)
	bau.block(mitte + vorne + Vector3(0, HOEHE - 0.1, 0), Vector3(0.18, 0.06, 0.03), _lampe, false, drehung, false)
	_licht = OmniLight3D.new()
	_licht.position = mitte + vorne + b * Vector3(0, 0, 0.25) + Vector3(0, 1.2, 0)
	_licht.light_color = PROBE if mit_probe else LEER
	_licht.light_energy = 1.1 if mit_probe else 0.25
	_licht.omni_range = 3.2
	_licht.light_volumetric_fog_energy = 1.4
	_licht.light_cull_mask = bau.ebene | Beleuchtung.ALLGEMEIN
	Bau.ausblenden(_licht)
	bau.wurzel.add_child(_licht)
	position = mitte + vorne + b * Vector3(0, 0, 0.35) + Vector3(0, 1.15, 0)


## Probe herausnehmen: Röhrchen weg, Lampe rot, dreimal Alarm.
func bergen() -> void:
	if not voll:
		return
	voll = false
	aktiv = false
	_probe.visible = false
	_lampe.albedo_color = LEER
	_lampe.emission = LEER
	_licht.light_color = LEER
	_licht.light_energy = 0.6
	var welt := get_parent()
	Effekte.klang_bei(welt, Klang.kaufen(), global_position, -2.0, 1.2)
	var t := create_tween()
	for i in 3:
		t.tween_interval(0.35)
		t.tween_callback(func(): Effekte.klang_bei(welt, Klang.absage(), global_position + Vector3(0, 0.7, 0), 2.0, 1.7))
	geborgen.emit(self)
