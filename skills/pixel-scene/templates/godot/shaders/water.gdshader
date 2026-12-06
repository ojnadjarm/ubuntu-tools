// Pond and streams: flow streaks, ripples, shore foam, mirrored screen reflection of the cliff and plateau.
shader_type canvas_item;
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform vec2 art = vec2(640.0, 360.0);
uniform float waterline = 127.0;
uniform vec3 ambient = vec3(0.23, 0.26, 0.48);
uniform vec3 deep : source_color = vec3(0.04, 0.07, 0.16);
uniform vec3 shallow : source_color = vec3(0.12, 0.3, 0.38);
uniform vec3 foam : source_color = vec3(0.75, 0.85, 1.0);
uniform float period = 9.0;
uniform float cliff = 26.0;
uniform vec2 moon = vec2(598.0, 176.0);

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void fragment() {
	vec4 d = texture(TEXTURE, UV);
	if (d.a < 0.5) { discard; }
	vec2 px = floor(UV * art);
	vec2 flow = d.rg * 2.0 - 1.0;
	float moving = step(0.2, length(flow));
	float shore = d.b;
	float w = 6.2831853 / period;
	float t = TIME * w;
	float rip = sin(px.y * 0.85 + t * 3.0 + sin(px.x * 0.13 + t) * 2.2) * (1.0 - moving);
	float ofs = floor(rip * 1.2 + 0.5);
	vec3 col = mix(shallow, deep, smoothstep(0.0, 0.8, shore));
	// flow streaks: dashes travelling along the stream direction, looped with the period
	vec2 across = vec2(-flow.y, flow.x);
	float lane = floor(dot(px, across) * 0.5);
	float along = dot(px, flow) - (TIME / period) * 36.0;
	float len = hash(vec2(lane, 3.0)) > 0.5 ? 12.0 : 18.0;
	float streak = step(0.8, fract(along / len + hash(vec2(lane, 7.0))));
	col = mix(col, foam * 0.6, streak * moving * 0.55);
	// reflection: the cliff face band mirrored from the screen, then night sky with stars and the moon
	float below = px.y - waterline;
	float k = (1.0 - moving) * (1.0 - smoothstep(cliff * 0.7, cliff, below));
	float ry = 2.0 * waterline - px.y - 1.0;
	vec3 sky = mix(vec3(0.03, 0.05, 0.13), vec3(0.08, 0.1, 0.24), smoothstep(0.0, 90.0, below));
	float star = step(0.993, hash(floor(vec2(px.x + ofs, px.y)))) * (0.6 + 0.4 * sin(t * 4.0 + hash(px) * 6.28));
	sky += vec3(0.75, 0.82, 1.0) * star * 0.7;
	float row = px.y - moon.y;
	float halfw = (6.0 - abs(row) * 0.32) * (0.55 + 0.45 * hash(vec2(row, floor(t * 1.5 / 6.2831853 * 6.0))));
	float shift = floor(sin(row * 0.9 + t * 3.0) * 1.5 + 0.5);
	float mrow = step(0.5, fract(row / 3.0)) * step(abs(row), 16.0);
	sky += vec3(0.7, 0.82, 1.0) * mrow * step(abs(px.x - moon.x - shift), halfw) * 0.75;
	col = mix(col, sky, (1.0 - moving) * smoothstep(0.0, 0.6, shore) * 0.85);
	if (ry > 1.0 && k > 0.0) {
		vec3 r = texture(screen_tex, (vec2(px.x + ofs, ry) + 0.5) / art).rgb;
		col = mix(col, r / ambient * 0.6, k * 0.85);
	}
	// sparse moon glints on ripple crests
	float g = step(0.985, hash(vec2(floor(px.x / 2.0), px.y) + floor(TIME * 6.0) * 0.0) ) * step(0.75, rip);
	col += foam * g * 0.8;
	// shore foam line
	float sf = step(shore, 0.12) * step(0.4, sin(px.x * 0.7 + px.y * 0.5 + t * 2.0) * 0.5 + 0.5);
	col = mix(col, foam * 0.75, sf * 0.7);
	COLOR = vec4(col, 1.0);
	float nx = (1.0 - moving) * cos(px.y * 0.85 + t * 3.0) * 0.35;
	NORMAL_MAP = normalize(vec3(nx * 0.4, nx, 1.0)) * 0.5 + 0.5;
}
