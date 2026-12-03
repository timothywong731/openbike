shader_type spatial;
render_mode cull_disabled;
// Birds (SkyLife's MultiMesh): model x runs across the wings, the body sits near x = 0. Each vertex turns about the body axis by the flap
// angle, so the wing tips move most. INSTANCE_CUSTOM.r = 1 flapping, 0 gliding (wings held in a slight V); .g = phase (0..1).
uniform vec3 color : source_color = vec3(0.17, 0.19, 0.23);
uniform float flap_hz = 3.2;

void vertex() {
	float a = mix(0.15, 0.8 * sin(TIME * TAU * flap_hz + INSTANCE_CUSTOM.g * TAU), INSTANCE_CUSTOM.r);
	float s = abs(VERTEX.x);
	VERTEX = vec3(sign(VERTEX.x) * s * cos(a), VERTEX.y + s * sin(a), VERTEX.z);
}

void fragment() {
	ALBEDO = color;
	ROUGHNESS = 1.0;
}
