shader_type spatial;

// Street props drawn as MultiMeshes (furniture 1.4, art bible section 3 "Paint and state slots"): the kit's own material (London Finish,
// Glazing, Lamp Glass: its constants copied in by StreetKit.Tinted, one shared material per kind) with each instance's paint, wear and
// states from INSTANCE_CUSTOM (StreetKit.Custom, Core PropVariation): rgb the slot-1 paint (linear); a an integer, exact in a float:
// bits 0-7 the states of state slots 0-3 (two bits each), 8-11 the wear (0-15 for 0-0.35), 12-23 the slot-2 paint as sRGB 4:4:4 (0:
// none, slot 1's: a band with no palette colour of its own takes the body's). The mesh's UV2 (tools/assets/_variation.py): x the paint slot (0 fixed, 0.25 slot 1, 0.5 slot 2, 0.75 slot 3: slot 3 is
// left as authored here), y the state code (1 + 8 slot + mask) / 256, a face whose bit for its slot's state is off collapsed (as
// frontages.gdshader does). A mesh with no UV2 reads (0, 0): fixed and always shown, as before.

global uniform float weather_wet;
uniform sampler2D detail : filter_linear_mipmap, repeat_enable;
uniform bool timber;
varying vec3 board;
varying vec3 position_m;
varying float wear;
uniform vec4 albedo : source_color = vec4(1.0);
uniform float roughness = 0.81;
uniform float metallic = 0.06;
uniform float specular = 0.5;
uniform vec4 emission : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_energy = 0.0;

vec3 srgb_to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void vertex() {
	board = VERTEX;
	position_m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	uint a = uint(INSTANCE_CUSTOM.a + 0.5);
	wear = float((a >> 8u) & 15u) / 15.0 * 0.35;
	if (UV2.y < 0.25) {
		uint code = uint(UV2.y * 256.0 + 0.5);
		if (code > 0u) {
			code -= 1u;
			uint slot = code >> 3u;
			uint state = slot < 4u ? (a >> (2u * slot)) & 3u : 0u;
			if ((((code & 7u) >> state) & 1u) == 0u) {
				VERTEX = vec3(0.0);
			}
		}
	}
	int paint = int(UV2.x * 4.0 + 0.5);
	if (paint == 1 || paint == 2) {
		vec3 tint = INSTANCE_CUSTOM.rgb;
		if (paint == 2) {
			uint c = (a >> 12u) & 4095u;
			tint = c == 0u ? INSTANCE_CUSTOM.rgb : srgb_to_linear(vec3(float(c & 15u), float((c >> 4u) & 15u), float(c >> 8u)) / 15.0);
		}
		COLOR.rgb *= tint * (1.0 - 0.25 * wear);
	}
}

void fragment() {
	ALBEDO = albedo.rgb * COLOR.rgb;
	vec3 p = position_m;
	vec2 grain = texture(detail, vec2(p.x + p.z * 0.74, p.y - p.z * 0.53) * 0.83).rg - 0.5;
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	float damp = weather_wet * smoothstep(-0.2, 0.6, up);
	float fleck = wear * smoothstep(0.18, 0.4, grain.x + grain.y * 0.5);
	ALBEDO = mix(ALBEDO, vec3(0.23, 0.19, 0.15), fleck);
	ALBEDO *= (1.0 + grain.x * 0.29) * (1.0 - 0.20 * damp) * mix(0.72, 1.0, smoothstep(-0.8, 0.2, up));
	ROUGHNESS = clamp(roughness + grain.y * 0.23 - damp * 0.4 - 0.1, 0.09, 1.0);
	METALLIC = metallic;
	// Follow the local axis of each bench, including its upright back slats. Leave the iron frame alone.
	if (timber && COLOR.r > COLOR.g * 1.24 && COLOR.g > COLOR.b * 1.12) {
		float across = board.z + board.y;
		vec2 knot = (vec2(board.x, across) - vec2(0.31, 0.59)) * vec2(6.0, 29.0);
		float ring = across * 420.0 + 1.6 * sin(7.5 * board.x + across * 14.0) + 10.0 * exp(-dot(knot, knot));
		float grain = sin(ring) * (1.0 - smoothstep(0.8, 3.2, fwidth(ring)));
		float streak = texture(detail, vec2(board.x * 0.76, across * 16.0)).g - 0.5;
		ALBEDO *= vec3(1.13, 1.02, 0.91) * (1.0 + 0.12 * grain + 0.52 * streak);
		ROUGHNESS = 0.54 + 0.18 * streak - 0.2 * damp;
		METALLIC = 0.0;
	}
	SPECULAR = specular;
	EMISSION = emission.rgb * emission_energy;
}
