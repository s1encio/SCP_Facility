class_name DirectivesPanel
extends PanelContainer
## O5 Directives (O): the open goals with progress and rewards, what's already done,
## and any site event that is running right now.

const BG := Color(0.02, 0.02, 0.02, 0.92)
const LINE := Color(0.86, 0.86, 0.84, 0.55)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)

var directives: Directives
var events: SiteEvents
var _body: RichTextLabel
var _t := 0.0


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 18))
	set_anchors_preset(Control.PRESET_CENTER)
	offset_left = -360
	offset_right = 360
	offset_top = -280
	offset_bottom = 280
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	add_child(v)
	var top := HBoxContainer.new()
	top.add_child(UiStyle.label("O5 COUNCIL  //  SITE DIRECTIVES", 20, WHITE, UiStyle.FONT_TYPE_BOLD))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	var close := Button.new()
	close.text = "CLOSE  [O]"
	close.focus_mode = Control.FOCUS_NONE
	close.pressed.connect(func() -> void: visible = false)
	top.add_child(close)
	v.add_child(top)
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.2)
	rule.custom_minimum_size.y = 1
	v.add_child(rule)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(scroll)
	_body = RichTextLabel.new()
	_body.bbcode_enabled = true
	_body.fit_content = true
	_body.scroll_active = false
	_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_body.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	_body.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	_body.add_theme_font_size_override("normal_font_size", 15)
	_body.add_theme_font_size_override("bold_font_size", 16)
	scroll.add_child(_body)


func toggle() -> void:
	visible = not visible
	if visible:
		refresh()


func _process(delta: float) -> void:
	if not visible:
		return
	_t -= delta
	if _t <= 0.0:
		_t = 0.5
		refresh()


static func _bar(v: int, goal: int) -> String:
	var n := clampi(int(roundf(10.0 * v / maxf(goal, 1))), 0, 10)
	return "■".repeat(n) + "□".repeat(10 - n)


func refresh() -> void:
	if directives == null:
		return
	var L: PackedStringArray = []
	var open := directives.active()
	L.append("[color=#7d7e79]OPEN DIRECTIVES[/color]")
	if open.is_empty():
		L.append("[color=#8cd98c]Every directive is complete. The Council has nothing more to ask of you.[/color]")
	for dv: Dictionary in open:
		var p := directives.progress(dv)
		L.append("")
		L.append("[b]%s[/b]   [color=#8cd98c]+%s[/color]" % [String(dv["title"]).to_upper(), UiStyle.format_money(int(dv["reward"]))])
		L.append("[color=#b5b3a8]%s[/color]" % dv["desc"])
		L.append("%s  %d / %d" % [_bar(p, int(dv["goal"])), p, int(dv["goal"])])
	L.append("")
	L.append("[color=#7d7e79]CLEAN-DAY STREAK[/color]  %d   [color=#7d7e79]COMPLETED[/color]  %d / %d   [color=#7d7e79]CLASSIFIED[/color]  %d" % [
		directives.clean_days, directives.done.size(), Directives.LIST.size(),
		Directives.LIST.size() - directives.done.size() - open.size()])
	var visit: EthicsVisit = directives.game.ethics if directives.game else null
	if events and (not events.running.is_empty() or (visit and visit.active())):
		L.append("")
		L.append("[color=#7d7e79]SITE EVENTS IN PROGRESS[/color]")
		if visit and visit.active():
			L.append("ETHICS COMMITTEE VISIT   %s%s" % [visit.stage_text(),
				"   [color=#d9a620]%d concern(s)[/color]" % visit.concerns.size() if not visit.concerns.is_empty() else ""])
		for r: Dictionary in events.running:
			var title := String(SiteEvents.EVENTS[r["id"]]["title"]).to_upper()
			var state := "  [color=#f24d45]FAILED[/color]" if bool(r["failed"]) else ""
			L.append("%s   %d s left%s" % [title, int(ceilf(float(r["left"]))), state])
	if not directives.done.is_empty():
		L.append("")
		L.append("[color=#7d7e79]DONE[/color]")
		for dv: Dictionary in Directives.LIST:
			if directives.done.has(dv["id"]):
				L.append("[color=#6f706b][x] %s[/color]" % String(dv["title"]).to_upper())
	_body.text = "\n".join(L)
