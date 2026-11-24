class_name MenuBackground
extends Control
## Dark animated backdrop: drifting grid, slow scan line and a vignette.

var _t := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


func _draw() -> void:
	var s := size
	draw_rect(Rect2(Vector2.ZERO, s), UiStyle.BG_DEEP)
	var step := 48.0
	var off := fmod(_t * 6.0, step)
	var grid := Color(UiStyle.ACCENT, 0.035)
	var x := -step + off
	while x < s.x + step:
		draw_line(Vector2(x, 0), Vector2(x, s.y), grid)
		x += step
	var y := -step + off
	while y < s.y + step:
		draw_line(Vector2(0, y), Vector2(s.x, y), grid)
		y += step
	# Scan line
	var scan_y := fmod(_t * 60.0, s.y + 200.0) - 100.0
	for i in 40:
		draw_line(Vector2(0, scan_y - i * 2.0), Vector2(s.x, scan_y - i * 2.0),
			Color(UiStyle.ACCENT, 0.03 * (1.0 - i / 40.0)), 2.0)
	# Vignette: dark bands at the edges
	for i in 24:
		var a := 0.03 * (1.0 - i / 24.0)
		var m := i * 6.0
		draw_rect(Rect2(Vector2(m, m), s - Vector2(m, m) * 2.0), Color(0, 0, 0, a), false, 6.0)
