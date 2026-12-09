class_name RohrpostStation
extends Kaufpunkt

var bereich: int
var _netz: Rohrpost
var _anzeige: Label3D
var _kapsel: MeshInstance3D
var _bewegung: Tween
var _geliefert: Node3D


func aufstellen(netz: Rohrpost, bereich_id: int, normale: Vector3) -> void:
	_netz = netz
	bereich = bereich_id
	position.y += 1.18
	rotation.y = atan2(normale.x, normale.z)
	einrichten("Rohrpost", Rohrpost.PREIS, netz.bunker.konto, 2.8)
	pruefung = _pruefen
	benutzt.connect(_benutzen)
	var stahl := Stoffe.metall(Color(0.22, 0.25, 0.28), 0.46, 0.7)
	_block(Vector3(1.38, 0.95, 0.18), Vector3.ZERO, stahl)
	_block(Vector3(0.86, 0.45, 0.02), Vector3(0, 0.06, 0.11), Stoffe.dunkel())
	var glas := StandardMaterial3D.new()
	glas.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glas.albedo_color = Color(0.34, 0.76, 0.86, 0.16)
	glas.roughness = 0.15
	_block(Vector3(0.86, 0.45, 0.015), Vector3(0, 0.06, 0.24), glas)
	var kapsel_stoff := Stoffe.metall(Color(0.65, 0.29, 0.09), 0.37, 0.65).duplicate() as StandardMaterial3D
	_kapsel = _block(Vector3(0.38, 0.11, 0.1), Vector3(0, 0.06, 0.16), kapsel_stoff)
	var titel := Label3D.new()
	titel.text = "ROHRPOST"
	titel.font_size = 44
	titel.pixel_size = 0.003
	titel.position = Vector3(0, 0.36, 0.12)
	add_child(titel)
	_anzeige = Label3D.new()
	_anzeige.font_size = 39
	_anzeige.pixel_size = 0.003
	_anzeige.position = Vector3(0, -0.31, 0.12)
	add_child(_anzeige)


func _block(groesse: Vector3, ort: Vector3, stoff: Material) -> MeshInstance3D:
	var einheit := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = groesse
	box.material = stoff
	einheit.mesh = box
	einheit.position = ort
	einheit.layers = Bunker.ebene_von(bereich)
	einheit.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(einheit)
	return einheit


func status_anzeigen(status: String, bereit: bool) -> void:
	if _geliefert:
		_geliefert.queue_free()
		_geliefert = null
	aktiv = bereit
	_anzeige.text = status
	_anzeige.modulate = Color(0.51, 0.92, 0.83) if bereit else Color(0.55, 0.59, 0.62)
	_kapsel.visible = bereit
	if _bewegung:
		_bewegung.kill()
	_kapsel.position.x = 0.0


func vorschau(waffe: WaffenDaten) -> void:
	_anzeige.text = waffe.name.to_upper()
	var stoff := (_kapsel.mesh as BoxMesh).material as StandardMaterial3D
	stoff.albedo_color = Sondermodell.FARBEN.get(Arsenal.kennung(waffe), Color(0.65, 0.29, 0.09))
	if _bewegung:
		_bewegung.kill()
	_bewegung = create_tween()
	_bewegung.tween_property(_kapsel, "position:x", 0.23, 0.085).from(-0.23)


func lieferung_zeigen(daten: WaffenDaten) -> void:
	_geliefert = Waffe.modell_bauen(daten)
	var box := Bau.umriss(_geliefert)
	var skala := Vector3(0.68, 0.28, 0.11) / box.size.max(Vector3.ONE * 0.01)
	var faktor := minf(skala.x, minf(skala.y, skala.z))
	_geliefert.scale *= faktor
	_geliefert.position = Vector3(0, 0.065, 0.162) - box.get_center() * faktor
	for netz in _geliefert.find_children("*", "MeshInstance3D", true, false):
		(netz as MeshInstance3D).layers = Bunker.ebene_von(bereich)
		(netz as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_geliefert)
	_kapsel.hide()
	Effekte.klang_bei(self, Klang.kaufen(), global_position, -11.0)


## Störung: rotes Licht im Schild, Dampf aus dem Gehäuse, Zischen.
func stoerung_zeigen() -> void:
	_anzeige.text = "LEITUNG GESTÖRT"
	_anzeige.modulate = Color(1.0, 0.32, 0.22)
	_kapsel.hide()
	if _bewegung:
		_bewegung.kill()
	_bewegung = create_tween().set_loops(4)
	_bewegung.tween_property(_anzeige, "modulate:a", 0.25, 0.16)
	_bewegung.tween_property(_anzeige, "modulate:a", 1.0, 0.16)
	Effekte.klang_bei(self, Klang.datei("slime_001.ogg"), global_position, -3.0, 0.6)
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.6
	p.amount = 36
	p.lifetime = 1.6
	var quad := QuadMesh.new()
	quad.size = Vector2(0.22, 0.22)
	var stoff := StandardMaterial3D.new()
	stoff.albedo_color = Color(0.85, 0.88, 0.9, 0.25)
	stoff.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	stoff.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	stoff.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	quad.material = stoff
	p.mesh = quad
	p.direction = Vector3(0, 1, 0.5)
	p.spread = 30.0
	p.initial_velocity_min = 0.8
	p.initial_velocity_max = 2.2
	p.gravity = Vector3(0, 0.6, 0)
	p.scale_amount_min = 0.6
	p.scale_amount_max = 2.0
	p.position = Vector3(0, 0.5, 0.1)
	add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)


func vorbereiten(_sp: Spieler) -> void:
	kosten = Rohrpost.PREIS if _netz.angebot == "" else 0
	text = "Rohrpost ziehen" if _netz.angebot == "" else "%s nehmen" % Arsenal.daten(_netz.angebot).name


func _pruefen(sp: Spieler) -> String:
	if sp.waffe and sp.waffe.in_kammer:
		return "Waffe wird aufgeladen"
	if _netz._lauf and _netz.angebot == "":
		return "Kapsel unterwegs"
	return ""


func _benutzen(sp: Spieler) -> void:
	if _netz.angebot == "":
		_netz.ordern()
	else:
		_netz.nehmen(sp)
