shader_type spatial;
render_mode cull_disabled;

uniform vec3 blue : source_color = vec3(0.02, 0.10, 0.33);
uniform vec3 white : source_color = vec3(0.80, 0.79, 0.76);
uniform vec3 red : source_color = vec3(0.62, 0.03, 0.08);

void vertex() {
	float drop = UV.y;
	float phase = dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.61));
	float a = 9.0 * drop - 3.2 * TIME + phase;
	float b = 13.0 * UV.x + 5.0 * drop - 4.7 * TIME + phase;
	VERTEX.z += drop * (sin(a) * 0.19 + sin(b) * 0.065);
	float slope = sin(a) * 0.19 + sin(b) * 0.065 + drop * (cos(a) * 1.71 + cos(b) * 0.325);
	NORMAL = normalize(vec3(-drop * cos(b) * 0.57, slope / 2.96, 1.0));
}

void fragment() {
	// Rotate the 2:1 flag artwork to hang vertically. Offset the red saltires in opposite halves.
	vec2 p = vec2(UV.y, 1.0 - UV.x) - 0.5;
	float d1 = p.y - p.x;
	float d2 = p.y + p.x;
	float aa = max(fwidth(p.x), fwidth(p.y));
	float white_diag = 1.0 - smoothstep(0.108-aa, 0.108+aa, min(abs(d1), abs(d2)));
	float bias = p.x < 0.0 ? 0.032 : -0.032;
	float red_diag = 1.0 - smoothstep(0.036-aa, 0.036+aa, min(abs(d1-bias), abs(d2-bias)));
	float cross_white = 1.0 - smoothstep(0.166-aa, 0.166+aa, min(2.0*abs(p.x), abs(p.y)));
	float cross_red = 1.0 - smoothstep(0.101-aa, 0.101+aa, min(2.0*abs(p.x), abs(p.y)));
	vec3 saltire = mix(mix(blue, white, white_diag), red, red_diag * white_diag);
	ALBEDO = mix(mix(saltire, white, cross_white), red, cross_red);
	ROUGHNESS = 0.92;
	SPECULAR = 0.1; // matte bunting: with the white below 0.8 the sunlit cloth stays under the bloom threshold
}
