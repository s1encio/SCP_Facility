class_name PauseMenu
extends CanvasLayer
## In-game pause menu (Esc): resume, save, settings, back to main menu, quit.

signal save_requested

## Set by the game: returns true when there are unsaved changes.
var is_dirty: Callable = func() -> bool: return false

var _dim: ColorRect
var _box: VBoxContainer
var _confirm: ConfirmationDialog
var _confirm_action := ""
var _site_name := ""


func _ready() -> void:
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false

	var root := Control.new()
	root.theme = UiStyle.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)

	_dim = ColorRect.new()
	_dim.color = Color(0.01, 0.01, 0.01, 0.72)
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dim.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(_dim)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(center)
	var panel := TermPanel.new("Operator menu")
	center.add_child(panel)
	_box = VBoxContainer.new()
	_box.add_theme_constant_override("separation", 10)
	panel.add_child(_box)

	_confirm = ConfirmationDialog.new()
	_confirm.process_mode = Node.PROCESS_MODE_ALWAYS
	_confirm.title = "UNSAVED CHANGES"
	_confirm.dialog_text = "Your facility has unsaved changes. Leave anyway?"
	_confirm.ok_button_text = "Leave without saving"
	_confirm.confirmed.connect(_on_confirmed)
	root.add_child(_confirm)


func open(site_name: String) -> void:
	_site_name = site_name
	visible = true
	get_tree().paused = true
	_show_main()


func close() -> void:
	visible = false
	get_tree().paused = false


func _unhandled_input(event: InputEvent) -> void:
	if visible and event is InputEventKey and event.pressed and not event.echo \
			and (event as InputEventKey).keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()


func _clear() -> void:
	for c in _box.get_children():
		c.queue_free()


func _show_main() -> void:
	_clear()
	_box.add_child(UiStyle.label("SIMULATION SUSPENDED", 14, UiStyle.RED))
	_box.add_child(UiStyle.heading(_site_name))
	var gap := Control.new()
	gap.custom_minimum_size.y = 8
	_box.add_child(gap)
	_button("Resume", close)
	_button("Save Facility", func() -> void: save_requested.emit())
	_button("Settings", _show_settings)
	_button("Exit to Main Menu", func() -> void: _leave("menu"))
	_button("Quit to Desktop", func() -> void: _leave("quit"))


func _button(text: String, action: Callable) -> void:
	var b := UiStyle.menu_button(text, 320)
	b.pressed.connect(action)
	_box.add_child(b)


func _show_settings() -> void:
	_clear()
	var s := SettingsPanel.new()
	s.closed.connect(_show_main)
	_box.add_child(s)


func _leave(action: String) -> void:
	if is_dirty.call():
		_confirm_action = action
		_confirm.popup_centered()
	else:
		_confirm_action = action
		_on_confirmed()


func _on_confirmed() -> void:
	if _confirm_action == "quit":
		GameState.quit_game()
	else:
		GameState.go_to_menu()
