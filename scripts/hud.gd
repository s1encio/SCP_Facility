class_name Hud
extends CanvasLayer
## Screen-space UI, built in code, styled after old survival-horror HUDs:
## no solid bars, just black see-through boxes with thin white borders floating
## over the map, typewriter messages that fade out, segmented meters and a
## display that glitches now and then.

signal tool_selected(tool: int)
signal subtype_selected(subtype: int)
signal action_requested(action: String)

const BOX_BG := Color(0.0, 0.0, 0.0, 0.72)
const BOX_LINE := Color(0.86, 0.86, 0.84, 0.55)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)
const DANGER_DIM := Color(0.8, 0.35, 0.3)

var _root: Control
var _money_label: Label
var _site_label: Label
var _location_label: Label
var _clock: Label
var _message_label: Label
var _tool_bar: HBoxContainer
var _sub_bar: HFlowContainer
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
var _power_meter: Meter
var _rooms_meter: Meter
var _glitch_time := 0.0
var _speed_buttons: Array[Button] = []
var _lockdown_button: Button
## Containment breach: red banner + pulsing red edge
var _breach_banner: Label
var _breach_edge: ColorRect
var _breach_t := 0.0
var _day_label: Label
## Build preview card (bottom right): live picture + stats of the hovered/selected option
var _card: PanelContainer
var _card_title: Label
var _card_pic: BuildPreview
var _card_text: RichTextLabel
var _card_selected: Dictionary = {}
var _card_options: Array = []
var _preview_rot := 0
var _next_glitch := 25.0


## Segmented meter like the blink/stamina bars: an icon box and a row of white blocks.
class Meter extends HBoxContainer:
	const SEGMENTS := 20
	var fraction := 0.0
	var alarm := false       ## red and blinking (overload / nothing working)
	var _bar: Control

	func _init(icon: String, tip: String) -> void:
		add_theme_constant_override("separation", 6)
		mouse_filter = Control.MOUSE_FILTER_PASS
		tooltip_text = tip.to_upper()
		var box := PanelContainer.new()
		box.add_theme_stylebox_override("panel", UiStyle.box(BOX_BG, BOX_LINE, 1, 3))
		box.custom_minimum_size = Vector2(34, 34)
		box.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var tr := TextureRect.new()
		tr.texture = load("res://assets/icons/%s.png" % icon)
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.modulate = Color(WHITE, 0.9)
		box.add_child(tr)
		add_child(box)
		_bar = Control.new()
		_bar.custom_minimum_size = Vector2(SEGMENTS * 9 + 8, 34)
		_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_bar.draw.connect(_draw_bar)
		add_child(_bar)

	func set_value(f: float, is_alarm: bool) -> void:
		fraction = clampf(f, 0.0, 1.0)
		alarm = is_alarm
		_bar.queue_redraw()

	func _process(_d: float) -> void:
		if alarm:
			_bar.queue_redraw()

	func _draw_bar() -> void:
		var r := Rect2(Vector2(0, 6), Vector2(_bar.size.x, 22))
		_bar.draw_rect(r, BOX_BG)
		var blink := alarm and fmod(Time.get_ticks_msec() / 1000.0, 0.8) < 0.4
		_bar.draw_rect(r, Color(0.85, 0.12, 0.1) if blink else BOX_LINE, false, 1.0)
		var lit := int(round(fraction * SEGMENTS))
		for i in SEGMENTS:
			var seg := Rect2(r.position + Vector2(5 + i * 9, 4), Vector2(6, 14))
			if i < lit:
				var c := Color(0.82, 0.16, 0.13) if alarm else WHITE
				# The last few segments flicker slightly, like a cheap LCD
				if i >= lit - 2 and randf() < 0.04:
					c.a = 0.4
				_bar.draw_rect(seg, c)
			else:
				_bar.draw_rect(seg, Color(1, 1, 1, 0.06))


func _ready() -> void:
	_root = Control.new()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = _hud_theme()
	add_child(_root)
	_build_top_bar()
	_build_bottom_bar()
	_build_meters()
	_build_info_panel()
	_build_message()
	_build_preview_card()
	_build_breach()
	_cursor_label = Label.new()
	_cursor_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cursor_label.add_theme_font_override("font", UiStyle.FONT_TYPE)
	_cursor_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_cursor_label.add_theme_constant_override("outline_size", 6)
	_cursor_label.add_theme_font_size_override("font_size", 15)
	_cursor_label.visible = false
	_root.add_child(_cursor_label)


