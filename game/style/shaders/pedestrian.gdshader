shader_type spatial;
// Stable outfit variation for the pooled walkers. Keep warm skin, hair and shoes in the authored palette.
instance uniform float outfit = 0.5;
void fragment() {
	vec3 c = COLOR.rgb;
	float cool = smoothstep(0.02, 0.11, max(c.b, c.g) - c.r);
	vec3 alternate = mix(c.brg, c.gbr, smoothstep(0.45, 0.55, outfit));
	c = mix(c, alternate, cool * smoothstep(0.12, 0.42, abs(outfit - 0.5)) * 0.74);
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	ALBEDO = c * (0.92 + 0.12 * up);
	ROUGHNESS = 0.74 + 0.13 * cool;
	RIM = 0.21;
	RIM_TINT = 0.72;
	BACKLIGHT = c * 0.13;
}
