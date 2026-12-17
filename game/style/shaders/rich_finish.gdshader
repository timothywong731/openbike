shader_type spatial;
// Rich materials' finish for vertex-coloured surfaces (RichMaterials.Finish): a landmark's London Finish, London Glazing, Heritage
// Window, Slate and Iron (HeritageDressing.StoneFinish), and the bridges, viaducts, cutting and retaining walls and flyovers merged from
// the urban kit (structure: RoadStructuresDressing, RailwayDressing, LevelsDressing). The vertex colour (albedo x the script's
// occlusion, linear) picks the surface class and tints its tile (rich.gdshaderinc); with rich_on off it draws as the glTF material did.
#include "res://style/shaders/rich.gdshaderinc"

uniform float roughness = 0.81;
uniform float metallic = 0.06;
uniform float specular = 0.5;
uniform bool glazing = false;
// a structure's pale grey faces are concrete (the asphalt scan's fine aggregate), not ashlar; its dark paint and steel keep their finish
uniform bool structure = false;
uniform bool local_front = false;
uniform bool flood = false; // a landmark's walls: floodlit at night (NightLights, HeritageDressing.StoneFinish)
#include "res://style/shaders/night.gdshaderinc"
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 world_p;
varying vec3 world_n;
varying float base_y;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; rich_rel = world_p - CAMERA_POSITION_WORLD;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	base_y = MODEL_MATRIX[3].y; // a landmark's pivot is the foot of its footprint (art bible section 6)
}

void fragment() {
	vec3 c = local_front ? pow(COLOR.rgb, vec3(2.2)) : COLOR.rgb;
	float rough = roughness, metal = metallic, spec = specular;
	vec3 dpdx = dFdx(rich_rel), dpdy = dFdy(rich_rel);
	if (rich_on) {
		vec3 n = normalize(world_n);
		float h = world_p.y - base_y;
		int k = local_front && UV.x < 8.0 ? int(round(UV.x)) : rich_class(c, n, glazing);
		if (structure && k < 0) k = RICH_NONE;
		bool concrete = structure && k == RICH_STONE && n.y <= 0.9;
		if (k == RICH_STONE && n.y > 0.9 && (structure || h < 1.0)) k = RICH_PAVING; // a bridge's footway, a landmark's forecourt or steps
		if (concrete) k = RICH_ASPHALT;
		float cavity = 1.0;
		vec3 nn = n;
		if (k >= 0) {
			// stone keeps its ashlar courses a third larger than the scan's (Portland's 600 mm rises); roofs and brick at their size
			Rich r = rich_layer(k, rich_rel, n, dpdx, dpdy, CAMERA_POSITION_WORLD, k == RICH_STONE ? 1.35 : 1.0, c, k == RICH_METAL ? 0.6 : 1.0);
			c = mix(c, r.albedo, concrete ? 0.45 : k == RICH_STONE ? 0.8 : 0.9);
			nn = r.normal;
			if (concrete) {
				// Formwork joints and paired tie holes on cast concrete. Detail follows the plane of the wall.
				vec3 axis = rich_t(n);
				vec2 metre = vec2(dot(world_p, axis), world_p.y);
				vec2 panel = fract(metre / vec2(2.4, 1.2));
				vec2 d = abs(panel - 0.5) * vec2(2.4, 1.2);
				float seam = min(1.2 - d.x, 0.6 - d.y);
				float hole = length(d - vec2(0.86, 0.36));
				float aa = max(length(dpdx), length(dpdy));
				float close = 1.0 - smoothstep(0.02, 0.10, aa);
				float joint = 1.0 - smoothstep(0.001, 0.006 + aa, seam);
				float tie = 1.0 - smoothstep(0.011, 0.019 + aa, hole);
				c *= 1.0 - close * (0.28 * joint + 0.64 * tie);
			}
			cavity = r.cavity;
			rough = mix(0.62, 0.98, r.roughness);
			if (k == RICH_METAL) { rough = mix(0.38, 0.7, r.roughness); metal = 0.35; spec = 0.5; }
			if (k == RICH_SLATE) { rough = mix(0.45, 0.85, r.roughness); spec = 0.4; }
		} else if (k == RICH_GLASS) {
			rough = 0.09; spec = 0.6; metal = 0.0;
		} else if (k == RICH_GILT) {
			rough = 0.28; metal = 0.85; spec = 0.5;
		}
		if (k != RICH_GLASS && k != RICH_NONE) c = rich_weather(c, world_p, n, h, cavity, 1.0, 0.0, detail, k == RICH_GILT ? 0.3 : 1.0);
		NORMAL = rich_view(VIEW_MATRIX, nn);
	}
	ALBEDO = c;
	if (night_darkness > 0.0 && flood) {
		if (!glazing) EMISSION = c * night_flood(normalize(world_n), world_p.y - base_y) * night_darkness * 0.75;
		else { // a landmark's windows: about a third lit warm, a window (a 2.4 by 3.6 m cell) at a time
			vec3 cell = floor(world_p / vec3(2.4, 3.6, 2.4));
			float lit = step(night_hash(cell.xz + cell.y * vec2(7.1, 3.3)), 0.33);
			EMISSION = vec3(1.0, 0.68, 0.36) * lit * night_darkness * 1.3;
		}
	}
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
}
