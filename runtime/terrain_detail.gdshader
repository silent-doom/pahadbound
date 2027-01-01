shader_type spatial;
render_mode cull_back;

uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repeats = 100.0;
uniform float normal_strength = 0.35;

void fragment() {
	vec2 detail_uv = UV * repeats;
	ALBEDO = texture(base_color, UV).rgb;
	ROUGHNESS = texture(detail_roughness, detail_uv).r;
	SPECULAR = 0.25;
	NORMAL_MAP = texture(detail_normal, detail_uv).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
}
