shader_type spatial;
// Tree sway for the pack trees (SceneryBuilder): AssetLibrary loads them 1 unit tall with the feet at y = 0 and each MultiMesh instance
// scales that to the tree's height, so model-space y is the height fraction. The bend grows with its square (trunk base still, crown
// moves most) and is scaled by the instance like the tree. Phase from the instance's world position, so neighbours differ.
uniform vec3 albedo : source_color = vec3(1.0);   // the imported surface's albedo (SceneryBuilder copies it)
uniform vec2 wind_dir = vec2(0.8, -0.6);         // world xz the wind blows toward (SkyLife.Wind: from the south-west)
uniform float amplitude = 0.012;                 // at the crown, in tree heights (~0.15 m on a 12 m tree)
uniform float speed = 1.4;

void vertex() {
	float h = clamp(VERTEX.y, 0.0, 1.0);
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.11, 0.07));
	// world wind into model space: v * M is transpose(M) * v, the inverse rotation for a yaw and a uniform scale
	vec3 w = normalize((vec4(wind_dir.x, 0.0, wind_dir.y, 0.0) * MODEL_MATRIX).xyz);
	float gust = 0.6 + 0.4 * sin(TIME * speed + ph) + 0.2 * sin(TIME * speed * 2.7 + ph * 1.7);
	VERTEX.xz += w.xz * amplitude * h * h * gust;
}

void fragment() {
	ALBEDO = albedo * COLOR.rgb;
	ROUGHNESS = 1.0;
}
