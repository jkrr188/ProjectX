class_name Waffe
extends Node3D
## Die Waffe in der Hand: Schießen (Hitscan, bei Schrotflinten mehrere Kugeln), Zielen, Nachladen (Magazin oder
## Patrone für Patrone), Durchladen, Ziehen, Rückstoß, Schwanken und Effekte. Hängt über das Arsenal an der Kamera.
## Hüft- und Visierhaltung, Mündung und Auswurf werden aus dem Modell vermessen, damit jede Waffe richtig sitzt.

signal munition_geaendert(inhalt: int, reserve: int)
signal getroffen(art: int)  ## 0 = Treffer, 1 = Kopfschuss, 2 = Kill
signal geschossen

const TREFFER := 0
const KOPF := 1
const KILL := 2

const MASKE_SCHUSS := 1 | 4      ## Welt (1) und Trefferzonen (4)
const POS_HUEFTE := Vector3(0.12, -0.112, -0.34)
const POS_VISIER := Vector3(0.0, -0.081, -0.24)
const POS_SPRINT := Vector3(0.12, -0.2, -0.3)
const ROT_SPRINT := Vector3(-0.35, 0.9, 0.25)
const FOV_HUEFTE := 62.0          ## vertikal, entspricht etwa 95° horizontal in 16:9
const FOV_VISIER := 46.0
const EBENE_WAFFE := 2           ## Render-Ebene der Waffe (für ihr eigenes Fülllicht)
const ZIEH_DAUER := 0.35         ## so lange dauert das Ziehen nach einem Wechsel
const MAX_EINSCHLAEGE := 4       ## Einschlagspuren pro Schrotschuss (spart Partikel)

var daten: WaffenDaten           ## die Waffe selbst (Kennung, Name, Modell)
var werte: WaffenDaten           ## Werte mit Aufsätzen (Kopie der Daten)
var aufsaetze: Array[String] = []   ## Aufsätze von der Werkbank, höchstens einer pro Platz
var resonanz := ""               ## Resonanz aus der Resonanzkammer (magie/resonanz.gd), "" = keine
var resonanz_stufe := 0
var in_kammer := false           ## liegt gerade in der Resonanzkammer: nicht in der Hand, schießt nicht
var magazin: Magazin
var rueckstoss := Rueckstoss.new()
var spieler: Spieler
var kamera: Camera3D

var zielen := 0.0                ## 0 = Hüfte, 1 = Visier
var laedt_nach := false
var _abklingen := 0.0
var _modell: Node3D
var _halter: Node3D              ## nimmt Rückstoß, Schwanken und Nachladebewegung auf
var _muendung: Node3D
var _auswurf: Node3D
var _blitz: OmniLight3D
var _blitz_netz: MeshInstance3D
var _blitz_zeit := 0.0
var _federweg := 0.0
var _tritt := 0.0                ## Geschwindigkeit der visuellen Rückstoßfeder
var _schwanken := Vector2.ZERO
var _maus := Vector2.ZERO
var _nachlade_dreh := 0.0
var _audio: AudioStreamPlayer          ## nur Schüsse: Stream bleibt gesetzt, damit sich Ausklänge überlagern
var _audio_klein: AudioStreamPlayer
var _lade_tween: Tween
var _zieh := 0.0                       ## 1 = gerade gezogen (unten), 0 = bereit
var _pump := 0.0                       ## Durchladebewegung (0..1)
var _pos_huefte := POS_HUEFTE
var _pos_visier := POS_VISIER
var _pos_sprint := POS_SPRINT
var _blitz_quad: QuadMesh
# Maße des Modells in der Hand (Meter, Griff am Ursprung, Lauf nach -Z) für die Aufsätze
var _oben := 0.08
var _unten := -0.08
var _vorn := 0.16
var _muendung_y := 0.06
var _visier_ohne := POS_VISIER
var _anbau: Node3D                     ## sichtbare Aufsätze
var _laserpunkt: MeshInstance3D
var _resonanzbahn: Node3D
var _optik: ResonanzOptik            ## Bauteil, Schussspur und Klang der Resonanz (magie/resonanzoptik.gd)
var _laser_takt := 0.0
var _laser_treffer: Dictionary = {}
static var _modellmasse: Dictionary = {}
static var _grundmaterialien: Dictionary = {}
var _laserstrahl: MeshInstance3D
var _laser_quelle := Vector3.ZERO       ## Austritt des Laserstrahls (im Halter)


