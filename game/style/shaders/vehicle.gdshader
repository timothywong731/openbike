shader_type spatial;

global uniform float weather_wet;
global uniform float night_darkness;
uniform sampler2D palette : source_color, filter_linear, repeat_disable;
uniform bool painted;
uniform bool wheel;
varying vec3 local;
varying vec3 panel;
varying flat int variant;
varying float plate;
void vertex() {
	variant = INSTANCE_ID;
	// Isolate the kit's raised plate mesh before the body transform changes its height.
	plate = abs(VERTEX.x) < 0.18 && abs(VERTEX.z) > 1.0 && VERTEX.y < 0.42 ? 1.0 : 0.0;
	local = VERTEX;
	panel = abs(NORMAL);
}

void fragment() {
	// The car kit uses a 16 by 4 palette. The London bus and taxi use vertex colours, including blue-black glass.
	ivec2 cell = ivec2(UV * vec2(16.0, 4.0));
	vec3 c = painted ? COLOR.rgb : texture(palette, UV).rgb;
	bool glass = painted ? c.b > c.r * 1.65 && c.b < 0.075 : cell == ivec2(1, 3);
	bool rubber = painted ? wheel && c.r < 0.045 : cell == ivec2(5, 2);
	bool alloy = !painted && cell == ivec2(11, 2);
	float close = 1.0 - smoothstep(14.0, 40.0, length(VERTEX));
	float height = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	// Use a stable paint per instance so a parked row can share one mesh and moving cars keep their colour.
	if (!painted && cell.y == 1) {
		int finish = (variant * 5 + cell.x) % 9;
		if (finish < 2) c = vec3(0.055, 0.068, 0.082);
		else if (finish < 4) c = vec3(0.36, 0.39, 0.42);
		else if (finish == 4) c = vec3(0.69, 0.71, 0.70);
		else if (finish == 5) c = vec3(0.029, 0.074, 0.14);
		else c = c * 0.48 + vec3(0.014);
	}
	if (glass) {
		float sky = smoothstep(-0.15, 0.9, (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).y);
		c = mix(vec3(0.012, 0.023, 0.036), vec3(0.095, 0.185, 0.265), sky);
		if (!painted) {
			float side = smoothstep(0.55, 0.95, panel.x);
			float post = (1.0 - smoothstep(0.024, 0.046, abs(local.z + 0.12))) * side;
			float seal = smoothstep(0.48, 0.55, abs(local.x)) * (1.0 - side);
			float tint = 0.78 + 0.33 * smoothstep(0.68, 1.10, local.y);
			float heater = local.z < 0.0 ? 0.09 * smoothstep(0.82, 1.0, cos(local.y * 115.0)) : 0.0;
			c *= tint * (1.0 - close * (0.82 * max(post, seal) + heater * (1.0 - side)));
		}
	} else if (rubber) {
		c *= 0.44;
	} else if (alloy && wheel) {
		float r = length(local.yz);
		float gap = smoothstep(0.048, 0.06, r) * (1.0 - smoothstep(0.145, 0.155, r));
		float spoke = cos(7.0 * atan(local.y, local.z + 0.00001) + 4.0 * r);
		c *= 1.0 - gap * 0.93 * smoothstep(-0.52, -0.25, spoke) * close;
	} else if (!painted && cell.y == 3 && (cell.x == 3 || cell.x == 5)) {
		float lens = 0.86 + 0.14 * cos(local.x * 144.0) * close;
		c *= lens;
		EMISSION = c * (cell.x == 5 ? 0.24 : 0.32) * (1.0 + 5.0 * night_darkness);
	} else if (!painted && !wheel && close > 0.0) {
		// Ribbed radiator, chrome waist trim and side door shuts in the car kit's +Z frame.
		if (panel.z > 0.85 && local.z > 0.94 && abs(local.x) < 0.31 && local.y > 0.36 && local.y < 0.54) {
			float slat = smoothstep(0.52, 0.93, cos(local.y * 153.0));
			c = mix(c, vec3(0.017, 0.021, 0.027) + 0.16 * slat, close);
		}
		if (panel.x > 0.8 && abs(local.z) < 0.65 && local.y > 0.22 && local.y < 0.65) {
			float gap = 1.0 - smoothstep(0.003, 0.011, abs(local.z + 0.12));
			float trim = 1.0 - smoothstep(0.007, 0.015, abs(local.y - 0.63));
			float handle = (1.0 - smoothstep(0.047, 0.059, abs(local.z + 0.026))) *
				(1.0 - smoothstep(0.009, 0.017, abs(local.y - 0.55)));
			c = mix(c * (1.0 - gap * close * 0.8), vec3(0.48, 0.52, 0.56), close * max(trim, handle));
		}
	}
	// White front and reflective yellow rear registration plates on the bumper.
	if (!painted && cell == ivec2(7, 2) && panel.z > 0.86 && plate > 0.999) {
		c = local.z < 0.0 ? vec3(0.89, 0.57, 0.035) : vec3(0.81);
		float ink = smoothstep(0.0, 0.52, cos(local.x * 138.0)) * (1.0 - smoothstep(0.10, 0.13, abs(local.x)));
		c *= 1.0 - ink * 0.88 * close;
	}
	ALBEDO = c * mix(0.68, 1.04, smoothstep(-0.7, 0.36, height));
	ROUGHNESS = (glass ? 0.105 : rubber ? 0.88 : 0.31) * (1.0 - 0.33 * weather_wet);
	METALLIC = alloy ? 0.78 : rubber || glass ? 0.0 : 0.24;
	SPECULAR = rubber ? 0.25 : 0.58;
	CLEARCOAT = rubber || alloy ? 0.0 : 0.58;
	CLEARCOAT_ROUGHNESS = 0.19;
}
