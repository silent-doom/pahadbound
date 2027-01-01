shader_type spatial;
render_mode cull_back;

uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repeats = 100.0;
uniform float normal_strength = 0.35;
uniform float color_detail_strength = 0.16;

void fragment() {
	vec2 detail_uv = UV * repeats;
	float rough = texture(detail_roughness, detail_uv).r;
	// The roughness map also marks embedded grit. Use it for subtle albedo variation.
	vec2 rotated_uv = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * detail_uv * 0.71;
	float broad_grit = texture(detail_roughness, rotated_uv).r;
	float grit = clamp((rough - 0.93) * 5.0 + (broad_grit - 0.93) * 2.0, -0.45, 0.20);
	ALBEDO = texture(base_color, UV).rgb * (1.0 + color_detail_strength * grit);
	ROUGHNESS = rough;
	SPECULAR = 0.25;
	NORMAL_MAP = texture(detail_normal, detail_uv).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
}