func einrichten(waffen_daten: WaffenDaten, besitzer: Spieler, cam: Camera3D) -> void:
	daten = waffen_daten
	werte = Aufsaetze.werte(daten, aufsaetze)
	spieler = besitzer
	kamera = cam
	magazin = Magazin.new(werte)
	_halter = Node3D.new()
	add_child(_halter)
	_baue_modell()
	_audio = AudioStreamPlayer.new()
	_audio.max_polyphony = 6
	_audio.stream = Klang.schuss(daten.klang)
	_audio.volume_db = -3.0
	add_child(_audio)
	_audio_klein = AudioStreamPlayer.new()
	_audio_klein.max_polyphony = 4
	add_child(_audio_klein)
	position = POS_HUEFTE
	munition_geaendert.emit.call_deferred(magazin.inhalt, magazin.reserve)


func _baue_modell() -> void:
	_modell = modell_bauen(daten)
	var s := daten.skala
	_modell.scale = Vector3.ONE * s
	_modell.rotation_degrees = Vector3(0, 90, 0)   # Lauf zeigt nach -Z
	_halter.add_child(_modell)
	# Haltung aus dem Modell: Griff am Ursprung, Lauf entlang +X; Visier auf Höhe der Oberkante
	var kennung := Arsenal.kennung(daten)
	var mass: Dictionary = _modellmasse.get(kennung, {})
	if mass.is_empty():
		mass = vermessen(_modell)
		if kennung != "":
			_modellmasse[kennung] = mass
	var box: AABB = mass.box
	var oben := box.end.y if box.size != Vector3.ZERO else 0.72
	var vorn := box.end.x if box.size != Vector3.ZERO else 1.45
	_pos_huefte = POS_HUEFTE + daten.halten
	_pos_visier = Vector3(0.0, -oben * s - 0.003, -daten.visier_abstand)
	_pos_sprint = POS_SPRINT + daten.halten
	_visier_ohne = _pos_visier
	_oben = oben * s
	_vorn = vorn * s
	_unten = box.position.y * s if box.size != Vector3.ZERO else -0.08
	_muendung_y = float(mass.muendung_y) * s
	for netz in _modell.find_children("*", "MeshInstance3D", true, false):
		(netz as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		(netz as MeshInstance3D).layers = EBENE_WAFFE
	# Fülllicht nur für die Waffe (wirkt nicht auf die Welt), damit sie auch im Dunkeln gut lesbar ist
	var fuell := OmniLight3D.new()
	fuell.light_cull_mask = EBENE_WAFFE
	fuell.light_color = Color(0.85, 0.9, 1.0)
	fuell.light_energy = 1.4
	fuell.omni_range = 1.5
	fuell.position = Vector3(-0.25, 0.25, 0.1)
	fuell.shadow_enabled = false
	add_child(fuell)
	_muendung = Node3D.new()
	_muendung.position = Vector3(0, float(mass.muendung_y) * s, -(vorn + 0.08) * s)
	_halter.add_child(_muendung)
	_auswurf = Node3D.new()
	_auswurf.position = Vector3(0.01, oben * 0.85 * s, -vorn * 0.35 * s)
	_halter.add_child(_auswurf)
	_blitz = OmniLight3D.new()
	_blitz.light_color = Color(1.0, 0.72, 0.4)
	_blitz.omni_range = 7.0
	_blitz.light_energy = 0.0
	_blitz.shadow_enabled = false
	_muendung.add_child(_blitz)
	_blitz_netz = MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.13, 0.13) * (1.6 if daten.ist_schrot() else 1.0)
	_blitz_quad = quad
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.albedo_texture = _blitz_textur()
	mat.albedo_color = Color(1.0, 0.8, 0.5)
	quad.material = mat
	_blitz_netz.mesh = quad
	_blitz_netz.visible = false
	_muendung.add_child(_blitz_netz)
	_anbau = Node3D.new()
	_halter.add_child(_anbau)


static func modell_bauen(d: WaffenDaten) -> Node3D:
	var id := Arsenal.kennung(d)
	if id in Arsenal.SONDER:
		return Sondermodell.bauen(id)
	if d.modell != "" and ResourceLoader.exists(d.modell):
		var modell := (load(d.modell) as PackedScene).instantiate() as Node3D
		materialien(modell)
		return modell
	return Node3D.new()


## Ersetzt die flachen Farben des Modells durch Metall, Holz und Kunststoff mit Glanz (auch für die Waffenwand).
static func oberflaeche(stoff: StandardMaterial3D, art: String) -> void:
	var textur: Texture2D
	match art:
		"holz": textur = preload("res://waffen/oberflaechen/holz.png")
		"griff": textur = preload("res://waffen/oberflaechen/griff.png")
		_: textur = preload("res://waffen/oberflaechen/stahl.png")
	stoff.albedo_texture = textur
	stoff.roughness_texture = textur
	stoff.uv1_triplanar = true
	stoff.uv1_scale = Vector3.ONE * 1.8
	stoff.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC


