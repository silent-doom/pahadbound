shader_type spatial;
render_mode cull_disabled;

uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slate_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slate_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slate_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repeats = 100.0;
uniform float normal_strength = 0.3;

void fragment() {
	vec3 macro_color = texture(base_color, UV).rgb;
	// The terrain export encodes soil as warm, turf as green, and slate as neutral.
	float soil = smoothstep(0.012, 0.065, macro_color.r - macro_color.g);
	float turf = smoothstep(0.004, 0.045, macro_color.g - macro_color.r) * (1.0 - soil);
	float slate = max(0.0, 1.0 - soil - turf);
	vec2 tile = UV * repeats;
	vec3 surface_color = texture(soil_color, tile).rgb * soil
		+ texture(turf_color, tile).rgb * turf + texture(slate_color, tile).rgb * slate;
	// Preserve the surveyed macro palette while adding restrained surface detail.
	float surface_luma = dot(surface_color, vec3(0.2126, 0.7152, 0.0722));
	float reference_luma = 0.11 * soil + 0.068 * turf + 0.119 * slate;
	float grain = clamp(surface_luma / max(reference_luma, 0.01), 0.65, 1.35);
	float detail = 1.0 - smoothstep(25.0, 55.0, length(VERTEX));
	ALBEDO = macro_color * mix(1.0, grain, (0.5 - 0.05 * slate) * detail);
	vec3 normal = texture(soil_normal, tile).rgb * soil
		+ texture(turf_normal, tile).rgb * turf + texture(slate_normal, tile).rgb * slate;
	NORMAL_MAP = normal;
	NORMAL_MAP_DEPTH = normal_strength * detail * (1.0 - 0.35 * slate);
	ROUGHNESS = texture(soil_roughness, tile).r * soil
		+ texture(turf_roughness, tile).r * turf + texture(slate_roughness, tile).r * slate;
	SPECULAR = 0.25;
}
