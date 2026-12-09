shader_type spatial;
// Ein getöteter Blockmann verwandelt sich: Kristall, Gold, Leere oder verkohlt. Nimmt die Pixeltextur des Zombies
// (atlas) und färbt sie um; zerfall löst die Figur von oben nach unten in Blockstücke auf (Zeitriss: Goldsand).

uniform sampler2D atlas : source_color, filter_nearest_mipmap;
uniform vec4 farbe : source_color = vec4(1.0);      // Tönung der Fläche
uniform vec4 leucht : source_color = vec4(1.0);     // Farbe von Rand, Rissen und Zerfallskante
uniform float mischung = 1.0;    // 0 = Zombie wie er war, 1 = ganz in der Farbe
uniform float hell = 1.0;        // Helligkeit der Fläche (Leere und verkohlt: fast schwarz)
uniform float glanz = 1.0;       // Leuchten am Rand
uniform float risse = 0.0;       // leuchtende Blockzellen (Kristall, Glut)
uniform float metall = 0.0;
uniform float rauheit = 0.6;
uniform float flackern = 0.0;
uniform float zerfall = 0.0;     // 0..1
uniform float boden = 0.0;       // Welthöhe der Füße
uniform float hoehe = 2.0;       // Größe der Figur in Metern

varying vec3 welt;

float zufall(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

void vertex() {
	welt = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 tex = texture(atlas, UV).rgb;
	float grau = dot(tex, vec3(0.3, 0.59, 0.11));
	vec3 grund = mix(tex, farbe.rgb * (0.35 + grau * 1.3), mischung) * hell;
	float z = zufall(floor(welt * 14.0));
	float kante = 0.0;
	if (zerfall > 0.0) {
		float h = clamp((welt.y - boden) / hoehe, 0.0, 1.0);
		float schwelle = 1.0 - zerfall * 1.15;
		float wert = h + (z - 0.5) * 0.14;
		if (wert > schwelle) {
			discard;
		}
		kante = 1.0 - smoothstep(0.0, 0.07, schwelle - wert);
	}
	float rand = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
	float zelle = risse * smoothstep(0.74, 0.9, z);
	float fl = 1.0;
	if (flackern > 0.0) {
		fl = mix(1.0, 0.2 + 1.6 * step(0.5, zufall(vec3(floor(TIME * 22.0)))), flackern);
	}
	ALBEDO = grund;
	METALLIC = metall;
	ROUGHNESS = rauheit;
	EMISSION = leucht.rgb * ((glanz * rand + zelle * 1.8) * fl + kante * 5.0);
}
