shader_type spatial;
// Walls: UV = (metres along wall, metres above the sunk base). Roofs (up-facing) are flat grey.
uniform vec3 base_color : source_color = vec3(0.7, 0.4, 0.29);
uniform vec3 window_color : source_color = vec3(0.365, 0.463, 0.565);   // #5d7690
uniform vec3 frame_color : source_color = vec3(0.95, 0.94, 0.9);
uniform vec3 roof_color : source_color = vec3(0.541, 0.565, 0.6);       // #8a9099
const float FLOOR_M = 3.2;
const float BAY_M = 3.5;
const float SINK_M = 1.5;   // SceneryBuilder sinks walls this far below base_h
varying float is_roof;
void vertex() { is_roof = step(0.5, NORMAL.y); }
void fragment() {
	vec3 c = roof_color;
	if (is_roof < 0.5) {
		vec2 g = vec2(UV.x / BAY_M, (UV.y - SINK_M) / FLOOR_M);
		vec2 f = fract(g);
		float row = floor(g.y);
		vec2 q = abs(f - vec2(0.5, 0.58));
		float win = step(q.x, 0.2) * step(q.y, 0.24) * step(0.0, row);
		float frm = step(q.x, 0.25) * step(q.y, 0.29) * step(0.0, row);
		c = mix(base_color, frame_color, frm);
		c = mix(c, window_color, win);
	}
	ALBEDO = c;
	ROUGHNESS = 0.9;
}
