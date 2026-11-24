// Facility ground renderer.
// Draws terrain, water, obstacles, floors, walls, shadows and zone tints procedurally
// from two small data textures (one texel per tile), so no art assets are needed.
shader_type canvas_item;

// One texel per tile. R = floor, G = wall, B = door, A = zone  (raw byte values / 255)
uniform sampler2D cells : filter_nearest, repeat_disable;
// One texel per tile, sampled smoothly. R = water, G = obstacle, B = light from lamps
uniform sampler2D mask : filter_linear, repeat_disable;
uniform vec2 map_size = vec2(100.0, 70.0);

uniform vec3 ground_color = vec3(0.3, 0.35, 0.25);
uniform vec3 obstacle_color = vec3(0.4, 0.4, 0.42);
uniform vec3 water_color = vec3(0.15, 0.35, 0.5);
uniform int ground_style = 0;    // 0 grass, 1 sand, 2 snow, 3 excavated rock (underground)
uniform bool outdoor = true;     // false underground: no cloud shadows
uniform float ambient = 1.0;     // overall light level
uniform int obstacle_style = 0;  // 0 rock, 1 trees, 2 ice
uniform bool show_grid = true;
uniform vec4 zone_colors[9];
uniform float zone_view = 0.0;   // 0 = normal view, 1 = zones map mode

// Material textures (see tools/gen_textures.py)
uniform sampler2D tex_wall_faces : repeat_enable, filter_linear_mipmap;   // atlas, one row per wall type
uniform sampler2D tex_wall_cap : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_concrete : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_tile : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_steel : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_grating : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_carpet : repeat_enable, filter_linear_mipmap;

uniform vec3 wall_caps[12];        // wall-top colour per wall type
const float WALL_TYPES = 9.0;     // rows in tex_wall_faces
uniform float power_view = 0.0;   // 0..1, Power map mode
uniform float indoor_dark = 0.55; // brightness of built floors with no lamp light
uniform float light_boost = 0.6;  // how much lamp light adds

const vec3 SUN_DIR = vec3(-0.48, -0.58, 0.66);   // from the top-left
const vec2 SHADOW_DIR = vec2(0.55, 0.75);       // shadows fall bottom-right

// ------------------------------------------------------------------ noise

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
	for (int i = 0; i < 4; i++) {
		v += a * noise(p);
		p = p * 2.03 + vec2(17.1, 9.2);
		a *= 0.5;
	}
	return v;
}

// ------------------------------------------------------------------ data access

bool inside(ivec2 c) {
	return c.x >= 0 && c.y >= 0 && c.x < int(map_size.x) && c.y < int(map_size.y);
}

vec4 cell(ivec2 c) {
	return inside(c) ? texelFetch(cells, c, 0) : vec4(0.0);
}

int ival(float v) {
	return int(v * 255.0 + 0.5);
}

bool is_wall(ivec2 c) {
	return ival(cell(c).g) > 0;
}

bool is_solid(ivec2 c) {
	vec4 v = cell(c);
	return ival(v.g) > 0 || ival(v.b) > 0;
}

bool is_built(ivec2 c) {
	vec4 v = cell(c);
	return ival(v.r) > 0 || ival(v.g) > 0 || ival(v.b) > 0;
}

// Bilinear sample plus a small blur, so tile-shaped masks become rounded, organic shapes.
vec2 mask_smooth(vec2 p) {
	vec2 inv = 1.0 / map_size;
	vec2 m = texture(mask, p * inv).rg * 2.0;
	m += texture(mask, (p + vec2(0.55, 0.2)) * inv).rg;
	m += texture(mask, (p + vec2(-0.2, 0.55)) * inv).rg;
	m += texture(mask, (p + vec2(-0.55, -0.2)) * inv).rg;
	m += texture(mask, (p + vec2(0.2, -0.55)) * inv).rg;
	return m / 6.0;
}

float light_at(vec2 p) {
	return texture(mask, p / map_size).b;
}

