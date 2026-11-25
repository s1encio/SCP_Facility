class_name SettingsPanel
extends VBoxContainer
## Settings page, used by the main menu and the pause menu.

signal closed


func _ready() -> void:
	add_theme_constant_override("separation", 14)
	add_child(UiStyle.heading("Settings"))

	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 30)
	grid.add_theme_constant_override("v_separation", 8)
	add_child(grid)

	_section(grid, "Display")
	_toggle(grid, "Fullscreen", "fullscreen")
	_toggle(grid, "VSync", "vsync")
	_toggle(grid, "Film grain / scanlines", "screen_effects")
	_section(grid, "Audio")
	_slider(grid, "Master volume", "master_volume", 0.0, 1.0, 0.05, true)
	_toggle(grid, "Facility ambience", "ambient_sound")
	_toggle(grid, "Interface sounds", "ui_sounds")
	_section(grid, "Controls")
	_slider(grid, "Camera pan speed", "pan_speed", 0.5, 2.5, 0.1, false)
	_toggle(grid, "Edge scrolling", "edge_scroll")
	_section(grid, "Game")
	_toggle(grid, "Show grid", "show_grid")
	_section(grid, "Debug")
	_toggle(grid, "Debug mode (money, spawn staff)", "debug_mode")

	var spacer := Control.new()
	spacer.custom_minimum_size.y = 4
	add_child(spacer)
	var back := UiStyle.menu_button("<  Back", 200)
	back.pressed.connect(func() -> void: closed.emit())
	add_child(back)


func _section(grid: GridContainer, title: String) -> void:
	var l := UiStyle.caption(title)
	l.add_theme_color_override("font_color", UiStyle.RED)
	grid.add_child(l)
	grid.add_child(Control.new())


func _toggle(grid: GridContainer, title: String, key: String) -> void:
	grid.add_child(UiStyle.label(title.to_upper(), 16))
	var cb := CheckButton.new()
	cb.focus_mode = Control.FOCUS_NONE
	cb.button_pressed = Settings.get(key)
	cb.text = "ON" if cb.button_pressed else "OFF"
	cb.toggled.connect(func(on: bool) -> void:
		cb.text = "ON" if on else "OFF"
		Settings.set_value(key, on))
	grid.add_child(cb)


func _slider(grid: GridContainer, title: String, key: String, lo: float, hi: float, step: float, percent: bool) -> void:
	grid.add_child(UiStyle.label(title.to_upper(), 16))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = Settings.get(key)
	s.custom_minimum_size = Vector2(190, 24)
	s.focus_mode = Control.FOCUS_NONE
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var val := UiStyle.label("", 16, UiStyle.ACCENT)
	val.custom_minimum_size.x = 56
	var fmt := func(v: float) -> String:
		return "%d%%" % roundi(v * 100) if percent else "%.1fx" % v
	val.text = fmt.call(s.value)
	s.value_changed.connect(func(v: float) -> void:
		val.text = fmt.call(v)
		Settings.set_value(key, v))
	row.add_child(s)
	row.add_child(val)
	grid.add_child(row)
