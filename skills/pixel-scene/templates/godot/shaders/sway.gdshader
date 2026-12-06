// Foliage: per-cluster wind sway (R weight x2, G cluster phase), stepped moon light on each cluster's lit side, moon rim (B).
shader_type canvas_item;
uniform sampler2D sway_tex : filter_nearest;
uniform vec2 tex_size;
uniform float amp = 1.0;
uniform float phase = 0.0;
uniform float period = 9.0;
uniform float moon_gain = 2.6;
uniform float rim_gain = 0.9;
varying float rim;

void fragment() {
	vec2 px = floor(UV * tex_size);
	vec4 w = texture(sway_tex, (px + 0.5) / tex_size);
	float a = TIME * 6.2831853 / period;
	float cp = w.g * 6.2831853 + phase;
	float gust = 0.55 + 0.45 * sin(a + phase * 0.5);
	float wave = (sin(a * 2.0 + cp) * 0.8 + sin(a * 3.0 + cp * 1.7 + 1.3) * 0.35) * gust;
	float off = round(wave * amp * w.r * 2.0);
	vec2 uv2 = (px + vec2(-off, 0.0) + 0.5) / tex_size;
	COLOR = texture(TEXTURE, uv2);
	NORMAL_MAP = texture(NORMAL_TEXTURE, uv2).rgb;
	rim = texture(sway_tex, uv2).b;
}

void light() {
	float nl = max(dot(NORMAL, LIGHT_DIRECTION), 0.0);
	vec3 lc = LIGHT_COLOR.rgb * LIGHT_ENERGY;
	if (LIGHT_IS_DIRECTIONAL) {
		float band = smoothstep(0.5, 0.78, nl);
		LIGHT = vec4(COLOR.rgb * lc * (0.3 + moon_gain * band) + lc * rim * rim_gain, LIGHT_COLOR.a);
	} else {
		LIGHT = vec4(COLOR.rgb * lc * nl, LIGHT_COLOR.a);
	}
}
