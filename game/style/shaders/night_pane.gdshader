shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;
#include "res://style/shaders/night.gdshaderinc"

// A landmark's night extras (NightLights), added over the model: a flat glow (Big Ben's dials), or with pane a window's lit room
// (night_window over UV, the pane's -1..1 coordinates, UV2 its id). Black by day (the node is hidden too).
uniform bool pane = false;
uniform vec3 glow = vec3(0.0);
uniform float share = 0.32;

void fragment() {
	vec3 c = glow;
	if (pane) {
		c = night_window(UV, UV2, share, 1.0 - smoothstep(0.05, 0.25, fwidth(UV.y))) * 1.6;
	}
	ALBEDO = c * night_darkness;
}
