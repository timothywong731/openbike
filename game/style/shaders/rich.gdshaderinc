// Rich materials (docs/art/rich-materials-pilot.md, network-wide from 1.4): CC0 tiling scans (tools/assets/rich_textures.py) laid on
// each flat face in world space and tinted by the surface's own colour, with relief, roughness and light London weathering. rich_on is
// set by RichMaterials for the Graphics preset (Ultra; --rich-materials / --no-rich-materials override it); off, London draws as before.
global uniform bool rich_on;
// The fragment from the camera, set in each shader's vertex(): kilometres from the origin (Richmond, Canary Wharf) a world position
// interpolated in float loses the millimetre, so its screen derivatives, the face's frame and the tile went to per-pixel noise on walls.
varying vec3 rich_rel;
uniform sampler2DArray rich_albedo : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray rich_nrm : filter_linear_mipmap_anisotropic, repeat_enable;

// Layers of the two arrays (rich_textures.py SETS); the gloss classes below them draw no tile.
const int RICH_BRICK = 0, RICH_STONE = 1, RICH_SLATE = 2, RICH_METAL = 3, RICH_PAVING = 4, RICH_ASPHALT = 5;
const int RICH_NONE = -1, RICH_GLASS = -2, RICH_GILT = -3;
// Each scan's real width in metres (Poly Haven's dimensions): a brick course is 75 mm, a slate 250 mm, a flag 600 mm.
const float RICH_WIDTH[6] = float[](2.0, 3.0, 3.0, 2.0, 2.0, 2.08);
// Stylised, not photoreal: each layer's pattern and relief pushed (or held) so it reads at riding distance under the golden-hour sun,
// where a sunlit Portland face sits near white and a scan's own contrast washes out.
const float RICH_CONTRAST[6] = float[](1.28, 1.76, 1.42, 1.3, 1.53, 1.24);
const float RICH_RELIEF[6] = float[](1.52, 1.75, 1.34, 1.0, 1.35, 1.14);

