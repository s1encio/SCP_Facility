extends Control
## Main menu: terminal status bar, emblem, title, and New Facility / Load / Settings / Exit.

const VERSION := "BUILD 0.3"

var _right: VBoxContainer
var _clock: Label
var _confirm: ConfirmationDialog
var _pending_delete := ""
var _page := "main"


func _ready() -> void:
	theme = UiStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(MenuBackground.new())
	ScreenFX.set_intensity(1.0)

	var root := VBoxContainer.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_theme_constant_override("separation", 0)
	add_child(root)
	root.add_child(_status_bar())
	root.add_child(HazardStripe.new(6, 10))

	var margin := MarginContainer.new()
	margin.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for side in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 70)
	root.add_child(margin)

	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 80)
	columns.alignment = BoxContainer.ALIGNMENT_CENTER
	margin.add_child(columns)

	var emblem := Emblem.new()
	emblem.custom_minimum_size = Vector2(470, 470)
	emblem.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	columns.add_child(emblem)

	_right = VBoxContainer.new()
	_right.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_right.custom_minimum_size.x = 520
	columns.add_child(_right)

	root.add_child(HazardStripe.new(6, -10))
	root.add_child(_footer())

	_confirm = ConfirmationDialog.new()
	_confirm.title = "DELETE RECORD"
	_confirm.ok_button_text = "DELETE"
	_confirm.confirmed.connect(_on_delete_confirmed)
	add_child(_confirm)

	_show_main()


func _process(_delta: float) -> void:
	var t := Time.get_datetime_dict_from_system()
	_clock.text = "%04d-%02d-%02d  %02d:%02d:%02d   //   UPLINK SECURE" % [
		t["year"], t["month"], t["day"], t["hour"], t["minute"], t["second"]]


func _status_bar() -> Control:
	var bar := PanelContainer.new()
	bar.add_theme_stylebox_override("panel", UiStyle.box(Color(0.02, 0.02, 0.02, 0.92), Color(0, 0, 0, 0), 0, 10))
	var h := HBoxContainer.new()
	bar.add_child(h)
	var dot := ColorRect.new()
	dot.color = UiStyle.RED
	dot.custom_minimum_size = Vector2(10, 10)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(dot)
	h.add_child(UiStyle.label("  SCP FOUNDATION  //  SECURE FACILITY MANAGEMENT TERMINAL", 14, UiStyle.MUTED))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(sp)
	_clock = UiStyle.label("", 14, UiStyle.MUTED)
	h.add_child(_clock)
	return bar


func _footer() -> Control:
	var bar := PanelContainer.new()
	bar.add_theme_stylebox_override("panel", UiStyle.box(Color(0.02, 0.02, 0.02, 0.92), Color(0, 0, 0, 0), 0, 10))
	var h := HBoxContainer.new()
	bar.add_child(h)
	h.add_child(UiStyle.label(VERSION + "   //   ALL TERMINAL ACTIVITY IS LOGGED", 13, UiStyle.MUTED))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(sp)
	h.add_child(UiStyle.label("SCP FOUNDATION CONCEPTS: CC BY-SA 3.0", 13, UiStyle.MUTED))
	return bar


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and (event as InputEventKey).keycode == KEY_ESCAPE and _page != "main":
		_show_main()


func _clear() -> void:
	for c in _right.get_children():
		c.queue_free()


