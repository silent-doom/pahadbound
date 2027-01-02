shader_type spatial;
render_mode cull_back;

uniform vec4 hillside_turf : source_color = vec4(0.25, 0.34, 0.17, 1.0);
uniform vec4 hillside_slate : source_color = vec4(0.42, 0.41, 0.39, 1.0);
uniform sampler2D trail_distance : filter_linear, repeat_disable;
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
uniform sampler2D slate_photo_detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repeats = 100.0;
uniform float normal_strength = 0.3;

varying float slope_up;

void vertex() {
	slope_up = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
}

void fragment() {
	vec3 macro_color = texture(base_color, UV).rgb;
	float distance_to_trail = texture(trail_distance, UV).r * 3.0;
	float warm_soil = smoothstep(0.012, 0.065, macro_color.r - macro_color.g);
	float slope_rock = 1.0 - smoothstep(0.62, 0.88, slope_up);
	vec3 hillside = mix(hillside_turf.rgb, hillside_slate.rgb, slope_rock);
	macro_color = mix(macro_color, hillside, warm_soil * smoothstep(0.75, 1.4, distance_to_trail));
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
	float photo_grain = texture(slate_photo_detail, tile * 0.73).r;
	ALBEDO = macro_color * mix(1.0, grain, (0.5 - 0.05 * slate) * detail)
		* (1.0 + (photo_grain - 0.5) * 0.65 * slate * detail);
	vec3 normal = texture(soil_normal, tile).rgb * soil
		+ texture(turf_normal, tile).rgb * turf + texture(slate_normal, tile).rgb * slate;
	NORMAL_MAP = normal;
	NORMAL_MAP_DEPTH = normal_strength * detail * (1.0 - 0.35 * slate);
	ROUGHNESS = texture(soil_roughness, tile).r * soil
		+ texture(turf_roughness, tile).r * turf + texture(slate_roughness, tile).r * slate;
	SPECULAR = 0.25;
}