static func materialien(wurzel: Node) -> void:
	for netz in wurzel.find_children("*", "MeshInstance3D", true, false):
		var m := netz as MeshInstance3D
		for i in m.mesh.get_surface_count():
			var alt := m.mesh.surface_get_material(i)
			var name := alt.resource_name if alt else ""
			if _grundmaterialien.has(name):
				m.set_surface_override_material(i, _grundmaterialien[name])
				continue
			var neu := StandardMaterial3D.new()
			match name:
				"Metal":
					neu.albedo_color = Color(0.19, 0.215, 0.24)
					neu.metallic = 0.85
					neu.roughness = 0.38
					neu.anisotropy_enabled = true
					neu.anisotropy = 0.15
				"LightMetal":
					neu.albedo_color = Color(0.55, 0.56, 0.58)
					neu.metallic = 1.0
					neu.roughness = 0.22
				"DarkMetal":
					neu.albedo_color = Color(0.15, 0.155, 0.16)
					neu.metallic = 0.8
					neu.roughness = 0.4
				"Grey":
					neu.albedo_color = Color(0.3, 0.31, 0.32)
					neu.metallic = 0.4
					neu.roughness = 0.5
				"Wood":
					neu.albedo_color = Color(0.26, 0.13, 0.058)
					neu.roughness = 0.6
				"DarkWood":
					neu.albedo_color = Color(0.11, 0.06, 0.03)
					neu.roughness = 0.65
				_:
					neu.albedo_color = Color(0.09, 0.09, 0.095)
					neu.metallic = 0.0
					neu.roughness = 0.62
			var art := "stahl"
			if name in ["Wood", "DarkWood"]:
				art = "holz"
			elif neu.metallic == 0.0:
				art = "griff"
			oberflaeche(neu, art)
			neu.rim_enabled = true
			neu.rim = 0.15
			_grundmaterialien[name] = neu
			m.set_surface_override_material(i, neu)


## Umriss des Modells (eigene Einheiten, ohne Skalierung der Wurzel) und die Höhe der Laufmitte vorn an der Mündung.
static func vermessen(m: Node3D) -> Dictionary:
	var box := Bau.umriss(m)
	var vorn := box.end.x - box.size.x * 0.04
	var unten := INF
	var oben := -INF
	for netz in m.find_children("*", "MeshInstance3D", true, false):
		var mi := netz as MeshInstance3D
		var t := Transform3D.IDENTITY
		var k: Node = mi
		while k != m and k is Node3D:
			t = (k as Node3D).transform * t
			k = k.get_parent()
		for i in mi.mesh.get_surface_count():
			var punkte: PackedVector3Array = mi.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			for p in punkte:
				var q := t * p
				if q.x >= vorn:
					unten = minf(unten, q.y)
					oben = maxf(oben, q.y)
	var mitte := (unten + oben) / 2.0 if oben > unten else box.end.y * 0.7
	return {"box": box, "muendung_y": mitte}


func _process(delta: float) -> void:
	if daten == null:
		return
	_abklingen = maxf(_abklingen - delta, 0.0)
	_zieh = move_toward(_zieh, 0.0, delta / ZIEH_DAUER)
	_pump = move_toward(_pump, 0.0, delta * 3.2)
	var will_zielen := Input.is_action_pressed("zielen") and not spieler.sprintet() and Steuerung.ist_gefangen()
	zielen = move_toward(zielen, 1.0 if will_zielen and not laedt_nach and _zieh < 0.5 else 0.0, delta * 6.5)
	if Steuerung.darf_schiessen() and not spieler.tot:
		# Patrone für Patrone: Schießen bricht das Nachladen ab, sobald etwas im Magazin ist
		if laedt_nach and werte.einzeln_laden and magazin.inhalt > 0 and Input.is_action_just_pressed("schiessen"):
			nachladen_abbrechen()
		var drueckt := Input.is_action_just_pressed("schiessen") if werte.halbautomatisch else Input.is_action_pressed("schiessen")
		if drueckt:
			schiessen()
		if Input.is_action_just_pressed("nachladen"):
			nachladen()
	_bewegung(delta)
	_blitz_zeit -= delta
	_blitz.light_energy = (1.2 if gedaempft() else 6.0) if _blitz_zeit > 0.0 else 0.0
	_blitz_netz.visible = _blitz_zeit > 0.0
	_halter.visible = not durchs_zielfernrohr() and not in_kammer
	_laser_aktualisieren(delta)
	var ziel_fov := lerpf(FOV_HUEFTE, werte.fov_visier, ease(zielen, -2.0))
	kamera.fov = lerpf(kamera.fov, ziel_fov, 1.0 - exp(-delta * 18.0))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Steuerung.ist_gefangen():
		_maus += event.relative


func kann_schiessen() -> bool:
	return not spieler.tot and not in_kammer and not laedt_nach and _abklingen <= 0.0 and not spieler.sprintet() and _zieh <= 0.0


## Nach einem Wechsel: Waffe kommt von unten ins Bild und schießt erst, wenn sie oben ist.
func ziehen() -> void:
	_zieh = 1.0
	zielen = 0.0
	_bewegung(0.0)
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