// Lighting for built areas: dark without lamps, bright under them.
float lighting(vec2 p) {
	return min(indoor_dark + light_boost * light_at(p), 1.2);
}

float obstacle_at(ivec2 c) {
	return inside(c) ? texelFetch(mask, c, 0).g : 0.0;
}

// ------------------------------------------------------------------ terrain

vec3 ground(vec2 p) {
	float big = fbm(p * 0.11);
	float mid = fbm(p * 0.55 + 3.1);
	float fine = noise(p * 9.0);
	vec3 c = ground_color;
	if (ground_style == 0) {          // grass / moss
		c *= 0.8 + 0.42 * big;
		c = mix(c, c * vec3(1.12, 1.02, 0.72), smoothstep(0.55, 0.78, mid) * 0.8);
		c = mix(c, c * vec3(0.8, 0.9, 0.8), smoothstep(0.6, 0.3, mid) * 0.5);
		c *= 0.9 + 0.2 * noise(p * 16.0);
		c *= 0.94 + 0.12 * fine;
	} else if (ground_style == 1) {   // sand
		c *= 0.88 + 0.26 * big;
		float ripple = sin(p.x * 2.4 + p.y * 1.1 + fbm(p * 0.45) * 9.0);
		c *= 0.965 + 0.05 * ripple;
		c *= 0.95 + 0.08 * fine;
		c *= 0.97 + 0.06 * noise(p * 22.0);
	} else if (ground_style == 3) {   // excavated rock floor: gravel and dust
		c *= 0.82 + 0.3 * big;
		c *= 0.9 + 0.2 * noise(p * 5.0);
		c += (hash(floor(p * 30.0)) - 0.5) * 0.04;
		c *= 1.0 - 0.15 * smoothstep(0.6, 0.85, fbm(p * 1.3 + 9.0));
		// Tool marks left by the excavation
		c *= 0.96 + 0.05 * sin(p.x * 9.0 + p.y * 4.0 + fbm(p * 0.8) * 6.0);
	} else {                          // snow
		c *= 0.93 + 0.1 * big;
		c = mix(c, c * vec3(0.86, 0.93, 1.06), smoothstep(0.4, 0.75, mid));
		float drift = sin(p.x * 1.3 - p.y * 0.6 + fbm(p * 0.6) * 6.0);
		c *= 0.985 + 0.025 * drift;
		c += step(0.986, hash(floor(p * 26.0))) * 0.12;
	}
	return c;
}

vec3 water(vec2 p, float m) {
	float depth = smoothstep(0.5, 1.0, m);
	vec3 shallow = water_color * 1.45 + vec3(0.02, 0.07, 0.06);
	vec3 deep = water_color * 0.62;
	vec3 c = mix(shallow, deep, depth);
	float t = TIME * 0.12;
	float w = fbm(p * 1.1 + vec2(t, t * 0.6)) - fbm(p * 1.4 - vec2(t * 0.7, -t * 0.4));
	c += w * 0.09;
	float glint = noise(p * 3.2 + vec2(TIME * 0.25, 0.0)) * noise(p * 2.1 - vec2(0.0, TIME * 0.18));
	c += smoothstep(0.45, 0.62, glint) * 0.12;
	float edge = 0.56 + 0.025 * sin(TIME * 1.4 + p.x * 2.3 + p.y * 1.7);
	float foam = 1.0 - smoothstep(0.5, edge, m);
	c = mix(c, vec3(0.86, 0.91, 0.93), foam * (0.45 + 0.35 * noise(p * 7.0 + TIME * 0.4)));
	return c;
}

float water_field(vec2 p) {
	return mask_smooth(p).r + (fbm(p * 0.9 + 40.0) - 0.5) * 0.34;
}

// Rocky / icy obstacle height field
float rock_h(vec2 p) {
	float m = mask_smooth(p).g + (fbm(p * 0.85 + 11.0) - 0.5) * 0.38;
	float body = smoothstep(0.42, 0.66, m);
	float lumps = obstacle_style == 2 ? (0.6 + 0.8 * abs(fbm(p * 1.3 + 5.0) - 0.5) * 2.0)
									  : (0.55 + 0.75 * fbm(p * 1.6 + 5.0));
	return body * lumps;
}

