class_name XRayView
extends Control
## An X-ray of one person, built like a real film: the soft tissue, every organ and every
## bone group are separate density layers (assets/xray/, made by tools/gen_xray.py) that
## add up on a dark film. Damaged organs glow red; a broken long bone is drawn in two
## pieces with a gap (knocked out of line until it's set); set bones get a metal plate and
## screws; bullets show as bright metal fragments. Numbers match the injury list.
## Drawn front-on: the patient's left is on the viewer's right.

const W := 300.0
const H := 560.0
const HURT := Color(1.0, 0.25, 0.18)
## Drawn this much larger than the film coordinates.
const S := 1.18

## Long bones: [top, bottom] in the 300 x 560 film coordinates.
const BONES := {
	"l_humerus": [Vector2(192, 120), Vector2(205, 210)],
	"l_forearm": [Vector2(206, 216), Vector2(212, 298)],
	"r_humerus": [Vector2(108, 120), Vector2(95, 210)],
	"r_forearm": [Vector2(94, 216), Vector2(88, 298)],
	"l_femur": [Vector2(180, 336), Vector2(174, 436)],
	"l_tibia": [Vector2(174, 450), Vector2(176, 530)],
	"r_femur": [Vector2(120, 336), Vector2(126, 436)],
	"r_tibia": [Vector2(126, 450), Vector2(124, 530)],
}
## Where an injury on each other part is marked.
const SPOT := {
	"skull": Vector2(160, 34), "brain": Vector2(150, 48), "spine": Vector2(150, 250), "ribs": Vector2(190, 150),
	"heart": Vector2(158, 186), "lung_l": Vector2(178, 150), "lung_r": Vector2(122, 150), "liver": Vector2(128, 222),
	"stomach": Vector2(172, 228), "kidneys": Vector2(150, 262), "pelvis": Vector2(178, 300),
}
const ORGANS := ["brain", "lung_l", "lung_r", "heart", "liver", "stomach", "kidneys"]
const FLAT_BONES := ["skull", "spine", "ribs", "pelvis"]

static var _tex := {}

var person: Person
var _t := 0.0
var _film: Control
var _marks: Control


func _ready() -> void:
	custom_minimum_size = Vector2(W, H) * S
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_film = Control.new()
	_film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_film.set_anchors_preset(Control.PRESET_FULL_RECT)
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_film.material = add
	_film.draw.connect(_draw_film)
	add_child(_film)
	_marks = Control.new()
	_marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marks.set_anchors_preset(Control.PRESET_FULL_RECT)
	_marks.draw.connect(_draw_marks)
	add_child(_marks)


func _process(delta: float) -> void:
	_t += delta
	if visible:
		queue_redraw()
		_film.queue_redraw()
		_marks.queue_redraw()


static func layer(name: String) -> Texture2D:
	if not _tex.has(name):
		var path := "res://assets/xray/%s.png" % name
		_tex[name] = load(path) if ResourceLoader.exists(path) else null
	return _tex[name]


static func spot(part: String) -> Vector2:
	if BONES.has(part):
		var seg: Array = BONES[part]
		return (Vector2(seg[0]) + Vector2(seg[1])) * 0.5
	return SPOT.get(part, Vector2(150, 200))


## Top-left of the film in film coordinates (each draw function scales by S first).
func _origin() -> Vector2:
	return ((size / S - Vector2(W, H)) * 0.5).floor()


## Worst injury of one kind on a part.
func _worst(part: String, kind: String) -> Dictionary:
	var w := {}
	if person == null:
		return w
	for inj: Dictionary in person.injuries:
		if inj["part"] == part and inj["kind"] == kind and (w.is_empty() or float(inj["sev"]) > float(w["sev"])):
			w = inj
	return w


# ---------------------------------------------------------------- the film (normal blend)