func ist_bereit() -> bool:
	return _zieh <= 0.0


func schiessen() -> bool:
	if not kann_schiessen():
		return false
	if not magazin.schiessen():
		_spiele_klein(Klang.klick(), 0.0)
		_abklingen = 0.25
		if magazin.kann_nachladen():
			nachladen()
		return false
	_abklingen = 1.0 / werte.feuerrate
	_audio.pitch_scale = randf_range(0.95, 1.05)
	_audio.play()
	_blitz_zeit = 0.045
	_blitz_netz.rotation.z = randf() * TAU
	_tritt = 65.0
	spieler.rueckstoss_geben(rueckstoss.schuss(werte) * lerpf(1.0, 0.55, zielen))
	_schuss_strahlen()
	if werte.repetieren:
		# Pumpgun: kurz nach dem Knall durchladen, dabei fliegt die Hülse
		get_tree().create_timer(0.24, false).timeout.connect(_durchladen)
	elif not werte.ist_schrot() and daten.art != "sonder":
		Effekte.huelse(get_tree().current_scene, _auswurf.global_transform, kamera.global_basis.x)
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)
	geschossen.emit()
	Tarnung.laerm(get_tree(), spieler.global_position, Aufsaetze.hoerweite(aufsaetze))
	return true


func _durchladen() -> void:
	if not is_inside_tree() or not visible:
		return
	_pump = 1.0
	_spiele_klein(Klang.pumpe(), randf_range(0.96, 1.04))
	Effekte.huelse(get_tree().current_scene, _auswurf.global_transform, kamera.global_basis.x)


func streuung_grad() -> float:
	var basis := lerpf(werte.streuung_huefte, werte.streuung_visier, zielen)
	var bewegung := clampf(spieler.horizontal_tempo() / 7.0, 0.0, 1.0) * lerpf(2.0, 0.6, zielen)
	var luft := 0.0 if spieler.is_on_floor() else 2.5
	return basis + bewegung + luft


## Wie weit das Fadenkreuz aufgeht: Streuung plus der Kegel der Schrotkugeln.
func kreuz_grad() -> float:
	return streuung_grad() + werte.schrot_streuung


## Zufällige Richtung in einem Kegel um achse (Öffnungswinkel in Grad), gleichmäßig über die Fläche verteilt.
static func streuen(achse: Vector3, grad: float, quer: Vector3, hoch: Vector3) -> Vector3:
	var winkel := randf() * TAU
	var radius := sqrt(randf()) * tan(deg_to_rad(grad))
	return (achse + quer * cos(winkel) * radius + hoch * sin(winkel) * radius).normalized()


## Ein Schuss: eine Kugel oder eine Ladung Schrot. Treffer derselben Ladung auf denselben Gegner werden
## zusammengezählt, damit er einen Treffer mit dem ganzen Schaden bekommt (eine Zahl, ein Blutspritzer, Punkte einmal).
func _schuss_strahlen() -> void:
	var raum := get_world_3d().direct_space_state
	var start := kamera.global_position
	var b := kamera.global_basis
	var mitte := streuen(-b.z, streuung_grad(), b.x, b.y)
	var welt := get_tree().current_scene
	var sonder := Arsenal.kennung(daten) if daten.art == "sonder" else ""
	if sonder == "bohrkopf":
		var bohrer := Bohrgeschoss.new()
		welt.add_child(bohrer)
		bohrer.starten(self, start, mitte)
		return
	var getroffene := {}   ## Kennung des Gegners → {gegner, menge, zone, punkt, richtung}
	var einschlaege := 0
	var spur_ende := start + mitte * 60.0   ## Resonanz: Ende der Schussspur (Treffpunkt der Mitte)
	for i in maxi(werte.schrot, 1):
		var richtung := mitte if werte.schrot <= 1 else streuen(mitte, werte.schrot_streuung, b.x, b.y)
		var abfrage := PhysicsRayQueryParameters3D.create(start, start + richtung * 200.0, MASKE_SCHUSS, [spieler.get_rid()])
		abfrage.collide_with_areas = true
		var ergebnis := raum.intersect_ray(abfrage)
		if ergebnis.is_empty():
			continue
		if i == 0:
			spur_ende = ergebnis.position
		var ziel: Object = ergebnis.collider
		var punkt: Vector3 = ergebnis.position
		if ziel is Area3D and ziel.has_meta("zone"):
			var zone: StringName = ziel.get_meta("zone")
			var gegner = ziel.get_meta("besitzer")
			var kennung: int = gegner.get_instance_id()
			if not getroffene.has(kennung):
				getroffene[kennung] = {"gegner": gegner, "menge": 0.0, "zone": zone, "punkt": punkt, "richtung": richtung}
			var e: Dictionary = getroffene[kennung]
			var menge := Schaden.berechne(werte, zone, start.distance_to(punkt))
			if zone == &"kopf" and spieler:
				menge *= spieler.kopfschuss_faktor   # Skilltree: Ruhige Hand
			e.menge += menge
			if zone == &"kopf":
				e.zone = zone
				e.punkt = punkt
		elif einschlaege < MAX_EINSCHLAEGE:
			einschlaege += 1
			Effekte.einschlag(welt, punkt, ergebnis.normal)
	if is_instance_valid(_optik):
		_optik.schuss(spur_ende)
	var beste := -1
	for e: Dictionary in getroffene.values():
		var gegner = e.gegner
		if not is_instance_valid(gegner) or gegner.ist_tot():
			continue
		var kopf: bool = e.zone == &"kopf"
		var tot: bool = gegner.treffer(e.menge, e.zone, e.punkt, e.richtung)
		if resonanz != "":
			Wirkung.ausloesen(self, gegner, e.menge, e.zone, e.punkt, e.richtung, tot)
		if sonder == "zerleger" and tot:
			Wirkung.zerlegen(welt, gegner, e.punkt, e.menge)
		elif sonder == "nietkanone" and not tot and gegner is Zombie:
			var wand := PhysicsRayQueryParameters3D.create(e.punkt, e.punkt + e.richtung * 1.75, 1)
			var aufprall := raum.intersect_ray(wand)
			if not aufprall.is_empty():
				gegner.festnieten(1.8)
				Wirkung.niete(welt, e.punkt, aufprall.position)
		Effekte.blut(welt, e.punkt, e.richtung, kopf)
		Effekte.schadenszahl(welt, e.punkt, e.menge, kopf)
		beste = maxi(beste, KILL if tot else (KOPF if kopf else TREFFER))
	if beste < 0:
		return
	getroffen.emit(beste)
	match beste:
		KILL:
			_spiele_klein(Klang.kill(), 1.0)
		KOPF:
			_spiele_klein(Klang.kopfschuss(), randf_range(0.97, 1.05))
		_:
			_spiele_klein(Klang.treffer(), randf_range(0.95, 1.1))


