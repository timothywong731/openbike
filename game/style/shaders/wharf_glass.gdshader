shader_type spatial;

// Opaque curtain wall. Project the pane grid onto the actual face tangent so it
// follows angled plots. Filter joints and blind variation down to their mean at distance.
varying vec3 position_m;
varying vec3 normal_w;

void vertex() {
	position_m = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	normal_w = MODEL_NORMAL_MATRIX * NORMAL;
}

float hash_cell(vec2 cell) {
	vec3 p = fract(cell.xyx * vec3(.1031, .1030, .0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

void fragment() {
	vec3 n = normalize(normal_w);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - position_m);
	vec3 ray = reflect(-eye, n);
	vec2 tangent = vec2(-n.z, n.x) / max(length(n.xz), .01);
	vec2 uv = vec2(dot(position_m.xz, tangent), position_m.y) / vec2(1.62, 3.94);
	vec2 pixel = max(fwidth(uv), vec2(.0001));
	vec2 edge = abs(fract(uv) - .5);
	vec2 frame = smoothstep(vec2(.473, .484) - .55*pixel, vec2(.473, .484) + .55*pixel, edge);
	frame = mix(frame, vec2(.054, .032), smoothstep(vec2(.24), vec2(.55), pixel));
	float detail = 1.0 - smoothstep(.20, .70, max(pixel.x, pixel.y));
	float blind = hash_cell(floor(uv * vec2(.5, 1.0)));
	float sheen = pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 3.0);

	// Stylised reflections of the dock skyline and high blue sky. Keep the
	// silhouette fixed in reflected direction as the camera moves past it.
	float az = atan(ray.x, ray.z) * 4.77465;
	float tower = hash_cell(vec2(floor(az), 7.0));
	float horizon = .04 + .38*tower - position_m.y*.007;
	float rim = smoothstep(horizon-.014, horizon+.014, ray.y);
	vec3 sky = mix(vec3(.61,.78,.85), vec3(.19,.44,.73), smoothstep(.08,.9,ray.y));
	vec3 opposite = mix(vec3(.039,.068,.096), vec3(.18,.26,.29), tower);
	vec3 reflected = mix(opposite, sky, rim);
	vec3 tint = COLOR.rgb * (.86 + (blind-.5)*.48*detail);
	vec3 pane = mix(tint, reflected, .24+.37*sheen);
	float vertical = 1.0 - smoothstep(.22, .74, abs(n.y));
	float mullion = max(frame.x, frame.y)*vertical;
	float warm = smoothstep(.91, .98, blind)*detail*vertical;
	pane = mix(pane, vec3(.61,.45,.24), .34*warm);
	ALBEDO = mix(pane, vec3(.044,.069,.086), mullion*.84);
	EMISSION = (.18+.25*sheen) * reflected * (1.0-mullion) + warm*vec3(.04,.022,.004);
	METALLIC = .13;
	ROUGHNESS = .27+.27*mullion;
}
