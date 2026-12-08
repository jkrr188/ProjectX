class_name Waffe
extends Node3D
## Die Waffe in der Hand: Schießen (Hitscan), Zielen, Nachladen, Rückstoß, Schwanken und Effekte.
## Hängt an der Kamera des Spielers.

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
const MODELL_SKALA := 0.108
const EBENE_WAFFE := 2           ## Render-Ebene der Waffe (für ihr eigenes Fülllicht)

var daten: WaffenDaten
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
var _tritt := 0.0                ## Rückstoß der Waffe selbst (0..1)
var _schwanken := Vector2.ZERO
var _maus := Vector2.ZERO
var _nachlade_dreh := 0.0
var _audio: AudioStreamPlayer          ## nur Schüsse: Stream bleibt gesetzt, damit sich Ausklänge überlagern
var _audio_klein: AudioStreamPlayer


func einrichten(waffen_daten: WaffenDaten, besitzer: Spieler, cam: Camera3D) -> void:
	daten = waffen_daten
	spieler = besitzer
	kamera = cam
	magazin = Magazin.new(daten)
	_halter = Node3D.new()
	add_child(_halter)
	_baue_modell()
	_audio = AudioStreamPlayer.new()
	_audio.max_polyphony = 6
	_audio.stream = Klang.schuss()
	_audio.volume_db = -3.0
	add_child(_audio)
	_audio_klein = AudioStreamPlayer.new()
	_audio_klein.max_polyphony = 4
	add_child(_audio_klein)
	position = POS_HUEFTE
	munition_geaendert.emit.call_deferred(magazin.inhalt, magazin.reserve)


func _baue_modell() -> void:
	if daten.modell != "" and ResourceLoader.exists(daten.modell):
		_modell = (load(daten.modell) as PackedScene).instantiate()
	else:
		_modell = Node3D.new()
	_modell.scale = Vector3.ONE * MODELL_SKALA
	_modell.rotation_degrees = Vector3(0, 90, 0)   # Lauf zeigt nach -Z
	_halter.add_child(_modell)
	_materialien(_modell)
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
	_muendung.position = Vector3(0, 0.055, -0.165)
	_halter.add_child(_muendung)
	_auswurf = Node3D.new()
	_auswurf.position = Vector3(0.01, 0.07, -0.06)
	_halter.add_child(_auswurf)
	_blitz = OmniLight3D.new()
	_blitz.light_color = Color(1.0, 0.72, 0.4)
	_blitz.omni_range = 7.0
	_blitz.light_energy = 0.0
	_blitz.shadow_enabled = false
	_muendung.add_child(_blitz)
	_blitz_netz = MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.13, 0.13)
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


## Ersetzt die flachen Farben des Modells durch Metall und Kunststoff mit Glanz.
func _materialien(wurzel: Node) -> void:
	for netz in wurzel.find_children("*", "MeshInstance3D", true, false):
		var m := netz as MeshInstance3D
		for i in m.mesh.get_surface_count():
			var alt := m.mesh.surface_get_material(i)
			var name := alt.resource_name if alt else ""
			var neu := StandardMaterial3D.new()
			match name:
				"Metal":
					neu.albedo_color = Color(0.26, 0.27, 0.28)
					neu.metallic = 0.85
					neu.roughness = 0.32
				"LightMetal":
					neu.albedo_color = Color(0.55, 0.56, 0.58)
					neu.metallic = 1.0
					neu.roughness = 0.22
				_:
					neu.albedo_color = Color(0.09, 0.09, 0.095)
					neu.metallic = 0.0
					neu.roughness = 0.62
			neu.rim_enabled = true
			neu.rim = 0.15
			m.set_surface_override_material(i, neu)


func _process(delta: float) -> void:
	if daten == null:
		return
	_abklingen = maxf(_abklingen - delta, 0.0)
	var will_zielen := Input.is_action_pressed("zielen") and not spieler.sprintet() and Steuerung.ist_gefangen()
	zielen = move_toward(zielen, 1.0 if will_zielen and not laedt_nach else 0.0, delta * 6.5)
	if Steuerung.darf_schiessen() and not spieler.tot:
		var drueckt := Input.is_action_just_pressed("schiessen") if daten.halbautomatisch else Input.is_action_pressed("schiessen")
		if drueckt:
			schiessen()
		if Input.is_action_just_pressed("nachladen"):
			nachladen()
	_bewegung(delta)
	_blitz_zeit -= delta
	_blitz.light_energy = 6.0 if _blitz_zeit > 0.0 else 0.0
	_blitz_netz.visible = _blitz_zeit > 0.0
	var ziel_fov := lerpf(FOV_HUEFTE, FOV_VISIER, ease(zielen, -2.0))
	kamera.fov = lerpf(kamera.fov, ziel_fov, 1.0 - exp(-delta * 18.0))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Steuerung.ist_gefangen():
		_maus += event.relative


func kann_schiessen() -> bool:
	return not spieler.tot and not laedt_nach and _abklingen <= 0.0 and not spieler.sprintet()


