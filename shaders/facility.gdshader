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
uniform sampler2D tex_terrazzo : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_vinyl : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_hazard : repeat_enable, filter_linear_mipmap;
// Terrain detail (see tools/gen_terrain.py): multipliers that average 0.5
uniform sampler2D tex_ground : repeat_enable, filter_linear_mipmap;   // grass, sand or snow
uniform sampler2D tex_soil : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_rock : repeat_enable, filter_linear_mipmap;
uniform sampler2D tex_foliage : repeat_enable, filter_linear_mipmap;
uniform float rock_snow = 0.0;
uniform int tree_kind = 0;        // 0 broadleaf, 1 conifer, 2 palm    // snow lying on rock tops (alpine sites)

uniform vec3 wall_caps[16];        // wall-top colour per wall type
const float WALL_TYPES = 12.0;     // rows in tex_wall_faces
uniform float power_view = 0.0;   // 0..1, Power map mode
uniform float indoor_dark = 0.55; // brightness of built floors with no lamp light
uniform float light_boost = 0.6;  // how much lamp light adds
uniform float daylight = 1.0;     // surface only: 1 at noon, low at night (lamps still light their area)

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

// Walls that block light: everything except observation glass.
bool is_opaque_wall(ivec2 c) {
	int w = ival(cell(c).g);
	return w > 0 && w != 6;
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

// Detail texture sampled at two scales/rotations and blended by noise, so the
// 4x4-tile repeat is never visible. Textures are multipliers averaging 0.5.
vec3 detail(sampler2D t, vec2 p) {
	vec3 a = texture(t, p * 0.25).rgb;
	vec2 q = vec2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 0.17 + vec2(0.37, 0.71);
	vec3 b = texture(t, q).rgb;
	float m = smoothstep(0.3, 0.7, noise(p * 0.21 + 7.0));
	return mix(a, b, m) * 2.0;
}

// Gentle rolling relief, lit from the sun: hills and hollows across the map.
float relief(vec2 p) {
	float amp = ground_style == 2 ? 0.9 : 1.5;
	return fbm(p * 0.045) * amp + noise(p * 0.3) * 0.18;
}

float relief_light(vec2 p) {
	float e = 0.6;
	float dx = relief(p + vec2(e, 0.0)) - relief(p - vec2(e, 0.0));
	float dy = relief(p + vec2(0.0, e)) - relief(p - vec2(0.0, e));
	vec3 n = normalize(vec3(-dx, -dy, 0.9));
	return clamp(dot(n, normalize(SUN_DIR)) / normalize(SUN_DIR).z, 0.6, 1.35);
}

const vec3 SOIL = vec3(0.33, 0.26, 0.17);

// near_obstacle: smoothed obstacle mask (0 open .. ~0.45 at the edge of rock/forest)
// wet: 0..1 how close to water
vec3 ground(vec2 p, float near_obstacle, float wet) {
	float big = fbm(p * 0.06);
	float mid = fbm(p * 0.23 + 3.1);
	vec3 c;
	if (ground_style == 3) {          // excavated rock floor: gravel and dust
		c = ground_color * detail(tex_soil, p * 1.3);
		c *= 0.82 + 0.3 * big;
		c *= 1.0 - 0.15 * smoothstep(0.6, 0.85, fbm(p * 1.3 + 9.0));
		c *= 0.96 + 0.05 * sin(p.x * 9.0 + p.y * 4.0 + fbm(p * 0.8) * 6.0);   // tool marks
		return c;
	}
	vec3 dt = detail(tex_ground, p);
	c = ground_color * mix(vec3(1.0), dt, ground_style == 0 ? 1.4 : 1.1);   // crisper blades
	c *= 0.84 + 0.32 * big;
	float bare = smoothstep(0.64, 0.72, fbm(p * 0.13 + 21.0) + 0.08 * noise(p * 1.7));
	if (ground_style == 0) {          // grass: drier yellow meadows, worn bare patches
		c = mix(c, c * vec3(1.18, 1.05, 0.7), smoothstep(0.55, 0.75, mid) * 0.7);
		c = mix(c, c * vec3(0.82, 0.92, 0.85), smoothstep(0.45, 0.25, mid) * 0.5);
		c = mix(c, SOIL * detail(tex_soil, p), bare * 0.9);
		// Mud and lush dark grass along water
		c = mix(c, c * vec3(0.75, 0.85, 0.7), smoothstep(0.0, 0.6, wet) * 0.6);
		c = mix(c, SOIL * 0.55 * detail(tex_soil, p * 1.4), smoothstep(0.65, 1.0, wet));
	} else if (ground_style == 1) {   // sand: damp darker hollows, wet sand at the shore
		c = mix(c, c * vec3(0.88, 0.85, 0.82), smoothstep(0.5, 0.25, mid) * 0.6);
		c = mix(c, c * 0.62 * vec3(0.9, 0.92, 0.95), smoothstep(0.3, 0.9, wet));
	} else {                          // snow: blue shadowed hollows, wind-scoured gravel
		c = mix(c, c * vec3(0.88, 0.94, 1.05), smoothstep(0.45, 0.7, mid) * 0.7);
		c = mix(c, obstacle_color * 0.55 * detail(tex_soil, p), bare * 0.35);
		c = mix(c, c * vec3(0.85, 0.9, 0.95), smoothstep(0.4, 1.0, wet));
	}
	// Ground around obstacles: scree under rocks, leaf litter under trees, drifts at ice
	float apron = smoothstep(0.1, 0.5, near_obstacle + (fbm(p * 0.7 + 13.0) - 0.5) * 0.35);
	apron *= 0.55 + 0.45 * smoothstep(0.3, 0.6, noise(p * 1.9));
	if (obstacle_style == 0) {
		vec3 scree = mix(obstacle_color, SOIL, 0.45) * 0.7 * detail(tex_soil, p * 1.6 + 3.0);
		c = mix(c, scree, apron * 0.6);
	} else if (obstacle_style == 1) {
		c = mix(c, mix(SOIL, ground_color, 0.4) * 0.75 * detail(tex_soil, p * 1.2), apron * 0.7);
	} else {
		c = mix(c, c * 1.08, apron);
	}
	return c * relief_light(p);
}

vec3 water(vec2 p, float m, vec3 bed) {
	float depth = smoothstep(0.5, 0.95, m);
	vec3 shallow = water_color * 1.35 + vec3(0.02, 0.06, 0.05);
	vec3 deep = water_color * 0.62;
	vec3 c = mix(shallow, deep, depth);
	// The bottom shows through near the shore
	c = mix(bed * water_color * 2.2, c, clamp(0.35 + depth * 1.6, 0.0, 1.0));
	// Ripples: a normal from two scrolling noise layers, sun glints and sky reflection
	float t = TIME * 0.35;
	vec2 q1 = p * 2.2 + vec2(t, t * 0.6);
	vec2 q2 = p * 3.1 - vec2(t * 0.7, -t * 0.5);
	float e = 0.08;
	float h0 = noise(q1) + 0.6 * noise(q2);
	float hx = noise(q1 + vec2(e, 0.0)) + 0.6 * noise(q2 + vec2(e, 0.0));
	float hy = noise(q1 + vec2(0.0, e)) + 0.6 * noise(q2 + vec2(0.0, e));
	vec3 n = normalize(vec3(-(hx - h0) / e * 0.12, -(hy - h0) / e * 0.12, 1.0));
	vec3 half_v = normalize(normalize(SUN_DIR) + vec3(0.0, 0.0, 1.0));
	float spec = pow(clamp(dot(n, half_v), 0.0, 1.0), 90.0);
	c += vec3(0.9, 0.92, 0.85) * spec * 0.55;
	c += vec3(0.05, 0.07, 0.08) * (n.x * -3.0 + n.y * -3.0) * 0.6;
	// Big slow swell
	c *= 0.94 + 0.1 * fbm(p * 0.3 + vec2(TIME * 0.02, 0.0));
	// Thin lapping edge
	float edge = 0.535 + 0.012 * sin(TIME * 1.3 + p.x * 2.3 + p.y * 1.7);
	float foam = 1.0 - smoothstep(0.5, edge, m);
	c = mix(c, vec3(0.82, 0.86, 0.86), foam * (0.3 + 0.35 * noise(p * 9.0 + TIME * 0.4)));
	return c;
}

float water_field(vec2 p) {
	return mask_smooth(p).r + (fbm(p * 0.9 + 40.0) - 0.5) * 0.34;
}

// Rocky / icy obstacle height field: crags with sharp ridges
float rock_h(vec2 p) {
	float m = mask_smooth(p).g + (fbm(p * 0.85 + 11.0) - 0.5) * 0.38;
	float body = smoothstep(0.4, 0.72, m);
	float ridged = 1.0 - abs(fbm(p * 1.1 + 5.0) * 2.0 - 1.0);
	float lumps = obstacle_style == 2 ? (0.6 + 0.8 * abs(fbm(p * 1.3 + 5.0) - 0.5) * 2.0)
									  : (0.4 + 0.75 * ridged * ridged + 0.25 * noise(p * 4.0));
	return body * lumps * (0.7 + 0.6 * smoothstep(0.55, 0.9, m));
}

vec4 rock(vec2 p) {
	float h = rock_h(p);
	if (h < 0.01) {
		return vec4(0.0);
	}
	float e = 0.04;
	float dx = rock_h(p + vec2(e, 0.0)) - rock_h(p - vec2(e, 0.0));
	float dy = rock_h(p + vec2(0.0, e)) - rock_h(p - vec2(0.0, e));
	vec3 n = normalize(vec3(-dx / (2.0 * e) * 0.55, -dy / (2.0 * e) * 0.55, 1.0));
	float l = clamp(dot(n, normalize(SUN_DIR)) / normalize(SUN_DIR).z, 0.0, 1.6);
	vec3 base = obstacle_color * detail(tex_rock, p * 1.3);
	vec3 c = base * (0.35 + 0.6 * min(l, 1.35));
	// Crevices between crags stay dark (cheap occlusion from the height field)
	c *= mix(0.6, 1.05, smoothstep(0.05, 0.6, h));
	if (obstacle_style == 2) {
		c = mix(c, vec3(0.92, 0.97, 1.0), 0.12) + pow(l, 10.0) * 0.3;
	} else {
		c = mix(c, c * vec3(0.8, 0.95, 0.75), smoothstep(0.62, 0.8, fbm(p * 2.5)) * 0.35);  // moss
		// Snow lying on flat, high, sunlit tops
		// Snow sits in broad patches on the higher, gentler parts of each rock
		float patch_n = fbm(p * 0.9 + 31.0);
		float sn = rock_snow * smoothstep(0.72, 0.86, h * 0.55 + patch_n * 0.6) * smoothstep(0.75, 0.95, n.z);
		c = mix(c, vec3(0.86, 0.89, 0.93) * (0.7 + 0.4 * l), sn);
	}
	return vec4(c, smoothstep(0.0, 0.12, h));
}

// ------------------------------------------------------------------ trees
// Three kinds, chosen per location: 0 broadleaf (clumped, lobed crown),
// 1 conifer (star of branches, cone-shaped), 2 palm (radial fronds).
// tree_at returns the canopy height at p (-1 = no tree) and its shaded colour.


// One broadleaf crown: a few overlapping leafy clumps around a centre.
float broadleaf(vec2 p, vec2 center, float R, float seed, bool want_col, inout vec3 col) {
	float best = -1.0;
	for (int j = 0; j < 7; j++) {
		float fj = float(j);
		float ang = seed * TAU + fj * 2.4;
		vec2 off = j == 0 ? vec2(0.0) : vec2(cos(ang), sin(ang)) * R * (0.3 + 0.25 * hash(vec2(seed, fj)));
		float sr = R * (j == 0 ? 0.55 : 0.34 + 0.12 * hash(vec2(fj, seed)));
		vec2 d = (p - center - off) / sr;
		float dd = dot(d, d);
		vec2 dir = d / max(sqrt(dd), 0.001);
		float rim = 0.22 * noise(dir * 3.0 + vec2(seed * 31.0, fj * 7.0)) + 0.22 * noise(p * 11.0 + seed * 13.0);
		if (dd < 1.0 - rim) {
			float hh = sqrt(max(1.0 - dd, 0.0)) * sr * 0.7 + R * (j == 0 ? 0.75 : 0.55);
			if (hh > best) {
				best = hh;
				if (want_col) {
					vec3 n = normalize(vec3(d * 0.7, sqrt(max(1.0 - dd, 0.0)) + 0.45));
					float l = clamp(dot(n, normalize(SUN_DIR)), 0.0, 1.0);
					vec3 leaf = detail(tex_foliage, p * 2.2 + vec2(seed * 9.0));
					float leaf_l = dot(leaf, vec3(0.333));
					// Leaves catch the light unevenly: deep gaps, bright sunlit tufts
					float lit = (0.3 + 0.95 * l) * (0.55 + 0.6 * leaf_l);
					col = leaf * lit;
					col *= mix(0.72, 1.0, smoothstep(1.0, 0.5, dd + rim));   // clump edges fall into shade
				}
			}
		}
	}
	return best;
}

float conifer(vec2 p, vec2 center, float R, float seed, bool want_col, inout vec3 col) {
	vec2 v = p - center;
	float dist = length(v) / R;
	if (dist >= 1.0) {
		return -1.0;
	}
	float a = atan(v.y, v.x);
	float nb = floor(8.0 + 5.0 * hash(vec2(seed, 2.0)));
	// Branch tips: a star outline, ragged with noise, with an inner tier of shorter branches
	float star = 0.5 + 0.5 * cos(nb * a + seed * 20.0);
	float star2 = 0.5 + 0.5 * cos(nb * a + seed * 20.0 + 3.14159);
	float edge = 0.55 + 0.45 * pow(star, 1.6);
	edge = max(edge, 0.6 * (0.6 + 0.4 * pow(star2, 1.6)));
	edge -= 0.12 * noise(vec2(a * 3.0, seed * 17.0) + p * 4.0);
	if (dist > edge) {
		return -1.0;
	}
	float h = (1.0 - dist) * R * 1.7 + 0.2;
	if (want_col) {
		vec2 out_dir = v / max(length(v), 0.001);
		vec3 n = normalize(vec3(out_dir * 0.85, 0.55));
		float l = clamp(dot(n, normalize(SUN_DIR)), 0.0, 1.0);
		// Each branch is a ridge: lit along its spine, dark in the gaps between branches
		float ridge = max(pow(star, 0.7), 0.7 * pow(star2, 0.7));
		float needles = dot(detail(tex_foliage, p * 3.5 + vec2(seed * 7.0)), vec3(0.333));
		vec3 base = vec3(0.82, 0.95, 0.9) * detail(tex_foliage, p * 2.0 + vec2(seed * 5.0));
		col = base * (0.25 + 0.95 * l) * (0.55 + 0.5 * ridge) * (0.7 + 0.45 * needles);
		col *= mix(0.65, 1.1, smoothstep(0.9, 0.0, dist));   // darker towards the tips
	}
	return h;
}

float palm(vec2 p, vec2 center, float R, float seed, bool want_col, inout vec3 col) {
	vec2 v = p - center;
	float len_v = length(v);
	float dist = len_v / R;
	if (dist >= 1.0) {
		return -1.0;
	}
	if (dist < 0.13) {   // crown: trunk top and coconuts
		if (want_col) {
			float nut = smoothstep(0.5, 0.7, noise(p * 30.0 + seed));
			col = mix(vec3(0.24, 0.17, 0.08), vec3(0.4, 0.32, 0.12), nut) * (0.7 + 0.5 * clamp(-v.x - v.y + 0.1, 0.0, 1.0) * 3.0);
		}
		return R * 1.25;
	}
	float nf = floor(7.0 + 3.0 * hash(vec2(seed, 5.0)));
	float a = atan(v.y, v.x) + dist * 0.5 * (hash(vec2(seed, 9.0)) - 0.5);   // fronds curve a little
	float sector = TAU / nf;
	float fa = (fract(a / sector + seed) - 0.5) * sector;     // angle from the frond's spine
	float side = fa * len_v;                                  // sideways distance in tiles
	float width = R * 0.2 * sin(3.14159 * clamp(dist * 1.1, 0.0, 1.0));
	if (abs(side) > width) {
		return -1.0;
	}
	// Leaflets: slanted strips along the frond with gaps between them
	float along = len_v * 26.0 / max(R, 0.3);
	float leaflet = fract(along - abs(side) / max(width, 0.01) * 1.6);
	if (leaflet > 0.62 && abs(side) > width * 0.18) {
		return -1.0;
	}
	float h = R * (1.2 - dist * 0.9);
	if (want_col) {
		vec2 out_dir = v / max(len_v, 0.001);
		vec3 n = normalize(vec3(out_dir * (0.3 + dist * 0.9) + vec2(-out_dir.y, out_dir.x) * sign(fa) * 0.4, 0.8));
		float l = clamp(dot(n, normalize(SUN_DIR)), 0.0, 1.0);
		float spine = 1.0 - smoothstep(0.0, width * 0.18, abs(side));
		vec3 base = mix(vec3(1.0), vec3(1.5, 1.35, 0.6), spine * 0.6);
		base *= mix(vec3(1.0), vec3(1.4, 1.2, 0.55), smoothstep(0.75, 1.0, dist) * hash(vec2(seed, floor(a / sector + seed))));  // dry frond tips
		col = base * (0.35 + 0.9 * l) * (0.75 + 0.5 * leaflet);
	}
	return h;
}

// Canopy at p from the trees of the surrounding tiles. Returns height (-1 = none).
float tree_at(vec2 p, bool want_col, out vec3 col) {
	col = vec3(0.0);
	ivec2 c0 = ivec2(floor(p));
	float best = -1.0;
	int per_tile = tree_kind == 2 ? 1 : 2;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			ivec2 c = c0 + ivec2(x, y);
			if (obstacle_at(c) < 0.5) {
				continue;
			}
			vec2 fc = vec2(c);
			for (int k = 0; k < 2; k++) {
				if (k >= per_tile) {
					break;
				}
				float fk = float(k);
				vec2 h = vec2(hash(fc + fk * 7.3), hash(fc * 1.7 + fk * 3.1));
				float seed = hash(fc * 0.37 + fk * 1.3 + 0.7);
				vec2 center = fc + 0.15 + h * 0.7;
				float size = hash(fc + fk * 1.9 + 0.5);
				vec3 tc = vec3(0.0);
				float th;
				if (tree_kind == 1) {
					th = conifer(p, center, 0.5 + 0.35 * size, seed, want_col, tc);
				} else if (tree_kind == 2) {
					th = palm(p, center, 0.75 + 0.35 * size, seed, want_col, tc);
				} else {
					// The odd emergent giant towers over the rest
					float R = 0.6 + 0.3 * size + step(0.93, seed) * 0.5;
					th = broadleaf(p, center, R, seed, want_col, tc);
				}
				if (th > best) {
					best = th;
					if (want_col) {
						// Per-tree colour: some trees yellower, some darker or bluer
						vec3 tint = mix(vec3(1.0), vec3(1.25, 1.12, 0.7), hash(vec2(seed, 3.0)) * 0.6);
						tint *= 0.8 + 0.35 * hash(vec2(seed, 4.0));
						col = obstacle_color * tc * tint;
						float tl = dot(col, vec3(0.299, 0.587, 0.114));
						col = mix(vec3(tl), col, 0.78);   // foliage is less saturated than it looks
					}
				}
			}
		}
	}
	return best;
}

