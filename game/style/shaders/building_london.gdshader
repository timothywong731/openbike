shader_type spatial;
#include "res://style/shaders/rich.gdshaderinc"
#include "res://style/shaders/night.gdshaderinc"

uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 world_p;
varying vec3 world_n;
varying flat vec3 finish;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; rich_rel = world_p - CAMERA_POSITION_WORLD;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	finish = COLOR.rgb;
}

// A window's share of its unit cell, per axis: sharp edges near, and where an axis has too many bays to the pixel (far off, or a wall
// seen edge-on) its mean cover. Wave G: windows faded to bare wall there, so a side wall seen along a street read flat and bright.
float rect_mask(vec2 p, vec2 radius, vec2 aa, vec2 sharp) {
	vec2 edge = mix(min(2.0 * radius, vec2(1.0)), 1.0 - smoothstep(radius - aa, radius + aa, abs(p)), sharp);
	return edge.x * edge.y;
}

vec3 wall_colour(int family, float seed) {
	if (family == 0 || family == 7) return mix(vec3(.20,.139,.081), vec3(.43,.34,.21), seed);
	if (family == 1 || family == 9) return mix(vec3(.22,.082,.048), vec3(.41,.174,.103), seed);
	if (family == 2) return mix(vec3(.22,.125,.079), vec3(.38,.31,.215), seed);
	if (family == 3) return mix(vec3(.58,.50,.40), vec3(.74,.69,.60), seed);
	if (family == 4) return mix(vec3(.43,.355,.27), vec3(.64,.58,.47), seed);
	if (family == 5) return mix(vec3(.28,.29,.29), vec3(.57,.53,.45), seed);
	if (family == 6) return mix(vec3(.13,.16,.18), vec3(.31,.34,.33), seed);
	return mix(vec3(.18,.20,.14), vec3(.38,.35,.27), seed);
}

