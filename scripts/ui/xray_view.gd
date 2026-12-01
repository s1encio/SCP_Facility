class_name XRayView
extends Control
## An X-ray of one person: skeleton and organs on a dark film, with damage marked.
## Broken bones show a crack (displaced while untreated, splinted once set), damaged
## organs glow red, wounds are marked on the body. Numbers match the injury list.
## Drawn front-on: the patient's left is on the viewer's right.

const W := 300.0
const H := 560.0
const BONE := Color(0.78, 0.9, 1.0)
const ORGAN := Color(0.55, 0.72, 0.9)
const HURT := Color(1.0, 0.28, 0.2)
const SET := Color(0.95, 0.8, 0.35)

## Bone segments (viewer space, 300x560 box).
const BONES := {
	"l_humerus": [Vector2(194, 116), Vector2(206, 212)],
	"l_forearm": [Vector2(206, 216), Vector2(212, 300)],
	"r_humerus": [Vector2(106, 116), Vector2(94, 212)],
	"r_forearm": [Vector2(94, 216), Vector2(88, 300)],
	"l_femur": [Vector2(170, 330), Vector2(174, 438)],
	"l_tibia": [Vector2(174, 444), Vector2(176, 534)],
	"r_femur": [Vector2(130, 330), Vector2(126, 438)],
	"r_tibia": [Vector2(126, 444), Vector2(124, 534)],
}
## Where an injury on each part is marked.
const SPOT := {
	"skull": Vector2(150, 44), "brain": Vector2(150, 52), "spine": Vector2(150, 250), "ribs": Vector2(122, 160),
	"heart": Vector2(160, 168), "lung_l": Vector2(178, 150), "lung_r": Vector2(122, 150), "liver": Vector2(128, 222),
	"stomach": Vector2(170, 226), "kidneys": Vector2(150, 262), "pelvis": Vector2(150, 312),
}

var person: Person
var _t := 0.0


func _ready() -> void:
	custom_minimum_size = Vector2(W, H)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
	_t += delta
	if visible:
		queue_redraw()


static func spot(part: String) -> Vector2:
	if BONES.has(part):
		var seg: Array = BONES[part]
		return (Vector2(seg[0]) + Vector2(seg[1])) * 0.5
	return SPOT.get(part, Vector2(150, 200))


## Worst damage to the part itself: fractures for bones, internal damage for organs
## (cuts, bruises and burns are marked on the body instead).
func _worst(part: String) -> Dictionary:
	var w := {}
	if person == null:
		return w
	var kind := "fracture" if Medical.PARTS.get(part, {}).get("type", "") == "bone" else "organ"
	for inj: Dictionary in person.injuries:
		if inj["part"] == part and inj["kind"] == kind and (w.is_empty() or float(inj["sev"]) > float(w["sev"])):
			w = inj
	return w


func _hurt_col(part: String, base: Color) -> Color:
	var w := _worst(part)
	if w.is_empty():
		return base
	var pulse := 0.75 + 0.25 * sin(_t * 5.0)
	var c := SET if w["treated"] else HURT
	return base.lerp(c, clampf(0.45 + float(w["sev"]) * 0.6, 0.0, 1.0) * (pulse if not w["treated"] else 1.0))


