shader_type spatial;
#include "res://style/shaders/rich.gdshaderinc"
#include "res://style/shaders/night.gdshaderinc"

uniform sampler2D signs : filter_linear_mipmap, repeat_disable;
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;

varying flat vec4 variation;
varying flat float plain;   // wave G: the unit's other bays carry a plain fascia (sign rows 64-127: LondonFrontages.Looks)
varying vec3 world_p;
varying vec3 world_n;
varying float base_y;

void vertex() {
	variation = INSTANCE_CUSTOM;
	plain = step(1.0, variation.b);
	variation.b = fract(variation.b);
	// F3: about a third of the shop units have wound their awning in: its fabric folds away into the fascia (per unit: paint, sign).
	if (UV2.x > 0.145 && UV2.x < 0.17 && fract(variation.g * 7.31 + variation.b * 17.3) < 0.34) {
		VERTEX = vec3(0.0);
	}
	// Wave G: a shop window's display props stand in slots, each prop shown in some of three states (frontages.py Bay.shown: UV2.y =
	// code / 256, code = 1 + 8 * slot + a mask of its states). Each bay rolls a state per slot, so neighbouring windows seldom dress alike.
	if (UV2.y < 0.25 && abs(UV2.x - 0.72) > 0.01) {
		uint code = uint(UV2.y * 256.0 + 0.5) - 1u;
		uint h = (uint(variation.a * 255.0 + 0.5) + uint(variation.r * 255.0 + 0.5) * 256u) * 747796405u + (code / 8u) * 2891336453u;
		h = (h ^ (h >> 16u)) * 2246822519u;
		if ((((code % 8u) >> ((h >> 13u) % 3u)) & 1u) == 0u) {
			VERTEX = vec3(0.0);
		}
	}
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; rich_rel = world_p - CAMERA_POSITION_WORLD;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	base_y = MODEL_MATRIX[3].y; // the bay's foot
}

vec3 fascia(float id) {
	if (id < 1.0) return vec3(0.055, 0.13, 0.105);
	if (id < 2.0) return vec3(0.25, 0.058, 0.045);
	if (id < 3.0) return vec3(0.04, 0.10, 0.18);
	if (id < 4.0) return vec3(0.20, 0.14, 0.082);
	if (id < 5.0) return vec3(0.10, 0.10, 0.105);
	if (id < 6.0) return vec3(0.16, 0.077, 0.12);
	if (id < 7.0) return vec3(0.036, 0.125, 0.155);
	if (id < 8.0) return vec3(0.30, 0.15, 0.047);
	if (id < 9.0) return vec3(0.26, 0.085, 0.19);
	if (id < 10.0) return vec3(0.09, 0.17, 0.15);
	if (id < 11.0) return vec3(0.42, 0.30, 0.17);
	return vec3(0.36, 0.075, 0.052);
}

