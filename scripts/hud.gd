class_name Hud
extends CanvasLayer
## Screen-space UI, built in code: terminal top bar, build toolbar, status panel, cursor tooltip.

signal tool_selected(tool: int)
signal subtype_selected(subtype: int)
signal action_requested(action: String)

var _root: Control
var _money_label: Label
var _site_label: Label
var _location_label: Label
var _clock: Label
var _message_label: Label
var _tool_bar: HBoxContainer
var _sub_bar: HBoxContainer
var _info: RichTextLabel
var _cursor_label: Label
var _tool_group := ButtonGroup.new()
var _tool_buttons: Array[Button] = []
var _view_build: Button
var _view_zones: Button
var _view_power: Button
var _view_hint: Label
var _level_buttons: Array[Button] = []
var _level_row: HBoxContainer
var _icon_buttons: Array[Button] = []
var _tool_names: Array = []
var _tool_title: Label
var _flicker_button: Button
var _flicker_time := 0.0
var _current_tool_name := ""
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
	_cursor_label.add_theme_constant_override("outline_size", 6)
	_cursor_label.add_theme_font_size_override("font_size", 15)
	_cursor_label.visible = false
	_root.add_child(_cursor_label)


func _process(delta: float) -> void:
	# Faulty-display flicker: now and then one icon stutters for a moment
	if _flicker_button and is_instance_valid(_flicker_button):
		_flicker_time -= delta
		_flicker_button.modulate.a = 0.35 if fmod(_flicker_time, 0.12) < 0.05 else 1.0
		if _flicker_time <= 0.0:
			_flicker_button.modulate.a = 1.0
			_flicker_button = null
	elif not _icon_buttons.is_empty() and randf() < delta * 0.12:
		var pick: Button = _icon_buttons[randi() % _icon_buttons.size()]
		if is_instance_valid(pick):
			_flicker_button = pick
			_flicker_time = randf_range(0.15, 0.45)
	if _message_time > 0.0:
		_message_time -= delta
		_message_label.modulate.a = clampf(_message_time, 0.0, 1.0)
	var t := Time.get_time_dict_from_system()
	_clock.text = "%02d:%02d:%02d" % [t["hour"], t["minute"], t["second"]]


func _bar_style() -> StyleBoxFlat:
	var s := UiStyle.box(Color(0.025, 0.026, 0.027, 0.94), UiStyle.LINE, 0, 8)
	return s


func _build_top_bar() -> void:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	col.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(col)

	var p := PanelContainer.new()
	var style := _bar_style()
	style.border_width_bottom = 1
	style.content_margin_left = 14
	style.content_margin_right = 10
	p.add_theme_stylebox_override("panel", style)
	col.add_child(p)
	col.add_child(HazardStripe.new(4))

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	p.add_child(row)

	var dot := ColorRect.new()
	dot.color = UiStyle.RED
	dot.custom_minimum_size = Vector2(10, 10)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(dot)

	_site_label = UiStyle.label("", 22, UiStyle.ACCENT, UiStyle.FONT_HEAD)
	row.add_child(_site_label)
	_location_label = UiStyle.label("", 15, UiStyle.MUTED)
	row.add_child(_location_label)

	row.add_child(_divider())
	row.add_child(UiStyle.label("FUNDS", 13, UiStyle.MUTED))
	_money_label = UiStyle.label("", 22, UiStyle.AMBER, UiStyle.FONT_HEAD)
	row.add_child(_money_label)

	_message_label = UiStyle.label("", 15, UiStyle.TEXT)
	_message_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_message_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_message_label.clip_text = true
	row.add_child(_message_label)

	_clock = UiStyle.label("", 15, UiStyle.MUTED)
	row.add_child(_clock)
	row.add_child(_divider())

	for pair: Array in [["Undo", "undo"], ["Save", "save"], ["Menu", "menu"]]:
		var b := Button.new()
		b.text = String(pair[0]).to_upper()
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size.x = 70
		var action: String = pair[1]
		b.pressed.connect(func() -> void: action_requested.emit(action))
		row.add_child(b)


func _divider() -> Control:
	var d := ColorRect.new()
	d.color = UiStyle.LINE
	d.custom_minimum_size = Vector2(1, 26)
	d.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return d


