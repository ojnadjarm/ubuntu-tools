// pixel-foliage wind (T713), mirrored by scripts/wind.py: a world-space gust field, branch lag + damped recoil,
// per-leaf flutter and flip, travelling grass ripple. Every term repeats exactly every `period` seconds.
uniform sampler2D motion_tex : filter_nearest;
uniform sampler2D under_tex : filter_nearest;
uniform bool has_motion = false;
uniform bool has_under = false;
uniform float loose = 0.5;
uniform float bob = 0.0;
uniform float ripple = 0.0;
uniform float gust_len = 1920.0;
varying float world_x;

const vec3 G_OFF = vec3(0.0, 0.41, 0.69);
const vec3 G_STR = vec3(1.0, 0.62, 0.38);
const vec3 G_RISE = vec3(0.07, 0.12, 0.045);
const vec3 G_FALL = vec3(0.24, 0.15, 0.11);
const float W_DAMP = 0.05;
const float W_SPRING = 0.11;

float w_env(float s, float rise, float fall) {
	return smoothstep(0.0, rise, s) * (1.0 - smoothstep(rise, rise + fall, s));
}

float w_recoil(float s, float rise, float fall) {
	float q = s - (rise + fall * 0.6);
	return q > 0.0 ? -exp(-q / W_DAMP) * sin(6.2831853 * q / W_SPRING) : 0.0;
}

float w_gust(float u, float ov) {
	float g = 0.0;
	for (int i = 0; i < 3; i++) {
		float s = fract(u - G_OFF[i]);
		g += G_STR[i] * (w_env(s, G_RISE[i], G_FALL[i]) + ov * w_recoil(s, G_RISE[i], G_FALL[i]));
	}
	return g;
}

// returns (dx, dy, flip) in whole pixels for texel px of a sprite whose left edge sits at world x `wx`
vec3 w_offset(vec4 sw, vec4 mo, float wx, float t_loop, float k_amp, float inst_phase) {
	float flex = has_motion ? mo.r * 2.0 : sw.r * 2.0;
	float flut = has_motion ? mo.g : 0.0;
	float lr = has_motion ? mo.b : sw.g;
	float cp = sw.g + inst_phase;
	float u = t_loop - wx / gust_len;
	float lag = 0.025 * fract(cp) + 0.035 * loose * flex;
	float g = w_gust(u - lag, 0.35 + 0.45 * loose);
	float br = 0.16 * sin(6.2831853 * (5.0 * u + cp)) + 0.1 * sin(6.2831853 * (7.0 * u + 1.7 * cp + 0.3))
		+ 0.07 * sin(6.2831853 * (11.0 * u + 2.9 * cp));
	float gate = clamp(g * 1.3, 0.0, 1.0);
	float rip = ripple * 0.5 * sin(6.2831853 * (4.0 * t_loop - wx / 48.0 + 0.15 * lr)) * (0.35 + 0.65 * gate);
	float fl = sin(6.2831853 * (23.0 * t_loop + lr * 7.0));
	float dx = k_amp * (1.6 * flex * (g * (1.0 + 0.6 * loose) + br + rip) + flut * (0.15 + 0.85 * gate) * fl * 1.1);
	float dy = k_amp * bob * flex * max(g, 0.0) * 1.5;
	float flip = (gate > 0.45 + 0.5 * lr && fl > 0.5) ? 1.0 : 0.0;
	return vec3(floor(dx + 0.5), floor(dy + 0.5), flip);
}
