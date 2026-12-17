shader_type spatial;
render_mode cull_disabled;
global uniform float weather_wind;
varying float fold;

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
	float wind = clamp(weather_wind, 0.0, 3.0);
	float t = TIME * speed * (0.42 + 0.58 * sqrt(wind));
	float a1 = x * 6.0 - t + ph + UV.y * 1.65;
	float a2 = x * 12.0 - t * 1.64 + ph * 1.3 - UV.y * 2.6;
	float wave = 0.72 * sin(a1) + 0.28 * sin(a2);
	float slope = 4.32 * cos(a1) + 3.36 * cos(a2);
	float amp = amplitude * (0.32 + min(wind, 1.8) * (0.72 + 0.22 * sin(t * 0.21 + ph)));
	VERTEX.z += wave * amp * x;
	VERTEX.y -= amplitude * x * x * (1.4 / (wind + 0.75) + 0.27 * cos(a1));
	NORMAL = normalize(vec3(-(slope * x + wave) * amp / width_m, amp * x * (1.188*cos(a1) - 0.728*cos(a2)), 1.0));
	fold = 0.94 + 0.06 * cos(a2) * x;
}

void fragment() {
	// OpenBike colours: navy field, an orange band and a white stripe below it
	float b = step(0.55, UV.y) * step(UV.y, 0.78);
	float s = step(0.82, UV.y) * step(UV.y, 0.87);
	ALBEDO = mix(mix(field, band, b), stripe, s);
	vec2 edge = min(UV, vec2(1.0) - UV);
	float hem = 1.0 - smoothstep(0.009, 0.017, min(edge.x, edge.y));
	ALBEDO *= fold * (1.0 - 0.18 * hem);
	BACKLIGHT = ALBEDO * 0.29;
	ROUGHNESS = 0.9;
}