// A face's frame: t level along the face, b up it (up the slope of a roof). Anything flatter than 25 degrees (ground, roads, flat roofs)
// is projected from above with one frame, so neighbouring ground triangles meet without a seam.
vec3 rich_t(vec3 n) { return abs(n.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : normalize(cross(vec3(0.0, 1.0, 0.0), n)); }
vec3 rich_b(vec3 n, vec3 t) { return abs(n.y) > 0.9 ? vec3(0.0, 0.0, -sign(n.y)) : cross(n, t); }

struct Rich { vec3 albedo; vec3 normal; float roughness; float cavity; };

// One layer's tile on a flat face, scale times its real size; rel: the fragment from the camera (rich_rel); n is the shading normal
// the relief tilts. The tile follows the face as drawn (the cross of dpdx and dpdy, dFdx and dFdy of rel taken in uniform control
// flow, turned to the camera), not n: a kerb or a footway edge whose normals point up still gets its own side's courses. The gradients follow the face too, so a facet edge (where the
// projection turns) picks no wrong mip. relief scales the normal map.
Rich rich_layer(int layer, vec3 rel, vec3 n, vec3 dpdx, vec3 dpdy, vec3 cam, float scale, vec3 tint, float relief) {
	vec3 f = cross(dpdx, dpdy);
	f = dot(f, f) > 1e-12 ? normalize(f) : n;
	f *= sign(1e-6 - dot(f, rel));
	// a wall whose shading normal agrees with the drawn face takes its frame from the normal, which is steady: the derivatives' cross
	// wobbles from pixel to pixel on a wall seen at a slant, and a wobbling frame scatters the courses into noise
	if (abs(f.y) < 0.9 && abs(dot(f, n)) > 0.9) f = n * sign(dot(f, n));
	vec3 t = rich_t(f), b = rich_b(f, t);
	float w = RICH_WIDTH[layer] * scale;
	// tile coordinates from the camera, plus the camera's own phase, so they stay small and exact far from the origin
	vec3 uvw = vec3(vec2(dot(rel, t), dot(rel, b)) / w + fract(vec2(dot(cam, t), dot(cam, b)) / w), float(layer));
	vec2 gx = vec2(dot(dpdx, t), dot(dpdx, b)) / w, gy = vec2(dot(dpdy, t), dot(dpdy, b)) / w;
	vec4 m = textureGrad(rich_nrm, uvw, gx, gy);
	vec2 xy = clamp((m.rg * 2.0 - 1.0) * relief * RICH_RELIEF[layer], -0.95, 0.95);
	vec3 tn = vec3(xy, sqrt(max(0.05, 1.0 - dot(xy, xy))));
	Rich r;
	r.albedo = tint * pow(textureGrad(rich_albedo, uvw, gx, gy).rgb * 2.0, vec3(RICH_CONTRAST[layer]));
	r.normal = normalize(n + t * tn.x + b * tn.y - f * (1.0 - tn.z)); // the face's tilt, laid on the shading normal
	r.roughness = m.b;
	r.cavity = m.a;
	return r;
}

// The surface class a linear vertex colour stands for, from the art bible's palette (section 2) as the landmark scripts author it:
// Portland and Anston stone, stock and red brick, slate and iron roof tiles, lead and copper, gilt, glass. n: the face's world normal.
int rich_class(vec3 linear_c, vec3 n, bool glazing) {
	vec3 c = pow(max(linear_c, vec3(0.0)), vec3(1.0 / 2.2));
	float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b));
	float s = hi > 0.0 ? (hi - lo) / hi : 0.0;
	float h = 0.0; // hue in degrees
	if (hi > lo) {
		if (hi == c.r) h = mod(60.0 * (c.g - c.b) / (hi - lo), 360.0);
		else if (hi == c.g) h = 60.0 * (c.b - c.r) / (hi - lo) + 120.0;
		else h = 60.0 * (c.r - c.g) / (hi - lo) + 240.0;
	}
	bool roof = n.y > 0.25;
	if (s > 0.7 && h > 30.0 && h < 60.0 && hi > 0.6) return RICH_GILT;
	if (glazing) return RICH_GLASS;
	if (hi < 0.34) return RICH_GLASS;                           // window recesses and dark glazing, cast iron
	if (h > 80.0 && h < 200.0 && s > 0.16) return RICH_METAL;   // copper's verdigris
	if (s < 0.16) return roof ? (hi < 0.56 ? RICH_SLATE : RICH_METAL) : RICH_STONE;
	if (s > 0.4 && h < 50.0) return RICH_BRICK;
	return RICH_STONE;
}

// Light London weathering on a lit colour c, London as it is today (the owner's 1.4 ruling: cleaned stone, no heavy soot runs): a
// little grime in the scan's cavities and the face's own baked occlusion, a faint splash-back over the first metre and a half, a shade
// under overhangs, faint broad blotches, and the rain's subtle staining under sills and copings, which the caller passes as streak (0..1
// where the drip falls) and the noise breaks into runs. h: metres above the building's foot. noise: the surface-detail tile (R grain,
// G broad, B mid).
vec3 rich_weather(vec3 c, vec3 p, vec3 n, float h, float cavity, float occlusion, float streak, sampler2D noise, float amount) {
	float wall = 1.0 - abs(n.y);
	float u = dot(p, rich_t(n));
	float broad = texture(noise, p.xz / 23.0 + vec2(p.y / 41.0)).g - 0.5;
	float runs = texture(noise, vec2(u / 7.0, p.y / 31.0)).b; // runs some 0.3 m wide, metres long
	float soot = (1.0 - cavity) * 0.3 + (1.0 - occlusion) * 0.6;
	soot += (1.0 - smoothstep(0.0, 1.6, h)) * 0.15;
	soot += max(-n.y, 0.0) * 0.25;
	soot += streak * smoothstep(0.35, 0.7, runs) * wall * 0.3;
	soot += broad * 0.12;
	soot = clamp(soot * amount, 0.0, 0.4);
	vec3 grime = vec3(dot(c, vec3(0.30, 0.55, 0.15))) * vec3(0.50, 0.465, 0.43);
	return mix(c, grime, soot) * (1.0 + max(n.y, 0.0) * 0.06 * amount);
}

// A world-space normal as the fragment's NORMAL (view space).
vec3 rich_view(mat4 view, vec3 n) { return normalize((view * vec4(n, 0.0)).xyz); }
