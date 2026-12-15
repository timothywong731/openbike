// Night lighting (NightLights.cs): night_darkness is 0 by day, 1 at night, between at sunrise and sunset. Every use is behind
// `night_darkness > 0.0` (a uniform branch), so the day look and cost are unchanged.
global uniform float night_darkness;

// A floodlit facade's warm wash: walls lit from ground uplights, brightest at the foot and fading up; tops and roofs catch a little.
// n: world normal, h: metres above the landmark's foot. Multiply by the albedo and night_darkness.
vec3 night_flood(vec3 n, float h) {
	float wall = 1.0 - smoothstep(0.35, 0.85, n.y);
	float rise = mix(1.0, 0.42, smoothstep(1.5, 38.0, h)) * smoothstep(-0.5, 0.6, h);
	return vec3(1.0, 0.70, 0.40) * 1.15 * (0.18 + 0.82 * wall) * rise;
}

float night_hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// A lit window's light: warm or cool white interior, brighter at the ceiling, and now and then a worker's dark figure (head and
// shoulders) against it. u: the pane's own coordinates, -1..1 across and up; id: the window's cell (stable per window); share: the
// chance it is lit; sharp: 1 near, 0 where the window grid is sub-pixel (there the lit share is averaged, so nothing sparkles).
vec3 night_window(vec2 u, vec2 id, float share, float sharp) {
	float r = night_hash(id);
	float lit = mix(share, step(r, share), sharp);
	float r2 = night_hash(id + vec2(17.3, 5.1));
	vec3 tone = r2 < 0.58 ? vec3(1.0, 0.66, 0.34) : r2 < 0.86 ? vec3(0.80, 0.86, 1.0) : vec3(1.0, 0.84, 0.62);
	float ceiling = 0.55 + 0.45 * smoothstep(-1.0, 1.0, u.y);
	// a worker: one in three lit windows, standing or seated somewhere across the pane
	float fx = (night_hash(id + vec2(3.7, 9.2)) - 0.5) * 0.9;
	float seated = step(0.5, night_hash(id + vec2(8.1, 1.3))) * 0.35;
	vec2 hd = (u - vec2(fx, 0.02 - seated)) / vec2(0.17, 0.14);
	float head = 1.0 - smoothstep(0.85, 1.15, length(hd));
	vec2 tb = abs(u - vec2(fx, -0.72 - seated)) - vec2(0.30, 0.52);
	float torso = 1.0 - smoothstep(-0.04, 0.04, length(max(tb + vec2(0.1), 0.0)) - 0.1 + min(max(tb.x, tb.y), 0.0));
	float figure = max(head, torso) * step(night_hash(id + vec2(2.9, 7.7)), 0.34) * sharp;
	// some blinds half down
	float blind = step(0.78, night_hash(id + vec2(5.5, 3.3))) * smoothstep(0.32, 0.36, u.y) * 0.55;
	return tone * ceiling * lit * (1.0 - 0.9 * figure) * (1.0 - blind);
}
