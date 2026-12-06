shader_type spatial;

uniform sampler2D signs : filter_linear_mipmap, repeat_disable;
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;

varying flat vec4 variation;
varying vec3 world_p;
varying vec3 world_n;

void vertex() {
	variation = INSTANCE_CUSTOM;
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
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
	ROUGHNESS = 0.83;
	SPECULAR = 0.28;
	if (finish < 0.17) {
		c = fascia(floor(variation.g * 12.0));
		if (finish > 0.145 && fract(variation.g * 3.0) > 0.32) {
			float stripe = smoothstep(0.44, 0.56, fract((UV.x + 0.08) * mix(2.4, 4.8, variation.b)));
			c = mix(c, c * 0.48 + vec3(0.34), stripe * 0.74);
		}
		if (finish < 0.08) {
			float row = floor(variation.b * 32.0);
			float ink = texture(signs, vec2(0.04 + UV.x * 0.92, (row + 0.10 + UV.y * 0.80) / 32.0)).r;
			c = mix(c, vec3(0.89, 0.76, 0.48), ink);
		}
	} else if (finish < 0.62) {
		bool brick = finish < 0.40;
		vec3 n = abs(normalize(world_n));
		vec2 xy = n.y > 0.6 ? world_p.xz : vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
		float bond = floor(variation.r * 3.0) * 0.5;
		vec2 scale = brick ? mix(vec2(0.235, 0.076), vec2(0.282, 0.092), bond) : vec2(1.22, 0.53);
		vec2 course = xy / scale;
		float row = floor(course.y);
		course.x += mod(row, 2.0) * 0.5;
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
		} else {
			c = mix(c * mix(vec3(0.92, 0.94, 1.04), vec3(1.09, 1.02, 0.91), variation.r), c * 0.81, mortar * 0.43);
		}
		c *= 1.0 + grain * 0.27 + patch * 0.20 * blend;
	} else if (finish < 0.91) {
		ROUGHNESS = 0.33;
		SPECULAR = 0.38;
		if (finish > 0.76) {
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
			EMISSION = c * (finish > .86 ? .98 : .21 + .27 * variation.a);
		} else {
			c = mix(c, mix(vec3(.16, .26, .38), vec3(.28, .31, .34), variation.r), 0.36) * (.88 + .31 * variation.a);
			// Broad interior tones stay visible after fine blind slats fade in the distance.
			float slat = world_p.y * 8.5;
			float blinds = (1.0 - smoothstep(.04, .20, fwidth(slat))) * smoothstep(.37, .53, fract(slat));
			if (variation.a > .78) c = mix(c, c * .67 + vec3(.11,.086,.061), .35 + .30 * blinds);
			if (variation.a < .16) c *= .72;
		}
	}
	ALBEDO = c;
}
