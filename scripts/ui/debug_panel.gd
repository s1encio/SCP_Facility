class_name DebugPanel
extends PanelContainer
## Test tools, shown in game when Settings > Debug mode is on (F3 hides/shows it):
## set or add money, spawn personnel by clicking the map, clear personnel.

signal set_money(amount: int)
signal add_money(amount: int)
signal spawn_requested(role: int)
signal clear_requested
signal rogue_requested
signal deliver_requested
signal dirty_requested

const BG := Color(0.0, 0.0, 0.0, 0.8)
const LINE := Color(0.85, 0.3, 0.25, 0.7)

var _money_edit: LineEdit
var _counts := {}
var _role_buttons := {}


func _ready() -> void:
	var s := UiStyle.box(BG, LINE, 1, 10)
	add_theme_stylebox_override("panel", s)
	set_anchors_preset(Control.PRESET_CENTER_LEFT)
	position = Vector2(16, 0)
	offset_left = 16
	offset_top = -300
	custom_minimum_size = Vector2(250, 0)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	add_child(v)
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


func update_counts(staff: Staff) -> void:
	for role: int in _counts:
		(_counts[role] as Label).text = "%-16s %d" % [String(Defs.ROLES[role]["name"]).to_upper(), staff.count(role)]
