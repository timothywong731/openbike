shader_type spatial;

// Street props drawn as MultiMeshes (furniture 1.4, art bible section 3 "Paint and state slots"): the kit's own material (London Finish,
// Glazing, Lamp Glass: its constants copied in by StreetKit.Tinted, one shared material per kind) with each instance's paint, wear and
// states from INSTANCE_CUSTOM (StreetKit.Custom, Core PropVariation): rgb the slot-1 paint (linear); a an integer, exact in a float:
// bits 0-7 the states of state slots 0-3 (two bits each), 8-11 the wear (0-15 for 0-0.35), 12-23 the slot-2 paint as sRGB 4:4:4 (0:
// none, slot 1's: a band with no palette colour of its own takes the body's). The mesh's UV2 (tools/assets/_variation.py): x the paint slot (0 fixed, 0.25 slot 1, 0.5 slot 2, 0.75 slot 3: slot 3 is
// left as authored here), y the state code (1 + 8 slot + mask) / 256, a face whose bit for its slot's state is off collapsed (as
// frontages.gdshader does). A mesh with no UV2 reads (0, 0): fixed and always shown, as before.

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
	uint a = uint(INSTANCE_CUSTOM.a + 0.5);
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
		float wear = float((a >> 8u) & 15u) / 15.0 * 0.35;
		COLOR.rgb *= tint * (1.0 - 0.25 * wear);
	}
}

void fragment() {
	ALBEDO = albedo.rgb * COLOR.rgb;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = specular;
	EMISSION = emission.rgb * emission_energy;
}
