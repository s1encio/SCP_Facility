class_name Emblem
extends Control
## Animated facility emblem for the main menu.
##
## If res://assets/logo.png exists it is drawn in the centre instead of the
## built-in hexagon mark, so you can drop in your own logo image.

const CUSTOM_LOGO := "res://assets/logo.png"

var _angle := 0.0
var _glitch := 0.0
var _logo: Texture2D


func _ready() -> void:
	if ResourceLoader.exists(CUSTOM_LOGO):
		_logo = load(CUSTOM_LOGO)


func _process(delta: float) -> void:
	_angle += delta * 0.15
	# Faulty-light flicker and the occasional glitch
	var dip := 1.0
	if randf() < 0.015:
		dip = randf_range(0.35, 0.8)
	modulate.a = lerpf(modulate.a, dip, 0.6)
	if _glitch > 0.0:
		_glitch -= delta
	elif randf() < 0.004:
		_glitch = randf_range(0.06, 0.18)
	queue_redraw()


func _draw() -> void:
	var c := size / 2.0
	var r := minf(size.x, size.y) / 2.0 - 4.0
	var accent := UiStyle.ACCENT

	# Rotating segmented outer ring
	var segments := 60
	for i in segments:
		if i % 5 == 4:
			continue
		var a0 := _angle + TAU * i / segments
		var a1 := a0 + TAU / segments * 0.6
		draw_arc(c, r, a0, a1, 4, Color(accent, 0.55), 3.0, true)
	# Counter-rotating thin ring with tick marks
	draw_arc(c, r * 0.9, 0, TAU, 96, Color(accent, 0.25), 1.0, true)
	for i in 24:
		var a := -_angle * 1.6 + TAU * i / 24
		var dir := Vector2.from_angle(a)
		draw_line(c + dir * r * 0.86, c + dir * r * 0.9, Color(accent, 0.6), 2.0, true)

	if _logo:
		var s := r * 1.5
		var tex_size := _logo.get_size()
		var k := s / maxf(tex_size.x, tex_size.y)
		var draw_size := tex_size * k
		draw_texture_rect(_logo, Rect2(c - draw_size / 2.0, draw_size), false)
		return

	# Hexagon mark
	var outer := _hexagon(c, r * 0.76)
	var inner := _hexagon(c, r * 0.62)
	draw_colored_polygon(outer, Color(0.03, 0.03, 0.03, 0.92))
	draw_polyline(_closed(outer), accent, 7.0, true)
	draw_polyline(_closed(inner), Color(accent, 0.7), 2.0, true)
	# Locking bolts on the hexagon corners
	for p in outer:
		var dir := (p - c).normalized()
		draw_line(p + dir * 6.0, p + dir * r * 0.12, accent, 6.0, true)
		draw_circle(p + dir * r * 0.12, 4.5, UiStyle.RED)

	var font: Font = UiStyle.FONT_HEAD
	var fs := int(r * 0.46)
	var text := "SCP"
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var base := c + Vector2(-w / 2.0, fs * 0.36)
	if _glitch > 0.0:
		var off := Vector2(randf_range(-8, 8), randf_range(-2, 2))
		draw_string(font, base + off, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(UiStyle.RED, 0.8))
		draw_string(font, base - off * 0.6, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.3, 0.8, 0.9, 0.35))
	draw_string_outline(font, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0, 0, 0, 0.8))
	draw_string(font, base, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.93, 0.92, 0.87))
	var sub := "CONTAINMENT DIVISION"
	var sub_font: Font = UiStyle.FONT_MONO
	var sfs := int(r * 0.07)
	var sw := sub_font.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs).x
	draw_string(sub_font, c + Vector2(-sw / 2.0, r * 0.4), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, sfs, Color(accent, 0.75))


func _hexagon(c: Vector2, radius: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 6:
		pts.append(c + Vector2.from_angle(TAU * i / 6.0 - PI / 2.0) * radius)
	return pts


func _closed(pts: PackedVector2Array) -> PackedVector2Array:
	var out := pts.duplicate()
	out.append(pts[0])
	return out
