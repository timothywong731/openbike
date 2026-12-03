shader_type spatial;
// Walls: UV = (metres along wall, metres above the sunk base). Roofs (up-facing) are flat grey.
uniform vec3 base_color : source_color = vec3(0.7, 0.4, 0.29);
uniform vec3 window_color : source_color = vec3(0.365, 0.463, 0.565);   // #5d7690
uniform vec3 frame_color : source_color = vec3(0.95, 0.94, 0.9);
uniform vec3 roof_color : source_color = vec3(0.541, 0.565, 0.6);       // #8a9099
const float FLOOR_M = 3.2;
const float BAY_M = 3.5;
uniform float sink_m = 1.5;   // set from SceneryBuilder.SinkM (walls are extruded this far below base_h)
varying float is_roof;
void vertex() { is_roof = step(0.5, NORMAL.y); }
void fragment() {
	vec3 c = roof_color;
	if (is_roof < 0.5) {
		vec2 g = vec2(UV.x / BAY_M, (UV.y - sink_m) / FLOOR_M);
		vec2 f = fract(g);
		vec2 q = abs(f - vec2(0.5, 0.58));
		vec2 aa = max(fwidth(g), vec2(0.0001));
		float row = step(0.0, floor(g.y));
		float win = (1.0 - smoothstep(0.2 - aa.x, 0.2 + aa.x, q.x)) * (1.0 - smoothstep(0.24 - aa.y, 0.24 + aa.y, q.y)) * row;
		float frm = (1.0 - smoothstep(0.25 - aa.x, 0.25 + aa.x, q.x)) * (1.0 - smoothstep(0.29 - aa.y, 0.29 + aa.y, q.y)) * row;
		vec3 detail = mix(mix(base_color, frame_color, frm), window_color, win);
		vec3 flat_c = mix(base_color, window_color, 0.22 * row);   // average look once a bay is under ~2 px
		c = mix(detail, flat_c, smoothstep(0.25, 0.6, max(aa.x, aa.y)));
	}
	ALBEDO = c;
	ROUGHNESS = 0.9;
}
