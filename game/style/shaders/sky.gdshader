shader_type sky;
// OpenBike's painted sky (RideLook.cs fills the uniforms from the time of day's LightRig): a zenith-to-horizon gradient that warms toward the
// sun's side of the horizon, a sun disc with an HDR halo for the glow pass, and a layer of faceted low-poly clouds. The clouds are made of
// Voronoi cells on a dome over the camera: a cell is one flat facet, in the cloud when a broad noise field is above the cover threshold at
// its centre (so outlines are polygons), shaded from where it sits on its cloud (top or belly, toward or away from the sun) with a little
// per-facet jitter, so they read as modelled, not painted. No TIME: the sky (and its radiance for the ambient light) is computed once.

uniform vec3 zenith : source_color = vec3(0.231, 0.510, 0.902);
uniform vec3 horizon : source_color = vec3(0.624, 0.804, 0.984);
uniform vec3 warm : source_color = vec3(1.0, 0.831, 0.639);    // the horizon under the sun
uniform vec3 ground : source_color = vec3(0.42, 0.42, 0.38);   // below the horizon: the bounce the ambient light picks up
uniform float gradient_power = 0.55;                           // < 1 keeps the blue deep down toward the horizon
uniform float warm_spread = 2.5;                               // how far round from the sun the warm band reaches (higher = tighter)
uniform float warm_height = 5.0;                               // how fast it fades with height
uniform vec3 sun_tint : source_color = vec3(1.0, 0.86, 0.66);
uniform float sun_size = 0.022;                                // disc radius, radians
uniform float sun_energy = 30.0;                               // disc brightness (HDR: the glow pass blooms it)
uniform float halo_energy = 0.5;
uniform float halo_falloff = 14.0;
uniform bool sun_disc = true;
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.953, 0.918);
uniform vec3 cloud_shade : source_color = vec3(0.788, 0.765, 0.863);
uniform float cloud_cover : hint_range(0.0, 1.0) = 0.4;
uniform float cloud_scale = 10.0;                              // facets per unit of the dome (dome())
uniform vec2 cloud_seed = vec2(17.3, 4.1);
// Night (LightRig.Darkness 1): LIGHT0 is the moon, drawn as a pale disc with a faint mottle and no glow-pass halo, over stars
uniform bool moon = false;
uniform float stars : hint_range(0.0, 1.0) = 0.0;          // how many stars show (clouds and haze hide the rest)
uniform float ambient_desat : hint_range(0.0, 1.0) = 0.75;     // the radiance pass (ambient fill, reflections) sees a greyer sky

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
vec2 hash2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }

float vnoise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

// the cloud field: broad puffs, drawn out east-west
float puff(vec2 q) {
	q += cloud_seed;
	return vnoise(q * vec2(0.11, 0.17)) * 0.72 + vnoise(q * 0.41) * 0.28;
}

vec2 cell_centre(vec2 cell) { return cell + 0.1 + hash2(cell) * 0.8; }

// the sky plane's coordinates of a direction: a dome, not a flat plane, so clouds near the horizon flatten without streaking
vec2 dome(vec3 d) { return d.xz / (max(d.y, 0.0) * 0.7 + 0.3) * cloud_scale; }

