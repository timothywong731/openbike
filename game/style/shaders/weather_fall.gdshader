shader_type particles;
// Rain, snow and blown leaves round the camera (WeatherFx): every particle lives forever in a box that rides with the camera (the emitter
// is local), falls at `fall` and is carried back by the camera's own motion, so it reads as standing in the world; a particle that leaves
// the box comes back in at the other side, so the box is always full however fast the rider goes. No collision: they pass into the ground.
uniform vec3 box = vec3(40.0, 18.0, 40.0);   // the box, metres, centred on the emitter
uniform vec3 fall = vec3(0.0, -12.0, 0.0);   // world metres per second
uniform vec3 cam_vel = vec3(0.0);            // the camera's velocity, set every frame
uniform float flutter = 0.0;                 // metres per second of side-to-side wander (snow, leaves)

float rand(inout uint seed) {
	seed = seed * 747796405u + 2891336453u;
	uint w = ((seed >> ((seed >> 28u) + 4u)) ^ seed) * 277803737u;
	return float((w >> 22u) ^ w) / 4294967295.0;
}

void start() {
	uint seed = INDEX * 7919u + 17u;
	if (RESTART_POSITION) TRANSFORM = mat4(vec4(1.0, 0.0, 0.0, 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4((vec3(rand(seed), rand(seed), rand(seed)) - 0.5) * box, 1.0));
	CUSTOM = vec4(rand(seed) * 6.2832, 0.6 + 0.8 * rand(seed), 0.0, 0.0); // phase, speed spread
	VELOCITY = fall;
}

void process() {
	float ph = CUSTOM.x, k = CUSTOM.y;
	vec3 wander = flutter * vec3(sin(TIME * 0.9 * k + ph), 0.35 * sin(TIME * 1.7 + ph * 2.0), cos(TIME * 0.7 * k + ph * 1.3));
	vec3 v = fall * mix(1.0, k, 0.3) + wander;
	vec3 p = TRANSFORM[3].xyz + (v - cam_vel) * DELTA;
	TRANSFORM[3].xyz = mod(p + box * 0.5, box) - box * 0.5;
	VELOCITY = v;
}
