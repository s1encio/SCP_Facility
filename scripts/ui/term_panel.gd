class_name TermPanel
extends PanelContainer
## Dark panel with corner brackets and an optional "// TITLE" tab, like a secure terminal window.

var title := ""
var bracket_color := UiStyle.ACCENT
var accent_bar := Color(0, 0, 0, 0)  ## optional coloured strip down the left edge


func _init(panel_title: String = "") -> void:
	title = panel_title
	var s := UiStyle.panel()
	if title != "":
		s.content_margin_top = 34
	add_theme_stylebox_override("panel", s)


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	var l := 12.0
	var c := Color(bracket_color, 0.9)
	var w := 2.0
	for corner in [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]:
		var sx := 1.0 if corner.x <= r.position.x else -1.0
		var sy := 1.0 if corner.y <= r.position.y else -1.0
		draw_line(corner, corner + Vector2(l * sx, 0), c, w)
		draw_line(corner, corner + Vector2(0, l * sy), c, w)
	if accent_bar.a > 0.0:
		draw_rect(Rect2(Vector2(1, 1), Vector2(3, size.y - 2)), accent_bar)
	if title != "":
		var font := UiStyle.FONT_MONO
		draw_rect(Rect2(Vector2(1, 1), Vector2(size.x - 2, 24)), Color(0.11, 0.115, 0.115))
		draw_line(Vector2(1, 25), Vector2(size.x - 1, 25), UiStyle.LINE)
		draw_rect(Rect2(Vector2(10, 9), Vector2(7, 7)), UiStyle.RED)
		draw_string(font, Vector2(24, 18), "// " + title.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, UiStyle.MUTED)