## Black boxes with thin pale borders; hover brightens the border, pressed inverts.
func _hud_theme() -> Theme:
	var t := UiStyle.theme().duplicate() as Theme
	var normal := UiStyle.box(BOX_BG, BOX_LINE, 1, 7.0)
	normal.content_margin_left = 12
	normal.content_margin_right = 12
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color(0.12, 0.12, 0.12, 0.85)
	hover.border_color = WHITE
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color(0.86, 0.86, 0.83, 0.92)
	pressed.border_color = WHITE
	t.set_stylebox("normal", "Button", normal)
	t.set_stylebox("hover", "Button", hover)
	t.set_stylebox("pressed", "Button", pressed)
	t.set_stylebox("hover_pressed", "Button", pressed)
	t.set_font("font", "Button", UiStyle.FONT_TYPE)
	t.set_font_size("font_size", "Button", 15)
	t.set_color("font_color", "Button", WHITE)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_pressed_color", "Button", Color(0.03, 0.03, 0.03))
	t.set_color("font_hover_pressed_color", "Button", Color(0.03, 0.03, 0.03))
	t.set_stylebox("panel", "TooltipPanel", UiStyle.box(Color(0, 0, 0, 0.92), BOX_LINE, 1, 7.0))
	t.set_font("font", "TooltipLabel", UiStyle.FONT_TYPE)
	t.set_color("font_color", "TooltipLabel", WHITE)
	return t


func _process(delta: float) -> void:
	# Faulty display: now and then one icon stutters for a moment
	if _flicker_button and is_instance_valid(_flicker_button):
		_flicker_time -= delta
		_flicker_button.modulate.a = 0.3 if fmod(_flicker_time, 0.12) < 0.05 else 1.0
		if _flicker_time <= 0.0:
			_flicker_button.modulate.a = 1.0
			_flicker_button = null
	elif not _icon_buttons.is_empty() and randf() < delta * 0.12:
		var pick: Button = _icon_buttons[randi() % _icon_buttons.size()]
		if is_instance_valid(pick):
			_flicker_button = pick
			_flicker_time = randf_range(0.15, 0.45)
	# Rare signal-loss glitch: the whole HUD jumps a few pixels and the screen tears
	_next_glitch -= delta
	if _next_glitch <= 0.0:
		_next_glitch = randf_range(30.0, 75.0)
		glitch(randf_range(0.15, 0.4))
	if _breach_banner.visible:
		_breach_t += delta
		var pulse := 0.5 + 0.5 * sin(_breach_t * 5.0)
		_breach_banner.modulate.a = 0.6 + 0.4 * pulse
		(_breach_edge.material as ShaderMaterial).set_shader_parameter("strength", 0.25 + 0.3 * pulse)
	if _glitch_time > 0.0:
		_glitch_time -= delta
		_root.position = Vector2(randf_range(-4, 4), randf_range(-1, 1)) if randf() < 0.6 else Vector2.ZERO
		_root.modulate.a = 0.55 if randf() < 0.3 else 1.0
		if _glitch_time <= 0.0:
			_root.position = Vector2.ZERO
			_root.modulate.a = 1.0
	if _message_time > 0.0:
		_message_time -= delta
		_message_label.modulate.a = clampf(_message_time / 1.5, 0.0, 1.0)



## Brief interference on the HUD (and the screen overlay, if present).
func glitch(duration: float = 0.25) -> void:
	_glitch_time = duration
	var fx := get_node_or_null("/root/ScreenFX")
	if fx and fx.has_method("glitch"):
		fx.glitch(duration)


func _corner_label(text: String, size: int, color: Color, font: Font = UiStyle.FONT_TYPE) -> Label:
	var l := UiStyle.label(text, size, color, font)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", 5)
	return l


