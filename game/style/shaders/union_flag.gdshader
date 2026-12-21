shader_type spatial;
render_mode cull_disabled;
global uniform float weather_wind;
varying float fold;
uniform bool barrier;
uniform bool flying;


uniform vec3 blue : source_color = vec3(0.02, 0.10, 0.33);
uniform vec3 white : source_color = vec3(0.80, 0.79, 0.76);
uniform vec3 red : source_color = vec3(0.62, 0.03, 0.08);

void vertex() {
	float phase = dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.61));
	float wind = clamp(weather_wind, 0.0, 3.0);
	float t = TIME * (1.3 + sqrt(wind) * 2.4);
	float gust = wind * (0.73 + 0.21 * sin(t * 0.29 + phase));
	if (flying) {
		// The hoist follows the inclined staff. UV.x runs from the hoist to the fly.
		float fly = UV.x;
		float a = 6.0 * fly + 2.0 * UV.y - t + phase;
		float b = 11.0 * fly + 4.0 * UV.y - 1.57 * t + phase;
		float ripple = 0.16 * sin(a) + 0.045 * sin(b);
		float lift = min(gust * 0.28, 0.7);
		VERTEX.x -= 0.25 * UV.y;
		VERTEX.z += 0.45 * fly * (lift * (0.55 + 0.45 * sin(a * 0.5 + phase)) + ripple * (0.34 + gust));
		VERTEX.y += fly * lift * 0.22 * sin(3.0 * UV.y - 1.1 * t + phase);
		NORMAL = normalize(vec3(-fly * (0.352 * cos(a) + 0.585 * cos(b)) * (0.34 + gust) / 4.0, fly * 0.11 * cos(3.0 * UV.y - 1.1 * t + phase), 1.0));
		fold = 0.94 + 0.06 * cos(b) * fly;
	} else {
		float drop = UV.y;
		float a = 7.7 * drop + UV.x * 2.2 - t + phase;
		float b = 13.0 * UV.x + 5.0 * drop - 1.57 * t + phase;
		float ripple = 0.16 * sin(a) + 0.045 * sin(b);
		float lift = min(gust * 0.32, 0.83);
		// The horizontal rail pins the entire top seam. A gust lifts the hem downwind.
		float curl = 0.035 * sin(24.0 * UV.x - 2.1 * t + phase) * drop * drop * gust;
		float blow = drop * (lift + ripple * (0.34 + gust)) + curl;
		VERTEX.z += barrier ? max(0.0, blow) * .19 : blow;
		VERTEX.y += drop * drop * lift * (0.36 + 0.08 * sin(a)) * (barrier ? .18 : 1.0);
		if (!barrier) VERTEX.x += drop * gust * .075 * sin(4.0 * drop + phase - t * .45);
		float slope = lift + (0.34 + gust) * (ripple + drop * (1.232 * cos(a) + 0.225 * cos(b)));
		NORMAL = normalize(vec3(-drop * (0.352*cos(a) + 0.585*cos(b)) * (0.34 + gust) / 1.48, slope / 2.96, 1.0));
		fold = 0.94 + 0.06 * cos(b) * drop;
	}
}

void fragment() {
	// Rotate the 2:1 flag artwork to hang vertically. Offset the red saltires in opposite halves.
	vec2 p = ((barrier || flying) ? UV : vec2(UV.y, 1.0 - UV.x)) - 0.5;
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
	vec2 edge = min(UV, vec2(1.0) - UV);
	float hem = 1.0 - smoothstep(0.009, 0.017, min(edge.x, edge.y));
	ALBEDO *= fold * (1.0 - 0.18 * hem);
	BACKLIGHT = ALBEDO * 0.29;
	ROUGHNESS = 0.92;
	SPECULAR = 0.1; // matte bunting: with the white below 0.8 the sunlit cloth stays under the bloom threshold
}
