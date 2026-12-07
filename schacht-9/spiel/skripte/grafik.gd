class_name Grafik
extends RefCounted
## Grafikstufen. Umschalten im Spiel mit F2. Ziel: mindestens 100 fps in 2560 × 1440 auf einer RTX 4060.

enum { ULTRA, HOCH, MITTEL, LEISTUNG }
const NAMEN := ["Ultra", "Hoch", "Mittel", "Leistung"]
const GRUPPE_UMGEBUNG := &"umgebung"
const GRUPPE_SCHATTEN := &"schattenlicht"


static func anwenden(baum: SceneTree, stufe: int) -> void:
	var welt := baum.get_first_node_in_group(GRUPPE_UMGEBUNG) as WorldEnvironment
	if welt and welt.environment:
		var u := welt.environment
		u.sdfgi_enabled = stufe <= HOCH
		u.ssil_enabled = stufe == ULTRA
		u.ssr_enabled = stufe <= MITTEL
		u.ssr_max_steps = [96, 56, 32, 32][stufe]
		u.ssao_enabled = stufe <= MITTEL
		u.volumetric_fog_enabled = true
		# ohne globale Beleuchtung etwas mehr Grundlicht, damit es nicht absäuft
		u.ambient_light_energy = 0.25 if stufe <= HOCH else 0.45
	# Ab „Hoch“ rechnet die globale Beleuchtung in halber Auflösung: kaum sichtbar, spart in QHD deutlich Zeit.
	RenderingServer.gi_set_use_half_resolution(stufe >= HOCH)
	for licht in baum.get_nodes_in_group(GRUPPE_SCHATTEN):
		(licht as Light3D).shadow_enabled = stufe <= MITTEL
	var ansicht := baum.root
	if stufe == LEISTUNG:
		ansicht.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
		ansicht.scaling_3d_scale = 0.77
	else:
		ansicht.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
		ansicht.scaling_3d_scale = 1.0
