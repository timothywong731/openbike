shader_type spatial;
render_mode cull_disabled;
// Stylised lake water for the Mobile renderer: no screen or depth texture reads (they force extra passes). Two layers of a noise normal
// map scroll in different directions; a Fresnel term tints toward the sky at grazing angles; rare twinkles where two finer layers peak
// together. UV = local metres (MeshBuilders.FlatPolygon).
uniform vec3 deep : source_color = vec3(0.13, 0.44, 0.62);
uniform vec3 shallow : source_color = vec3(0.25, 0.62, 0.77);   // the old flat water was #3f9fc4
uniform vec3 sky : source_color = vec3(0.74, 0.89, 0.98);
uniform sampler2D waves : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float scale = 0.035;            // noise tiles per metre
uniform vec2 flow_a = vec2(0.018, 0.011);
uniform vec2 flow_b = vec2(-0.012, 0.016);
uniform float sparkle = 0.55;

void fragment() {
	vec2 uv = UV * scale;
	vec3 n1 = texture(waves, uv + TIME * flow_a).rgb;
	vec3 n2 = texture(waves, uv * 1.9 + TIME * flow_b).rgb;
	NORMAL_MAP = normalize(n1 + n2 - 1.0) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 0.5;
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = mix(mix(deep, shallow, n1.g), sky, fres * 0.5);
	ROUGHNESS = 0.1;
	SPECULAR = 0.7;
	float tw = texture(waves, uv * 7.0 + TIME * flow_a * 4.0).r * texture(waves, uv * 5.3 - TIME * flow_b * 4.0).g;
	EMISSION = vec3(smoothstep(0.40, 0.48, tw)) * sparkle;
}
