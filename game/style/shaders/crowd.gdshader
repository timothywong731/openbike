shader_type spatial;
// The gantry crowd (Crowd.cs): one MultiMesh per body and skin of people baked in a cheering pose, arms raised (tools/assets/people.py).
// UV2 marks the arms: x = weight on the arm and hand bones, y = metres above the shoulder. Each person bounces on their toes and either
// waves both arms side to side or claps the hands together over the head. INSTANCE_CUSTOM: r = phase, g = tempo, b > 0.5 = a clapper.
// excite is 1 at rest; the rider's lap or finish raises it for 4 s (CrowdExcitement), so they bounce higher and wave and clap faster.
uniform sampler2D skin : source_color, filter_linear_mipmap;
uniform float excite = 1.0;
// The roadside crowds (RoadsideCrowd.cs, 1.5): rider is the camera's place (RoadsideCheer), and near_cheer how much harder someone cheers
// with it close (fully within 8 m, nothing past 35 m). The gantry's leaves near_cheer at 0.
uniform vec3 rider = vec3(1e6);
uniform float near_cheer = 0.0;

void vertex() {
	float k = excite - 1.0;
	// the rider's nearness lifts the bounce and the wave, not the tempo: a tempo moving with distance would scrub the phase (TIME is large)
	float near = near_cheer * (1.0 - smoothstep(8.0, 35.0, distance(MODEL_MATRIX[3].xyz, rider)));
	float t = TIME * (4.5 + 3.5 * k) * (0.85 + 0.3 * INSTANCE_CUSTOM.g) + INSTANCE_CUSTOM.r * 6.2832;
	float shear = INSTANCE_CUSTOM.b > 0.5
		? -sign(VERTEX.x) * (0.5 + 0.5 * sin(2.0 * t)) * 0.5   // clap: the hands meet over the head
		: sin(t) * (0.3 + 0.1 * (k + near));                            // wave
	// Shift weight at the hips and reach towards the road as the rider passes. Feet stay planted.
	float torso = smoothstep(0.64, 1.53, VERTEX.y);
	VERTEX.x += torso * 0.052 * sin(t * 0.62) + UV2.x * UV2.y * shear;
	VERTEX.z += torso * (0.028 * cos(t) + near * 0.047) + UV2.x * UV2.y * 0.15 * sin(t + VERTEX.x * 2.7);
	VERTEX.y += max(sin(t), 0.0) * (0.02 + 0.05 * (k + near));          // bounce: 2 cm at rest, 9.5 cm at the peak of a cheer
}

void fragment() {
	ALBEDO = texture(skin, UV).rgb;
	ROUGHNESS = 0.78;
	RIM = 0.18;
	RIM_TINT = 0.7;
}
