shader_type spatial;
#include "res://style/shaders/rich.gdshaderinc"
uniform bool brick;
varying vec3 world_n;
// Walls: UV = (metres along wall, metres above the sunk base). Roofs (up-facing) are flat grey.
uniform vec3 base_color : source_color = vec3(0.7, 0.4, 0.29);
uniform vec3 window_color : source_color = vec3(0.365, 0.463, 0.565);   // #5d7690
uniform vec3 frame_color : source_color = vec3(0.95, 0.94, 0.9);
uniform vec3 roof_color : source_color = vec3(0.541, 0.565, 0.6);       // #8a9099
const float FLOOR_M = 3.2;
const float BAY_M = 3.5;
uniform float sink_m = 1.5;   // set from SceneryBuilder.SinkM (walls are extruded this far below base_h)
varying float is_roof;
void vertex() {
	is_roof = step(0.5, NORMAL.y);
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	rich_rel = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - CAMERA_POSITION_WORLD;
}
void fragment() {
	vec3 c = roof_color;
	float glaze = 0.0;
	float masonry = 1.0;
	if (is_roof < 0.5) {
		vec2 g = vec2(UV.x / BAY_M, (UV.y - sink_m) / FLOOR_M);
		vec2 f = fract(g);
		vec2 q = abs(f - vec2(0.5, 0.58));
		vec2 aa = max(fwidth(g), vec2(0.0001));
		float row = step(0.0, floor(g.y));
		float win = (1.0 - smoothstep(0.2 - aa.x, 0.2 + aa.x, q.x)) * (1.0 - smoothstep(0.24 - aa.y, 0.24 + aa.y, q.y)) * row;
		float frm = (1.0 - smoothstep(0.25 - aa.x, 0.25 + aa.x, q.x)) * (1.0 - smoothstep(0.29 - aa.y, 0.29 + aa.y, q.y)) * row;
		// Render the sash, reveal and sill at riding distance. Fade before the bars become subpixel.
		float near = 1.0 - smoothstep(0.012, 0.08, max(aa.x, aa.y));
		vec2 bars = 1.0 - smoothstep(vec2(0.006) - aa, vec2(0.009) + aa, q);
		glaze = win * (1.0 - near * max(bars.x, bars.y));
		float sill = (1.0 - smoothstep(0.25, 0.28, q.x)) * (1.0 - smoothstep(0.012, 0.02, abs(f.y - 0.30))) * row;
		float course = 1.0 - smoothstep(0.025, 0.05, abs(f.y - 0.04));
		float sunken = 1.0 - 0.43 * smoothstep(0.67, 0.84, f.y);
		float bay = fract(dot(floor(g), vec2(0.371, 0.817)));
		vec3 glass = window_color * (0.32 + 0.42 * f.y + 0.3 * bay) * sunken;
		vec3 wall = base_color * (1.0 + near * (0.19 * course - 0.24 * (1.0 - smoothstep(0.0, 0.22, g.y))));
		masonry = 1.0 - max(frm, near * sill);
		vec3 detail = mix(mix(frame_color, wall, masonry), glass, glaze);
		vec3 flat_c = mix(base_color, window_color, 0.22 * row);   // average look once a bay is under ~2 px
		c = mix(detail, flat_c, smoothstep(0.25, 0.6, max(aa.x, aa.y)));
	}
	float rough = 0.9;
	if (rich_on) {
		vec3 n = normalize(world_n);
		int layer = is_roof > 0.5 ? RICH_SLATE : (brick ? RICH_BRICK : RICH_STONE);
		Rich r = rich_layer(layer, rich_rel, n, dFdx(rich_rel), dFdy(rich_rel), CAMERA_POSITION_WORLD, 1.0, c, 1.0);
		c = mix(c, r.albedo * (0.85 + 0.15 * r.cavity), 0.94 * masonry);
		NORMAL = rich_view(VIEW_MATRIX, normalize(mix(n, r.normal, masonry)));
		rough = mix(rough, 0.53 + 0.43 * r.roughness, masonry);
	}
	ALBEDO = c;
	ROUGHNESS = mix(rough, 0.24, glaze);
}
