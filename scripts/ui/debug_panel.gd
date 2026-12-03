class_name DebugPanel
extends PanelContainer
## Test tools, shown in game when Settings > Debug mode is on (F3 hides/shows it):
## set or add money, spawn personnel, SCPs and MTF squads by clicking the map, clear personnel.

signal set_money(amount: int)
signal add_money(amount: int)
signal spawn_requested(role: int)
signal clear_requested
signal rogue_requested
signal deliver_requested
signal scp_spawn_requested(idx: int, loose: bool)
signal mtf_spawn_requested(unit: String)
signal dirty_requested

const BG := Color(0.0, 0.0, 0.0, 0.8)
const LINE := Color(0.85, 0.3, 0.25, 0.7)

var _money_edit: LineEdit
var _counts := {}
var _role_buttons := {}
var _scp_pick: OptionButton
var _scp_loose: Button
var _mtf_pick: OptionButton
var _mtf_place: Button


func _ready() -> void:
	var s := UiStyle.box(BG, LINE, 1, 10)
	add_theme_stylebox_override("panel", s)
	set_anchors_preset(Control.PRESET_CENTER_LEFT)
	position = Vector2(16, 0)
	offset_left = 16
	offset_top = -330
	custom_minimum_size = Vector2(262, 0)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(250, 640)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(v)
	var title := UiStyle.label("DEBUG  //  F3", 15, Color(0.95, 0.4, 0.3), UiStyle.FONT_TYPE_BOLD)
	v.add_child(title)
	v.add_child(_rule())

	v.add_child(UiStyle.label("FUNDS", 12, Color(0.6, 0.6, 0.58), UiStyle.FONT_TYPE))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	_money_edit = LineEdit.new()
	_money_edit.placeholder_text = "amount"
	_money_edit.custom_minimum_size = Vector2(130, 30)
	_money_edit.add_theme_font_override("font", UiStyle.FONT_TYPE)
	_money_edit.text_submitted.connect(func(_t: String) -> void: _emit_set())
	row.add_child(_money_edit)
	row.add_child(_button("SET", _emit_set))
	v.add_child(row)
	var quick := HBoxContainer.new()
	quick.add_theme_constant_override("separation", 6)
	for amt: int in [10000, 100000, 1000000]:
		var label := "+%dk" % (amt / 1000) if amt < 1000000 else "+1M"
		var a := amt
		quick.add_child(_button(label, func() -> void: add_money.emit(a)))
	v.add_child(quick)

	v.add_child(_rule())
	v.add_child(UiStyle.label("SPAWN PERSONNEL  (click map)", 12, Color(0.6, 0.6, 0.58), UiStyle.FONT_TYPE))
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	for role: int in Defs.ROLE_ORDER:
		var d: Dictionary = Defs.ROLES[role]
		var b := Button.new()
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.text = String(d["name"]).to_upper().replace("SECURITY ", "")
		b.tooltip_text = "%s\n%s\nClick the map to place. Shift-click places several. Right-click stops." % [d["name"], d["desc"]]
		b.icon = WorldView._mipmapped("res://assets/people/%s_0_s.png" % d["sprite"])
		b.expand_icon = true
		b.custom_minimum_size = Vector2(118, 40)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_constant_override("icon_max_width", 30)
		b.add_theme_font_size_override("font_size", 12)
		var r := role
		b.pressed.connect(func() -> void: spawn_requested.emit(r))
		grid.add_child(b)
		_role_buttons[role] = b
	v.add_child(grid)
	var counts := VBoxContainer.new()
	counts.add_theme_constant_override("separation", 0)
	for role: int in Defs.ROLE_ORDER:
		var l := UiStyle.label("", 12, Color(0.75, 0.75, 0.72), UiStyle.FONT_TYPE)
		counts.add_child(l)
		_counts[role] = l
	v.add_child(counts)
	v.add_child(_button("CLEAR ALL PERSONNEL", func() -> void: clear_requested.emit()))
	v.add_child(_rule())
	v.add_child(UiStyle.label("SPAWN SCP", 12, Color(0.6, 0.6, 0.58), UiStyle.FONT_TYPE))
	_scp_pick = OptionButton.new()
	_scp_pick.focus_mode = Control.FOCUS_NONE
	_scp_pick.add_theme_font_size_override("font_size", 13)
	for i in Research.ANOMALIES.size():
		var a: Dictionary = Research.ANOMALIES[i]
		_scp_pick.add_item("SCP-%s  %s" % [a["id"], a["name"]], i)
		_scp_pick.set_item_icon(i, WorldView._mipmapped("res://assets/anomalies/%s.png" % a["id"]))
	_scp_pick.add_theme_constant_override("icon_max_width", 24)
	v.add_child(_scp_pick)
	var srow := HBoxContainer.new()
	srow.add_theme_constant_override("separation", 6)
	var cell_b := _button("TO A CELL", func() -> void: scp_spawn_requested.emit(_scp_pick.get_selected_id(), false))
	cell_b.tooltip_text = "Deliver it straight into a free containment cell"
	cell_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	srow.add_child(cell_b)
	_scp_loose = _button("LOOSE (CLICK)", func() -> void: scp_spawn_requested.emit(_scp_pick.get_selected_id(), true))
	_scp_loose.toggle_mode = true
	_scp_loose.tooltip_text = "Click the map to release it there, already breached (hostile SCPs only)"
	_scp_loose.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	srow.add_child(_scp_loose)
	v.add_child(srow)
	v.add_child(_rule())
	v.add_child(UiStyle.label("SPAWN MTF SQUAD  (click map)", 12, Color(0.6, 0.6, 0.58), UiStyle.FONT_TYPE))
	_mtf_pick = OptionButton.new()
	_mtf_pick.focus_mode = Control.FOCUS_NONE
	_mtf_pick.add_theme_font_size_override("font_size", 13)
	for k in MtfDispatch.UNIT_ORDER.size():
		var u: Dictionary = MtfDispatch.UNITS[MtfDispatch.UNIT_ORDER[k]]
		_mtf_pick.add_item("%s  %s" % [u["name"], u["nick"]], k)
		_mtf_pick.set_item_icon(k, WorldView._mipmapped("res://assets/people/%s_0_s.png" % u["sprite"]))
	_mtf_pick.add_theme_constant_override("icon_max_width", 24)
	v.add_child(_mtf_pick)
	_mtf_place = _button("PLACE SQUAD", func() -> void: mtf_spawn_requested.emit(MtfDispatch.UNIT_ORDER[_mtf_pick.get_selected_id()]))
	_mtf_place.toggle_mode = true
	_mtf_place.tooltip_text = "Click the map to place a full squad. They stand by and go after the next breach.\nShift-click places several."
	v.add_child(_mtf_place)
	v.add_child(_rule())
	v.add_child(UiStyle.label("EVENTS", 12, Color(0.6, 0.6, 0.58), UiStyle.FONT_TYPE))
	v.add_child(_button("D-CLASS GOES ROGUE", func() -> void: rogue_requested.emit()))
	v.add_child(_button("DELIVER UNKNOWN SCP", func() -> void: deliver_requested.emit()))
	v.add_child(_button("DIRTY THE FLOORS", func() -> void: dirty_requested.emit()))


func _rule() -> Control:
	var r := ColorRect.new()
	r.color = Color(1, 1, 1, 0.15)
	r.custom_minimum_size.y = 1
	return r


func _button(text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 13)
	b.pressed.connect(cb)
	return b


func _emit_set() -> void:
	var t := _money_edit.text.strip_edges().replace(",", "").replace(".", "").replace("'", "").replace(" ", "")
	if t.is_valid_int():
		set_money.emit(int(t))
	_money_edit.release_focus()


## Highlights the role being placed (-1 = none).
func set_spawn_role(role: int) -> void:
	for r: int in _role_buttons:
		(_role_buttons[r] as Button).set_pressed_no_signal(r == role)


func set_spawn_scp(idx: int) -> void:
	if _scp_loose:
		_scp_loose.set_pressed_no_signal(idx >= 0)


func set_spawn_mtf(unit: String) -> void:
	if _mtf_place:
		_mtf_place.set_pressed_no_signal(unit != "")


func update_counts(staff: Staff) -> void:
	for role: int in _counts:
		(_counts[role] as Label).text = "%-16s %d" % [String(Defs.ROLES[role]["name"]).to_upper(), staff.count(role)]