// Shadow cast by the canopy onto whatever is below, softened by three samples.
float tree_shadow(vec2 p) {
	vec3 dummy;
	float s = 0.0;
	s += tree_at(p - SHADOW_DIR * 0.35, false, dummy) > -1.0 ? 1.0 : 0.0;
	s += tree_at(p - SHADOW_DIR * 0.55, false, dummy) > -1.0 ? 1.0 : 0.0;
	s += tree_at(p - SHADOW_DIR * 0.75 + vec2(0.04, -0.03), false, dummy) > -1.0 ? 1.0 : 0.0;
	return s / 3.0;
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
	} else if (f == 6) {     // EZ terrazzo, polished: catches lamp light
		col = texture(tex_terrazzo, p / 2.0).rgb;
		col += vec3(0.06) * light_at(p);
	} else if (f == 7) {     // LCZ vinyl
		col = texture(tex_vinyl, p / 2.0).rgb;
		col += vec3(0.03) * light_at(p);
	} else if (f == 8) {     // HCZ concrete
		col = texture(tex_hazard, p / 2.0).rgb;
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
	float row = float(clamp(w, 1, 12) - 1);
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
	vec3 base = wall_caps[clamp(w, 0, 15)];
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

// Observation glass (wall type 6): you see the floor through it. A thin pane runs along
// the wall, with steel rails on both sides, mullions between panes, a blue-green tint and
// diagonal reflections.
vec3 glass_col(int f, vec2 p, ivec2 c) {
	vec2 l = fract(p);
	bool horiz = is_solid(c + ivec2(-1, 0)) || is_solid(c + ivec2(1, 0)) || !(is_solid(c + ivec2(0, -1)) || is_solid(c + ivec2(0, 1)));
	vec3 steel = vec3(0.34, 0.36, 0.38);
	float d = fract((p.x + p.y) * 0.55);
	float glint = (smoothstep(0.0, 0.04, d) - smoothstep(0.07, 0.12, d)) * 0.14
		+ (smoothstep(0.18, 0.2, d) - smoothstep(0.21, 0.23, d)) * 0.07;
	if (horiz) {
		// Seen from the front like other walls: through the pane you see the room behind it
		ivec2 back = c + ivec2(0, -1);
		int fb = ival(cell(back).r);
		if (fb == 0 || is_solid(back)) fb = ival(cell(c + ivec2(0, 1)).r);
		vec2 q = vec2(p.x, float(back.y) + 0.35 + l.y * 0.6);   // the floor just behind the glass
		vec3 behind = fb > 0 ? floor_col(fb, q, back) : vec3(0.2);
		if (fb > 0 || !outdoor) behind *= lighting(q);
		float top = 1.0 - FACE_H;
		vec3 col;
		if (l.y < top - 0.07) {
			// Top edge of the pane seen from above: thin, mostly the floor beyond
			col = behind * vec3(0.8, 0.9, 0.95);
		} else if (l.y < top) {
			col = steel * 1.15;                       // top rail
		} else {
			float fy = (l.y - top) / FACE_H;
			col = behind * vec3(0.62, 0.78, 0.86) + vec3(0.03, 0.05, 0.06) + vec3(glint);
			col *= 1.0 - 0.25 * fy;                   // darker toward the bottom, like real glass
			if (fy > 0.9) col = steel * 0.85;         // sill
		}
		float mull = (1.0 - smoothstep(0.0, 0.035, l.x)) + smoothstep(0.965, 1.0, l.x);
		col = mix(col, steel * 0.75, clamp(mull, 0.0, 1.0) * step(top - 0.07, l.y));
		if (!outdoor) col *= mix(1.0, lighting(p), 0.5);
		return col;
	}
	// Running north-south: a thin pane seen from above, floor visible on both sides
	int fl = f;
	if (fl == 0) fl = ival(cell(c + ivec2(1, 0)).r);
	if (fl == 0) fl = ival(cell(c + ivec2(-1, 0)).r);
	vec3 under = fl > 0 ? floor_col(fl, p, c) : vec3(0.22, 0.23, 0.24);
	if (fl > 0 || !outdoor) under *= lighting(p);
	float pane = smoothstep(0.38, 0.41, l.x) * (1.0 - smoothstep(0.59, 0.62, l.x));
	vec3 col = mix(under, under * vec3(0.7, 0.85, 0.92) + vec3(0.04, 0.06, 0.07) + vec3(glint), pane);
	float rail = (smoothstep(0.34, 0.37, l.x) - smoothstep(0.4, 0.43, l.x))
		+ (smoothstep(0.57, 0.6, l.x) - smoothstep(0.63, 0.66, l.x));
	col = mix(col, steel * (outdoor ? 1.0 : lighting(p)), clamp(rail, 0.0, 1.0));
	return col;
}

// Soft shadow cast by walls to the north and west (light comes from the top-left).
float wall_shadow(vec2 p) {
	ivec2 c = ivec2(floor(p));
	vec2 l = fract(p);
	float sn = 1.0 - smoothstep(0.0, 0.6, l.y);
	float sw = 1.0 - smoothstep(0.0, 0.38, l.x);
	float s = 0.0;
	if (is_opaque_wall(c + ivec2(0, -1))) s = max(s, sn);
	if (is_opaque_wall(c + ivec2(-1, 0))) s = max(s, sw);
	if (is_opaque_wall(c + ivec2(-1, -1))) s = max(s, sn * sw);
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
		vec3 base = wall_caps[clamp(nw, 0, 15)];
		col = texture(tex_wall_cap, p).rgb * base * 1.45;
		col *= 1.0 + (1.0 - smoothstep(0.0, 0.1, fract(p.y))) * 0.18 * (is_solid(c + ivec2(0, -1)) ? 0.0 : 1.0);
		col *= 1.0 + (1.0 - smoothstep(0.0, 0.05, (1.0 - FACE_H) - fract(p.y))) * 0.22;
		float lw2 = dot(col, vec3(0.299, 0.587, 0.114));
		col = mix(col, vec3(lw2 * 0.7), zone_view * 0.6);
	} else if (w == 6) {
		col = glass_col(f, p, c);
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
			float wm = water_field(p);
			float near_obs = mask_smooth(p * 0.97 + 0.015).g;
			col = ground(p, near_obs, smoothstep(0.3, 0.5, wm));
			if (wm > 0.5) {
				col = water(p, wm, col);
			} else {
				if (obstacle_style == 1) {
					vec3 tcol;
					float th = tree_at(p, true, tcol);
					if (th > -1.0) {
						// Self-shadowing: a taller crown up-sun darkens this one
						vec3 dummy;
						float up = tree_at(p - SHADOW_DIR * 0.22, false, dummy);
						tcol *= up > th + 0.12 ? 0.6 : 1.0;
						col = tcol;
					} else {
						col *= 1.0 - 0.5 * tree_shadow(p);
					}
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
	if (outdoor && daylight < 0.999) {
		// Night: unlit ground goes dark and blue; lamp light keeps its area lit
		float lit = clamp(light_at(p) * 1.6, 0.0, 1.0);
		float k = mix(daylight, 1.0, lit);
		col *= k;
		col = mix(col, col * vec3(0.62, 0.74, 1.0), (1.0 - daylight) * (1.0 - lit) * 0.9);
	}
	// Colour grade: slightly desaturated, cooler in the shadows, a touch more contrast
	float lum = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(lum), col, 0.8);
	col = mix(col, col * vec3(0.9, 0.96, 1.06), 1.0 - smoothstep(0.0, 0.45, lum));
	col = clamp((col - 0.45) * 1.08 + 0.45, 0.0, 1.0);
	COLOR = vec4(col, 1.0);
}
