shader_type spatial;
// Blockmänner: Pixeltextur ohne Glättung, dazu ein Leucht-Bild für die glühenden Augen.

uniform sampler2D atlas : source_color, filter_nearest_mipmap;
uniform sampler2D leucht : source_color, filter_nearest_mipmap, hint_default_black;
uniform float leucht_staerke = 2.6;

void fragment() {
	ALBEDO = texture(atlas, UV).rgb;
	EMISSION = texture(leucht, UV).rgb * leucht_staerke;
	ROUGHNESS = 0.84;
	SPECULAR = 0.35;
	RIM = 0.25;
	RIM_TINT = 0.5;
}
