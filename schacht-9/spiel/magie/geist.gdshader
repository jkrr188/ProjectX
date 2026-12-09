shader_type spatial;
// Leuchtende Hülle ohne eigene Fläche: Trefferblitz über einem Zombie (material_overlay), Geisterbilder von Echo,
// die Seele beim Seelenfaden und der Geist der Echo-Waffe. Additiv, nur der Rand leuchtet kräftig.
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 farbe : source_color = vec4(0.4, 0.85, 1.0, 1.0);
uniform float staerke = 1.0;
uniform float kern = 0.2;        // Leuchten der ganzen Fläche, ohne Rand
uniform float flackern = 0.0;    // 0..1: hartes Zucken (Überspannung)
uniform float streifen = 0.0;    // 0..1: wandernde Querstreifen wie ein Nachbild (Echo)

float zufall(float x) {
	return fract(sin(x * 12.9898) * 43758.5453);
}

void fragment() {
	float rand = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	float s = staerke * (kern + rand * 1.6);
	if (flackern > 0.0) {
		s *= mix(1.0, 0.15 + 1.7 * step(0.45, zufall(floor(TIME * 26.0))), flackern);
	}
	if (streifen > 0.0) {
		vec3 welt = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
		s *= mix(1.0, 0.35 + 0.65 * step(0.45, fract(welt.y * 22.0 - TIME * 3.0)), streifen);
	}
	ALBEDO = farbe.rgb * 1.6;
	ALPHA = clamp(s, 0.0, 1.0);
}
