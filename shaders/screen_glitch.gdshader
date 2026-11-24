// Short signal-loss burst: torn horizontal bands of static and a dark roll bar.
// Drawn with normal blending above the multiply overlay; amount 0 = invisible.
shader_type canvas_item;

uniform float amount = 0.0;

float hash(vec2 p) {
	p = fract(p * vec2(443.897, 441.423));
	p += dot(p, p.yx + 19.19);
	return fract((p.x + p.y) * p.x);
}

void fragment() {
	float t = floor(TIME * 30.0);
	float band = floor(SCREEN_UV.y * 48.0);
	// Only some bands tear in each frame
	float on = step(0.82, hash(vec2(band, t)));
	float noise = hash(FRAGCOORD.xy * 0.7 + vec2(t * 3.1, t * 1.7));
	float roll = smoothstep(0.0, 0.05, abs(fract(SCREEN_UV.y - TIME * 1.7) - 0.5) - 0.42);
	float a = amount * (on * 0.35 * noise + (1.0 - roll) * 0.25);
	COLOR = vec4(vec3(noise * on), a);
}