void fragment() {
	int family = int(floor(finish.g * 16.0));
	float seed = finish.r;
	bool fine_brick = family <= 2 || family == 7 || family == 9;
	bool classical = family == 3 || family == 4;
	float grain = texture(detail, world_p.xz / 4.0 + vec2(world_p.y * .17)).b - .5;
	vec3 c = wall_colour(family, seed);
	float rough = .83;
	float occlusion = 1.0;
	// rich materials (rich.gdshaderinc): scanned brick, ashlar, render, concrete and slate for the drawn courses; rain stains sills, copings
	vec3 dpdx = dFdx(rich_rel), dpdy = dFdy(rich_rel);
	bool rich = rich_on;
	vec3 n = normalize(world_n), rn = n;
	float cavity = 1.0, drip = 0.0, foot_h = 99.0, glass_share = 0.0;
	vec3 night = vec3(0.0);

	if (world_n.y > .025) {
		vec3 slate = mix(vec3(.11,.12,.143), vec3(.22,.22,.21), seed);
		float seam = sin(world_p.z * 16.0 + cos(world_p.x * 9.0) * .9) * .028;
		c = mix(slate, c * .61, family == 5 || family == 6 ? .65 : .16) * (1.0 + .22 * grain + seam);
		if (rich) {
			Rich r = rich_layer(RICH_SLATE, rich_rel, n, dpdx, dpdy, CAMERA_POSITION_WORLD, 1.0, c * (1.0 - .22 * grain - seam), 1.0);
			c = r.albedo; rn = r.normal; cavity = r.cavity; rough = mix(.45, .85, r.roughness);
		}
	} else {
		float h = UV.y - 1.5;
		foot_h = h;
		float total = max(1.0, finish.b * 100.0 - 1.5);
		float first = total < 5.0 ? total : clamp(2.65 + seed * .6 + (classical ? .65 : 0.0), 2.5, total * .61);
		float floors = max(1.0, round((total - first) / (3.15 + seed * .35 + (classical ? .28 : 0.0))));
		float upper = max(.9, (total - first) / floors);
		float base_floor = 1.0 - step(first, h);
		float level = h < first ? h / first : 1.0 + (h - first) / upper;
		vec2 grid = vec2(UV.x, level);
		vec2 cell = fract(grid);
		vec2 aa = clamp(fwidth(grid), vec2(.001), vec2(.27));
		vec2 sharp = 1.0 - smoothstep(vec2(.08), vec2(.27), aa);
		float distance_fade = min(sharp.x, sharp.y);
		float horizontal = abs(world_n.x) > abs(world_n.z) ? world_p.z : world_p.x;
		vec2 bond = vec2(horizontal, world_p.y) / (fine_brick ? vec2(.224,.076) : vec2(.98,.52));
		bond.x += mod(floor(bond.y), 2.0) * .5;
		vec2 joint = abs(fract(bond) - .5);
		float mortar = smoothstep(.468,.498,max(joint.x,joint.y))
			* (1.0 - smoothstep(.055,.25,max(fwidth(bond.x),fwidth(bond.y))));
		float stone_tone = texture(detail, (floor(bond) + vec2(19.2,46.6)) / 61.0).g - .5;
		if (rich && family != 6) {
			// brick: the stock-brick scan (red brick takes it tinted); stone and modern stone: ashlar; stucco (3): the ashlar it is lined as,
			// faint under its smooth render; service blocks (8): concrete, the asphalt scan's fine aggregate faint. Glass curtain (6): no tile.
			int k = fine_brick ? RICH_BRICK : family == 8 ? RICH_ASPHALT : RICH_STONE;
			float share = family == 3 ? .35 : family == 8 ? .45 : 1.0;
			Rich r = rich_layer(k, rich_rel, n, dpdx, dpdy, CAMERA_POSITION_WORLD, k == RICH_STONE ? 1.35 : 1.0, c, family == 3 ? .4 : family == 5 || family == 8 ? .6 : 1.0);
			c = mix(c, r.albedo, share); rn = normalize(mix(n, r.normal, share)); cavity = mix(1.0, r.cavity, share); rough = mix(.66, .98, r.roughness);
		} else {
			c *= 1.0 + .19 * grain + (fine_brick ? .33 : .17) * stone_tone * distance_fade;
			c = mix(c, c * .66 + (fine_brick ? vec3(.087,.073,.055) : vec3(.02)), mortar * .54);
		}
		vec3 trim = mix(c * 1.27 + vec3(.032,.026,.018), vec3(.62,.54,.43), classical ? .53 : .18);
		float footing = 1.0 - smoothstep(.37,.54,h);
		c = mix(c, mix(c * .76, trim, .23), footing);
		if (classical || family == 5 || family == 2) {
			float base_course = smoothstep(first - .29, first - .22, h) * (1.0 - smoothstep(first - .025, first + .07, h));
			float cornice = smoothstep(total - .48, total - .41, h) * (1.0 - smoothstep(total - .19, total - .125, h));
			float pilaster = (1.0 - smoothstep(.042,.073,min(cell.x, 1.0-cell.x))) * (1.0-base_floor);
			c = mix(c, trim, max(max(base_course, cornice), pilaster * (classical ? .44 : .15)));
			occlusion *= 1.0 - .20 * smoothstep(.08,.18,total-h) * (1.0-smoothstep(.35,.68,total-h));
		}

		// Inset glass, shadow at the head, projecting stone sills and individual sash bars.
		float bay_seed = fract(sin(dot(floor(grid) + vec2(seed*97.0), vec2(19.7,51.3))) * 715.3);
		float wide = family == 6 || (family == 5 && seed > .54) ? .34 : .218 + seed * .028;
		float tall = classical ? .292 : .252 + seed * .036;
		if (family == 7) { wide = mix(.21, .385, base_floor); tall = mix(.237, .354, base_floor); }
		if (family == 9) { wide = .29; tall = .235; }
		vec2 w = cell - vec2(.5, family == 7 && base_floor > .5 ? .47 : .57);
		float arch = 0.0;
		if (classical || family == 1 || family == 9) {
			arch = clamp((w.x * w.x) / (wide * wide),0.0,1.3) * .12 * smoothstep(.055,.22,w.y);
		}
		vec2 window_p = vec2(w.x,w.y+arch);
		float rows = smoothstep(.18,.41,h) * step(h,total-.16);
		float show = rows;
		if (family == 8) show *= (seed < .26 ? .26 : 0.0);
		vec2 size = vec2(wide, tall);
		float reveal = rect_mask(window_p - vec2(.010,-.022), size + vec2(.047,.054), aa, sharp) * show;
		float jamb = rect_mask(window_p, size + vec2(.025,.034), aa, sharp) * show;
		float pane = rect_mask(window_p,size,aa,sharp) * show;
		float high = smoothstep(-.13,.14,w.y);
		vec3 glass = mix(vec3(.070,.105,.127), vec3(.158,.219,.268), high * .70 + bay_seed * .30);
		if (base_floor > .5 && family == 7) glass = mix(vec3(.05,.101,.083), vec3(.159,.113,.057), seed);
		float vertical = min(abs(w.x), family == 9 ? abs(abs(w.x)-.12) : 1.0);
		float bar = (1.0-smoothstep(.013,.027+aa.x,vertical)) * sharp.x;
		bar = max(bar,(1.0-smoothstep(.012,.026+aa.y,abs(w.y-.015))) * sharp.y);
		vec3 sash = mix(trim, c * .62, (family == 6 || family == 7) ? .85 : .20);
		float ledge = rect_mask(w + vec2(0.0,tall+.042), vec2(wide+.058,.023), aa, sharp) * show;
		c = mix(c, c * .66, reveal);
		c = mix(c, trim * .82, jamb);
		c = mix(c, mix(glass, sash, bar * .78), pane);
		c = mix(c, trim * 1.10, ledge);
		rough = mix(rich ? rough : .87, rich ? .1 : .41, pane);
		rn = normalize(mix(rn, n, max(pane, jamb)));
		glass_share = pane;
		// Night: offices (glass, modern stone, the City's stone) keep many windows lit, homes fewer (NightLights; nothing by day)
		if (night_darkness > 0.0 && pane > 0.0) {
			float share = family == 6 ? .62 : family == 5 ? .52 : family == 4 ? .40 : family == 8 ? .30 : .24;
			vec3 room = night_window(window_p / size, floor(grid) + vec2(seed * 97.0, seed * 31.0), share, distance_fade);
			night = room * pane * (family == 6 || family == 5 ? 1.25 : 1.0);
			c = mix(c, c * .35, pane * night_darkness); // the glass's day reflection goes; the room's light shows instead
		}
		drip = show * (1.0 - smoothstep(wide * .55, wide, abs(w.x))) * smoothstep(-tall - .55, -tall - .08, w.y) * step(w.y, -tall - .08);
		drip = max(drip, 1.0 - smoothstep(.3, 1.8, total - h)); // and under the coping, the parapet's top
		occlusion *= mix(1.0,.76,footing * .55 + reveal * .45);
	}
	if (rich) {
		c = mix(rich_weather(c, world_p, n, foot_h, cavity, 1.0, drip, detail, 1.0), c, glass_share);
		NORMAL = rich_view(VIEW_MATRIX, rn);
	}
	ALBEDO = c;
	if (night_darkness > 0.0) EMISSION = night * night_darkness * 1.6;
	ROUGHNESS = rough;
	SPECULAR = rich ? .3 : .23;
	AO = occlusion;
	AO_LIGHT_AFFECT = .48;
}