void fragment() {
	vec3 c = COLOR.rgb;
	float finish = UV2.x;
	vec3 dpdx = dFdx(rich_rel), dpdy = dFdy(rich_rel);
	bool rich = rich_on; // rich materials (rich.gdshaderinc)
	ROUGHNESS = 0.83;
	SPECULAR = 0.28;
	if (finish < 0.17) {
		c = fascia(floor(variation.g * 12.0));
		if (finish > 0.145 && fract(variation.g * 3.0) > 0.32) {
			float stripe = smoothstep(0.44, 0.56, fract((UV.x + 0.08) * mix(2.4, 4.8, variation.b)));
			c = mix(c, c * 0.48 + vec3(0.34), stripe * 0.74);
		}
		if (finish < 0.08 && plain < 0.5) {
			float row = floor(variation.b * 64.0);
			float ink = texture(signs, vec2(0.04 + UV.x * 0.92, (row + 0.10 + UV.y * 0.80) / 64.0)).r;
			c = mix(c, vec3(0.89, 0.76, 0.48), ink);
		}
	} else if (finish < 0.62) {
		bool brick = finish < 0.40;
		bool glazed = finish > .44 && finish < .50;
		vec3 n = abs(normalize(world_n));
		vec2 xy = n.y > 0.6 ? world_p.xz : vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
		float bond = floor(variation.r * 3.0) * 0.5;
		vec2 scale = brick ? mix(vec2(0.235, 0.076), vec2(0.282, 0.092), bond) : glazed ? vec2(.155,.155) : vec2(1.22, 0.53);
		vec2 course = xy / scale;
		float row = floor(course.y);
		if (!glazed) course.x += mod(row, 2.0) * 0.5;
		if (brick && bond > 0.74 && mod(row, 3.0) < .5) {
			course.x *= 1.71;
		}
		vec2 seam = abs(fract(course) - 0.5);
		float blend = 1.0 - smoothstep(0.08, 0.36, max(fwidth(course.x), fwidth(course.y)));
		float mortar = smoothstep(0.454, 0.499, max(seam.x, seam.y)) * blend;
		float grain = texture(detail, xy / 2.5).b - 0.5;
		float patch = texture(detail, (floor(course) + 0.5) / 61.0).g - 0.5;
		float face_tone = texture(detail, (floor(course) + vec2(37.5, 21.5)) / 19.0).r - 0.5;
		float edge_lip = smoothstep(.39, .475, fract(course.y)) * (1.0 - mortar) * blend;
		if (brick) {
			c *= mix(vec3(0.79, 0.88, 1.08), vec3(1.12, 1.04, 0.83), variation.r);
			c *= 1.0 + (.54 * patch + .31 * face_tone) * blend - edge_lip * .13;
			c = mix(c, c * 0.57 + vec3(0.125, 0.105, 0.08), mortar * 0.72);
		} else if (glazed) {
			float lip = smoothstep(.34, .47, max(seam.x, seam.y)) * blend;
			float tint = step(.58, variation.r) * (finish < .485 ? .43 : .15);
			c = mix(c, c * mix(vec3(.76, 1.12, .98), vec3(1.16, .91, .70), variation.r), tint);
			c = mix(c * (1.0 + face_tone * .22 - lip * .16), c * .55, mortar * .87);
			ROUGHNESS = .32 + .44 * mortar + grain * .15;
			SPECULAR = .45;
		} else {
			c = mix(c * mix(vec3(0.92, 0.94, 1.04), vec3(1.09, 1.02, 0.91), variation.r), c * 0.81, mortar * 0.43);
		}
		c *= 1.0 + grain * 0.27 + patch * 0.20 * blend;
		if (rich && !glazed) {
			// the scan's courses for the drawn ones: the tint without its mortar, then relief and weathering
			vec3 tint = COLOR.rgb * (brick ? mix(vec3(0.79, 0.88, 1.08), vec3(1.12, 1.04, 0.83), variation.r) : mix(vec3(0.92, 0.94, 1.04), vec3(1.09, 1.02, 0.91), variation.r));
			vec3 wn = normalize(world_n);
			Rich r = rich_layer(brick ? RICH_BRICK : RICH_STONE, rich_rel, wn, dpdx, dpdy, CAMERA_POSITION_WORLD, brick ? 1.0 : 1.35, tint * (1.0 + patch * 0.2), 1.0);
			c = rich_weather(r.albedo, world_p, wn, world_p.y - base_y, r.cavity, 1.0, 0.0, detail, 1.0);
			NORMAL = rich_view(VIEW_MATRIX, r.normal);
			ROUGHNESS = mix(0.66, 0.98, r.roughness);
		}
	} else if (finish < 0.91) {
		ROUGHNESS = rich ? 0.1 : 0.33;
		SPECULAR = rich ? 0.55 : 0.38;
		if (finish > .71 && finish < .73) {
			float window_seed = fract(variation.a + UV2.y * .83);
			float phase = TIME * .027 + window_seed * 31.0;
			float roll = mix(.45, .90, .5 + .5 * sin(phase));
			float sky = smoothstep(.06, .94, 1.0 - UV.y);
			c = mix(c * .60, c * 1.12, sky);
			float shade = 1.0 - smoothstep(roll - .026, roll + .026, UV.y);
			float stripe = (.82 + .18 * cos(UV.y * 87.0)) * (1.0 - smoothstep(.05,.18,fwidth(UV.y)));
			float curtains = 1.0 - smoothstep(.10,.19,min(UV.x,1.0-UV.x));
			if (window_seed > .62) c = mix(c, mix(vec3(.12,.077,.046),vec3(.29,.26,.18),stripe),shade * .65);
			if (window_seed < .30) c = mix(c, mix(vec3(.18,.16,.13),vec3(.28,.11,.08),variation.r),curtains * .62);
			float warm = smoothstep(.76,.94,window_seed) * (.8 + .2 * sin(phase * 2.7));
			EMISSION = vec3(.27,.105,.032) * warm * (.22 + .48 * shade);
			if (night_darkness > 0.0) { // night: the flats over the shops, a third lit (NightLights)
				vec3 room = night_window(UV * 2.0 - 1.0, floor(vec2(window_seed, variation.r) * 97.0), .34, 1.0 - smoothstep(.05, .25, fwidth(UV.y)));
				c = mix(c, c * .35, night_darkness);
				EMISSION += room * night_darkness * 1.4;
			}
		} else if (finish > 0.76) {
			vec3 tint = mix(vec3(0.72, 0.77, 1.1), vec3(1.12, 1.0, 0.76), variation.a);
			c *= tint;
			if (abs(finish - .848) < .004) {
				float spot = exp(-7.0 * length(vec2((UV.x - .49) * 1.1, UV.y - .19)));
				c *= .70 + .20 * (1.0 - UV.y) + spot * .28;
				// Posters and display backdrops are chosen per bay at load time.
				vec2 card = (UV - vec2(mix(.28, .68, variation.a), .49)) / vec2(.31, .49);
				float panel = 1.0 - smoothstep(.42, .49, max(abs(card.x), abs(card.y)));
				float illustration = smoothstep(.07, .13, length((card + vec2(.06, .05)) * vec2(.8, 1.15)));
				vec3 ink = mix(fascia(floor(variation.g * 12.0)) * 1.4, vec3(.82, .56, .26), illustration);
				if (variation.a > .46) c = mix(c, ink, panel * .82);
			}
			if (abs(finish - .877) < .004) {
				float panel = smoothstep(.38,.47,1.0-abs(UV.x-.50)*2.0);
				float light = .81 + .19 * sin(TIME * .20 + variation.a * 11.0);
				c *= .61 + .22 * panel + .25 * UV.y;
				EMISSION = c * (.30 + .18 * light + .25 * variation.a);
			} else {
				EMISSION = c * (finish > .86 ? .98 : .21 + .27 * variation.a);
			}
		} else {
			c = mix(c, mix(vec3(.16, .26, .38), vec3(.28, .31, .34), variation.r), 0.36) * (.88 + .31 * variation.a);
			// Broad interior tones stay visible after fine blind slats fade in the distance.
			float slat = world_p.y * 8.5;
			float blinds = (1.0 - smoothstep(.04, .20, fwidth(slat))) * smoothstep(.37, .53, fract(slat));
			if (variation.a > .78) c = mix(c, c * .67 + vec3(.11,.086,.061), .35 + .30 * blinds);
			if (variation.a < .16) c *= .72;
			if (night_darkness > 0.0) { // night: an office front's floors, half the bays lit (NightLights)
				vec3 n = abs(normalize(world_n));
				vec2 g = vec2((n.x > n.z ? world_p.z : world_p.x) / 1.6, (world_p.y - base_y) / 3.4);
				vec2 sharp = 1.0 - smoothstep(vec2(.08), vec2(.27), fwidth(g));
				vec3 room = night_window(fract(g) * 2.0 - 1.0, floor(g) + vec2(variation.r * 71.0, 0.0), .5, min(sharp.x, sharp.y));
				c = mix(c, c * .35, night_darkness);
				EMISSION = room * night_darkness * 1.5;
			}
		}
	} else if (abs(finish - .934) < .003) {
		float ruled = smoothstep(.38,.44,fract(UV.y * 8.0)) * (1.0 - smoothstep(.49,.54,fract(UV.y * 8.0)));
		float right = .78 - .19 * fract(floor(UV.y * 8.0) * .37 + variation.a);
		float mask = smoothstep(.13,.16,UV.x) * (1.0 - smoothstep(right,right+.033,UV.x));
		c = mix(c, vec3(.14,.08,.04),ruled * mask * .72);
	}
	ALBEDO = c;
	if (night_darkness > 0.0 && finish > 0.76 && finish < 0.91) EMISSION *= 1.0 + 1.1 * night_darkness; // shop windows lit for the night
}
