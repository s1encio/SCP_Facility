// Menu backdrop: a dim concrete bunker wall lit by a flickering lamp,
// with drifting dust and a faint red emergency light.
shader_type canvas_item;

uniform vec2 resolution = vec2(1600.0, 900.0);
uniform vec2 lamp_pos = vec2(0.3, -0.05);   // in UV space
uniform float red_alert = 0.35;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
			   mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += a * noise(p);
		p = p * 2.07 + 13.1;
		a *= 0.5;
	}
	return v;
}

void fragment() {
	vec2 px = UV * resolution;
	vec2 uv = UV;
	float aspect = resolution.x / resolution.y;

	// Concrete
	float c = 0.075 + 0.05 * fbm(px * 0.006) + 0.025 * fbm(px * 0.05) + 0.015 * noise(px * 0.6);
	// Water stains running down
	float streak = fbm(vec2(px.x * 0.02, px.y * 0.002));
	c -= 0.03 * smoothstep(0.55, 0.75, streak) * smoothstep(0.0, 0.6, uv.y);

	// Wall panels with seams and bolts
	vec2 panel = vec2(px.x / 400.0, px.y / 300.0);
	vec2 pf = fract(panel);
	float seam = max(1.0 - smoothstep(0.0, 0.004, pf.x), 1.0 - smoothstep(0.0, 0.005, pf.y));
	c *= 1.0 - seam * 0.5;
	vec2 bolt = abs(pf - 0.5) - vec2(0.47, 0.46);
	float bolts = 1.0 - smoothstep(0.003, 0.008, length(max(bolt * vec2(400.0, 300.0) / 400.0, 0.0)));
	c += bolts * 0.04;

	vec3 col = vec3(c) * vec3(1.0, 1.0, 0.97);

	// Flickering lamp
	float t = TIME;
	float flick = 0.85 + 0.15 * noise(vec2(t * 3.0, 0.0));
	float dropout = step(0.93, noise(vec2(t * 7.0, 5.0)));
	flick *= 1.0 - dropout * 0.6;
	vec2 d = (uv - lamp_pos) * vec2(aspect, 1.0);
	float light = 1.0 / (1.0 + dot(d, d) * 5.5);
	col += vec3(0.95, 0.92, 0.82) * light * 0.22 * flick;
	col *= 0.55 + 0.6 * light * flick;

	// Slow red emergency light sweeping from the right
	float pulse = 0.5 + 0.5 * sin(t * 1.6);
	float red = smoothstep(0.55, 1.15, uv.x) * pulse * red_alert;
	col += vec3(0.55, 0.03, 0.03) * red * 0.35;

	// Drifting dust motes
	vec2 dust_uv = px / 7.0 + vec2(t * 2.0, -t * 4.0);
	vec2 cell = floor(dust_uv / 9.0);
	vec2 local = fract(dust_uv / 9.0);
	float h = hash(cell);
	vec2 pos = vec2(hash(cell + 1.3), hash(cell + 7.1));
	float mote = (1.0 - smoothstep(0.0, 0.04, length(local - pos))) * step(0.82, h);
	col += vec3(0.9) * mote * 0.25 * light * 3.0;

	COLOR = vec4(col, 1.0);
}