func _build_top_bar() -> void:
	var row := HBoxContainer.new()
	row.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	row.offset_left = 16
	row.offset_right = -16
	row.offset_top = 12
	row.add_theme_constant_override("separation", 12)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(row)

	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", -2)
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(left)
	_site_label = _corner_label("", 26, WHITE, UiStyle.FONT_TYPE_BOLD)
	left.add_child(_site_label)
	_location_label = _corner_label("", 14, DIM)
	left.add_child(_location_label)

	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(spacer)

	var funds := PanelContainer.new()
	funds.add_theme_stylebox_override("panel", UiStyle.box(BOX_BG, BOX_LINE, 1, 6))
	funds.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	funds.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fr := HBoxContainer.new()
	fr.add_theme_constant_override("separation", 10)
	funds.add_child(fr)
	fr.add_child(UiStyle.label("FUNDS", 12, DIM, UiStyle.FONT_TYPE))
	_money_label = UiStyle.label("", 18, WHITE, UiStyle.FONT_TYPE_BOLD)
	fr.add_child(_money_label)
	var sep := ColorRect.new()
	sep.color = BOX_LINE
	sep.custom_minimum_size = Vector2(1, 18)
	sep.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	fr.add_child(sep)
	_day_label = UiStyle.label("DAY 1", 14, WHITE, UiStyle.FONT_TYPE_BOLD)
	fr.add_child(_day_label)
	_clock = UiStyle.label("06:00", 14, DIM, UiStyle.FONT_TYPE)
	fr.add_child(_clock)
	row.add_child(funds)

	# Simulation speed: pause / normal / fast / fastest
	var speeds := HBoxContainer.new()
	speeds.add_theme_constant_override("separation", 2)
	speeds.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var sgroup := ButtonGroup.new()
	var glyphs := ["II", ">", ">>", ">>>"]
	var tips := ["Pause  [Space]", "Normal speed  [-]", "Fast  [+]", "Fastest  [+]"]
	for i in glyphs.size():
		var sb := Button.new()
		sb.text = glyphs[i]
		sb.tooltip_text = tips[i].to_upper()
		sb.toggle_mode = true
		sb.button_group = sgroup
		sb.focus_mode = Control.FOCUS_NONE
		sb.custom_minimum_size = Vector2(44, 36)
		var idx := i
		sb.pressed.connect(func() -> void: action_requested.emit("speed:%d" % idx))
		speeds.add_child(sb)
		_speed_buttons.append(sb)
	row.add_child(speeds)

	for pair: Array in [["Lockdown", "lockdown"], ["Staff", "staff"], ["Research", "research"], ["Undo", "undo"],
			["Save", "save"], ["Menu", "menu"]]:
		var b := Button.new()
		if pair[1] == "lockdown":
			_lockdown_button = b
			b.toggle_mode = true
			b.tooltip_text = "SEAL EVERY DOOR FOR ALL BUT SECURITY  [L]"
		b.text = String(pair[0]).to_upper()
		b.focus_mode = Control.FOCUS_NONE
		b.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		b.custom_minimum_size = Vector2(70, 36)
		var action: String = pair[1]
		b.pressed.connect(func() -> void: action_requested.emit(action))
		row.add_child(b)


func _build_message() -> void:
	# Typewriter line above the toolbar, centred, fading out like in-game notes
	_message_label = Label.new()
	_message_label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_message_label.offset_left = -500
	_message_label.offset_right = 500
	_message_label.offset_top = -236
	_message_label.offset_bottom = -206
	_message_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_message_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_message_label.add_theme_font_override("font", UiStyle.FONT_TYPE)
	_message_label.add_theme_font_size_override("font_size", 19)
	_message_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_message_label.add_theme_constant_override("outline_size", 7)
	_root.add_child(_message_label)


