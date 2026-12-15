shader_type spatial;
// The rich-materials pilot's finish for a landmark's vertex-coloured surfaces (London Finish, London Glazing, Heritage Window, Slate,
// Iron): HeritageDressing.StoneFinish swaps it in for the glTF material inside the pilot corridor. The vertex colour (albedo x the
// script's occlusion, linear) picks the surface class and tints its tile (rich.gdshaderinc); outside rich_box it draws as the glTF
// material did.
#include "res://style/shaders/rich.gdshaderinc"

uniform float roughness = 0.81;
uniform float metallic = 0.06;
uniform float specular = 0.5;
uniform bool glazing = false;
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 world_p;
varying vec3 world_n;
varying float base_y;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	base_y = MODEL_MATRIX[3].y; // a landmark's pivot is the foot of its footprint (art bible section 6)
}

void fragment() {
	vec3 c = COLOR.rgb;
	float rough = roughness, metal = metallic, spec = specular;
	vec3 dpdx = dFdx(world_p), dpdy = dFdy(world_p);
	if (rich_in(world_p)) {
		vec3 n = normalize(world_n);
		float h = world_p.y - base_y;
		int k = rich_class(c, n, glazing);
		if (k == RICH_STONE && n.y > 0.9 && h < 1.0) k = RICH_PAVING; // a landmark's own forecourt or steps
		float cavity = 1.0;
		vec3 nn = n;
		if (k >= 0) {
			// stone keeps its ashlar courses a third larger than the scan's (Portland's 600 mm rises); roofs and brick at their size
			Rich r = rich_layer(k, world_p, n, dpdx, dpdy, CAMERA_POSITION_WORLD, k == RICH_STONE ? 1.35 : 1.0, c, k == RICH_METAL ? 0.6 : 1.0);
			c = mix(c, r.albedo, k == RICH_STONE ? 0.8 : 0.9);
			nn = r.normal;
			cavity = r.cavity;
			rough = mix(0.62, 0.98, r.roughness);
			if (k == RICH_METAL) { rough = mix(0.38, 0.7, r.roughness); metal = 0.35; spec = 0.5; }
			if (k == RICH_SLATE) { rough = mix(0.45, 0.85, r.roughness); spec = 0.4; }
		} else if (k == RICH_GLASS) {
			rough = 0.09; spec = 0.6; metal = 0.0;
		} else if (k == RICH_GILT) {
			rough = 0.28; metal = 0.85; spec = 0.5;
		}
		if (k != RICH_GLASS) c = rich_weather(c, world_p, n, h, cavity, 1.0, 0.0, detail, k == RICH_GILT ? 0.3 : 1.0);
		NORMAL = rich_view(VIEW_MATRIX, nn);
	}
	ALBEDO = c;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = spec;
}
