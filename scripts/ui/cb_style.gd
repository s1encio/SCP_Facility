class_name CbStyle
extends RefCounted
## The old-school menu look (main menu, new game, loading): black screens, grey worn-metal
## buttons with a bevelled frame, white typewriter text, grainy dark art. Deliberately
## plain, like menus from mid-2000s indie horror games.

const WHITE := Color(0.92, 0.92, 0.9)
const GREY := Color(0.62, 0.62, 0.6)
const DIM := Color(0.42, 0.42, 0.4)
const RED := Color(0.72, 0.1, 0.1)

const FONT := preload("res://assets/fonts/courier-prime-latin-400-normal.woff2")
const FONT_BOLD := preload("res://assets/fonts/courier-prime-latin-700-normal.woff2")

static var _theme: Theme


static func _plate(lit: bool) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = load("res://assets/ui/button_hover.png" if lit else "res://assets/ui/button.png")
	s.set_texture_margin_all(6)
	s.content_margin_left = 18
	s.content_margin_right = 18
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s


## Theme for menu screens: grey plates, white Courier text.
static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = FONT
	t.default_font_size = 18
	var normal := _plate(false)
	var hover := _plate(true)
	var pressed := _plate(true)
	pressed.modulate_color = Color(0.8, 0.8, 0.8)
	var disabled := _plate(false)
	disabled.modulate_color = Color(0.45, 0.45, 0.45)
	for kind in ["Button", "OptionButton", "CheckButton"]:
		t.set_stylebox("normal", kind, normal)
		t.set_stylebox("hover", kind, hover)
		t.set_stylebox("pressed", kind, pressed)
		t.set_stylebox("hover_pressed", kind, pressed)
		t.set_stylebox("disabled", kind, disabled)
		t.set_stylebox("focus", kind, StyleBoxEmpty.new())
		t.set_color("font_color", kind, WHITE)
		t.set_color("font_hover_color", kind, Color.WHITE)
		t.set_color("font_pressed_color", kind, Color.WHITE)
		t.set_color("font_disabled_color", kind, Color(0.5, 0.5, 0.48))
		t.set_font("font", kind, FONT_BOLD)
		t.set_font_size("font_size", kind, 20)
	t.set_color("font_color", "Label", WHITE)
	var field := StyleBoxFlat.new()
	field.bg_color = Color(0.05, 0.05, 0.05)
	field.border_color = Color(0.4, 0.4, 0.38)
	field.set_border_width_all(2)
	field.set_content_margin_all(8)
	t.set_stylebox("normal", "LineEdit", field)
	t.set_stylebox("focus", "LineEdit", field)
	t.set_color("font_color", "LineEdit", WHITE)
	var panel := StyleBoxFlat.new()
	panel.bg_color = Color(0.03, 0.03, 0.03, 0.92)
	panel.border_color = Color(0.42, 0.42, 0.4)
	panel.set_border_width_all(2)
	panel.set_content_margin_all(16)
	t.set_stylebox("panel", "PanelContainer", panel)
	t.set_stylebox("panel", "PopupPanel", panel)
	_theme = t
	return t


static func button(text: String, width: float = 320.0) -> Button:
	var b := Button.new()
	b.text = text.to_upper()
	b.custom_minimum_size = Vector2(width, 54)
	b.focus_mode = Control.FOCUS_NONE
	return b


static func label(text: String, size: int = 18, color: Color = WHITE, bold: bool = false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", FONT_BOLD if bold else FONT)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


## A dark, grainy picture that fills its rect, with a slow flicker.
static func art(path: String) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = load(path)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr
