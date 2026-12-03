shader_type spatial;
render_mode cull_disabled;
// Cloth on a pole: a subdivided QuadMesh, UV.x = 0 at the pole (pinned) to 1 at the free edge, UV.y = 0 at the top. Two travelling
// sine waves bend it along its normal (model z), growing toward the free edge, with a slight droop. Phase from the world position.
uniform vec3 field : source_color = vec3(0.043, 0.086, 0.149);  // navy #0b1626
uniform vec3 band : source_color = vec3(1.0, 0.541, 0.165);     // orange #ff8a2a
uniform vec3 stripe : source_color = vec3(1.0, 1.0, 1.0);
uniform float width_m = 1.0;      // the quad's width, for the normal
uniform float amplitude = 0.12;   // metres at the free edge
uniform float speed = 5.0;

void vertex() {
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.61));
	float x = UV.x;
	float a1 = x * 6.0 - TIME * speed + ph, a2 = x * 11.0 - TIME * speed * 1.7 + ph * 1.3;
	float wave = 0.7 * sin(a1) + 0.3 * sin(a2);
	float slope = 0.7 * 6.0 * cos(a1) + 0.3 * 11.0 * cos(a2);   // d(wave)/d(UV.x)
	VERTEX.z += wave * amplitude * x;
	VERTEX.y -= amplitude * 0.4 * x * x;
	NORMAL = normalize(vec3(-(slope * x + wave) * amplitude / width_m, 0.0, 1.0));
}

void fragment() {
	// OpenBike colours: navy field, an orange band and a white stripe below it
	float b = step(0.55, UV.y) * step(UV.y, 0.78);
	float s = step(0.82, UV.y) * step(UV.y, 0.87);
	ALBEDO = mix(mix(field, band, b), stripe, s);
	ROUGHNESS = 0.9;
}