func _build_bottom_bar() -> void:
	# Floating, centred: sub-options above, icon row below. No background bar.
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	col.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	col.grow_horizontal = Control.GROW_DIRECTION_BOTH
	col.grow_vertical = Control.GROW_DIRECTION_BEGIN
	col.offset_bottom = -14
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(col)

	# Wraps onto extra rows when a tool has many variants
	_sub_bar = HFlowContainer.new()
	_sub_bar.custom_minimum_size = Vector2(1000, 34)
	_sub_bar.alignment = FlowContainer.ALIGNMENT_CENTER
	_sub_bar.add_theme_constant_override("h_separation", 6)
	_sub_bar.add_theme_constant_override("v_separation", 6)
	col.add_child(_sub_bar)

	var tool_row := HBoxContainer.new()
	tool_row.alignment = BoxContainer.ALIGNMENT_CENTER
	tool_row.add_theme_constant_override("separation", 6)
	col.add_child(tool_row)
	_tool_bar = HBoxContainer.new()
	_tool_bar.add_theme_constant_override("separation", 6)
	tool_row.add_child(_tool_bar)
	tool_row.add_child(_gap())

	_level_row = HBoxContainer.new()
	_level_row.add_theme_constant_override("separation", 6)
	tool_row.add_child(_level_row)
	tool_row.add_child(_gap())

	var group := ButtonGroup.new()
	_view_build = _view_button("map_build", "Build view  [Tab]", "view_build", group)
	_view_zones = _view_button("map_zones", "Zones view  [Tab]", "view_zones", group)
	_view_power = _view_button("map_power", "Power view  [Tab]", "view_power", group)
	tool_row.add_child(_view_build)
	tool_row.add_child(_view_zones)
	tool_row.add_child(_view_power)
	_view_hint = _corner_label("", 12, DIM)
	_view_hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tool_row.add_child(_view_hint)


## Thin vertical rule between button groups.
func _gap() -> Control:
	var c := CenterContainer.new()
	c.custom_minimum_size.x = 18
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var line := ColorRect.new()
	line.color = Color(1, 1, 1, 0.25)
	line.custom_minimum_size = Vector2(1, 30)
	c.add_child(line)
	return c


func _build_meters() -> void:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	col.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	col.grow_vertical = Control.GROW_DIRECTION_BEGIN
	col.offset_left = 16
	col.offset_bottom = -16
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(col)
	_power_meter = Meter.new("power", "Power load (demand against generator output)")
	_rooms_meter = Meter.new("zones", "Rooms operational")
	col.add_child(_power_meter)
	col.add_child(_rooms_meter)


## Power: demand/supply (alarm when overloaded or devices have none).
## Rooms: share of rooms on this level without issues (alarm when none work).
func set_meters(demand: int, supply: int, overloaded: bool, rooms_ok: int, rooms_total: int) -> void:
	var pf := 0.0
	if supply > 0:
		pf = float(demand) / float(supply)
	elif demand > 0:
		pf = 1.0
	_power_meter.set_value(pf, overloaded or (demand > 0 and supply == 0))
	_power_meter.tooltip_text = "POWER LOAD  %d / %d" % [demand, supply]
	var rf := float(rooms_ok) / float(rooms_total) if rooms_total > 0 else 0.0
	_rooms_meter.set_value(rf, rooms_total > 0 and rooms_ok == 0)
	_rooms_meter.tooltip_text = "ROOMS OPERATIONAL  %d / %d" % [rooms_ok, rooms_total]


func _view_button(icon: String, tip: String, action: String, group: ButtonGroup) -> Button:
	var b := _icon_button(icon, tip, 44)
	b.button_group = group
	b.pressed.connect(func() -> void: action_requested.emit(action))
	return b


## Square pictogram button: pale stencil icon in a see-through black box.
## Selected = inverted (pale box, dark icon), like a highlighted inventory slot.
func _icon_button(icon: String, tip: String, size: float = 52.0) -> Button:
	var b := Button.new()
	b.icon = load("res://assets/icons/%s.png" % icon)
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.tooltip_text = tip.to_upper()
	b.toggle_mode = true
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(size, size)
	var m := size * 0.17
	var normal := UiStyle.box(BOX_BG, BOX_LINE, 1, m)
	var hover := UiStyle.box(Color(0.1, 0.1, 0.1, 0.85), WHITE, 1, m)
	var pressed := UiStyle.box(Color(0.84, 0.84, 0.8, 0.9), Color.WHITE, 2, m)
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("hover_pressed", pressed)
	b.add_theme_color_override("icon_normal_color", Color(0.85, 0.85, 0.82, 0.8))
	b.add_theme_color_override("icon_hover_color", Color(1, 1, 1))
	b.add_theme_color_override("icon_pressed_color", Color(0.05, 0.05, 0.05))
	b.add_theme_color_override("icon_hover_pressed_color", Color(0.05, 0.05, 0.05))
	_icon_buttons.append(b)
	return b