func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(S, S))
	var o := _origin()
	draw_rect(Rect2(o, Vector2(W, H)), Color(0.015, 0.03, 0.045))
	# Faint light-box glow toward the middle
	for k in 10:
		draw_rect(Rect2(o + Vector2(k * 6, k * 9), Vector2(W - k * 12, H - k * 18)), Color(0.12, 0.2, 0.26, 0.006 * (10 - k)))
	draw_rect(Rect2(o, Vector2(W, H)), Color(0.55, 0.75, 0.9, 0.35), false, 1.0)
	# Film markers: side letters and a scale bar, like a real radiograph
	var font := ThemeDB.fallback_font
	draw_string(font, o + Vector2(W - 22, 22), "L", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.8, 0.9, 1.0, 0.7))
	draw_string(font, o + Vector2(10, 22), "R", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.8, 0.9, 1.0, 0.7))
	for k in 6:
		draw_line(o + Vector2(12, H - 60 + k * 8), o + Vector2(18 if k % 5 else 22, H - 60 + k * 8), Color(0.7, 0.85, 1.0, 0.5), 1.0)


# ---------------------------------------------------------------- the film (additive)

func _layer_rect(tex: Texture2D, col: Color, shift: Vector2 = Vector2.ZERO) -> void:
	_film.draw_texture_rect(tex, Rect2(_origin() + shift, Vector2(W, H)), false, col)


## Draws only rows y0..y1 (film coordinates) of a layer, moved by shift.
func _layer_part(tex: Texture2D, y0: float, y1: float, col: Color, shift: Vector2) -> void:
	var k := tex.get_height() / H
	_film.draw_texture_rect_region(tex, Rect2(_origin() + Vector2(0, y0) + shift, Vector2(W, y1 - y0)),
		Rect2(0, y0 * k, tex.get_width(), (y1 - y0) * k), col)


func _draw_film() -> void:
	if person == null:
		return
	_film.draw_set_transform(Vector2.ZERO, 0.0, Vector2(S, S))
	var pulse := 0.75 + 0.25 * sin(_t * 5.0)
	var bone_col := Color(0.86, 0.94, 1.0)
	var fl := layer("flesh")
	if fl:
		_layer_rect(fl, Color(0.42, 0.6, 0.72))
	for organ: String in ORGANS:
		var tex := layer("organ_" + organ)
		if tex == null:
			continue
		var w := _worst(organ, "organ")
		var c := Color(0.55, 0.72, 0.85)
		if not w.is_empty():
			var k := clampf(0.5 + float(w["sev"]), 0.0, 1.4)
			c = Color(HURT.r * k * 1.6, HURT.g * k, HURT.b * k) * (pulse if not w["treated"] else 0.8)
			_layer_rect(tex, c)          # twice: damaged organs stand out
		_layer_rect(tex, c)
	for part: String in FLAT_BONES:
		var tex := layer("bone_" + part)
		if tex:
			_layer_rect(tex, bone_col)
	for part: String in BONES:
		var tex := layer("bone_" + part)
		if tex == null:
			continue
		var fr := _worst(part, "fracture")
		if fr.is_empty():
			_layer_rect(tex, bone_col)
			continue
		# Broken: two pieces with a gap; out of line until a doctor sets it
		var seg: Array = BONES[part]
		var a: Vector2 = seg[0]
		var b: Vector2 = seg[1]
		var mid := a.lerp(b, 0.5).y
		var shift := Vector2.ZERO
		if not fr["treated"]:
			var side := 1.0 if (b - a).x >= 0.0 else -1.0
			shift = Vector2(side * (3.0 + 6.0 * float(fr["sev"])), 1.5 + 3.0 * float(fr["sev"]))
		_layer_part(tex, 0.0, mid - 0.5, bone_col, Vector2.ZERO)
		_layer_part(tex, mid + 1.0, H, bone_col, shift + Vector2(0, 1.5))
	# Bullets and their fragments: bright metal
	var n := 0
	for inj: Dictionary in person.injuries:
		n += 1
		if inj["kind"] != "gunshot":
			continue
		var at := _origin() + _wound_at(inj, n)
		var rng := RandomNumberGenerator.new()
		rng.seed = n * 977 + int(float(inj["sev"]) * 1000)
		var slug := PackedVector2Array()
		for k in 8:
			slug.append(at + Vector2.from_angle(TAU * k / 8.0) * rng.randf_range(2.8, 4.6) * Vector2(1.0, 1.4))
		_film.draw_circle(at, 9.0, Color(0.25, 0.3, 0.35))
		_film.draw_colored_polygon(slug, Color(1, 1, 1))
		_film.draw_colored_polygon(slug, Color(1, 1, 1))
		for k in 5 + int(float(inj["sev"]) * 6):
			var d := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(4.0, 12.0)
			_film.draw_circle(at + d, rng.randf_range(0.6, 1.2), Color(0.9, 0.95, 1.0))


