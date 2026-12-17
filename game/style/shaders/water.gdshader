shader_type spatial;
render_mode cull_disabled;

// Short wind ripples cross longer swells. World-space normals keep the flow continuous across chunks.
global uniform float weather_wind;
global uniform float weather_wet;
uniform sampler2D waves : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 deep : source_color = vec3(0.075, 0.19, 0.20);
uniform vec3 shallow : source_color = vec3(0.16, 0.32, 0.31);
uniform int reflection_steps = 0;
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
uniform sampler2D scene : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
#endif
varying vec2 position_m;
void vertex() {
	position_m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 p = position_m;
	float wind = clamp(weather_wind, 0.0, 3.0);
	float t = TIME * (0.55 + 0.45 * sqrt(wind));
	vec2 swell = texture(waves, p * vec2(0.022, 0.037) + t * vec2(-0.013, 0.011)).rg - 0.5;
	vec2 chop = texture(waves, p.yx * vec2(0.17, 0.081) + t * vec2(0.041, -0.024)).gr - 0.5;
	vec2 capillary = texture(waves, p * vec2(0.48, 0.82) - t * vec2(0.095, 0.13)).rg - 0.5;
	float near = 1.0 - smoothstep(24.0, 145.0, length(VERTEX));
	vec2 slope = (swell * 0.23 + chop * 0.16 + capillary * near * (0.08 + 0.23 * weather_wet)) * (0.52 + 0.48 * wind);
	NORMAL = normalize(mat3(VIEW_MATRIX) * vec3(slope.x, 1.0, slope.y));
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = mix(deep, shallow, clamp(0.55 + swell.x - 0.36 * fresnel, 0.0, 1.0));
	ROUGHNESS = clamp(0.049 + 0.024 * wind + 0.035 * chop.x + 0.06 * weather_wet, 0.07, 0.28);
	SPECULAR = 0.78;
	METALLIC = 0.18;
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	// The shallow rim follows the bank's real depth. The depth buffer uses reverse Z.
	float bed = textureLod(depth, SCREEN_UV, 0.0).r;
	vec4 floor_pos = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, bed, 1.0);
	float depth_m = (mat3(INV_VIEW_MATRIX) * (VERTEX - floor_pos.xyz / max(floor_pos.w, 0.00001))).y;
	float bank = 1.0 - smoothstep(0.01, 0.46, depth_m);
	ALBEDO = mix(ALBEDO, vec3(0.058, 0.126, 0.097), bank * 0.65);
	// Step along the reflected ray in screen space. Reject foreground riders and fade to sky at the border.
	if (reflection_steps > 0) {
		vec3 ray = reflect(-VIEW, NORMAL);
		vec4 end = PROJECTION_MATRIX * vec4(VERTEX + ray * 650.0, 1.0);
		vec3 origin = FRAGCOORD.xyz;
		origin.xy = SCREEN_UV;
		vec3 span = (end.xyz / max(0.01, end.w)) * vec3(0.5, 0.5, 1.0) + vec3(0.5, 0.5, 0.0) - origin;
		vec3 step_uv = span / float(reflection_steps);
		for (int i = 1; i <= reflection_steps; i++) {
			vec3 q = origin + step_uv * float(i);
			if (min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0) break;
			float z = textureLod(depth, q.xy, 0.0).r;
			if (z < q.z || z >= origin.z) continue;
			for (int j = 0; j < 4; j++) {
				step_uv *= 0.5;
				vec3 mid = q - step_uv;
				float test = textureLod(depth, mid.xy, 0.0).r;
				if (test >= mid.z && test < origin.z) q = mid;
			}
			vec2 edge = smoothstep(vec2(0.0), vec2(0.045), min(q.xy, 1.0 - q.xy));
			float amount = edge.x * edge.y * (0.29 + 0.61 * fresnel) * (1.0 - bank * 0.32);
			EMISSION = textureLod(scene, q.xy, 0.0).rgb * amount;
			ALBEDO *= 1.0 - amount;
			SPECULAR *= 1.0 - amount;
			METALLIC *= 1.0 - amount;
			break;
		}
	}
#endif
}