## Builds/updates the level buttons (Surface, B1, ...).
func set_level(current: int, count: int) -> void:
	if _level_buttons.size() != count:
		for b in _level_buttons:
			_icon_buttons.erase(b)
			b.queue_free()
		_level_buttons.clear()
		for c in _level_row.get_children():
			c.queue_free()
		var group := ButtonGroup.new()
		for i in count:
			var level_name: String = Defs.LEVEL_NAMES[i] if i < Defs.LEVEL_NAMES.size() else "Sublevel %d" % i
			var b := _icon_button("level_surface" if i == 0 else "level_down", "%s  [PgUp / PgDn]" % level_name, 44)
			b.button_group = group
			var target := i
			b.pressed.connect(func() -> void: action_requested.emit("level:%d" % target))
			_level_row.add_child(b)
			_level_buttons.append(b)
	for i in _level_buttons.size():
		_level_buttons[i].set_pressed_no_signal(i == current)


## mode: 0 build, 1 zones, 2 power. forced: shown because the current tool needs it.
func set_view_mode(mode: int, forced: bool) -> void:
	_view_build.set_pressed_no_signal(mode == 0)
	_view_zones.set_pressed_no_signal(mode == 1)
	_view_power.set_pressed_no_signal(mode == 2)
	_view_hint.text = " TOOL VIEW" if forced else ""


func _build_info_panel() -> void:
	var p := PanelContainer.new()
	var s := UiStyle.box(Color(0, 0, 0, 0.66), BOX_LINE, 1, 12)
	s.content_margin_top = 10
	p.add_theme_stylebox_override("panel", s)
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.offset_left = -330
	p.offset_right = -16
	p.offset_top = 62
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	p.add_child(v)
	v.add_child(UiStyle.label("SITE STATUS", 13, DIM, UiStyle.FONT_TYPE))
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.2)
	rule.custom_minimum_size.y = 1
	v.add_child(rule)
	_info = RichTextLabel.new()
	_info.bbcode_enabled = true
	_info.fit_content = true
	_info.scroll_active = false
	_info.custom_minimum_size = Vector2(290, 0)
	_info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_info.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	_info.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	_info.add_theme_font_size_override("normal_font_size", 14)
	_info.add_theme_font_size_override("bold_font_size", 17)
	v.add_child(_info)


## tools: Array of [label, hotkey_hint, icon_name]
func set_tools(tools: Array) -> void:
	_tool_names = tools.map(func(t: Array) -> String: return String(t[0]).to_upper())
	for b in _tool_buttons:
		_icon_buttons.erase(b)
		b.queue_free()
	_tool_buttons.clear()
	for i in tools.size():
		var b := _icon_button(tools[i][2], "%s  [%s]" % [tools[i][0], tools[i][1]], 52)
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
	_card_selected = {}
	_card_options = options
	for opt: Dictionary in options:
		if int(opt["id"]) == selected:
			_card_selected = opt
	_show_card(_card_selected)
	# Name of the active tool, since the tool buttons are icon-only
	_tool_title = _corner_label(_current_tool_name, 18, WHITE, UiStyle.FONT_TYPE_BOLD)
	_tool_title.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sub_bar.add_child(_tool_title)
	if options.is_empty():
		var hint := _corner_label("- hover to inspect tiles and rooms -", 14, DIM)
		hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_sub_bar.add_child(hint)
		return
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.25)
	rule.custom_minimum_size = Vector2(14, 1)
	rule.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sub_bar.add_child(rule)
	var group := ButtonGroup.new()
	for opt: Dictionary in options:
		if opt.get("icon") != null:
			# Picture button (furniture): the sprite itself, name in the tooltip
			var ib := Button.new()
			ib.icon = opt["icon"]
			ib.expand_icon = true
			ib.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
			ib.tooltip_text = opt.get("tooltip", opt["label"])
			ib.toggle_mode = true
			ib.button_group = group
			ib.focus_mode = Control.FOCUS_NONE
			ib.custom_minimum_size = Vector2(46, 46)
			for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
				var st := (_root.theme.get_stylebox(state, "Button") as StyleBoxFlat).duplicate() as StyleBoxFlat
				st.content_margin_left = 5
				st.content_margin_right = 5
				st.content_margin_top = 5
				st.content_margin_bottom = 5
				if state.begins_with("hover_pressed") or state == "pressed":
					st.bg_color = Color(0.45, 0.45, 0.43, 0.9)
				ib.add_theme_stylebox_override(state, st)
			var iid: int = opt["id"]
			ib.button_pressed = iid == selected
			ib.pressed.connect(func() -> void:
				_card_selected = opt
				subtype_selected.emit(iid))
			_hook_card(ib, opt)
			_sub_bar.add_child(ib)
			continue
		var b := Button.new()
		b.text = String(opt["label"]).to_upper()
		b.tooltip_text = opt.get("tooltip", "")
		b.toggle_mode = true
		b.button_group = group
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 14)
		for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
			var st := (_root.theme.get_stylebox(state, "Button") as StyleBoxFlat).duplicate() as StyleBoxFlat
			st.content_margin_left = 26
			st.content_margin_top = 5
			st.content_margin_bottom = 5
			b.add_theme_stylebox_override(state, st)
		# Small colour chip on the left, in the item's own colour
		var col: Color = opt.get("color", Color.WHITE)
		col.a = 1.0
		var chip := ColorRect.new()
		chip.color = col
		chip.mouse_filter = Control.MOUSE_FILTER_IGNORE
		chip.position = Vector2(8, 0)
		chip.size = Vector2(10, 10)
		chip.set_anchors_preset(Control.PRESET_CENTER_LEFT)
		chip.offset_left = 8
		chip.offset_right = 18
		chip.offset_top = -5
		chip.offset_bottom = 5
		b.add_child(chip)
		var id: int = opt["id"]
		b.button_pressed = id == selected
		b.pressed.connect(func() -> void:
			_card_selected = opt
			subtype_selected.emit(id))
		_hook_card(b, opt)
		_sub_bar.add_child(b)
	var cyc := _corner_label("Q / E" + ("   R ROTATE" if options[0].get("icon") != null else ""), 12, DIM)
	cyc.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sub_bar.add_child(cyc)


