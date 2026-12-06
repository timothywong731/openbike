shader_type spatial;
// Tree sway (SceneryBuilder, PalaceDressing): every tree mesh (tools/assets/trees.py) carries its sway weight in the vertex colour's
// alpha, 0 up to 2 m and rising to 1 at the crown, a function of height alone, so trunk, branches and leaves bend together from the
// root and no crown slides off its trunk. The amplitude is in world metres whatever the instance's (uniform) scale. Phase from the
// instance's world position, so neighbours differ.
uniform vec3 albedo : source_color = vec3(1.0);   // the imported surface's albedo (SceneryBuilder copies it)
uniform vec2 wind_dir = vec2(0.8, -0.6);         // world xz the wind blows toward (SkyLife.Wind: from the south-west)
uniform float amplitude = 0.18;                  // metres, at the top of the crown
uniform float speed = 1.4;

void vertex() {
	float ph = dot(MODEL_MATRIX[3].xz, vec2(0.11, 0.07));
	// world wind into model space: v * M is transpose(M) * v, the inverse rotation for a yaw and a uniform scale (times that scale)
	vec3 w = normalize((vec4(wind_dir.x, 0.0, wind_dir.y, 0.0) * MODEL_MATRIX).xyz);
	float gust = 0.6 + 0.4 * sin(TIME * speed + ph) + 0.2 * sin(TIME * speed * 2.7 + ph * 1.7);
	VERTEX.xz += w.xz * amplitude * COLOR.a * gust / length(MODEL_MATRIX[0].xyz);
}

void fragment() {
	ALBEDO = albedo * COLOR.rgb;
	ROUGHNESS = 1.0;
}
