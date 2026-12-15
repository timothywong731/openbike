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

varying float leaf;

void vertex() {
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.11, 0.07));
	// world wind into model space: v * M is transpose(M) * v, the inverse rotation for a yaw and a uniform scale (times that scale)
	vec3 w = normalize((vec4(wind_dir.x, 0.0, wind_dir.y, 0.0) * MODEL_MATRIX).xyz);
	float wind = max(weather_wind, 0.0), pace = speed * mix(1.0, sqrt(max(wind, 1.0)), 0.6);
	float gust = (0.6 + 0.4 * sin(TIME * pace + ph) + 0.2 * sin(TIME * pace * 2.7 + ph * 1.7)) * wind;
	float height = length(MODEL_MATRIX[0].xyz);
	VERTEX.xz += w.xz * amplitude * sqrt(height / 14.0) * COLOR.a * gust / height; // world metres back into the unit mesh
	leaf = UV.x;
	// the whole cluster shifts together (one direction from its phase): moving each vertex along its flat face's normal would open
	// cracks between the facets
	float tremble = sin(TIME * 5.3 + UV.y * 41.0 + ph * 3.0) * (0.5 + 0.5 * gust);
	vec3 shake = vec3(sin(UV.y * 19.0), 0.4, cos(UV.y * 19.0));
	VERTEX += shake * (flutter * leaf * COLOR.a * tremble / height);
}

void fragment() {
	ALBEDO = albedo * COLOR.rgb;
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	ALBEDO = mix(ALBEDO, vec3(0.86, 0.88, 0.92), weather_snow * 0.75 * smoothstep(0.25, 0.75, up));
	ROUGHNESS = 1.0;
	BACKLIGHT = ALBEDO * translucency * leaf;
}
