shader_type sky;
// A cloud bank with turbulence at several scales. The same field lights the radiance map.
uniform vec3 zenith : source_color = vec3(0.231, 0.510, 0.902);
uniform vec3 horizon : source_color = vec3(0.624, 0.804, 0.984);
uniform vec3 warm : source_color = vec3(1.0, 0.831, 0.639);    // the horizon under the sun
uniform vec3 ground : source_color = vec3(0.42, 0.42, 0.38);   // below the horizon: the bounce the ambient light picks up
uniform float gradient_power = 0.43;                           // < 1 keeps the blue deep down toward the horizon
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
uniform float cloud_scale = 10.0;                              // horizontal cloud frequency
uniform vec2 cloud_seed = vec2(17.3, 4.1);
// Night (LightRig.Darkness 1): LIGHT0 is the moon, drawn as a pale disc with a faint mottle and no glow-pass halo, over stars
uniform bool moon = false;
uniform float stars : hint_range(0.0, 1.0) = 0.0;          // how many stars show (clouds and haze hide the rest)
uniform float ambient_desat : hint_range(0.0, 1.0) = 0.75;     // the radiance pass (ambient fill, reflections) sees a greyer sky

float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float hash(vec2 p) { return hash13(vec3(p, 0.573)); }
float vnoise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

float density(vec2 p) {
	p = p * vec2(0.13, 0.19) + cloud_seed;
	mat2 octave = mat2(vec2(1.64, 1.22), vec2(-1.22, 1.64));
	float d = 0.0, amplitude = 0.53;
	for (int i = 0; i < 6; i++) {
		d += amplitude * vnoise(p);
		p = octave * p + vec2(7.5, 2.4);
		amplitude *= 0.48;
	}
	return d;
}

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
		float field = density(p);
		float cut = 0.89 - 0.68 * cloud_cover;
		float thickness = smoothstep(cut - 0.055, cut + 0.15, field);
		float toward = density(p + sxz * 0.55);
		float edge = clamp(0.5 + 3.8 * (field - toward), 0.0, 1.0);
		float silver = pow(max(dot(d, sun), 0.0), 9.0) * (1.0 - thickness);
		vec3 cloud = mix(cloud_shade * 0.73, cloud_lit, clamp(edge + 0.34 - thickness * 0.32, 0.0, 1.0));
		cloud += sun_tint * silver * 0.55;
		cloud = mix(cloud, cloud * warm * 1.14, 0.26 * sunward);
		col = mix(col, cloud, smoothstep(0.01, 0.15, h) * smoothstep(0.0, 0.1, cloud_cover) * thickness);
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
