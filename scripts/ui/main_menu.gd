extends Control
## Main menu: title, emblem, and New Facility / Load / Settings / Exit.

const VERSION := "v0.2  ·  build mode"

var _right: VBoxContainer
var _confirm: ConfirmationDialog
var _pending_delete := ""


func _ready() -> void:
	theme = UiStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(MenuBackground.new())

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 60)
	add_child(margin)

	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 70)
	columns.alignment = BoxContainer.ALIGNMENT_CENTER
	margin.add_child(columns)

	var emblem := Emblem.new()
	emblem.custom_minimum_size = Vector2(480, 480)
	emblem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	columns.add_child(emblem)

	_right = VBoxContainer.new()
	_right.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_right.custom_minimum_size.x = 480
	columns.add_child(_right)

	_footer()

	_confirm = ConfirmationDialog.new()
	_confirm.title = "Delete save"
	_confirm.ok_button_text = "Delete"
	_confirm.confirmed.connect(_on_delete_confirmed)
	add_child(_confirm)

	_show_main()


func _footer() -> void:
	var v := UiStyle.label(VERSION, 13, UiStyle.MUTED)
	v.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 16)
	add_child(v)
	var lic := UiStyle.label("SCP Foundation concepts are licensed CC BY-SA 3.0", 13, UiStyle.MUTED)
	lic.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 16)
	lic.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	add_child(lic)


func _clear() -> void:
	for c in _right.get_children():
		c.queue_free()


func _show_main() -> void:
	_clear()
	_right.add_theme_constant_override("separation", 12)
	var title := UiStyle.label("SCP FACILITY", 72, UiStyle.ACCENT)
	title.add_theme_constant_override("outline_size", 8)
	title.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	_right.add_child(title)
	_right.add_child(UiStyle.label("SECURE.  CONTAIN.  PROTECT.", 20, UiStyle.MUTED))
	var gap := Control.new()
	gap.custom_minimum_size.y = 30
	_right.add_child(gap)

	var new_b := UiStyle.menu_button("New Facility")
	new_b.pressed.connect(GameState.go_to_new_game)
	_right.add_child(new_b)

	var load_b := UiStyle.menu_button("Load Save")
	load_b.pressed.connect(_show_load)
	load_b.disabled = GameState.list_saves().is_empty()
	if load_b.disabled:
		load_b.tooltip_text = "No saved facilities yet"
	_right.add_child(load_b)

	var settings_b := UiStyle.menu_button("Settings")
	settings_b.pressed.connect(_show_settings)
	_right.add_child(settings_b)

	var exit_b := UiStyle.menu_button("Exit")
	exit_b.pressed.connect(GameState.quit_game)
	_right.add_child(exit_b)


func _show_settings() -> void:
	_clear()
	var panel := SettingsPanel.new()
	panel.closed.connect(_show_main)
	_right.add_child(panel)


func _show_load() -> void:
	_clear()
	_right.add_theme_constant_override("separation", 14)
	_right.add_child(UiStyle.heading("LOAD FACILITY"))

	var saves := GameState.list_saves()
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(560, mini(saves.size(), 5) * 84 + 8)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	scroll.add_child(list)
	_right.add_child(scroll)

	if saves.is_empty():
		list.add_child(UiStyle.label("No saved facilities yet.", 18, UiStyle.MUTED))
	for s: Dictionary in saves:
		list.add_child(_save_row(s))

	var back := UiStyle.menu_button("Back", 200)
	back.pressed.connect(_show_main)
	_right.add_child(back)


func _save_row(s: Dictionary) -> Control:
	var row := PanelContainer.new()
	row.add_theme_stylebox_override("panel", UiStyle.box(Color(0.1, 0.11, 0.12, 0.95), Color(0.25, 0.25, 0.25), 1, 10))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	row.add_child(h)

	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.add_child(UiStyle.label(s["name"], 20))
	var loc := Locations.get_location(s["location"])
	var detail := "%s  ·  %s  ·  %s" % [loc["name"], UiStyle.format_money(s["money"]), _format_time(s["saved_at"])]
	info.add_child(UiStyle.label(detail, 14, UiStyle.MUTED))
	h.add_child(info)

	var path: String = s["path"]
	var load_b := Button.new()
	load_b.text = "Load"
	load_b.focus_mode = Control.FOCUS_NONE
	load_b.custom_minimum_size = Vector2(80, 0)
	load_b.pressed.connect(func() -> void: GameState.load_save(path))
	h.add_child(load_b)

	var del_b := Button.new()
	del_b.text = "Delete"
	del_b.focus_mode = Control.FOCUS_NONE
	del_b.add_theme_color_override("font_color", UiStyle.DANGER)
	del_b.pressed.connect(func() -> void:
		_pending_delete = path
		_confirm.dialog_text = "Delete \"%s\"? This cannot be undone." % s["name"]
		_confirm.popup_centered())
	h.add_child(del_b)
	return row


func _on_delete_confirmed() -> void:
	GameState.delete_save(_pending_delete)
	_pending_delete = ""
	if GameState.list_saves().is_empty():
		_show_main()
	else:
		_show_load()


static func _format_time(unix: float) -> String:
	if unix <= 0.0:
		return "unknown date"
	var bias := int(Time.get_time_zone_from_system().get("bias", 0))
	var d := Time.get_datetime_dict_from_unix_time(int(unix) + bias * 60)
	return "%04d-%02d-%02d %02d:%02d" % [d["year"], d["month"], d["day"], d["hour"], d["minute"]]