func schiessen() -> bool:
	if not kann_schiessen():
		return false
	if not magazin.schiessen():
		_spiele_klein(Klang.klick(), 0.0)
		_abklingen = 0.25
		if magazin.kann_nachladen():
			nachladen()
		return false
	_abklingen = 1.0 / daten.feuerrate
	_audio.pitch_scale = randf_range(0.95, 1.05)
	_audio.play()
	_blitz_zeit = 0.045
	_blitz_netz.rotation.z = randf() * TAU
	_tritt = 1.0
	spieler.rueckstoss_geben(rueckstoss.schuss(daten).lerp(rueckstoss.schuss(daten) * 0.55, zielen))
	_strahl()
	Effekte.huelse(get_tree().current_scene, _auswurf.global_transform, kamera.global_basis.x)
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)
	geschossen.emit()
	Tarnung.laerm(get_tree(), spieler.global_position, Tarnung.LAERM_SCHUSS)
	return true


func streuung_grad() -> float:
	var basis := lerpf(daten.streuung_huefte, daten.streuung_visier, zielen)
	var bewegung := clampf(spieler.horizontal_tempo() / 7.0, 0.0, 1.0) * lerpf(2.0, 0.6, zielen)
	var luft := 0.0 if spieler.is_on_floor() else 2.5
	return basis + bewegung + luft


func _strahl() -> void:
	var raum := get_world_3d().direct_space_state
	var start := kamera.global_position
	var streu := deg_to_rad(streuung_grad())
	var winkel := randf() * TAU
	var radius := sqrt(randf()) * tan(streu)
	var b := kamera.global_basis
	var richtung := (-b.z + b.x * cos(winkel) * radius + b.y * sin(winkel) * radius).normalized()
	var abfrage := PhysicsRayQueryParameters3D.create(start, start + richtung * 200.0, MASKE_SCHUSS, [spieler.get_rid()])
	abfrage.collide_with_areas = true
	var ergebnis := raum.intersect_ray(abfrage)
	if ergebnis.is_empty():
		return
	var ziel: Object = ergebnis.collider
	var punkt: Vector3 = ergebnis.position
	var welt := get_tree().current_scene
	if ziel is Area3D and ziel.has_meta("zone"):
		var zone: StringName = ziel.get_meta("zone")
		var gegner = ziel.get_meta("besitzer")
		var menge := Schaden.berechne(daten, zone, start.distance_to(punkt))
		var kopf := zone == &"kopf"
		var tot: bool = gegner.treffer(menge, zone, punkt, richtung)
		Effekte.blut(welt, punkt, richtung, kopf)
		Effekte.schadenszahl(welt, punkt, menge, kopf)
		var art := KILL if tot else (KOPF if kopf else TREFFER)
		getroffen.emit(art)
		if tot:
			_spiele_klein(Klang.kill(), 1.0)
		elif kopf:
			_spiele_klein(Klang.kopfschuss(), randf_range(0.97, 1.05))
		else:
			_spiele_klein(Klang.treffer(), randf_range(0.95, 1.1))
	else:
		Effekte.einschlag(welt, punkt, ergebnis.normal)


func nachladen() -> void:
	if laedt_nach or not magazin.kann_nachladen():
		return
	laedt_nach = true
	_spiele_klein(Klang.magazin_raus(), 1.0)
	var t := create_tween()
	t.tween_property(self, "_nachlade_dreh", 1.0, 0.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_interval(daten.nachladezeit * 0.35)
	t.tween_callback(func(): _spiele_klein(Klang.magazin_rein(), 1.0))
	t.tween_interval(daten.nachladezeit * 0.25)
	t.tween_callback(func(): _spiele_klein(Klang.schlitten(), 1.0))
	t.tween_property(self, "_nachlade_dreh", 0.0, daten.nachladezeit * 0.4 - 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_callback(_nachladen_fertig)


## Reserve und Magazin sind voll (Munitionsschrank bietet dann nichts an).
func munition_voll() -> bool:
	return magazin.inhalt + magazin.reserve >= daten.magazin + daten.reserve


## Füllt auf den Startbestand auf (volles Magazin plus volle Reserve); die Lücke im Magazin wandert in die Reserve.
func munition_auffuellen() -> void:
	magazin.reserve = daten.reserve + (magazin.groesse - magazin.inhalt)
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


func _nachladen_fertig() -> void:
	magazin.nachladen()
	laedt_nach = false
	munition_geaendert.emit(magazin.inhalt, magazin.reserve)


## Position zwischen Hüfte, Visier und Sprint; Schwanken, Wippen, Rückstoß und Nachladekippen.
func _bewegung(delta: float) -> void:
	var sprint := 1.0 if spieler.sprintet() else 0.0
	var ziel_pos := POS_HUEFTE.lerp(POS_VISIER, ease(zielen, -2.0)).lerp(POS_SPRINT, sprint)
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
	_tritt = move_toward(_tritt, 0.0, delta * 9.0)
	var kick := ease(_tritt, 0.4)
	_halter.position = wipp + Vector3(0, 0.004, 0.045 * lerpf(1.0, 0.6, zielen)) * kick
	_halter.rotation = Vector3(
		deg_to_rad(9.0 * lerpf(1.0, 0.45, zielen)) * kick + _schwanken.y - deg_to_rad(28.0) * _nachlade_dreh,
		_schwanken.x,
		_schwanken.x * 0.6 + deg_to_rad(22.0) * _nachlade_dreh)
	_halter.position.y -= 0.06 * _nachlade_dreh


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