func _build_bottom_bar() -> void:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	col.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	col.grow_vertical = Control.GROW_DIRECTION_BEGIN
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(col)

	var p := PanelContainer.new()
	var style := _bar_style()
	style.border_width_top = 1
	style.content_margin_left = 12
	p.add_theme_stylebox_override("panel", style)
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	col.add_child(p)

	var inner := VBoxContainer.new()
	inner.add_theme_constant_override("separation", 8)
	p.add_child(inner)
	_sub_bar = HBoxContainer.new()
	_sub_bar.custom_minimum_size.y = 32
	_sub_bar.add_theme_constant_override("separation", 6)
	inner.add_child(_sub_bar)
	var tool_row := HBoxContainer.new()
	tool_row.add_theme_constant_override("separation", 6)
	inner.add_child(tool_row)
	_tool_bar = HBoxContainer.new()
	_tool_bar.add_theme_constant_override("separation", 6)
	_tool_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tool_row.add_child(_tool_bar)

	# Level switch
	_level_row = HBoxContainer.new()
	_level_row.add_theme_constant_override("separation", 6)
	tool_row.add_child(_level_row)
	var sep := Control.new()
	sep.custom_minimum_size.x = 18
	tool_row.add_child(sep)

	# Map mode switch
	_view_hint = UiStyle.label("", 12, UiStyle.AMBER)
	_view_hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tool_row.add_child(_view_hint)
	var group := ButtonGroup.new()
	_view_build = _view_button("map_build", "Build view  [Tab]", "view_build", group)
	_view_zones = _view_button("map_zones", "Zones view  [Tab]", "view_zones", group)
	_view_power = _view_button("map_power", "Power view  [Tab]", "view_power", group)
	tool_row.add_child(_view_build)
	tool_row.add_child(_view_zones)
	tool_row.add_child(_view_power)
	var pad := Control.new()
	pad.custom_minimum_size.x = 6
	tool_row.add_child(pad)


func _view_button(icon: String, tip: String, action: String, group: ButtonGroup) -> Button:
	var b := _icon_button(icon, tip, 46)
	b.button_group = group
	b.pressed.connect(func() -> void: action_requested.emit(action))
	return b


## Square pictogram button: white stencil icon in a thin-bordered dark box, red when selected.
func _icon_button(icon: String, tip: String, size: float = 52.0) -> Button:
	var b := Button.new()
	b.icon = load("res://assets/icons/%s.png" % icon)
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.tooltip_text = tip.to_upper()
	b.toggle_mode = true
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(size, size)
	var normal := UiStyle.box(Color(0.03, 0.03, 0.035, 0.9), Color(0.62, 0.61, 0.57, 0.55), 2, size * 0.16)
	var hover := UiStyle.box(Color(0.1, 0.1, 0.1, 0.95), UiStyle.ACCENT, 2, size * 0.16)
	var pressed := UiStyle.box(Color(0.22, 0.03, 0.03, 0.95), Color(0.85, 0.12, 0.12), 2, size * 0.16)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("hover_pressed", pressed)
	b.add_theme_color_override("icon_normal_color", Color(0.85, 0.84, 0.79, 0.85))
	b.add_theme_color_override("icon_hover_color", Color(1, 1, 1))
	b.add_theme_color_override("icon_pressed_color", Color(1, 0.92, 0.9))
	b.add_theme_color_override("icon_hover_pressed_color", Color(1, 0.92, 0.9))
	_icon_buttons.append(b)
	return b


## Builds/updates the level buttons (Surface, B1, ...).
func set_level(current: int, count: int) -> void:
	if _level_buttons.size() != count:
		for b in _level_buttons:
			b.queue_free()
		_level_buttons.clear()
		for c in _level_row.get_children():
			c.queue_free()
		var group := ButtonGroup.new()
		for i in count:
			var level_name: String = Defs.LEVEL_NAMES[i] if i < Defs.LEVEL_NAMES.size() else "Sublevel %d" % i
			var b := _icon_button("level_surface" if i == 0 else "level_down", "%s  [PgUp / PgDn]" % level_name, 46)
			b.button_group = group
			var target := i
			b.pressed.connect(func() -> void: action_requested.emit("level:%d" % target))
			_level_row.add_child(b)
			_level_buttons.append(b)
	for i in _level_buttons.size():
		_level_buttons[i].set_pressed_no_signal(i == current)


## zones: whether zones are currently shown; forced: shown because the Zones tool is active.
## mode: 0 build, 1 zones, 2 power. forced: shown because the current tool needs it.
func set_view_mode(mode: int, forced: bool) -> void:
	_view_build.set_pressed_no_signal(mode == 0)
	_view_zones.set_pressed_no_signal(mode == 1)
	_view_power.set_pressed_no_signal(mode == 2)
	_view_hint.text = "  (TOOL VIEW)" if forced else ""


func _build_info_panel() -> void:
	var p := TermPanel.new("Site status")
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.offset_left = -330
	p.offset_right = -12
	p.offset_top = 66
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(p)
	_info = RichTextLabel.new()
	_info.bbcode_enabled = true
	_info.fit_content = true
	_info.scroll_active = false
	_info.custom_minimum_size = Vector2(296, 0)
	_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_info.add_theme_font_size_override("normal_font_size", 15)
	_info.add_theme_font_size_override("bold_font_size", 18)
	p.add_child(_info)


## tools: Array of [label, hotkey_hint, icon_name]
func set_tools(tools: Array) -> void:
	_tool_names = tools.map(func(t: Array) -> String: return String(t[0]).to_upper())
	for b in _tool_buttons:
		b.queue_free()
	_tool_buttons.clear()
	for i in tools.size():
		var b := _icon_button(tools[i][2], "%s  [%s]" % [tools[i][0], tools[i][1]], 54)
		b.button_group = _tool_group
		var tool_index := i
		b.pressed.connect(func() -> void: tool_selected.emit(tool_index))
		_tool_bar.add_child(b)
		_tool_buttons.append(b)


