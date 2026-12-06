// pixel-foliage glow pass: the emissive map moved by the same wind as the albedo, added unshaded (night flora).
shader_type canvas_item;
render_mode blend_add, unshaded;
uniform sampler2D sway_tex : filter_nearest;
uniform vec2 tex_size;
uniform float amp = 1.0;
uniform float phase = 0.0;
uniform float period = 9.0;
uniform float strength = 1.0;
//@WIND

void vertex() {
	world_x = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).x;
}

void fragment() {
	vec2 px = floor(UV * tex_size);
	vec2 uv0 = (px + 0.5) / tex_size;
	vec3 o = w_offset(texture(sway_tex, uv0), texture(motion_tex, uv0), world_x, TIME / period, amp, phase);
	vec4 e = texture(TEXTURE, (px - o.xy + 0.5) / tex_size);
	COLOR = vec4(e.rgb * strength, e.a);
}
