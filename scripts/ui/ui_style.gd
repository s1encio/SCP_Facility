class_name UiStyle
extends RefCounted
## Shared look for every screen: bleak, industrial, terminal-like.
## Bone-white text on near-black, warning red for alerts, hazard amber for money/stripes.

const BG := Color(0.055, 0.058, 0.06, 0.94)
const BG_DEEP := Color(0.025, 0.027, 0.028)
const LINE := Color(0.3, 0.31, 0.3)
const ACCENT := Color(0.86, 0.85, 0.79)   ## bone white, used for highlights and titles
const TEXT := Color(0.78, 0.78, 0.74)
const MUTED := Color(0.48, 0.49, 0.47)
const RED := Color(0.78, 0.09, 0.11)
const DANGER := Color(0.95, 0.3, 0.27)
const AMBER := Color(0.85, 0.65, 0.13)
const GOOD := Color(0.55, 0.85, 0.55)

const FONT_MONO := preload("res://assets/fonts/share-tech-mono-latin-400-normal.woff2")
const FONT_TYPE := preload("res://assets/fonts/courier-prime-latin-400-normal.woff2")
const FONT_TYPE_BOLD := preload("res://assets/fonts/courier-prime-latin-700-normal.woff2")
const FONT_HEAD := preload("res://assets/fonts/oswald-latin-600-normal.woff2")
const FONT_HEAD_LIGHT := preload("res://assets/fonts/oswald-latin-400-normal.woff2")

static var _theme: Theme


static func box(bg: Color, border: Color, border_width: int = 1, margin: float = 8.0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(border_width)
	s.set_content_margin_all(margin)
	return s


static func panel() -> StyleBoxFlat:
	return box(BG, LINE, 1, 14.0)


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = FONT_MONO
	t.default_font_size = 16

	var normal := box(Color(0.07, 0.072, 0.075, 0.9), Color(0.24, 0.25, 0.25), 1, 8.0)
	normal.content_margin_left = 14
	var hover := box(ACCENT, ACCENT, 1, 8.0)
	hover.content_margin_left = 14
	var pressed := box(RED, RED, 1, 8.0)
	pressed.content_margin_left = 14
	var disabled := box(Color(0.05, 0.05, 0.05, 0.8), Color(0.14, 0.14, 0.14), 1, 8.0)
	disabled.content_margin_left = 14
	t.set_stylebox("normal", "Button", normal)
	t.set_stylebox("hover", "Button", hover)
	t.set_stylebox("pressed", "Button", pressed)
	t.set_stylebox("hover_pressed", "Button", pressed)
	t.set_stylebox("disabled", "Button", disabled)
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new())
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_hover_color", "Button", Color(0.04, 0.04, 0.04))
	t.set_color("font_pressed_color", "Button", Color(1, 0.95, 0.92))
	t.set_color("font_hover_pressed_color", "Button", Color(1, 0.95, 0.92))
	t.set_color("font_disabled_color", "Button", Color(0.3, 0.3, 0.3))

	t.set_stylebox("panel", "PanelContainer", panel())
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("normal", "LineEdit", box(Color(0.02, 0.02, 0.02), LINE, 1, 9.0))
	t.set_stylebox("focus", "LineEdit", box(Color(0.02, 0.02, 0.02), ACCENT, 1, 9.0))
	t.set_color("font_color", "LineEdit", ACCENT)
	t.set_color("caret_color", "LineEdit", RED)
	t.set_constant("caret_width", "LineEdit", 8)
	t.set_stylebox("panel", "PopupPanel", panel())
	t.set_stylebox("panel", "AcceptDialog", panel())
	t.set_stylebox("embedded_border", "Window", box(BG_DEEP, LINE, 1, 4.0))
	t.set_font("normal_font", "RichTextLabel", FONT_MONO)
	t.set_font("bold_font", "RichTextLabel", FONT_HEAD_LIGHT)
	t.set_color("default_color", "RichTextLabel", TEXT)
	t.set_font("font", "TooltipLabel", FONT_MONO)
	t.set_stylebox("panel", "TooltipPanel", box(BG_DEEP, LINE, 1, 8.0))

	# Sliders and toggles
	var slider_bg := box(Color(0.12, 0.12, 0.12), Color(0.12, 0.12, 0.12), 0, 2.0)
	slider_bg.content_margin_top = 2
	slider_bg.content_margin_bottom = 2
	t.set_stylebox("slider", "HSlider", slider_bg)
	var fill := box(ACCENT, ACCENT, 0, 2.0)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", box(Color.WHITE, Color.WHITE, 0, 2.0))
	t.set_color("font_color", "CheckButton", TEXT)
	t.set_stylebox("normal", "CheckButton", StyleBoxEmpty.new())
	t.set_stylebox("hover", "CheckButton", StyleBoxEmpty.new())
	t.set_stylebox("pressed", "CheckButton", StyleBoxEmpty.new())
	t.set_stylebox("hover_pressed", "CheckButton", StyleBoxEmpty.new())
	t.set_stylebox("focus", "CheckButton", StyleBoxEmpty.new())
	t.set_stylebox("panel", "ScrollContainer", StyleBoxEmpty.new())
	_theme = t
	return t


## Terminal-style menu entry.
static func menu_button(text: String, min_width: float = 360.0) -> Button:
	var b := Button.new()
	b.text = text.to_upper()
	b.focus_mode = Control.FOCUS_NONE
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(min_width, 50)
	b.add_theme_font_size_override("font_size", 21)
	return b


static func label(text: String, size: int = 16, color: Color = TEXT, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font:
		l.add_theme_font_override("font", font)
	return l


## Section heading, e.g. "// SETTINGS"
static func heading(text: String) -> Label:
	var l := label(text.to_upper(), 30, ACCENT, FONT_HEAD)
	return l


## Small terminal caption, e.g. "SITE DESIGNATION"
static func caption(text: String) -> Label:
	return label("// " + text.to_upper(), 13, MUTED)


## Typewriter body text with word wrap.
static func document(text: String, width: float, size: int = 16) -> Label:
	var l := label(text, size, Color(0.8, 0.8, 0.76), FONT_TYPE)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	return l


static func format_money(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.substr(s.length() - 3) + out
		s = s.substr(0, s.length() - 3)
	return ("-$" if n < 0 else "$") + s + out
