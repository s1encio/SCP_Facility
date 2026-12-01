extends Control
## Main menu in the old-school style: black screen, a dark grainy anomaly on the right,
## the title and grey plate buttons on the left (New Game / Example Site / Load / Options / Quit).

const VERSION := "BUILD 0.3"

var _right: VBoxContainer
var _confirm: ConfirmationDialog
var _pending_delete := ""
var _page := "main"


## Pictures for the right side of the menu (rendered by tools/gen_menu_art.py).
const ART := ["173", "106", "096", "049", "682"]

var _art: TextureRect
var _flicker := 0.0


func _ready() -> void:
	theme = CbStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	ScreenFX.set_intensity(0.45)
	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	# A dark, grainy anomaly on the right, fading into black toward the buttons
	_art = CbStyle.art("res://assets/ui/portrait_%s.png" % ART[randi() % ART.size()])
	_art.anchor_left = 0.38
	_art.anchor_right = 1.0
	_art.anchor_bottom = 1.0
	add_child(_art)
	var fade := TextureRect.new()
	var grad := Gradient.new()
	grad.set_color(0, Color(0, 0, 0, 1))
	grad.set_color(1, Color(0, 0, 0, 0))
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill_from = Vector2(0, 0)
	gt.fill_to = Vector2(1, 0)
	fade.texture = gt
	fade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	fade.anchor_left = 0.38
	fade.anchor_right = 0.62
	fade.anchor_bottom = 1.0
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fade)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 90)
	margin.add_theme_constant_override("margin_top", 70)
	margin.add_theme_constant_override("margin_bottom", 50)
	add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	margin.add_child(col)
	var title := CbStyle.label("SCP", 120, CbStyle.WHITE, true)
	title.add_theme_constant_override("line_spacing", -30)
	col.add_child(title)
	col.add_child(CbStyle.label("FACILITY", 50, CbStyle.WHITE, true))
	var tag := CbStyle.label("Secure. Contain. Protect.", 20, CbStyle.GREY)
	col.add_child(tag)
	var gap := Control.new()
	gap.custom_minimum_size.y = 50
	col.add_child(gap)
	_right = VBoxContainer.new()
	_right.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(_right)
	var foot := HBoxContainer.new()
	foot.add_child(CbStyle.label(VERSION.to_lower().capitalize(), 14, CbStyle.DIM))
	col.add_child(foot)
	var credit := CbStyle.label("SCP Foundation concepts: CC BY-SA 3.0", 14, CbStyle.DIM)
	credit.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	credit.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	credit.grow_vertical = Control.GROW_DIRECTION_BEGIN
	credit.offset_right = -24
	credit.offset_bottom = -18
	add_child(credit)

	_confirm = ConfirmationDialog.new()
	_confirm.title = "DELETE RECORD"
	_confirm.ok_button_text = "DELETE"
	_confirm.confirmed.connect(_on_delete_confirmed)
	add_child(_confirm)

	_show_main()


func _process(delta: float) -> void:
	# Old fluorescent flicker on the picture
	_flicker -= delta
	if _flicker <= 0.0:
		_flicker = randf_range(0.05, 0.25) if randf() < 0.15 else randf_range(1.0, 4.0)
		_art.modulate = Color(1, 1, 1, randf_range(0.35, 0.6) if _flicker < 0.3 else 1.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and (event as InputEventKey).keycode == KEY_ESCAPE and _page != "main":
		_show_main()


func _clear() -> void:
	for c in _right.get_children():
		c.queue_free()


func _show_main() -> void:
	_page = "main"
	_clear()
	_right.add_theme_constant_override("separation", 14)
	_entry("New Game", GameState.go_to_new_game)
	var ex := _entry("Example Site", GameState.start_example)
	ex.tooltip_text = "A fully built, staffed two-level site in the Swiss Alps to explore and expand."
	var load_b := _entry("Load Game", _show_load)
	load_b.disabled = GameState.list_saves().is_empty()
	if load_b.disabled:
		load_b.tooltip_text = "No saved facilities"
	_entry("Options", _show_settings)
	_entry("Quit", GameState.quit_game)


func _entry(text: String, action: Callable) -> Button:
	var b := CbStyle.button(text, 330)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	b.pressed.connect(action)
	_right.add_child(b)
	return b


func _show_settings() -> void:
	_page = "settings"
	_clear()
	var panel := TermPanel.new("Options")
	var s := SettingsPanel.new()
	s.closed.connect(_show_main)
	panel.add_child(s)
	_right.add_child(panel)


func _show_load() -> void:
	_page = "load"
	_clear()
	var panel := TermPanel.new("Load game")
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

	var back := CbStyle.button("Back", 200)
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