vec4 rock(vec2 p) {
	float h = rock_h(p);
	if (h < 0.01) {
		return vec4(0.0);
	}
	float e = 0.05;
	float dx = rock_h(p + vec2(e, 0.0)) - rock_h(p - vec2(e, 0.0));
	float dy = rock_h(p + vec2(0.0, e)) - rock_h(p - vec2(0.0, e));
	vec3 n = normalize(vec3(-dx / (2.0 * e), -dy / (2.0 * e), 0.5));
	float l = clamp(dot(n, normalize(SUN_DIR)), 0.0, 1.0);
	vec3 base = obstacle_color * (0.82 + 0.3 * noise(p * 4.5));
	vec3 c = base * (0.22 + 1.05 * l);
	c *= mix(0.5, 1.0, smoothstep(0.03, 0.4, h));   // darker at the base of the rock
	if (obstacle_style == 2) {
		c = mix(c, vec3(0.92, 0.97, 1.0), 0.12) + pow(l, 10.0) * 0.3;
	} else {
		float crack = 1.0 - smoothstep(0.0, 0.035, abs(noise(p * 3.1) - 0.5));
		c *= 1.0 - crack * 0.3;
		c = mix(c, c * vec3(0.8, 0.95, 0.75), smoothstep(0.6, 0.8, fbm(p * 2.5)) * 0.4);  // lichen
	}
	return vec4(c, smoothstep(0.01, 0.1, h));
}

// Tree canopies: up to two trees per obstacle tile, drawn as shaded spheres.
vec4 trees(vec2 p, bool coverage_only) {
	ivec2 c0 = ivec2(floor(p));
	float best = -1.0;
	vec3 col = vec3(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			ivec2 c = c0 + ivec2(x, y);
			if (obstacle_at(c) < 0.5) {
				continue;
			}
			vec2 fc = vec2(c);
			for (int k = 0; k < 2; k++) {
				float fk = float(k);
				vec2 h = vec2(hash(fc + fk * 7.3), hash(fc * 1.7 + fk * 3.1));
				vec2 center = fc + 0.2 + h * 0.6;
				float r = 0.48 + 0.26 * hash(fc + fk * 1.9 + 0.5);
				vec2 d = (p - center) / r;
				float dd = dot(d, d);
				float wobble = 0.1 * noise(p * 6.0 + fc);
				if (dd < 1.0 - wobble) {
					float height = sqrt(1.0 - dd) * r + h.x * 0.35;
					if (height > best) {
						best = height;
						if (!coverage_only) {
							vec3 n = normalize(vec3(d.x, d.y, sqrt(max(1.0 - dd, 0.0)) + 0.25));
							float l = clamp(dot(n, normalize(SUN_DIR)), 0.0, 1.0);
							float leaf = noise(p * 8.0 + fc * 3.0);
							vec3 base = obstacle_color * (0.78 + 0.45 * hash(fc + fk + 0.3));
							col = base * (0.4 + 0.85 * l) * (0.82 + 0.3 * leaf);
							col *= mix(0.7, 1.0, smoothstep(1.0, 0.75, dd));
						}
					}
				}
			}
		}
	}
	return vec4(col, best > -1.0 ? 1.0 : 0.0);
}

// ------------------------------------------------------------------ buildings

// Overhead light fixtures every 4 tiles: soft pools of light on interior floors.
float light_pool(vec2 p) {
	vec2 q = mod(p, 4.0) - 2.0;
	q.x *= 0.7;  // fixtures are long tubes, so the pools are a bit elongated
	return exp(-dot(q, q) * 0.32);
}

