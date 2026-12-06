// Ground fog: two fbm sheets drifting on looping circles, masked by the fog density map.
shader_type canvas_item;
uniform sampler2D mask : filter_linear;
uniform vec2 art = vec2(640.0, 360.0);
uniform vec4 tint : source_color = vec4(0.42, 0.52, 0.8, 1.0);
uniform float strength = 0.5;
uniform float period = 9.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 15731.743); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
	float v = 0.0, a = 0.5;
	for (int i = 0; i < 4; i++) { v += noise(p) * a; p *= 2.03; a *= 0.5; }
	return v;
}

void fragment() {
	vec2 px = UV * art;
	float t = TIME * 6.2831853 / period;
	vec2 o1 = vec2(cos(t), sin(t)) * 9.0 + vec2(t * 0.0, 0.0);
	vec2 o2 = vec2(sin(t), cos(t)) * 14.0;
	float n = fbm((px + o1) * vec2(0.018, 0.04)) * 0.6 + fbm((px - o2) * vec2(0.03, 0.06) + 13.0) * 0.4;
	float m = texture(mask, UV).r;
	float a = smoothstep(0.35, 0.8, n * (0.6 + m)) * m * strength;
	COLOR = vec4(tint.rgb, a);
}
