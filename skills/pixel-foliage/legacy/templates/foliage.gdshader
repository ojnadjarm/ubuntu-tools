// pixel-foliage: world-space wind (gust fronts, branch lag + recoil, leaf flutter + underside flip), normal-mapped,
// night moon rim (sway map B). Sway map R/G (T710 contract) still drive it when no motion map is given.
shader_type canvas_item;
uniform sampler2D sway_tex : filter_nearest;
uniform vec2 tex_size;
uniform float amp = 1.0;
uniform float phase = 0.0;
uniform float period = 9.0;
uniform float rim_gain = 0.0;
uniform vec3 rim_color : source_color = vec3(0.66, 0.91, 1.0);
//@WIND

void vertex() {
	world_x = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).x;
}

void fragment() {
	vec2 px = floor(UV * tex_size);
	vec2 uv0 = (px + 0.5) / tex_size;
	vec3 o = w_offset(texture(sway_tex, uv0), texture(motion_tex, uv0), world_x, TIME / period, amp, phase);
	vec2 uv2 = (px - o.xy + 0.5) / tex_size;
	COLOR = texture(TEXTURE, uv2);
	if (has_under && o.z > 0.5) {
		vec4 u = texture(under_tex, uv2);
		COLOR.rgb = mix(COLOR.rgb, u.rgb, u.a);
	}
	NORMAL_MAP = texture(NORMAL_TEXTURE, uv2).rgb;
	COLOR.rgb = mix(COLOR.rgb, rim_color, texture(sway_tex, uv2).b * rim_gain);
}