vec3 floor_col(int f, vec2 p, ivec2 c) {
	vec2 l = fract(p);
	vec3 col;
	if (f == 1) {            // polished concrete, texture covers 4x4 tiles
		col = texture(tex_concrete, p / 4.0).rgb;
		col += vec3(0.06) * light_at(p);     // polished sheen under the lights
	} else if (f == 2) {     // glazed ceramic, texture covers 2x2 tiles
		col = texture(tex_tile, p / 2.0).rgb;
		col += vec3(0.05) * light_at(p);
	} else if (f == 4) {     // open grating over a dark void
		col = texture(tex_grating, p / 2.0).rgb;
	} else if (f == 5) {     // carpet tiles, matte
		col = texture(tex_carpet, p / 2.0).rgb;
	} else {                 // steel tread plate, texture covers 2x2 tiles
		col = texture(tex_steel, p / 2.0).rgb * 0.85;
		// Painted hazard band along walls
		float band = 0.0;
		if (is_solid(c + ivec2(-1, 0))) { band = max(band, step(0.06, l.x) * step(l.x, 0.2)); }
		if (is_solid(c + ivec2(1, 0)))  { band = max(band, step(0.8, l.x) * step(l.x, 0.94)); }
		if (is_solid(c + ivec2(0, -1))) { band = max(band, step(0.06, l.y) * step(l.y, 0.2)); }
		if (is_solid(c + ivec2(0, 1)))  { band = max(band, step(0.8, l.y) * step(l.y, 0.94)); }
		float stripe = step(0.5, fract((p.x + p.y) * 3.0));
		float wear = smoothstep(0.35, 0.75, noise(p * 9.0));
		vec3 paint = mix(vec3(0.72, 0.56, 0.12), vec3(0.08), stripe) * (0.8 + 0.25 * noise(p * 22.0));
		col = mix(col, paint, band * (0.85 - 0.35 * wear));
	}
	// Curb shadow where the floor meets bare ground
	float curb = 0.0;
	if (!is_built(c + ivec2(-1, 0))) curb = max(curb, 1.0 - smoothstep(0.0, 0.06, l.x));
	if (!is_built(c + ivec2(1, 0)))  curb = max(curb, 1.0 - smoothstep(0.0, 0.06, 1.0 - l.x));
	if (!is_built(c + ivec2(0, -1))) curb = max(curb, 1.0 - smoothstep(0.0, 0.06, l.y));
	if (!is_built(c + ivec2(0, 1)))  curb = max(curb, 1.0 - smoothstep(0.0, 0.06, 1.0 - l.y));
	col *= 1.0 - curb * 0.35;
	return col;
}

// Walls are drawn in 2.5D: a plain top cap, plus a front face where the south side is open.
// The face is a painted wall: off-white upper wall, a bolted metal rail, dark lower skirting.
const float FACE_H = 0.68;

vec3 wall_face(int w, vec2 p, float fy) {
	// fy: 0 = top edge of the face, 1 = where it meets the floor. Texture spans 2 tiles.
	float row = float(clamp(w, 1, 9) - 1);
	float v = (row + clamp(fy, 0.01, 0.99)) / WALL_TYPES;
	vec3 c = textureLod(tex_wall_faces, vec2(p.x / 2.0, v), 0.0).rgb;
	c *= 1.0 - smoothstep(0.9, 1.0, fy) * 0.35;   // contact shadow at the floor
	return c;
}

