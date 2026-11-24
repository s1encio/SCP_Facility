class_name Hud
extends CanvasLayer
## Screen-space UI, built in code: top bar, build toolbar, info panel, cursor tooltip.

signal tool_selected(tool: int)
signal subtype_selected(subtype: int)
signal action_requested(action: String)

const PANEL_BG := Color(0.07, 0.08, 0.09, 0.93)
const PANEL_BORDER := Color(0.9, 0.75, 0.1, 0.35)
const ACCENT := Color(0.95, 0.78, 0.15)

var _root: Control
var _money_label: Label
var _site_label: Label
var _message_label: Label
var _tool_bar: HBoxContainer
var _sub_bar: HBoxContainer
var _info: RichTextLabel
var _cursor_label: Label
var _tool_group := ButtonGroup.new()
var _tool_buttons: Array[Button] = []
var _message_time := 0.0


func _ready() -> void:
	_root = Control.new()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UiStyle.theme()
	add_child(_root)
	_build_top_bar()
	_build_bottom_bar()
	_build_info_panel()
	_cursor_label = Label.new()
	_cursor_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cursor_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_cursor_label.add_theme_constant_override("outline_size", 5)
	_cursor_label.visible = false
	_root.add_child(_cursor_label)


func _process(delta: float) -> void:
	if _message_time > 0.0:
		_message_time -= delta
		_message_label.modulate.a = clampf(_message_time, 0.0, 1.0)


func _panel_style() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = PANEL_BG
	s.border_color = PANEL_BORDER
	s.set_border_width_all(1)
	s.set_content_margin_all(8)
	return s


func _make_panel() -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _panel_style())
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.add_child(p)
	return p


func _build_top_bar() -> void:
	var p := _make_panel()
	p.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	p.add_child(row)

	var title := Label.new()
	title.text = "SCP FACILITY"
	title.add_theme_color_override("font_color", ACCENT)
	title.add_theme_font_size_override("font_size", 18)
	row.add_child(title)

	_site_label = Label.new()
	_site_label.add_theme_color_override("font_color", Color(0.75, 0.77, 0.8))
	row.add_child(_site_label)

	_money_label = Label.new()
	_money_label.add_theme_font_size_override("font_size", 18)
	row.add_child(_money_label)

	_message_label = Label.new()
	_message_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_message_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	row.add_child(_message_label)

	for pair: Array in [["Undo", "undo"], ["Save", "save"], ["Menu", "menu"]]:
		var b := Button.new()
		b.text = pair[0]
		b.focus_mode = Control.FOCUS_NONE
		var action: String = pair[1]
		b.pressed.connect(func() -> void: action_requested.emit(action))
		row.add_child(b)


func _build_bottom_bar() -> void:
	var p := _make_panel()
	p.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var col := VBoxContainer.new()
	p.add_child(col)
	_sub_bar = HBoxContainer.new()
	_sub_bar.custom_minimum_size.y = 32
	col.add_child(_sub_bar)
	_tool_bar = HBoxContainer.new()
	col.add_child(_tool_bar)


func _build_info_panel() -> void:
	var p := _make_panel()
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.offset_left = -310
	p.offset_right = -10
	p.offset_top = 56
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_info = RichTextLabel.new()
	_info.bbcode_enabled = true
	_info.fit_content = true
	_info.scroll_active = false
	_info.custom_minimum_size = Vector2(290, 0)
	_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(_info)


## tools: Array of [label, hotkey_hint]
func set_tools(tools: Array) -> void:
	for b in _tool_buttons:
		b.queue_free()
	_tool_buttons.clear()
	for i in tools.size():
		var b := Button.new()
		b.text = "%s [%s]" % [tools[i][0], tools[i][1]]
		b.toggle_mode = true
		b.button_group = _tool_group
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(110, 34)
		var tool_index := i
		b.pressed.connect(func() -> void: tool_selected.emit(tool_index))
		_tool_bar.add_child(b)
		_tool_buttons.append(b)


func highlight_tool(tool: int) -> void:
	# set_pressed_no_signal bypasses the ButtonGroup, so update every button.
	for i in _tool_buttons.size():
		_tool_buttons[i].set_pressed_no_signal(i == tool)


## options: Array of {"id": int, "label": String, "color": Color, "tooltip": String}
func set_subtypes(options: Array, selected: int) -> void:
	for child in _sub_bar.get_children():
		child.queue_free()
	if options.is_empty():
		var hint := Label.new()
		hint.text = "Hover to inspect tiles and rooms."
		hint.modulate = Color(1, 1, 1, 0.6)
		_sub_bar.add_child(hint)
		return
	var group := ButtonGroup.new()
	for opt: Dictionary in options:
		var b := Button.new()
		b.text = opt["label"]
		b.tooltip_text = opt.get("tooltip", "")
		b.toggle_mode = true
		b.button_group = group
		b.focus_mode = Control.FOCUS_NONE
		var col: Color = opt.get("color", Color.WHITE)
		col.a = 1.0
		var swatch := StyleBoxFlat.new()
		swatch.bg_color = Color(0.15, 0.16, 0.18)
		swatch.border_color = col
		swatch.border_width_left = 6
		swatch.set_content_margin_all(6)
		swatch.content_margin_left = 12
		var pressed_style := swatch.duplicate() as StyleBoxFlat
		pressed_style.bg_color = Color(0.28, 0.26, 0.15)
		pressed_style.border_width_bottom = 2
		b.add_theme_stylebox_override("normal", swatch)
		b.add_theme_stylebox_override("hover", swatch)
		b.add_theme_stylebox_override("pressed", pressed_style)
		b.add_theme_stylebox_override("hover_pressed", pressed_style)
		var id: int = opt["id"]
		b.button_pressed = id == selected
		b.pressed.connect(func() -> void: subtype_selected.emit(id))
		_sub_bar.add_child(b)
	var hint := Label.new()
	hint.text = "   Q/E to cycle"
	hint.modulate = Color(1, 1, 1, 0.45)
	_sub_bar.add_child(hint)


func set_site(site_name: String, location_name: String) -> void:
	_site_label.text = "%s  ·  %s" % [site_name, location_name]


func set_money(amount: int) -> void:
	_money_label.text = UiStyle.format_money(amount)
	_money_label.add_theme_color_override("font_color",
		Color(0.5, 0.95, 0.5) if amount >= 0 else Color(1, 0.4, 0.4))


func flash(text: String, color: Color = Color.WHITE) -> void:
	_message_label.text = text
	_message_label.add_theme_color_override("font_color", color)
	_message_label.modulate.a = 1.0
	_message_time = 3.0


func set_info(bbcode: String) -> void:
	_info.text = bbcode


func set_cursor_text(text: String, screen_pos: Vector2, color: Color = Color.WHITE) -> void:
	_cursor_label.visible = text != ""
	_cursor_label.text = text
	_cursor_label.add_theme_color_override("font_color", color)
	_cursor_label.position = screen_pos + Vector2(18, 14)
