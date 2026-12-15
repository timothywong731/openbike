shader_type spatial;
#include "res://style/shaders/rich.gdshaderinc"

// Regent's Park's Nash stucco (tools/assets/regents.py, RegentsDressing): the vertex colour is the finish, its alpha the class:
// 1 stucco lined as ashlar, 0.75 channelled rustication, 0.5 plain (slate, lead, shaded stucco, pots), 0 glass and cast iron.
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
// the art bible's landmark rule: a face square to the golden-hour sun clips at the table's #eadcc1, so the finish is scaled in linear light
uniform float scale : hint_range(0.5, 1.0) = 0.72;
varying vec3 world_p;
varying vec3 world_normal;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; rich_rel = world_p - CAMERA_POSITION_WORLD;
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 dpdx = dFdx(rich_rel), dpdy = dFdy(rich_rel);
	vec3 n = abs(normalize(world_normal));
	vec2 xy = vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
	if (n.y > 0.6) { xy = world_p.xz; }
	float lined = step(0.9, COLOR.a);
	float rustic = step(0.6, COLOR.a) * (1.0 - lined);
	float glossy = 1.0 - step(0.25, COLOR.a);
	vec2 tiles = xy / vec2(1.35, 0.45);
	tiles.x += mod(floor(tiles.y), 2.0) * 0.5;
	vec2 seam = abs(fract(tiles) - 0.5);
	float vertical = n.y > 0.6 ? 0.0 : 1.0;
	float ashlar = smoothstep(0.478, 0.499, max(seam.x, seam.y)) * lined * vertical;
	float channel = smoothstep(0.44, 0.5, abs(fract(world_p.y / 0.55) - 0.5)) * rustic * vertical;
	float fade = 1.0 - smoothstep(0.016, 0.075, max(fwidth(tiles.x), fwidth(tiles.y)));
	float grain = texture(detail, xy / 3.2).b - 0.5;
	float variation = texture(detail, (floor(tiles) + 0.5) / 73.0).g - 0.5;
	float tone = 1.0 + (0.1 * grain + 0.06 * variation) * (1.0 - glossy) - (ashlar * 0.09 + channel * 0.28) * fade;
	ALBEDO = COLOR.rgb * tone * scale;
	ROUGHNESS = mix(0.86 + grain * 0.12, 0.3, glossy);
	SPECULAR = mix(0.22, 0.5, glossy);
	if (rich_on && glossy < 0.5) {
		// rich materials: the stucco takes the ashlar scan faintly under its smooth render (its own lines and channels stay drawn);
		// slate and lead roofs their scans
		vec3 wn = normalize(world_normal);
		int k = max(rich_class(COLOR.rgb, wn, false), RICH_STONE);
		bool render = k == RICH_STONE;
		Rich r = rich_layer(k, rich_rel, wn, dpdx, dpdy, CAMERA_POSITION_WORLD, render ? 1.35 : 1.0, ALBEDO, render ? 0.4 : 1.0);
		float share = render ? 0.35 : 0.9;
		ALBEDO = rich_weather(mix(ALBEDO, r.albedo, share), world_p, wn, 99.0, mix(1.0, r.cavity, share), 1.0, 0.0, detail, 1.0);
		NORMAL = rich_view(VIEW_MATRIX, normalize(mix(wn, r.normal, share)));
	}
}
