shader_type spatial;
// Gebrauchsspuren für fremde Modelle (Kenney-Bausätze): etwas entsättigt, Schmutz in Weltkoordinaten,
// unten mehr Dreck als oben, Rauheit schwankt. So passen die sauberen Bausatz-Farben in den Bunker.

uniform sampler2D textur : source_color, filter_linear_mipmap, repeat_enable;
uniform float entsaettigung = 0.3;
uniform float schmutz = 0.5;
uniform float metallisch = 0.25;
uniform float rauheit = 0.62;
uniform float helligkeit = 0.85;

varying vec3 welt_pos;

void vertex() {
	welt_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float zufall(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 45.164))) * 43758.5453);
}

float wertrauschen(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = zufall(i);
	float b = zufall(i + vec3(1, 0, 0));
	float c = zufall(i + vec3(0, 1, 0));
	float d = zufall(i + vec3(1, 1, 0));
	float e = zufall(i + vec3(0, 0, 1));
	float g = zufall(i + vec3(1, 0, 1));
	float h = zufall(i + vec3(0, 1, 1));
	float k = zufall(i + vec3(1, 1, 1));
	return mix(mix(mix(a, b, f.x), mix(c, d, f.x), f.y), mix(mix(e, g, f.x), mix(h, k, f.x), f.y), f.z);
}

void fragment() {
	vec3 farbe = texture(textur, UV).rgb;
	float grau = dot(farbe, vec3(0.299, 0.587, 0.114));
	farbe = mix(farbe, vec3(grau), entsaettigung) * helligkeit;
	float n = wertrauschen(welt_pos * 2.3) * 0.6 + wertrauschen(welt_pos * 7.1) * 0.4;
	float unten = clamp(1.0 - welt_pos.y * 0.8, 0.0, 1.0);
	float d = clamp((n - 0.35) * 1.6 + unten * 0.25, 0.0, 1.0) * schmutz;
	ALBEDO = farbe * (1.0 - d * 0.55) * vec3(1.0, 0.97, 0.92);
	METALLIC = metallisch;
	ROUGHNESS = clamp(rauheit + d * 0.3 - (1.0 - n) * 0.1, 0.05, 1.0);
	SPECULAR = 0.45;
}
