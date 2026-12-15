shader_type spatial;

// 1.4 railways (RailwayDressing): the ballast's vertex colour, grit speckled by world position, rail dust browning the strips under the
// rails, and the sleepers as stripes where UV.y (metres across from a track's centre; 9 off any track) lies under one: UV.x is metres
// along the track from the line's start, the sleepers' own pitch and phase, so the near MultiMesh sleepers sit on their stripes and
// the far track keeps its rhythm. The stripes are box-filtered over the pixel: far off they settle to their mean share, no shimmer.

uniform float pitch = 0.65;
uniform float sleeper_half = 0.14;
uniform float sleeper_reach = 1.25;
uniform vec3 sleeper : source_color = vec3(0.56, 0.54, 0.5);
uniform vec3 dust : source_color = vec3(0.32, 0.22, 0.16);
varying vec3 world_p;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	float x = (UV.x - pitch * 0.5) / pitch;
	float fw = max(fwidth(x), 1e-4);
	float d = abs(x - round(x)) * pitch;
	float stripe = 1.0 - smoothstep(sleeper_half - fw * pitch, sleeper_half + fw * pitch, d);
	stripe = mix(stripe, 2.0 * sleeper_half / pitch, smoothstep(0.15, 0.5, fw));
	float across = abs(UV.y);
	stripe *= 1.0 - step(sleeper_reach, across);
	float rails = smoothstep(0.35, 0.55, across) * (1.0 - smoothstep(0.9, 1.1, across)) * (1.0 - step(5.0, across));
	float grit = hash(floor(world_p.xz * 9.0)) - 0.5;
	vec3 base = COLOR.rgb * (1.0 + 0.18 * grit);
	base = mix(base, dust, rails * 0.45);
	ALBEDO = mix(base, sleeper * COLOR.a, stripe);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
}
