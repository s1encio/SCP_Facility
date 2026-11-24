class_name HazardStripe
extends Control
## Diagonal warning stripes (amber/black), optionally scrolling.

var speed := 0.0
var stripe_color := UiStyle.AMBER
var _offset := 0.0


func _init(height: float = 10.0, scroll_speed: float = 0.0) -> void:
	custom_minimum_size.y = height
	speed = scroll_speed
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true


func _process(delta: float) -> void:
	if speed != 0.0:
		_offset = fmod(_offset + delta * speed, 28.0)
		queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.05, 0.05))
	var w := 14.0
	var h := size.y
	var x := -h - 28.0 + _offset
	var col := Color(stripe_color, 0.85)
	while x < size.x + h:
		draw_colored_polygon(PackedVector2Array([
			Vector2(x, h), Vector2(x + h, 0), Vector2(x + h + w, 0), Vector2(x + w, h)]), col)
		x += w * 2.0
