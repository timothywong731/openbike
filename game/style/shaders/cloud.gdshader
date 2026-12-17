shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec3 sunlit : source_color;
uniform vec3 shade : source_color;
uniform sampler2D mist : filter_linear_mipmap, repeat_enable;
varying vec3 local;
varying float up;

void vertex() {
	local = VERTEX;
	up = NORMAL.y;
}

void fragment() {
	vec2 p = vec2(local.x + local.z * 0.53, local.y - local.z * 0.64);
	float grain = texture(mist, p * 0.69).g + 0.34 * texture(mist, p * 2.71).r - 0.67;
	float body = abs(dot(NORMAL, VIEW)) + 0.92 * grain;
	ALBEDO = mix(shade, sunlit, clamp(0.61 + 0.28 * up + 0.40 * local.y + 0.64 * grain, 0.0, 1.0));
	ALPHA = 0.32 * smoothstep(0.17, 0.93, body);
}