## Where a wound is marked (slightly spread out so tags don't overlap).
func _wound_at(inj: Dictionary, n: int) -> Vector2:
	return spot(String(inj["part"])) + Vector2(((n * 7) % 9) - 4, ((n * 5) % 7) - 3)


# ---------------------------------------------------------------- marks (normal blend)

func _draw_marks() -> void:
	if person == null:
		return
	_marks.draw_set_transform(Vector2.ZERO, 0.0, Vector2(S, S))
	var o := _origin()
	var font := ThemeDB.fallback_font
	var pulse := 0.6 + 0.4 * sin(_t * 5.0)
	# Fractures: a red halo at the break; a plate and screws once set
	for inj: Dictionary in person.injuries:
		if inj["kind"] != "fracture":
			continue
		var part := String(inj["part"])
		var at := o + spot(part)
		if inj["treated"]:
			if BONES.has(part):
				var seg: Array = BONES[part]
				var dir := (Vector2(seg[1]) - Vector2(seg[0])).normalized()
				var c := o + Vector2(seg[0]).lerp(Vector2(seg[1]), 0.5)
				_marks.draw_line(c - dir * 18.0, c + dir * 18.0, Color(0.92, 0.96, 1.0), 3.2)
				for k in [-14.0, -7.0, 7.0, 14.0]:
					var sp: Vector2 = c + dir * k
					_marks.draw_line(sp - dir.orthogonal() * 5.0, sp + dir.orthogonal() * 5.0, Color(1, 1, 1), 1.6)
			else:
				_marks.draw_arc(at, 10.0, 0, TAU, 24, Color(0.95, 0.8, 0.35, 0.8), 1.5, true)
		else:
			for r in [16.0, 11.0, 7.0]:
				_marks.draw_circle(at, r, Color(HURT, 0.09 * pulse))
			if not BONES.has(part):
				# Crack line on a flat bone
				var crack := PackedVector2Array()
				for k in 6:
					crack.append(at + Vector2(-8.0 + k * 3.2, (4.0 if k % 2 == 0 else -4.0)))
				_marks.draw_polyline(crack, Color(1.0, 0.35, 0.25, 0.95), 1.6, true)
	# Wounds on soft tissue, then numbered tags for every injury
	var n := 0
	for inj: Dictionary in person.injuries:
		n += 1
		var at := o + _wound_at(inj, n)
		var sev := float(inj["sev"])
		var col := HURT if not inj["treated"] else Color(0.95, 0.8, 0.35)
		match String(inj["kind"]):
			"gunshot":
				_marks.draw_arc(at, 7.0 + sev * 4.0, 0, TAU, 20, Color(col, 0.7), 1.2, true)
			"laceration":
				_marks.draw_line(at + Vector2(-8, 4), at + Vector2(8, -4), Color(col, 0.85), 2.0, true)
				for k in 4:
					var p: Vector2 = at + Vector2(-6 + k * 4, 3 - k * 2)
					_marks.draw_line(p + Vector2(-1.5, -2), p + Vector2(1.5, 2), Color(col, 0.7), 1.0)
			"burn":
				_marks.draw_circle(at, 8.0 + sev * 7.0, Color(1.0, 0.55, 0.15, 0.22 * (pulse if not inj["treated"] else 0.6)))
			"bruise":
				_marks.draw_circle(at, 6.0 + sev * 6.0, Color(0.65, 0.4, 0.95, 0.22))
		var tag := at + Vector2(13, -11)
		_marks.draw_line(at, tag, Color(col, 0.6), 1.0)
		_marks.draw_circle(tag, 8.0, Color(0, 0, 0, 0.8))
		_marks.draw_arc(tag, 8.0, 0, TAU, 18, col, 1.4, true)
		_marks.draw_string(font, tag + Vector2(-3.6 if n < 10 else -7.0, 4.6), str(n), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color.WHITE)
	# Scan line sweeping down the film
	var sy := fmod(_t * 90.0, H + 60.0) - 30.0
	if sy > 0.0 and sy < H - 3.0:
		_marks.draw_rect(Rect2(o + Vector2(0, sy), Vector2(W, 2)), Color(0.55, 0.85, 1.0, 0.1))