# ---------------------------------------------------------------- preview card

func _build_preview_card() -> void:
	_card = PanelContainer.new()
	var s := UiStyle.box(Color(0, 0, 0, 0.78), BOX_LINE, 1, 10)
	s.content_margin_top = 8
	_card.add_theme_stylebox_override("panel", s)
	_card.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_card.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_card.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_card.offset_left = -300
	_card.offset_right = -16
	_card.offset_bottom = -16
	_card.offset_top = -16
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.visible = false
	_root.add_child(_card)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.add_child(v)
	_card_title = UiStyle.label("", 17, WHITE, UiStyle.FONT_TYPE_BOLD)
	v.add_child(_card_title)
	var frame := PanelContainer.new()
	var fs := UiStyle.box(Color.BLACK, Color(1, 1, 1, 0.3), 1, 0)
	frame.add_theme_stylebox_override("panel", fs)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(frame)
	_card_pic = BuildPreview.new()
	frame.add_child(_card_pic)
	_card_text = RichTextLabel.new()
	_card_text.bbcode_enabled = true
	_card_text.fit_content = true
	_card_text.scroll_active = false
	_card_text.custom_minimum_size = Vector2(264, 0)
	_card_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card_text.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	_card_text.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	_card_text.add_theme_font_size_override("normal_font_size", 13)
	_card_text.add_theme_font_size_override("bold_font_size", 13)
	v.add_child(_card_text)


func _hook_card(b: Control, opt: Dictionary) -> void:
	b.mouse_entered.connect(func() -> void: _show_card(opt))
	b.mouse_exited.connect(func() -> void: _show_card(_card_selected))


## Shows the picture and stats of a build option (hidden for options without a preview).
func _show_card(opt: Dictionary) -> void:
	if _card == null:
		return
	if opt.is_empty() or not opt.has("preview"):
		_card.visible = false
		return
	_card.visible = true
	_card_title.text = String(opt.get("title", opt["label"])).to_upper()
	var pv: Array = opt["preview"]
	_card_pic.show_item(pv[0], pv[1], _preview_rot if pv[0] == "furniture" else 0)
	var t := ""
	for row: Array in opt.get("stats", []):
		t += "[color=#8c8c87]%s[/color]  [b]%s[/b]\n" % [String(row[0]).to_upper(), row[1]]
	var desc := String(opt.get("desc", ""))
	if desc != "":
		t += "[color=#a9a9a3]%s[/color]" % desc
	_card_text.text = t.strip_edges()


