shader_type spatial;
// Trees and planting (SceneryBuilder, PalaceDressing, Understorey): every mesh from tools/assets/trees.py and understorey.py carries
// its sway weight in the vertex colour's alpha, 0 up to 2 m and rising to 1 at the crown, a function of height alone, so trunk,
// branches and leaves bend together from the root and no crown slides off its trunk. The meshes are unit height, so the instance's
// (uniform) scale is the tree's height: the crown moves `amplitude` metres on a 14 m tree and with the square root of height otherwise,
// so a 4 m ornamental barely stirs and a 24 m plane moves a little more. Phase from the instance's world position, so neighbours differ.
// UV is the leaf mask (u = 1 on leaf faces, 0 on bark; v a phase per leaf cluster): each leaf cluster flutters a few centimetres on top
// of the sway, in its own time, and leaves let the low sun through (BACKLIGHT), so a crown seen against the light glows at its edges.
uniform vec3 albedo : source_color = vec3(1.0);   // the imported surface's albedo (SceneryBuilder copies it)
uniform vec2 wind_dir = vec2(0.8, -0.6);         // world xz the wind blows toward (SkyLife.Wind: from the south-west)
uniform float amplitude = 0.18;                  // metres at the top of a 14 m crown
uniform float speed = 1.4;
uniform float flutter = 0.035;                   // metres a leaf cluster trembles
uniform float translucency = 0.45;               // share of the leaf colour the sun lights from behind

// weather_wind: the weather's wind (LightRig.Wind, 1 = a breeze), set by RideLook: a gale bends the crowns further and faster
global uniform float weather_wind;
global uniform float weather_snow; // snow lies on the crowns' upward faces

uniform sampler2D foliage : filter_linear_mipmap, repeat_enable;
uniform sampler2D detail : filter_linear_mipmap, repeat_enable;
uniform int quality;
varying vec3 local_m;
varying float leaf;

void vertex() {
	local_m = VERTEX * vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	// Break up parallel streaks. A single rotation per cluster keeps the pattern continuous within it.
	float a = 6.283185 * UV.y * step(0.5, UV.x);
	local_m.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * local_m.xz;
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.11, 0.07));
	// world wind into model space: v * M is transpose(M) * v, the inverse rotation for a yaw and a uniform scale (times that scale)
	vec3 w = normalize((vec4(wind_dir.x, 0.0, wind_dir.y, 0.0) * MODEL_MATRIX).xyz);
	float wind = max(weather_wind, 0.0), pace = speed * mix(1.0, sqrt(max(wind, 1.0)), 0.6);
	float gust = (0.6 + 0.4 * sin(TIME * pace + ph) + 0.2 * sin(TIME * pace * 2.7 + ph * 1.7)) * wind;
	float height = length(MODEL_MATRIX[0].xyz);
	VERTEX.xz += w.xz * amplitude * sqrt(height / 14.0) * COLOR.a * gust / height; // world metres back into the unit mesh
	leaf = UV.x;
	if (leaf > 1.5) VERTEX.xz += w.xz * (0.025 * gust * COLOR.a);
	// the whole cluster shifts together (one direction from its phase): moving each vertex along its flat face's normal would open
	// cracks between the facets
	float tremble = sin(TIME * 5.3 + UV.y * 41.0 + ph * 3.0) * (0.5 + 0.5 * gust);
	vec3 shake = vec3(sin(UV.y * 19.0), 0.4, cos(UV.y * 19.0));
	VERTEX += shake * (flutter * min(leaf, 1.0) * COLOR.a * tremble / height);
}

void fragment() {
	ALBEDO = albedo * COLOR.rgb;
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	if (leaf > 1.5) {
		ALBEDO *= mix(vec3(0.65, 0.77, 0.86), vec3(1.09, 1.06, 0.90), smoothstep(0.0, 0.18, local_m.y));
	} else if (leaf > 0.5) {
		ALBEDO *= mix(vec3(0.56, 0.72, 0.97), vec3(0.89, 0.96, 0.88), smoothstep(-0.75, 0.85, up));
		if (quality > 0) {
			vec3 p = local_m;
			vec2 front = texture(foliage, vec2(p.x + p.z * 0.53, p.y + p.z * 0.46 - p.x * 0.30) / 3.6).rg;
			float light = front.x;
			if (quality >= 2) {
				vec2 back = texture(foliage, vec2(p.z - p.x * 0.74, p.y + p.x * 0.38) / 4.7).rg;
				// Lace at the outline and small gaps through the interior cast broken shadows.
				float edge = 1.0 - smoothstep(0.25, 0.85, dot(NORMAL, VIEW));
				if (front.g + 0.47 * back.g < 0.32 + 0.39 * edge) discard;
				light = mix(back.x * 0.67, front.x, front.g);
			}
			ALBEDO *= mix(vec3(0.45, 0.53, 0.72), vec3(1.89, 1.62, 1.10), light);
		}
	} else if (quality > 0) {
		vec2 grain = vec2(local_m.x + local_m.z * 0.79, local_m.y * 0.15);
		float ridge = texture(detail, grain * vec2(2.7, 0.92)).g;
		float crack = 1.0 - smoothstep(0.23, 0.44, ridge);
		ALBEDO *= 0.63 + texture(detail, grain * 0.76).r - crack * 0.39;
		if (quality >= 2) {
			vec3 axis = normalize(cross(NORMAL, vec3(0.1, 0.99, 0.001)) + vec3(0.0001));
			NORMAL = normalize(NORMAL + axis * (ridge - 0.5) * 0.61);
		}
	}
	ALBEDO = mix(ALBEDO, vec3(0.86, 0.88, 0.92), weather_snow * 0.75 * smoothstep(0.25, 0.75, up));
	ROUGHNESS = 1.0;
	BACKLIGHT = ALBEDO * translucency * min(leaf, 1.0);
}
