// Full-screen overlay: film grain, scanlines, vignette and occasional light flicker.
// Multiplies whatever is underneath, so it only ever darkens.
shader_type canvas_item;
render_mode blend_mul;

uniform float intensity = 1.0;
uniform float grain = 0.09;
uniform float scanlines = 0.07;
uniform float vignette = 0.55;
uniform float flicker = 0.06;

float hash(vec2 p) {
	p = fract(p * vec2(443.897, 441.423));
	p += dot(p, p.yx + 19.19);
	return fract((p.x + p.y) * p.x);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	float t = floor(TIME * 24.0);
	float g = hash(FRAGCOORD.xy * 0.5 + vec2(t * 13.1, t * 7.7));
	float grain_f = 1.0 - grain * intensity * g;
	float scan_f = 1.0 - scanlines * intensity * (0.5 + 0.5 * sin(FRAGCOORD.y * 3.14159));
	vec2 d = (uv - 0.5) * vec2(1.15, 1.0);
	float vig_f = 1.0 - vignette * intensity * smoothstep(0.3, 0.85, length(d));
	// Rare short dips in brightness, like a failing fluorescent tube
	float burst = step(0.975, hash(vec2(floor(TIME * 9.0), 3.7)));
	float flick_f = 1.0 - flicker * intensity * (burst * (0.6 + 0.4 * hash(vec2(TIME, 1.0))) + 0.15 * sin(TIME * 60.0) * 0.5);
	COLOR = vec4(vec3(grain_f * scan_f * vig_f * flick_f), 1.0);
}