void sky() {
	vec3 d = EYEDIR;
	float h = max(d.y, 0.0);
	vec3 sun = LIGHT0_ENABLED ? LIGHT0_DIRECTION : vec3(0.0, 1.0, 0.0);
	vec2 sxz = length(sun.xz) > 1e-4 ? normalize(sun.xz) : vec2(0.0, 1.0);
	vec2 dxz = length(d.xz) > 1e-4 ? normalize(d.xz) : vec2(0.0, 1.0);
	float sunward = pow(max(dot(dxz, sxz), 0.0), warm_spread);

	vec3 col = mix(horizon, zenith, pow(h, gradient_power));
	col = mix(col, warm, sunward * exp(-h * warm_height));
	if (d.y < 0.0) col = mix(col, ground, smoothstep(0.0, 0.08, -d.y));

	if (stars > 0.0 && d.y > 0.0 && !AT_CUBEMAP_PASS) { // stars: one in some cells of a fine grid on the direction cube, fading to the horizon
		vec3 g = d * 260.0; vec3 cell = floor(g);
		float pick = hash13(cell);
		if (pick > 1.0 - 0.012 * stars) {
			vec3 at = cell + 0.5 + (vec3(hash13(cell + 1.7), hash13(cell + 5.3), hash13(cell + 9.1)) - 0.5) * 0.6;
			float r = length(g - at);
			float twinkle = 0.4 + 0.6 * hash13(cell + 13.9);
			col += vec3(0.85, 0.9, 1.0) * twinkle * (1.0 - smoothstep(0.12, 0.5, r)) * smoothstep(0.02, 0.25, d.y) * 1.6;
		}
	}

	if (d.y > 0.0 && cloud_cover > 0.0) {
		vec2 p = dome(d);
		vec2 ip = floor(p), fp = fract(p);
		vec2 mr = vec2(0.0), mc = vec2(0.0); float md = 8.0; // the nearest cell: this pixel's facet
		for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
			vec2 c = cell_centre(ip + vec2(float(i), float(j))) - ip; vec2 r = c - fp; float dd = dot(r, r);
			if (dd < md) { md = dd; mr = r; mc = ip + c; }
		}
		float border = 8.0; vec2 nc = mc; // distance to the facet's nearest edge, and the cell across it
		for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
			vec2 c = cell_centre(ip + vec2(float(i), float(j))) - ip; vec2 r = c - fp;
			if (dot(mr - r, mr - r) > 1e-5) { float b = dot(0.5 * (mr + r), normalize(r - mr)); if (b < border) { border = b; nc = ip + c; } }
		}
		float cut = 1.0 - cloud_cover * 0.6;
		float here = step(cut, puff(mc)), there = step(cut, puff(nc));
		float aa = max(length(fwidth(p)), 1e-4);
		float a = mix((here + there) * 0.5, here, smoothstep(0.0, aa, border)) * smoothstep(0.03, 0.16, d.y);
		if (a > 0.0) {
			float e = 0.6;
			vec2 gr = vec2(puff(mc + vec2(e, 0.0)) - puff(mc - vec2(e, 0.0)), puff(mc + vec2(0.0, e)) - puff(mc - vec2(0.0, e)));
			vec2 gn = length(gr) > 1e-5 ? normalize(gr) : vec2(0.0);
			vec2 radial = length(mc) > 1e-3 ? normalize(mc) : vec2(0.0);
			vec2 sp = dome(sun); vec2 away = length(mc - sp) > 1e-3 ? normalize(mc - sp) : vec2(0.0);
			float top = dot(gn, radial), sunside = dot(gn, away); // +1: the facet faces the zenith side / the sun
			float lit = clamp(0.55 + 0.28 * top + 0.3 * sunside + (hash(mc) - 0.5) * 0.3 - (puff(mc) - cut) * 0.6, 0.0, 1.0);
			vec3 c = mix(cloud_shade, cloud_lit, lit);
			c = mix(c, c * warm * 1.15, sunward * (1.0 - h) * 0.3); // warm rims on the sun's side
			col = mix(col, c, a);
		}
	}

	if (sun_disc && LIGHT0_ENABLED) {
		float ang = acos(clamp(dot(d, sun), -1.0, 1.0));
		col += sun_tint * halo_energy * exp(-ang * halo_falloff);
		float disc = 1.0 - smoothstep(sun_size * 0.85, sun_size, ang);
		if (moon) { // the moon: a pale disc, its maria a few darker blotches
			vec3 side = normalize(cross(sun, vec3(0.0, 1.0, 0.0) + vec3(1e-3, 0.0, 0.0))), up = cross(side, sun);
			vec2 m = vec2(dot(d, side), dot(d, up)) / sun_size;
			float maria = smoothstep(0.55, 0.75, vnoise(m * 2.3 + 5.0)) * 0.35;
			if (!AT_CUBEMAP_PASS) col = mix(col, vec3(0.92, 0.94, 1.0) * sun_energy * (1.0 - maria), disc);
		} else if (!AT_CUBEMAP_PASS) col += sun_tint * sun_energy * disc;
	}
	if (AT_CUBEMAP_PASS) col = mix(col, vec3(dot(col, vec3(0.2126, 0.7152, 0.0722))), ambient_desat);
	COLOR = col;
}
