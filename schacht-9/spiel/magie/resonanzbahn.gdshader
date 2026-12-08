shader_type spatial;
render_mode cull_back, shadows_disabled;

uniform vec4 farbe : source_color = vec4(1.0, 0.6, 0.2, 1.0);
uniform float stufe = 1.0;

void fragment() {
	float segment = fract(UV.x * (2.0 + stufe));
	float trennung = smoothstep(0.06, 0.14, segment) * (1.0 - smoothstep(0.84, 0.94, segment));
	float impuls = pow(0.5 + 0.5 * cos((UV.x - TIME * (0.32 + stufe * 0.1)) * 6.283), 7.0);
	ALBEDO = mix(vec3(0.06, 0.072, 0.08), farbe.rgb * 0.42, trennung);
	METALLIC = 0.5;
	ROUGHNESS = 0.38;
	EMISSION = farbe.rgb * trennung * (0.45 + stufe * 0.17 + impuls * 1.55);
}