## Points the card at the option with this id (when the variant changes from code or keys).
func select_card(id: int) -> void:
	for opt: Dictionary in _card_options:
		if int(opt["id"]) == id:
			_card_selected = opt
	_show_card(_card_selected)


func _build_breach() -> void:
	_breach_edge = ColorRect.new()
	_breach_edge.set_anchors_preset(Control.PRESET_FULL_RECT)
	_breach_edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform float strength = 0.4;
void fragment() {
	vec2 d = abs(UV - 0.5) * 2.0;
	float e = smoothstep(0.55, 1.0, max(d.x, d.y));
	COLOR = vec4(0.75, 0.02, 0.02, e * strength);
}"""
	var mat := ShaderMaterial.new()
	mat.shader = sh
	_breach_edge.material = mat
	_breach_edge.visible = false
	_root.add_child(_breach_edge)
	_root.move_child(_breach_edge, 0)
	_breach_banner = UiStyle.label("", 22, Color.WHITE, UiStyle.FONT_TYPE_BOLD)
	var bs := UiStyle.box(Color(0.45, 0.02, 0.02, 0.9), Color(1, 0.3, 0.25, 0.9), 2, 10)
	_breach_banner.add_theme_stylebox_override("normal", bs)
	_breach_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_breach_banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_breach_banner.offset_left = -360
	_breach_banner.offset_right = 360
	_breach_banner.offset_top = 64
	_breach_banner.offset_bottom = 104
	_breach_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_breach_banner.visible = false
	_root.add_child(_breach_banner)


## names: breached anomalies ("" = none).
func set_breach(names: String) -> void:
	var on := names != ""
	_breach_banner.visible = on
	_breach_edge.visible = on
	if on:
		_breach_banner.text = "CONTAINMENT BREACH  //  %s  //  LOCKDOWN [L]" % names


func breach_visible() -> bool:
	return _breach_banner.visible


func set_lockdown(on: bool) -> void:
	if _lockdown_button:
		_lockdown_button.set_pressed_no_signal(on)
		_lockdown_button.add_theme_color_override("font_color", DANGER_DIM if on else WHITE)
		_lockdown_button.add_theme_color_override("font_pressed_color", Color(1, 0.4, 0.35))


func set_preview_rot(rot: int) -> void:
	_preview_rot = rot
	_show_card(_card_selected)


## True while the preview card is up (tests/screenshots).
func preview_visible() -> bool:
	return _card != null and _card.visible


## Game clock: day number and time of day.
func set_clock(day: int, hour: int, minute: int) -> void:
	_day_label.text = "DAY %d" % day
	_clock.text = "%02d:%02d" % [hour, minute]
	# Night shift: the clock turns red between 22:00 and 06:00
	_clock.add_theme_color_override("font_color", DANGER_DIM if hour >= 22 or hour < 6 else DIM)


## index into Defs.SIM_SPEEDS (0 = paused).
func set_speed(index: int) -> void:
	for i in _speed_buttons.size():
		_speed_buttons[i].set_pressed_no_signal(i == index)
	if index == 0:
		flash("SIMULATION PAUSED  //  building still allowed", DIM)


func set_site(site_name: String, location_name: String) -> void:
	_site_label.text = site_name.to_upper()
	_location_label.text = location_name.to_upper()


func set_money(amount: int) -> void:
	_money_label.text = UiStyle.format_money(amount)
	_money_label.add_theme_color_override("font_color", WHITE if amount >= 0 else UiStyle.DANGER)


func flash(text: String, color: Color = Color.WHITE) -> void:
	# Messages read like notes: sentence case, typewriter font, soft fade
	_message_label.text = text
	_message_label.add_theme_color_override("font_color", color.lerp(WHITE, 0.35))
	_message_label.modulate.a = 1.0
	_message_time = 5.0


func set_info(bbcode: String) -> void:
	_info.text = bbcode


func set_cursor_text(text: String, screen_pos: Vector2, color: Color = Color.WHITE) -> void:
	_cursor_label.visible = text != ""
	_cursor_label.text = text.to_upper()
	_cursor_label.add_theme_color_override("font_color", color)
	_cursor_label.position = screen_pos + Vector2(18, 14)
