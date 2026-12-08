shader_type spatial;
// Macht knallige Comicfarben fahl: entsättigen, ins Grünlich-Graue ziehen, matt mit leichtem Randlicht.

uniform sampler2D textur : source_color, filter_linear_mipmap;
uniform float entsaettigung : hint_range(0.0, 1.0) = 0.65;
uniform vec3 toenung : source_color = vec3(0.72, 0.78, 0.66);
uniform float helligkeit = 0.8;
uniform float flecken : hint_range(0.0, 1.0) = 0.35;

float rauschen(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec3 farbe = texture(textur, UV).rgb;
	float grau = dot(farbe, vec3(0.299, 0.587, 0.114));
	farbe = mix(farbe, vec3(grau), entsaettigung) * toenung * helligkeit;
	// grober Schmutz über die Objektkoordinaten
	float schmutz = rauschen(floor(UV * 64.0));
	farbe *= mix(1.0, 0.75 + 0.25 * schmutz, flecken);
	ALBEDO = farbe;
	ROUGHNESS = 0.82;
	SPECULAR = 0.35;
	RIM = 0.3;
	RIM_TINT = 0.5;
}
