shader_type spatial;
#include "res://style/shaders/rich.gdshaderinc"
#include "res://style/shaders/night.gdshaderinc"

uniform vec3 stone : source_color;
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool paving = false;
uniform bool brick = false;
varying vec3 world_p;
varying vec3 world_normal;
varying float base_y;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; rich_rel = world_p - CAMERA_POSITION_WORLD;
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	base_y = MODEL_MATRIX[3].y;
}

void fragment() {
	vec3 dpdx = dFdx(rich_rel), dpdy = dFdy(rich_rel);
	if (rich_on) {
		// rich materials: the scan's courses replace the drawn joints (rich.gdshaderinc)
		vec3 wn = normalize(world_normal);
		int k = paving ? RICH_PAVING : brick ? RICH_BRICK : max(rich_class(stone * COLOR.rgb, wn, false), RICH_STONE); // roofs: slate, lead
		Rich r = rich_layer(k, rich_rel, wn, dpdx, dpdy, CAMERA_POSITION_WORLD, k == RICH_STONE ? 1.35 : 1.0, stone * COLOR.rgb, 1.0);
		ALBEDO = rich_weather(mix(stone * COLOR.rgb, r.albedo, 0.8), world_p, wn, world_p.y - base_y, r.cavity, 1.0, 0.0, detail, paving ? 0.6 : 1.0);
		NORMAL = rich_view(VIEW_MATRIX, r.normal);
		ROUGHNESS = mix(0.66, 0.98, r.roughness);
		SPECULAR = 0.3;
	} else {
		vec3 n = abs(normalize(world_normal));
		vec2 xy = vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
		if (n.y > 0.6) { xy = world_p.xz; }
		vec2 tiles = xy / (paving ? vec2(0.94, 0.68) : brick ? vec2(0.229, 0.076) : vec2(1.65, 0.61));
		tiles.x += mod(floor(tiles.y), 2.0) * 0.5;
		vec2 seam = abs(fract(tiles) - 0.5);
		float joint = smoothstep(0.477, 0.499, max(seam.x, seam.y));
		float fade = 1.0 - smoothstep(0.016, 0.075, max(fwidth(tiles.x), fwidth(tiles.y)));
		if (brick) {
			// 10 mm joints round 215 by 65 mm bricks, box-filtered over the pixel: the courses read down to about two pixels a course
			// (some 12 m off at 1080p) without shimmer, then settle to the joints' mean share of the wall
			vec2 fw = max(fwidth(tiles), vec2(1e-4));
			vec2 half_joint = vec2(0.022, 0.066);
			vec2 j = mix(smoothstep(0.5 - half_joint - fw, 0.5 - half_joint + fw, seam), 2.0 * half_joint, smoothstep(0.2, 0.5, fw));
			joint = max(j.x, j.y);
			fade = 1.0;
		}
		float grain = texture(detail, xy / 3.2).b - 0.5;
		float variation = texture(detail, (floor(tiles) + 0.5) / 73.0).g - 0.5;
		ALBEDO = stone * COLOR.rgb * (1.0 + 0.16 * grain + 0.11 * variation - joint * fade * (brick ? 0.24 : 0.12));
		ROUGHNESS = 0.87 + grain * 0.16;
		SPECULAR = 0.22;
	}
	// Night: the floodlights' warm wash up the walls from their feet (NightLights; nothing by day)
	if (night_darkness > 0.0 && !paving) {
		EMISSION = ALBEDO * night_flood(normalize(world_normal), world_p.y - base_y) * night_darkness;
	}
}