func highlight_tool(tool: int) -> void:
	if tool >= 0 and tool < _tool_names.size():
		_current_tool_name = _tool_names[tool]
	# set_pressed_no_signal bypasses the ButtonGroup, so update every button.
	for i in _tool_buttons.size():
		_tool_buttons[i].set_pressed_no_signal(i == tool)


## options: Array of {"id": int, "label": String, "color": Color, "tooltip": String}
func set_subtypes(options: Array, selected: int) -> void:
	for child in _sub_bar.get_children():
		child.queue_free()
	# Name of the active tool, since the tool buttons are icon-only
	_tool_title = UiStyle.label(_current_tool_name, 20, UiStyle.ACCENT, UiStyle.FONT_HEAD)
	_tool_title.custom_minimum_size.x = 96
	_tool_title.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sub_bar.add_child(_tool_title)
	if options.is_empty():
		var hint := UiStyle.label("> HOVER TO INSPECT TILES AND ROOMS", 15, UiStyle.MUTED)
		hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_sub_bar.add_child(hint)
		return
	var group := ButtonGroup.new()
	for opt: Dictionary in options:
		var b := Button.new()
		b.text = String(opt["label"]).to_upper()
		b.tooltip_text = opt.get("tooltip", "")
		b.toggle_mode = true
		b.button_group = group
		b.focus_mode = Control.FOCUS_NONE
		var col: Color = opt.get("color", Color.WHITE)
		col.a = 1.0
		var normal := UiStyle.box(Color(0.07, 0.072, 0.075), Color(0.2, 0.2, 0.2), 1, 6)
		normal.border_color = Color(0.2, 0.2, 0.2)
		normal.border_width_left = 6
		normal.content_margin_left = 12
		var hover := normal.duplicate() as StyleBoxFlat
		hover.bg_color = Color(0.13, 0.135, 0.14)
		var pressed_style := normal.duplicate() as StyleBoxFlat
		pressed_style.bg_color = Color(0.17, 0.17, 0.165)
		pressed_style.border_color = UiStyle.ACCENT
		for s: StyleBoxFlat in [normal, hover, pressed_style]:
			s.border_width_left = 6
		# Swatch on the left edge in the item's own colour
		normal.border_color = Color(0.2, 0.2, 0.2)
		for s: StyleBoxFlat in [normal, hover]:
			s.border_color = Color(0.22, 0.22, 0.22)
		b.add_theme_stylebox_override("normal", _with_swatch(normal, col))
		b.add_theme_stylebox_override("hover", _with_swatch(hover, col))
		b.add_theme_stylebox_override("pressed", _with_swatch(pressed_style, col))
		b.add_theme_stylebox_override("hover_pressed", _with_swatch(pressed_style, col))
		b.add_theme_color_override("font_hover_color", UiStyle.ACCENT)
		b.add_theme_color_override("font_pressed_color", Color.WHITE)
		b.add_theme_color_override("font_hover_pressed_color", Color.WHITE)
		var id: int = opt["id"]
		b.button_pressed = id == selected
		b.pressed.connect(func() -> void: subtype_selected.emit(id))
		_sub_bar.add_child(b)
	var cyc := UiStyle.label("   Q / E", 13, UiStyle.MUTED)
	cyc.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sub_bar.add_child(cyc)


## StyleBoxFlat can only have one border colour, so the swatch is drawn via a
## StyleBoxLine-like trick: we keep the left border but tint it with the item colour.
func _with_swatch(s: StyleBoxFlat, col: Color) -> StyleBoxFlat:
	var out := s.duplicate() as StyleBoxFlat
	out.border_color = col
	out.border_width_top = 0
	out.border_width_right = 0
	out.border_width_bottom = 2 if s.bg_color.v > 0.15 else 0
	return out


func set_site(site_name: String, location_name: String) -> void:
	_site_label.text = site_name.to_upper()
	_location_label.text = "//  " + location_name.to_upper()


func set_money(amount: int) -> void:
	_money_label.text = UiStyle.format_money(amount)
	_money_label.add_theme_color_override("font_color", UiStyle.AMBER if amount >= 0 else UiStyle.DANGER)


func flash(text: String, color: Color = Color.WHITE) -> void:
	_message_label.text = "> " + text.to_upper()
	_message_label.add_theme_color_override("font_color", color)
	_message_label.modulate.a = 1.0
	_message_time = 4.0


func set_info(bbcode: String) -> void:
	_info.text = bbcode


func set_cursor_text(text: String, screen_pos: Vector2, color: Color = Color.WHITE) -> void:
	_cursor_label.visible = text != ""
	_cursor_label.text = text.to_upper()
	_cursor_label.add_theme_color_override("font_color", color)
	_cursor_label.position = screen_pos + Vector2(18, 14)