func _show_main() -> void:
	_page = "main"
	_clear()
	_right.add_theme_constant_override("separation", 10)
	_right.add_child(UiStyle.label("SITE DIRECTOR INTERFACE", 15, UiStyle.RED))
	var title := UiStyle.label("SCP FACILITY", 92, UiStyle.ACCENT, UiStyle.FONT_HEAD)
	title.add_theme_constant_override("outline_size", 10)
	title.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	title.add_theme_constant_override("line_spacing", -20)
	_right.add_child(title)
	_right.add_child(UiStyle.label("SECURE  ·  CONTAIN  ·  PROTECT", 20, UiStyle.MUTED))
	var gap := Control.new()
	gap.custom_minimum_size.y = 26
	_right.add_child(gap)

	_entry("01", "New Facility", GameState.go_to_new_game)
	var ex := _entry("02", "Example Site", GameState.start_example)
	ex.tooltip_text = "A furnished, powered, staffed two-level site in the Swiss Alps to explore and expand."
	var load_b := _entry("03", "Load Save", _show_load)
	load_b.disabled = GameState.list_saves().is_empty()
	if load_b.disabled:
		load_b.tooltip_text = "No archived facilities"
	_entry("04", "Settings", _show_settings)
	_entry("05", "Exit", GameState.quit_game)


func _entry(num: String, text: String, action: Callable) -> Button:
	var b := UiStyle.menu_button("%s   %s" % [num, text], 420)
	b.pressed.connect(action)
	_right.add_child(b)
	return b


func _show_settings() -> void:
	_page = "settings"
	_clear()
	var panel := TermPanel.new("Terminal configuration")
	var s := SettingsPanel.new()
	s.closed.connect(_show_main)
	panel.add_child(s)
	_right.add_child(panel)


func _show_load() -> void:
	_page = "load"
	_clear()
	var panel := TermPanel.new("Facility archive")
	_right.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	panel.add_child(box)
	box.add_child(UiStyle.heading("Load facility"))

	var saves := GameState.list_saves()
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(600, mini(maxi(saves.size(), 1), 5) * 82 + 4)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	scroll.add_child(list)
	box.add_child(scroll)

	if saves.is_empty():
		list.add_child(UiStyle.label("NO RECORDS FOUND.", 18, UiStyle.MUTED))
	for s: Dictionary in saves:
		list.add_child(_save_row(s))

	var back := UiStyle.menu_button("<  Back", 200)
	back.pressed.connect(_show_main)
	box.add_child(back)


func _save_row(s: Dictionary) -> Control:
	var row := PanelContainer.new()
	row.add_theme_stylebox_override("panel", UiStyle.box(Color(0.08, 0.082, 0.085, 0.95), Color(0.2, 0.2, 0.2), 1, 10))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	row.add_child(h)
	var bar := ColorRect.new()
	bar.color = UiStyle.RED
	bar.custom_minimum_size.x = 3
	h.add_child(bar)

	var info := VBoxContainer.new()
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.add_theme_constant_override("separation", 0)
	info.add_child(UiStyle.label(String(s["name"]).to_upper(), 22, UiStyle.ACCENT, UiStyle.FONT_HEAD))
	var loc := Locations.get_location(s["location"])
	var detail := "%s  //  %s  //  %s" % [String(loc["name"]).to_upper(), UiStyle.format_money(s["money"]), _format_time(s["saved_at"])]
	info.add_child(UiStyle.label(detail, 14, UiStyle.MUTED))
	h.add_child(info)

	var path: String = s["path"]
	var load_b := Button.new()
	load_b.text = "LOAD"
	load_b.focus_mode = Control.FOCUS_NONE
	load_b.custom_minimum_size = Vector2(84, 0)
	load_b.pressed.connect(func() -> void: GameState.load_save(path))
	h.add_child(load_b)

	var del_b := Button.new()
	del_b.text = "DELETE"
	del_b.focus_mode = Control.FOCUS_NONE
	del_b.add_theme_color_override("font_color", UiStyle.DANGER)
	del_b.pressed.connect(func() -> void:
		_pending_delete = path
		_confirm.dialog_text = "Permanently delete the record for \"%s\"?\nThis cannot be undone." % s["name"]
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
		return "UNKNOWN DATE"
	var bias := int(Time.get_time_zone_from_system().get("bias", 0))
	var d := Time.get_datetime_dict_from_unix_time(int(unix) + bias * 60)
	return "%04d-%02d-%02d %02d:%02d" % [d["year"], d["month"], d["day"], d["hour"], d["minute"]]
