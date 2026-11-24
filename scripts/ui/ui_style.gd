class_name UiStyle
extends RefCounted
## Shared colours and theme for all menus and the HUD.

const BG := Color(0.07, 0.08, 0.09, 0.95)
const BG_DEEP := Color(0.035, 0.04, 0.045)
const ACCENT := Color(0.95, 0.78, 0.15)
const TEXT := Color(0.88, 0.9, 0.9)
const MUTED := Color(0.58, 0.6, 0.62)
const DANGER := Color(1.0, 0.4, 0.35)
const GOOD := Color(0.5, 0.92, 0.5)

static var _theme: Theme


static func box(bg: Color, border: Color, border_width: int = 1, margin: float = 8.0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(border_width)
	s.set_content_margin_all(margin)
	return s


static func panel() -> StyleBoxFlat:
	return box(BG, Color(ACCENT, 0.35), 1, 12.0)


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.set_stylebox("normal", "Button", box(Color(0.12, 0.13, 0.15), Color(0.3, 0.31, 0.33), 1, 8.0))
	t.set_stylebox("hover", "Button", box(Color(0.17, 0.16, 0.11), ACCENT, 1, 8.0))
	t.set_stylebox("pressed", "Button", box(Color(0.3, 0.25, 0.08), ACCENT, 1, 8.0))
	t.set_stylebox("hover_pressed", "Button", box(Color(0.32, 0.27, 0.09), ACCENT, 1, 8.0))
	t.set_stylebox("disabled", "Button", box(Color(0.09, 0.09, 0.1), Color(0.18, 0.18, 0.18), 1, 8.0))
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_hover_color", "Button", ACCENT)
	t.set_color("font_pressed_color", "Button", ACCENT)
	t.set_color("font_hover_pressed_color", "Button", ACCENT)
	t.set_color("font_disabled_color", "Button", Color(0.4, 0.4, 0.4))
	t.set_stylebox("panel", "PanelContainer", panel())
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("normal", "LineEdit", box(Color(0.05, 0.06, 0.07), Color(0.35, 0.35, 0.35), 1, 8.0))
	t.set_stylebox("focus", "LineEdit", box(Color(0.05, 0.06, 0.07), ACCENT, 1, 8.0))
	t.set_color("font_color", "LineEdit", TEXT)
	t.set_color("caret_color", "LineEdit", ACCENT)
	t.set_stylebox("panel", "PopupPanel", panel())
	t.set_stylebox("panel", "AcceptDialog", panel())
	_theme = t
	return t


## Large left-aligned button used in menus.
static func menu_button(text: String, min_width: float = 340.0) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(min_width, 54)
	b.add_theme_font_size_override("font_size", 22)
	return b


static func label(text: String, size: int = 16, color: Color = TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


static func heading(text: String) -> Label:
	var l := label(text, 26, ACCENT)
	return l


static func format_money(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.substr(s.length() - 3) + out
		s = s.substr(0, s.length() - 3)
	return ("-$" if n < 0 else "$") + s + out