vec3 wall_col(int w, vec2 p, ivec2 c) {
	vec2 l = fract(p);
	bool open_n = !is_solid(c + ivec2(0, -1));
	bool open_s = !is_solid(c + ivec2(0, 1));
	bool open_w = !is_solid(c + ivec2(-1, 0));
	bool open_e = !is_solid(c + ivec2(1, 0));

	if (open_s && l.y > 1.0 - FACE_H) {
		return wall_face(w, p, (l.y - (1.0 - FACE_H)) / FACE_H);
	}

	// Plain matte cap with a soft bevel and a little grime
	float cap_bottom = open_s ? 1.0 - FACE_H : 1.0;
	vec3 base = wall_caps[clamp(w, 0, 11)];
	vec3 col = texture(tex_wall_cap, p).rgb * base * 1.45;
	float b = 0.1;
	float shade = 0.0;
	if (open_w) shade += (1.0 - smoothstep(0.0, b, l.x)) * 0.14;
	if (open_n) shade += (1.0 - smoothstep(0.0, b, l.y)) * 0.18;
	if (open_e) shade -= (1.0 - smoothstep(0.0, b, 1.0 - l.x)) * 0.22;
	if (open_s) shade += (1.0 - smoothstep(0.0, 0.05, cap_bottom - l.y)) * 0.22;
	col *= 1.0 + shade;
	float rim = 0.0;
	if (open_w) rim = max(rim, 1.0 - smoothstep(0.0, 0.025, l.x));
	if (open_n) rim = max(rim, 1.0 - smoothstep(0.0, 0.025, l.y));
	if (open_e) rim = max(rim, 1.0 - smoothstep(0.0, 0.025, 1.0 - l.x));
	return mix(col, col * 0.35, rim);
}

// Soft shadow cast by walls to the north and west (light comes from the top-left).
float wall_shadow(vec2 p) {
	ivec2 c = ivec2(floor(p));
	vec2 l = fract(p);
	float sn = 1.0 - smoothstep(0.0, 0.6, l.y);
	float sw = 1.0 - smoothstep(0.0, 0.38, l.x);
	float s = 0.0;
	if (is_wall(c + ivec2(0, -1))) s = max(s, sn);
	if (is_wall(c + ivec2(-1, 0))) s = max(s, sw);
	if (is_wall(c + ivec2(-1, -1))) s = max(s, sn * sw);
	return s;
}

float ambient_occlusion(vec2 p, ivec2 c) {
	vec2 l = fract(p);
	float r = 0.45;
	float a = 0.0;
	if (is_wall(c + ivec2(-1, 0))) a = max(a, 1.0 - l.x / r);
	if (is_wall(c + ivec2(1, 0)))  a = max(a, 1.0 - (1.0 - l.x) / r);
	if (is_wall(c + ivec2(0, -1))) a = max(a, 1.0 - l.y / r);
	if (is_wall(c + ivec2(0, 1)))  a = max(a, 1.0 - (1.0 - l.y) / r);
	return clamp(a, 0.0, 1.0);
}

// ------------------------------------------------------------------ main