func nachladen() -> void:
	if laedt_nach or not magazin.kann_nachladen() or _zieh > 0.0:
		return
	laedt_nach = true
	if werte.einzeln_laden:
		_einzeln_laden()
		return
	_spiele_klein(Klang.magazin_raus(), 1.0)
	var t := create_tween()
	t.set_speed_scale(1.0 / spieler.nachlade_faktor if spieler else 1.0)
	_lade_tween = t
	t.tween_property(self, "_nachlade_dreh", 1.0, 0.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_interval(werte.nachladezeit * 0.35)
	t.tween_callback(func(): _spiele_klein(Klang.magazin_rein(), 1.0))
	t.tween_interval(werte.nachladezeit * 0.25)
	t.tween_callback(func(): _spiele_klein(Klang.schlitten(), 1.0))
	t.tween_property(self, "_nachlade_dreh", 0.0, maxf(0.04, werte.nachladezeit * 0.4 - 0.25)).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_callback(_nachladen_fertig)


## Patrone für Patrone: anheben, je Patrone einen Takt, am Ende durchladen.
func _einzeln_laden() -> void:
	var noetig := mini(magazin.groesse - magazin.inhalt, magazin.reserve)
	var t := create_tween()
	t.set_speed_scale(1.0 / spieler.nachlade_faktor if spieler else 1.0)
	_lade_tween = t
	t.tween_property(self, "_nachlade_dreh", 0.55, 0.22).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	for i in noetig:
		t.tween_interval(werte.nachladezeit)
		t.tween_callback(_patrone_rein)
	t.tween_callback(_durchladen)
	t.tween_property(self, "_nachlade_dreh", 0.0, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_callback(_nachladen_fertig)


func _patrone_rein() -> void:
	if magazin.nachladen_eine():
		_spiele_klein(Klang.patrone(), randf_range(0.95, 1.08))
		_tritt = 16.0
		munition_geaendert.emit(magazin.inhalt, magazin.reserve)


## Bricht das Nachladen ab (Schießen mit der Pumpgun, Waffenwechsel). Schon geladene Patronen bleiben drin.
func nachladen_abbrechen() -> void:
	if _lade_tween:
		_lade_tween.kill()
		_lade_tween = null
	if not laedt_nach:
		return
	laedt_nach = false
	if is_inside_tree():
		_lade_tween = create_tween()
		_lade_tween.tween_property(self, "_nachlade_dreh", 0.0, 0.12)
	else:
		_nachlade_dreh = 0.0
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


## Reserve und Magazin sind voll (Munitionsschrank bietet dann nichts an).
func munition_voll() -> bool:
	return magazin.inhalt + magazin.reserve >= werte.magazin + werte.reserve


## Füllt auf den Startbestand auf (volles Magazin plus volle Reserve); die Lücke im Magazin wandert in die Reserve.
func munition_auffuellen() -> void:
	magazin.reserve = werte.reserve + (magazin.groesse - magazin.inhalt)
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


func _nachladen_fertig() -> void:
	if not werte.einzeln_laden:
		magazin.nachladen()
	laedt_nach = false
	_lade_tween = null
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


# --- Aufsätze (Werkbank) -------------------------------------------------------------------------

func hat_aufsatz(id: String) -> bool:
	return aufsaetze.has(id)


func gedaempft() -> bool:
	return aufsaetze.has("schalldaempfer")


## Beim Zielen mit Zielfernrohr sieht man durch das Glas: Die Waffe verschwindet, das HUD zeigt das Fadenkreuz.
func durchs_zielfernrohr() -> bool:
	return aufsaetze.has("zielfernrohr") and zielen > 0.85


## Baut einen Aufsatz an (ersetzt den im selben Platz). Werte, Magazin, Klang und Aussehen passen sich an.
func aufsatz_anbringen(id: String) -> void:
	aufsaetze = Aufsaetze.einsetzen(aufsaetze, id)
	_werte_neu()


## Alle Aufsätze auf einmal setzen (Waffeneditor im Hauptmenü, Spawn im freien Modus).
func aufsaetze_setzen(liste: Array) -> void:
	var neu: Array[String] = []
	for id: String in liste:
		if Aufsaetze.passt(id, daten) == "":
			neu = Aufsaetze.einsetzen(neu, id)
	if aufsaetze == neu:
		return
	aufsaetze = neu
	_werte_neu()


## Name mit Resonanz, z. B. „Sturmgewehr · Singularität II“ (HUD).
func anzeige_name() -> String:
	return Resonanz.waffen_name(daten.name, resonanz, resonanz_stufe)


## Lädt die Waffe mit einer Resonanz auf (Kammer oder Waffeneditor). Füllt dabei die Munition auf.
func resonanz_setzen(art: String, stufe: int) -> void:
	nachladen_abbrechen()
	if has_meta(Wirkung.PAUSE_META):
		remove_meta(Wirkung.PAUSE_META)
	resonanz = art if Resonanz.ARTEN.has(art) and stufe > 0 else ""
	resonanz_stufe = clampi(stufe, 0, Resonanz.STUFEN) if resonanz != "" else 0
	_werte_neu()
	magazin.inhalt = magazin.groesse
	munition_auffuellen()
	_resonanz_zeigen()
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


## Werte aus Daten, Aufsätzen und Resonanz neu rechnen; Magazin, Klang und Aussehen passen sich an.
func _werte_neu() -> void:
	werte = Aufsaetze.werte(daten, aufsaetze)
	Resonanz.verstaerken(werte, resonanz, resonanz_stufe)
	var alt := magazin.groesse
	magazin.groesse = werte.magazin
	if magazin.inhalt > magazin.groesse:
		magazin.reserve += magazin.inhalt - magazin.groesse
		magazin.inhalt = magazin.groesse
	elif magazin.groesse > alt:
		magazin.reserve = maxi(magazin.reserve, werte.reserve - (magazin.groesse - magazin.inhalt))   # die Reserve wächst mit
	_audio.stream = Klang.schuss(werte.klang)
	_audio.volume_db = -9.0 if gedaempft() else -3.0
	_anbau_zeigen()
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


## Schmale Leiterbahnen auf beiden Seiten lassen Metall, Holz und Aufsätze sichtbar.
func _resonanz_zeigen() -> void:
	if _resonanzbahn:
		_halter.remove_child(_resonanzbahn)
		_resonanzbahn.queue_free()
		_resonanzbahn = null
	var farbe := Resonanz.farbe_von(resonanz)
	var blitz_stoff := _blitz_quad.material as StandardMaterial3D
	blitz_stoff.albedo_color = Color(1.0, 0.8, 0.5) if resonanz == "" else farbe.lightened(0.27)
	_blitz.light_color = Color(1.0, 0.72, 0.4) if resonanz == "" else farbe.lerp(Color.WHITE, 0.2)
	_optik = null
	if resonanz == "":
		return
	var stoff := ShaderMaterial.new()
	stoff.shader = preload("res://magie/resonanzbahn.gdshader")
	stoff.set_shader_parameter("farbe", farbe)
	stoff.set_shader_parameter("stufe", float(resonanz_stufe))
	_resonanzbahn = Node3D.new()
	_halter.add_child(_resonanzbahn)
	var metallbox := Bau.umriss(_modell)
	var quer := maxf(absf(metallbox.position.z), absf(metallbox.end.z)) * daten.skala
	var streifen := BoxMesh.new()
	streifen.size = Vector3(0.005, 0.009, clampf(_vorn * 0.48, 0.04, 0.17))
	streifen.material = stoff
	for seite in [-1, 1]:
		var netz := MeshInstance3D.new()
		netz.mesh = streifen
		netz.layers = EBENE_WAFFE
		netz.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		netz.position = Vector3(seite * (quer + 0.001), _oben - 0.018, -_vorn * 0.46)
		_resonanzbahn.add_child(netz)
	_optik = ResonanzOptik.new()
	_optik.einrichten(self, quer)
	_resonanzbahn.add_child(_optik)


## Setzt die Modelle der Aufsätze an die Waffe und verschiebt Mündung und Visierlinie.
func _anbau_zeigen() -> void:
	for k in _anbau.get_children():
		_anbau.remove_child(k)
		k.queue_free()
	var muendung_z := -_vorn
	_pos_visier = _visier_ohne
	var pistole := daten.art == "pistole"
	for id in aufsaetze:
		var m := Aufsaetze.modell(id, EBENE_WAFFE)
		for netz in m.find_children("*", "MeshInstance3D", true, false):
			(netz as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		match Aufsaetze.platz_von(id):
			"optik":
				var klein := 0.75 if pistole else 1.0   # Pistolen bekommen kleinere Visiere
				m.scale = Vector3.ONE * klein
				m.position = Vector3(0, _oben - 0.002, -_vorn * (0.3 if pistole else 0.42))
				var mitte: float = 0.03 if id == "zielfernrohr" else (0.024 if id == "holo" else 0.021)
				_pos_visier = _visier_ohne - Vector3(0, mitte * klein - 0.002, 0)
			"lauf":
				m.position = Vector3(0, _muendung_y, -_vorn + 0.004)
				muendung_z = -_vorn - float(Aufsaetze.LAUF_LAENGE.get(id, 0.0))
			"unterlauf":
				var unter := _muendung_y - (0.03 if pistole else 0.035)
				m.position = Vector3(0, unter, -_vorn * (0.8 if pistole else 0.68))
				if id == "laser":
					_laser_quelle = Vector3(0, unter - 0.01, m.position.z - 0.025)
			"magazin":
				m.position = Vector3(0, _unten + 0.03, -_vorn * (0.05 if pistole else 0.3))
			"schaft":
				m.position = Vector3(0, _oben * 0.35, 0.0)
			"abzug":
				m.position = Vector3(0, _unten * 0.35, -_vorn * 0.12)
		_anbau.add_child(m)
	_muendung.position.z = muendung_z - 0.08 * daten.skala
	_blitz_quad.size = Vector2(0.13, 0.13) * (1.6 if daten.ist_schrot() else 1.0) * (0.35 if gedaempft() else 1.0)
	if aufsaetze.has("laser") and _laserpunkt == null:
		_laserpunkt = MeshInstance3D.new()
		var kugel := SphereMesh.new()
		kugel.radius = 0.012
		kugel.height = 0.024
		var stoff := StandardMaterial3D.new()
		stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		stoff.albedo_color = Aufsaetze.ROT * 2.5
		kugel.material = stoff
		_laserpunkt.mesh = kugel
		_laserpunkt.top_level = true
		_laserpunkt.visible = false
		_laserpunkt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_laserpunkt)
		# Strahl: dünner, leicht leuchtender Faden von der Waffe zum Punkt
		_laserstrahl = MeshInstance3D.new()
		var faden := CylinderMesh.new()
		faden.top_radius = 0.0016
		faden.bottom_radius = 0.0016
		faden.height = 1.0
		faden.radial_segments = 4
		faden.rings = 1
		var glimm := StandardMaterial3D.new()
		glimm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		glimm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		glimm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		glimm.albedo_color = Color(1.0, 0.1, 0.06, 0.35)
		faden.material = glimm
		_laserstrahl.mesh = faden
		_laserstrahl.top_level = true
		_laserstrahl.visible = false
		_laserstrahl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_laserstrahl)
	elif not aufsaetze.has("laser") and _laserpunkt:
		_laserpunkt.queue_free()
		_laserpunkt = null
		_laserstrahl.queue_free()
		_laserstrahl = null


## Roter Punkt dort, wohin die Waffe aus der Hüfte zeigt (nur mit Laser, nicht beim Zielen).
func _laser_aktualisieren(delta: float) -> void:
	if _laserpunkt == null:
		return
	_laserpunkt.visible = false
	_laserstrahl.visible = false
	if not visible or in_kammer or zielen > 0.6 or _zieh > 0.3 or not is_inside_tree():
		_laser_takt = 0.0
		_laser_treffer.clear()
		return
	var start := kamera.global_position
	_laser_takt -= delta
	if _laser_takt <= 0.0:
		_laser_takt = 1.0 / 30.0
		var abfrage := PhysicsRayQueryParameters3D.create(start, start - kamera.global_basis.z * 60.0, MASKE_SCHUSS, [spieler.get_rid()])
		abfrage.collide_with_areas = true
		_laser_treffer = get_world_3d().direct_space_state.intersect_ray(abfrage)
	var treffer := _laser_treffer
	if treffer.is_empty():
		return
	var punkt: Vector3 = treffer.position
	_laserpunkt.global_position = punkt + (treffer.normal as Vector3) * 0.01
	# Punkt wächst mit dem Abstand, damit er auch weit weg ein paar Pixel groß bleibt
	_laserpunkt.scale = Vector3.ONE * clampf(start.distance_to(punkt) * 0.08, 0.6, 4.0)
	_laserpunkt.visible = true
	var quelle := _halter.global_transform * _laser_quelle
	var weg := punkt - quelle
	if weg.length() > 0.05:
		var y := weg.normalized()
		var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
		_laserstrahl.global_transform = Transform3D(Basis(x, y * weg.length(), y.cross(x)), quelle + weg / 2.0)
		_laserstrahl.visible = true


func position_visier() -> Vector3:
	return _pos_visier


## Position zwischen Hüfte, Visier und Sprint; Schwanken, Wippen, Rückstoß und Nachladekippen.
func _bewegung(delta: float) -> void:
	var sprint := 1.0 if spieler.sprintet() else 0.0
	var ziel_pos := _pos_huefte.lerp(_pos_visier, ease(zielen, -2.0)).lerp(_pos_sprint, sprint)
	var ziel_rot := Vector3(0, deg_to_rad(3.5) * (1.0 - zielen), 0).lerp(ROT_SPRINT, sprint)
	position = position.lerp(ziel_pos, 1.0 - exp(-delta * 14.0))
	rotation = rotation.lerp(ziel_rot, 1.0 - exp(-delta * 10.0))
	# Schwanken: Waffe hängt der Maus leicht hinterher
	var staerke := lerpf(1.0, 0.15, zielen)
	_schwanken = _schwanken.lerp(-_maus * 0.0009 * staerke, 1.0 - exp(-delta * 9.0))
	_schwanken = _schwanken.clamp(Vector2(-0.08, -0.08), Vector2(0.08, 0.08))
	_maus = Vector2.ZERO
	# Wippen beim Gehen
	var schritt := spieler.schritt_phase
	var tempo := clampf(spieler.horizontal_tempo() / 4.5, 0.0, 1.6) * lerpf(1.0, 0.12, zielen)
	var wipp := Vector3(sin(schritt) * 0.006, -absf(cos(schritt)) * 0.007, 0.0) * tempo
	# Rückstoß der Waffe: nach hinten und nach oben kippen, dann zurückfedern
	# Gedämpfte Feder analytisch fortschreiben, auch bei langen Frames stabil.
	var phase := 36.0 * delta
	var daempfung := exp(-18.0 * delta)
	var quer := (_tritt + 18.0 * _federweg) / 36.0
	var weg := daempfung * (_federweg * cos(phase) + quer * sin(phase))
	_tritt = daempfung * (_tritt * cos(phase) - (36.0 * _federweg + 18.0 * quer) * sin(phase))
	_federweg = weg
	var kick := _federweg
	var schwer := clampf(0.65 + 0.18 * werte.rueckstoss_hoch, 0.75, 1.65)
	var pump := sin(_pump * PI)
	var zieh := ease(_zieh, 1.8)
	_halter.position = wipp + Vector3(0, 0.004, 0.045 * schwer * lerpf(1.0, 0.6, zielen)) * kick
	_halter.rotation = Vector3(
		deg_to_rad(9.0 * schwer * lerpf(1.0, 0.45, zielen)) * kick + _schwanken.y - deg_to_rad(28.0) * _nachlade_dreh
			- deg_to_rad(45.0) * zieh + deg_to_rad(5.0) * pump,
		_schwanken.x,
		_schwanken.x * 0.6 + deg_to_rad(22.0) * _nachlade_dreh - deg_to_rad(10.0) * zieh)
	_halter.position.y -= 0.06 * _nachlade_dreh + 0.24 * zieh
	_halter.position.z += 0.035 * pump


func _spiele_klein(strom: AudioStream, tonhoehe: float) -> void:
	_audio_klein.stream = strom
	_audio_klein.pitch_scale = tonhoehe
	_audio_klein.volume_db = -6.0
	_audio_klein.play()


func _blitz_textur() -> Texture2D:
	var bild := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var v := Vector2(x - 31.5, y - 31.5) / 32.0
			var d := v.length()
			var stern := pow(maxf(absf(cos(atan2(v.y, v.x) * 2.5)), 0.0), 6.0)
			var a := clampf((1.0 - d) * (0.35 + stern * 0.9) + (1.0 - smoothstep(0.0, 0.3, d)), 0.0, 1.0)
			bild.set_pixel(x, y, Color(1, 1, 1, a))
	return ImageTexture.create_from_image(bild)