func _draw() -> void:
	var o := (size - Vector2(W, H)) * 0.5
	draw_set_transform(o, 0.0, Vector2.ONE)
	# Film: dark blue with a faint grid and scanlines
	draw_rect(Rect2(Vector2.ZERO, Vector2(W, H)), Color(0.02, 0.045, 0.07))
	for y in range(0, int(H), 28):
		draw_line(Vector2(0, y), Vector2(W, y), Color(0.3, 0.5, 0.7, 0.06), 1.0)
	for x in range(0, int(W), 28):
		draw_line(Vector2(x, 0), Vector2(x, H), Color(0.3, 0.5, 0.7, 0.06), 1.0)
	if person == null:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	_draw_flesh()
	_draw_organs()
	_draw_skeleton()
	_draw_wounds()
	# Scan line sweeping down
	var sy := fmod(_t * 90.0, H + 60.0) - 30.0
	draw_rect(Rect2(Vector2(0, sy), Vector2(W, 3)), Color(0.5, 0.85, 1.0, 0.12))
	draw_rect(Rect2(Vector2.ZERO, Vector2(W, H)), Color(0.6, 0.8, 1.0, 0.35), false, 1.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Soft tissue: a faint glow around the body.
func _draw_flesh() -> void:
	var c := Color(0.45, 0.65, 0.85, 0.09)
	draw_circle(Vector2(150, 56), 40, c)
	draw_rect(Rect2(Vector2(136, 90), Vector2(28, 22)), c)
	var torso := PackedVector2Array([Vector2(92, 110), Vector2(208, 110), Vector2(214, 160), Vector2(204, 250),
		Vector2(196, 300), Vector2(204, 335), Vector2(96, 335), Vector2(104, 300), Vector2(96, 250), Vector2(86, 160)])
	draw_colored_polygon(torso, c)
	for seg: Array in BONES.values():
		draw_line(seg[0], seg[1], c, 30.0)
	for x in [116.0, 184.0]:
		draw_circle(Vector2(x if x < 150 else x, 120), 18, c)


func _organ(part: String, pts: PackedVector2Array, base: Color) -> void:
	var col := _hurt_col(part, base)
	var fill := col
	fill.a = 0.28 if _worst(part).is_empty() else 0.55
	draw_colored_polygon(pts, fill)
	var loop := pts.duplicate()
	loop.append(pts[0])
	draw_polyline(loop, Color(col, 0.7), 1.2, true)


static func _ellipse(c: Vector2, r: Vector2, n: int = 18, rot: float = 0.0) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in n:
		var a := TAU * i / n
		out.append(c + Vector2(cos(a) * r.x, sin(a) * r.y).rotated(rot))
	return out


func _draw_organs() -> void:
	_organ("brain", _ellipse(Vector2(150, 50), Vector2(24, 19)), Color(0.75, 0.7, 0.85))
	_organ("lung_r", PackedVector2Array([Vector2(140, 122), Vector2(118, 126), Vector2(104, 150), Vector2(102, 192),
		Vector2(112, 204), Vector2(138, 196), Vector2(142, 150)]), ORGAN)
	_organ("lung_l", PackedVector2Array([Vector2(160, 122), Vector2(182, 126), Vector2(196, 150), Vector2(198, 192),
		Vector2(188, 204), Vector2(166, 198), Vector2(170, 178), Vector2(158, 150)]), ORGAN)
	_organ("heart", _ellipse(Vector2(160, 172), Vector2(15, 19), 16, -0.5), Color(0.85, 0.55, 0.6))
	_organ("liver", PackedVector2Array([Vector2(104, 208), Vector2(150, 206), Vector2(158, 214), Vector2(140, 236),
		Vector2(112, 240), Vector2(102, 226)]), Color(0.7, 0.55, 0.5))
	_organ("stomach", _ellipse(Vector2(170, 226), Vector2(18, 13), 16, 0.4), Color(0.75, 0.65, 0.55))
	_organ("kidneys", _ellipse(Vector2(130, 262), Vector2(8, 13)), Color(0.75, 0.55, 0.55))
	_organ("kidneys", _ellipse(Vector2(170, 262), Vector2(8, 13)), Color(0.75, 0.55, 0.55))
	# Intestines: a loose coil, no injuries of their own (counted as stomach)
	var col := Color(ORGAN, 0.18)
	for k in 4:
		draw_arc(Vector2(150, 272 + k * 6), 30 - k * 3, PI * 0.1, PI * 0.9 + k * 0.1, 16, col, 3.0, true)


## A bone as a glowing line: wide soft pass, then a bright core.
func _bone_line(a: Vector2, b: Vector2, wpx: float, col: Color) -> void:
	draw_line(a, b, Color(col, 0.18), wpx + 6.0, true)
	draw_line(a, b, Color(col, 0.85), wpx, true)
	draw_circle(a, wpx * 0.75, Color(col, 0.85))
	draw_circle(b, wpx * 0.75, Color(col, 0.85))


func _long_bone(part: String, wpx: float, twin: bool = false) -> void:
	var seg: Array = BONES[part]
	var a: Vector2 = seg[0]
	var b: Vector2 = seg[1]
	var col := _hurt_col(part, BONE)
	var fr := Medical.has_fracture(person, part)
	var lines: Array = [[a, b]]
	if twin:
		var n := (b - a).normalized().orthogonal() * 3.5
		lines = [[a + n, b + n], [a - n, b - n]]
	for ln: Array in lines:
		var p0: Vector2 = ln[0]
		var p1: Vector2 = ln[1]
		if fr.is_empty():
			_bone_line(p0, p1, wpx * (0.6 if twin else 1.0), col)
			continue
		# Broken in the middle: a gap and, while untreated, the lower half knocked out of line
		var mid := p0.lerp(p1, 0.52)
		var dir := (p1 - p0).normalized()
		var shift := Vector2.ZERO if fr["treated"] else dir.orthogonal() * 5.0 * float(fr["sev"])
		_bone_line(p0, mid - dir * 3.0, wpx * (0.6 if twin else 1.0), col)
		_bone_line(mid + dir * 3.0 + shift, p1 + shift * 0.5, wpx * (0.6 if twin else 1.0), col)
		var crack := PackedVector2Array()
		for k in 5:
			crack.append(mid + dir * (-3.0 + k * 1.5) + dir.orthogonal() * (4.0 if k % 2 == 0 else -4.0))
		draw_polyline(crack, Color(1, 0.9, 0.85, 0.9), 1.2, true)
	if not fr.is_empty() and fr["treated"]:
		# Splint: two straps across the break
		var mid2 := a.lerp(b, 0.52)
		var d2 := (b - a).normalized()
		for s in [-9.0, 9.0]:
			var c: Vector2 = mid2 + d2 * s
			draw_line(c - d2.orthogonal() * 9.0, c + d2.orthogonal() * 9.0, Color(SET, 0.9), 3.0)


func _draw_skeleton() -> void:
	# Skull and jaw
	var sc := _hurt_col("skull", BONE)
	draw_arc(Vector2(150, 54), 30, 0, TAU, 40, Color(sc, 0.2), 9.0, true)
	draw_arc(Vector2(150, 54), 30, 0, TAU, 40, Color(sc, 0.9), 3.0, true)
	draw_circle(Vector2(139, 60), 6, Color(0.02, 0.045, 0.07))
	draw_circle(Vector2(161, 60), 6, Color(0.02, 0.045, 0.07))
	draw_arc(Vector2(139, 60), 6, 0, TAU, 16, Color(sc, 0.6), 1.2, true)
	draw_arc(Vector2(161, 60), 6, 0, TAU, 16, Color(sc, 0.6), 1.2, true)
	draw_arc(Vector2(150, 76), 16, 0.15, PI - 0.15, 16, Color(sc, 0.85), 3.0, true)
	for k in 6:
		draw_line(Vector2(140 + k * 4, 82), Vector2(140 + k * 4, 86), Color(sc, 0.7), 1.5)
	if not Medical.has_fracture(person, "skull").is_empty():
		draw_polyline(PackedVector2Array([Vector2(160, 26), Vector2(156, 34), Vector2(163, 40), Vector2(158, 48)]),
			Color(1, 0.9, 0.85), 1.4, true)
	# Spine: vertebrae from the neck to the pelvis
	var spc := _hurt_col("spine", BONE)
	var broken_spine := not Medical.has_fracture(person, "spine").is_empty()
	for k in 22:
		var y := 94.0 + k * 9.6
		var wv := 7.0 + minf(k, 14) * 0.25
		var off := 4.0 if broken_spine and k > 15 and not Medical.has_fracture(person, "spine")["treated"] else 0.0
		draw_rect(Rect2(Vector2(150 - wv * 0.5 + off, y), Vector2(wv, 6.5)), Color(spc, 0.85))
	# Collarbones and shoulder blades
	draw_line(Vector2(150, 110), Vector2(108, 112), Color(BONE, 0.85), 3.5, true)
	draw_line(Vector2(150, 110), Vector2(192, 112), Color(BONE, 0.85), 3.5, true)
	draw_circle(Vector2(106, 116), 7, Color(BONE, 0.8))
	draw_circle(Vector2(194, 116), 7, Color(BONE, 0.8))
	# Ribs: six pairs curving round from the spine, and the sternum
	var rc := _hurt_col("ribs", BONE)
	var broken_ribs := Medical.has_fracture(person, "ribs")
	for k in 7:
		var y := 122.0 + k * 13.0
		var span := 40.0 + sin(PI * (k + 1) / 8.0) * 16.0
		for side in [-1.0, 1.0]:
			var pts := PackedVector2Array()
			for s in 9:
				var u := s / 8.0
				pts.append(Vector2(150 + side * (6 + span * sin(u * PI * 0.62)), y - 4 + u * u * 22.0 - sin(u * PI) * 8.0))
			var rib_col := rc
			if not broken_ribs.is_empty() and k == 3 and side > 0:
				# The cracked rib
				rib_col = HURT if not broken_ribs["treated"] else SET
				draw_polyline(pts.slice(0, 5), Color(rib_col, 0.9), 2.6, true)
				draw_polyline(pts.slice(5), Color(rib_col, 0.9), 2.6, true)
				continue
			draw_polyline(pts, Color(rib_col, 0.18), 6.0, true)
			draw_polyline(pts, Color(rib_col, 0.85), 2.4, true)
	draw_line(Vector2(150, 118), Vector2(150, 200), Color(rc, 0.85), 5.0, true)
	# Pelvis
	var pc := _hurt_col("pelvis", BONE)
	var pelvis := PackedVector2Array([Vector2(150, 292), Vector2(176, 286), Vector2(196, 296), Vector2(190, 318),
		Vector2(172, 330), Vector2(160, 322), Vector2(150, 330), Vector2(140, 322), Vector2(128, 330), Vector2(110, 318),
		Vector2(104, 296), Vector2(124, 286)])
	draw_colored_polygon(pelvis, Color(pc, 0.35))
	var loop := pelvis.duplicate()
	loop.append(pelvis[0])
	draw_polyline(loop, Color(pc, 0.9), 2.4, true)
	draw_circle(Vector2(130, 312), 8, Color(0.02, 0.045, 0.07))
	draw_circle(Vector2(170, 312), 8, Color(0.02, 0.045, 0.07))
	if not Medical.has_fracture(person, "pelvis").is_empty():
		draw_polyline(PackedVector2Array([Vector2(180, 292), Vector2(176, 300), Vector2(184, 306)]), Color(1, 0.9, 0.85), 1.4)
	# Limbs
	for part in ["l_humerus", "r_humerus", "l_femur", "r_femur"]:
		_long_bone(part, 5.0 if part.ends_with("femur") else 4.2)
	for part in ["l_forearm", "r_forearm", "l_tibia", "r_tibia"]:
		_long_bone(part, 4.0, true)
	# Hands and feet: a few small bones
	for side in [-1.0, 1.0]:
		var wrist := Vector2(150 + side * 62, 302)
		for f in 4:
			var tip := wrist + Vector2(side * (f - 1.5) * 4.0, 26 + (2 - absf(f - 1.5)) * 4.0)
			draw_line(wrist, tip, Color(BONE, 0.7), 1.6, true)
		var ankle := Vector2(150 + side * 26, 536)
		draw_line(ankle, ankle + Vector2(-side * 2, 12), Color(BONE, 0.8), 4.0, true)
		draw_line(ankle + Vector2(0, 10), ankle + Vector2(side * 14, 14), Color(BONE, 0.7), 3.0, true)


## Wounds on the body, numbered like the list beside the film.
func _draw_wounds() -> void:
	var font := ThemeDB.fallback_font
	var n := 0
	for inj: Dictionary in person.injuries:
		n += 1
		var at := spot(String(inj["part"])) + Vector2(((n * 7) % 9) - 4, ((n * 5) % 7) - 3)
		var sev := float(inj["sev"])
		var col := HURT if not inj["treated"] else SET
		match String(inj["kind"]):
			"gunshot":
				draw_circle(at, 3.5, col)
				draw_arc(at, 7.0 + sev * 4.0, 0, TAU, 20, Color(col, 0.6), 1.4, true)
			"laceration":
				draw_line(at - Vector2(7, -5), at + Vector2(7, -5), col, 2.4, true)
			"burn":
				draw_circle(at, 7.0 + sev * 6.0, Color(1.0, 0.55, 0.15, 0.35 if not inj["treated"] else 0.2))
			"bruise":
				draw_circle(at, 6.0 + sev * 5.0, Color(0.6, 0.35, 0.8, 0.35))
		# Number tag
		var tag := at + Vector2(12, -10)
		draw_circle(tag, 7.5, Color(0, 0, 0, 0.75))
		draw_arc(tag, 7.5, 0, TAU, 16, col, 1.2, true)
		draw_string(font, tag + Vector2(-3.5 if n < 10 else -7.0, 4.5), str(n), HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color.WHITE)