void fragment() {
	vec2 p = UV * map_size;
	ivec2 c = ivec2(floor(p));
	vec4 cv = cell(c);
	int f = ival(cv.r);
	int w = ival(cv.g);
	int z = ival(cv.a);
	vec3 col;

	int dr = ival(cv.b);
	bool door_in_hwall = dr > 0 && is_solid(c + ivec2(-1, 0)) && is_solid(c + ivec2(1, 0));
	if (door_in_hwall && fract(p.y) < 1.0 - FACE_H) {
		// Wall top continues over doors in horizontal walls (the door front is drawn on top).
		int nw = max(ival(cell(c + ivec2(-1, 0)).g), 1);
		vec3 base = wall_caps[clamp(nw, 0, 11)];
		col = texture(tex_wall_cap, p).rgb * base * 1.45;
		col *= 1.0 + (1.0 - smoothstep(0.0, 0.1, fract(p.y))) * 0.18 * (is_solid(c + ivec2(0, -1)) ? 0.0 : 1.0);
		col *= 1.0 + (1.0 - smoothstep(0.0, 0.05, (1.0 - FACE_H) - fract(p.y))) * 0.22;
		float lw2 = dot(col, vec3(0.299, 0.587, 0.114));
		col = mix(col, vec3(lw2 * 0.7), zone_view * 0.6);
	} else if (w > 0) {
		col = wall_col(w, p, c);
		if (!outdoor) {
			col *= lighting(p);
		}
		float lw = dot(col, vec3(0.299, 0.587, 0.114));
		col = mix(col, vec3(lw * 0.7), max(zone_view * 0.6, power_view * 0.75));
	} else {
		if (f > 0) {
			col = floor_col(f, p, c);
		} else {
			col = ground(p);
			float wm = water_field(p);
			if (wm > 0.5) {
				col = water(p, wm);
			} else {
				col *= mix(1.0, 0.72, smoothstep(0.36, 0.5, wm));  // wet bank
				if (obstacle_style == 1) {
					col *= 1.0 - 0.4 * trees(p - SHADOW_DIR * 0.32, true).a;
					vec4 t = trees(p, false);
					col = mix(col, t.rgb, t.a);
				} else {
					col *= 1.0 - 0.45 * smoothstep(0.02, 0.3, rock_h(p - SHADOW_DIR * 0.42));
					vec4 r = rock(p);
					col = mix(col, r.rgb, r.a);
				}
			}
		}
		// Lamp light: built floors (and everything underground) are dark until lit
		if (f > 0 || !outdoor) {
			float lt = light_at(p);
			col *= lighting(p);
			col += vec3(0.05, 0.04, 0.015) * lt;   // warm tint from the lamps
		}
		col *= 1.0 - 0.5 * wall_shadow(p);
		if (f > 0) {
			float ao = ambient_occlusion(p, c);
			col *= 1.0 - 0.34 * ao * ao;
		}
		if (zone_view > 0.0) {
			// Zones map mode: wash out the scene and paint rooms in their zone colours
			float lum0 = dot(col, vec3(0.299, 0.587, 0.114));
			col = mix(col, vec3(lum0 * 0.55), zone_view * 0.7);
			if (z > 0) {
				vec4 zc = zone_colors[z];
				vec2 l = fract(p);
				col = mix(col, zc.rgb, zone_view * 0.55);
				float edge = 0.0;
				if (ival(cell(c + ivec2(-1, 0)).a) != z) edge = max(edge, 1.0 - smoothstep(0.04, 0.09, l.x));
				if (ival(cell(c + ivec2(1, 0)).a) != z)  edge = max(edge, 1.0 - smoothstep(0.04, 0.09, 1.0 - l.x));
				if (ival(cell(c + ivec2(0, -1)).a) != z) edge = max(edge, 1.0 - smoothstep(0.04, 0.09, l.y));
				if (ival(cell(c + ivec2(0, 1)).a) != z)  edge = max(edge, 1.0 - smoothstep(0.04, 0.09, 1.0 - l.y));
				col = mix(col, zc.rgb * 1.3, edge * zone_view * 0.9);
				// Diagonal hatching so zones read even on dark floors
				float hatch = step(0.85, fract((p.x - p.y) * 2.5));
				col = mix(col, zc.rgb * 1.2, hatch * zone_view * 0.25);
			}
		}
		if (power_view > 0.0) {
			// Power map mode: dim everything so cables and devices stand out
			float lum1 = dot(col, vec3(0.299, 0.587, 0.114));
			col = mix(col, vec3(lum1 * 0.4), power_view * 0.8);
		}
		if (show_grid) {
			vec2 l = fract(p);
			float g = max(1.0 - smoothstep(0.0, 0.02, l.x), 1.0 - smoothstep(0.0, 0.02, l.y));
			col = mix(col, vec3(1.0), g * (f > 0 ? 0.06 : 0.03));
		}
	}
	// Drifting cloud shadows
	if (outdoor) {
		float cloud = smoothstep(0.48, 0.74, fbm(p * 0.04 + vec2(TIME * 0.011, TIME * 0.005)));
		col *= 1.0 - cloud * 0.2;
	}
	col *= ambient;
	// Colour grade: slightly desaturated, cooler in the shadows, a touch more contrast
	float lum = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(lum), col, 0.8);
	col = mix(col, col * vec3(0.9, 0.96, 1.06), 1.0 - smoothstep(0.0, 0.45, lum));
	col = clamp((col - 0.45) * 1.08 + 0.45, 0.0, 1.0);
	COLOR = vec4(col, 1.0);
}
