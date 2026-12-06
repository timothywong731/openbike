shader_type spatial;

uniform vec3 stone : source_color;
uniform sampler2D detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool paving = false;
uniform bool brick = false;
varying vec3 world_p;
varying vec3 world_normal;

void vertex() {
	world_p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 n = abs(normalize(world_normal));
	vec2 xy = vec2(n.x > n.z ? world_p.z : world_p.x, world_p.y);
	if (n.y > 0.6) { xy = world_p.xz; }
	vec2 tiles = xy / (paving ? vec2(0.94, 0.68) : brick ? vec2(0.229, 0.076) : vec2(1.65, 0.61));
	tiles.x += mod(floor(tiles.y), 2.0) * 0.5;
	vec2 seam = abs(fract(tiles) - 0.5);
	float joint = smoothstep(0.477, 0.499, max(seam.x, seam.y));
	float fade = 1.0 - smoothstep(0.016, 0.075, max(fwidth(tiles.x), fwidth(tiles.y)));
	float grain = texture(detail, xy / 3.2).b - 0.5;
	float variation = texture(detail, (floor(tiles) + 0.5) / 73.0).g - 0.5;
	ALBEDO = stone * COLOR.rgb * (1.0 + 0.16 * grain + 0.11 * variation - joint * fade * (brick ? 0.24 : 0.12));
	ROUGHNESS = 0.87 + grain * 0.16;
	SPECULAR = 0.22;
}
