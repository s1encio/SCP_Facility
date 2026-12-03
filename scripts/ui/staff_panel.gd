class_name StaffPanel
extends PanelContainer
## Personnel office (P): hire and dismiss staff, see wages and the last daily report.

signal hire_requested(role: int)
signal fire_requested(role: int)

const BG := Color(0.02, 0.02, 0.02, 0.92)
const LINE := Color(0.86, 0.86, 0.84, 0.55)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)

var _rows := {}          ## role -> {"count": Label, "fire": Button}
var _summary: RichTextLabel
var _report: RichTextLabel


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 18))
	set_anchors_preset(Control.PRESET_CENTER)
	offset_left = -380
	offset_right = 380
	offset_top = -270
	offset_bottom = 270
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	add_child(v)
	var top := HBoxContainer.new()
	top.add_child(UiStyle.label("PERSONNEL OFFICE  //  SITE ROSTER", 20, WHITE, UiStyle.FONT_TYPE_BOLD))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	var close := Button.new()
	close.text = "CLOSE  [P]"
	close.focus_mode = Control.FOCUS_NONE
	close.pressed.connect(func() -> void: visible = false)
	top.add_child(close)
	v.add_child(top)
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.2)
	rule.custom_minimum_size.y = 1
	v.add_child(rule)
	var head := _row_box()
	for pair: Array in [["", 48], ["ROLE", 190], ["ON SITE", 80], ["HIRE", 80], ["WAGE/DAY", 90], ["", 150]]:
		var l := UiStyle.label(pair[0], 12, DIM, UiStyle.FONT_TYPE)
		l.custom_minimum_size.x = pair[1]
		head.add_child(l)
	v.add_child(head)
	for role: int in Defs.ROLE_ORDER:
		var d: Dictionary = Defs.ROLES[role]
		var r := _row_box()
		var pic := TextureRect.new()
		pic.texture = load("res://assets/people/%s_0_s.png" % d["sprite"])
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		pic.custom_minimum_size = Vector2(48, 48)
		pic.tooltip_text = d["desc"]
		pic.mouse_filter = Control.MOUSE_FILTER_PASS
		r.add_child(pic)
		var name_l := UiStyle.label(String(d["name"]).to_upper(), 16, WHITE, UiStyle.FONT_TYPE_BOLD)
		name_l.custom_minimum_size.x = 190
		name_l.tooltip_text = d["desc"]
		name_l.mouse_filter = Control.MOUSE_FILTER_PASS
		r.add_child(name_l)
		var cnt := UiStyle.label("0", 16, WHITE, UiStyle.FONT_TYPE)
		cnt.custom_minimum_size.x = 80
		r.add_child(cnt)
		var hire_l := UiStyle.label("$%d" % d["hire"], 15, WHITE, UiStyle.FONT_TYPE)
		hire_l.custom_minimum_size.x = 80
		r.add_child(hire_l)
		var wage := UiStyle.label("$%d" % d["salary"], 15, DIM, UiStyle.FONT_TYPE)
		wage.custom_minimum_size.x = 90
		r.add_child(wage)
		var hire := Button.new()
		hire.text = "REQUEST" if role == Defs.Role.DCLASS else "HIRE"
		if role == Defs.Role.DCLASS:
			hire.tooltip_text = "Request D-Class from O5 Command (needs a D-Class cell with free beds)"
		hire.focus_mode = Control.FOCUS_NONE
		var rr := role
		hire.pressed.connect(func() -> void: hire_requested.emit(rr))
		r.add_child(hire)
		var fire := Button.new()
		fire.text = "DISMISS"
		fire.focus_mode = Control.FOCUS_NONE
		fire.pressed.connect(func() -> void: fire_requested.emit(rr))
		r.add_child(fire)
		v.add_child(r)
		_rows[role] = {"count": cnt, "fire": fire, "hire": hire_l, "button": hire}
	var rule2 := ColorRect.new()
	rule2.color = Color(1, 1, 1, 0.2)
	rule2.custom_minimum_size.y = 1
	v.add_child(rule2)
	_summary = _rich(15)
	v.add_child(_summary)
	_report = _rich(14)
	v.add_child(_report)
	var note := UiStyle.label("New staff arrive by the personnel lift (or the nearest floor). D-Class can't be hired: request them from O5 Command and a convoy brings them to your D-Class cells.",
		12, DIM, UiStyle.FONT_TYPE)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(note)


func _row_box() -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	return h


func _rich(size: int) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	r.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	r.add_theme_font_size_override("normal_font_size", size)
	r.add_theme_font_size_override("bold_font_size", size)
	return r


func toggle() -> void:
	visible = not visible


## staff: Staff node. forecast: {"grant": int, "wages": int}. report: last day's report (may be empty).
func refresh(staff: Staff, forecast: Dictionary, report: Dictionary) -> void:
	if _summary == null:
		return
	for role: int in _rows:
		var n := staff.count(role)
		(_rows[role]["count"] as Label).text = str(n)
		(_rows[role]["fire"] as Button).disabled = n == 0
		if role == Defs.Role.DCLASS:
			var cap := int(forecast.get("dclass_cap", 0))
			var pend := int(forecast.get("dclass_pending", 0))
			(_rows[role]["count"] as Label).text = "%d/%d" % [n, cap]
			(_rows[role]["hire"] as Label).text = ("ETA %ds" % int(ceilf(float(forecast.get("dclass_eta", 0.0))))) if pend > 0 else "O5"
			(_rows[role]["button"] as Button).disabled = cap == 0 or n + pend >= cap
			continue
		var cost := int(round(float(Defs.ROLES[role]["hire"]) * float(forecast.get("hire_factor", 1.0))))
		(_rows[role]["hire"] as Label).text = "$%d" % cost
	var net := int(forecast["grant"]) - int(forecast["wages"])
	_summary.text = "[color=#8c8c87]TODAY'S FORECAST[/color]   grant [b]+$%d[/b]   wages [b]-$%d[/b]   net [b][color=%s]%s$%d[/color][/b]" % [
		forecast["grant"], forecast["wages"], "#8fd98f" if net >= 0 else "#f0605a", "+" if net >= 0 else "-", absi(net)]
	if report.is_empty():
		_report.text = "[color=#8c8c87]No daily report yet. The Foundation pays at midnight.[/color]"
	else:
		_report.text = "[color=#8c8c87]DAY %d REPORT[/color]   %s" % [report["day"], report["text"]]
