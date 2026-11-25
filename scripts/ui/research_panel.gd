class_name ResearchPanel
extends PanelContainer
## Research window (T): SCP research (tests on anomalies) and facility research
## (projects worked on by employees). Styled like a terminal dossier.

const BG := Color(0.02, 0.02, 0.02, 0.92)
const LINE := Color(0.86, 0.86, 0.84, 0.55)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)
const REDACT := "████████"

var research: Research
var _tabs: TabContainer
var _list: VBoxContainer
var _file: RichTextLabel
var _test_row: VBoxContainer
var _status: Label
var _projects: VBoxContainer
var _selected := 0
var _refresh_t := 0.0


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 18))
	set_anchors_preset(Control.PRESET_CENTER)
	offset_left = -460
	offset_right = 460
	offset_top = -300
	offset_bottom = 300
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	add_child(v)
	var top := HBoxContainer.new()
	top.add_child(UiStyle.label("RESEARCH  //  SECURE TERMINAL", 20, WHITE, UiStyle.FONT_TYPE_BOLD))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	var close := Button.new()
	close.text = "CLOSE  [T]"
	close.focus_mode = Control.FOCUS_NONE
	close.pressed.connect(func() -> void: visible = false)
	top.add_child(close)
	v.add_child(top)
	_tabs = TabContainer.new()
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tabs.add_theme_font_override("font", UiStyle.FONT_TYPE)
	v.add_child(_tabs)
	_build_scp_tab()
	_build_facility_tab()


func _build_scp_tab() -> void:
	var h := HBoxContainer.new()
	h.name = "SCP Research"
	h.add_theme_constant_override("separation", 16)
	_tabs.add_child(h)
	var left := VBoxContainer.new()
	left.custom_minimum_size.x = 250
	left.add_child(UiStyle.label("ANOMALIES ON SITE", 13, DIM, UiStyle.FONT_TYPE))
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 4)
	left.add_child(_list)
	h.add_child(left)
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	_file = RichTextLabel.new()
	_file.bbcode_enabled = true
	_file.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_file.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	_file.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	_file.add_theme_font_size_override("normal_font_size", 15)
	_file.add_theme_font_size_override("bold_font_size", 18)
	right.add_child(_file)
	right.add_child(UiStyle.label("RUN A TEST", 13, DIM, UiStyle.FONT_TYPE))
	_test_row = VBoxContainer.new()
	_test_row.add_theme_constant_override("separation", 4)
	right.add_child(_test_row)
	_status = UiStyle.label("", 14, Color(0.95, 0.75, 0.3), UiStyle.FONT_TYPE)
	right.add_child(_status)
	h.add_child(right)


func _build_facility_tab() -> void:
	var v := VBoxContainer.new()
	v.name = "Facility Research"
	v.add_theme_constant_override("separation", 10)
	v.add_child(UiStyle.label("Employees working at desks, computers and filing cabinets produce research points.", 14,
		DIM, UiStyle.FONT_TYPE))
	_projects = VBoxContainer.new()
	_projects.add_theme_constant_override("separation", 10)
	v.add_child(_projects)
	_tabs.add_child(v)


func toggle() -> void:
	visible = not visible
	if visible:
		refresh()


func _process(delta: float) -> void:
	if not visible or research == null:
		return
	_refresh_t -= delta
	if _refresh_t <= 0.0:
		_refresh_t = 0.5
		refresh()


func refresh() -> void:
	if research == null:
		return
	_refresh_list()
	_refresh_file()
	_refresh_projects()


func _refresh_list() -> void:
	for c in _list.get_children():
		c.queue_free()
	if research.held.is_empty():
		_list.add_child(_wrap_label("No anomalies yet. Build an operational Containment Cell and the Foundation will send one."))
		return
	_selected = clampi(_selected, 0, research.held.size() - 1)
	for i in research.held.size():
		var b := Button.new()
		b.toggle_mode = true
		b.button_pressed = i == _selected
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var n := (research.held[i]["known"] as Array).size()
		b.text = "%s   %d/%d" % [research.display_name(i).to_upper(), n, Research.TESTS.size()]
		var idx := i
		b.pressed.connect(func() -> void:
			_selected = idx
			refresh())
		_list.add_child(b)


func _wrap_label(t: String) -> Label:
	var l := UiStyle.label(t, 14, DIM, UiStyle.FONT_TYPE)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.custom_minimum_size.x = 240
	return l


func _refresh_file() -> void:
	for c in _test_row.get_children():
		c.queue_free()
	if research.held.is_empty():
		_file.text = "[color=#7d7e79]// NO FILE SELECTED[/color]"
		_status.text = ""
		return
	var h: Dictionary = research.held[_selected]
	var a: Dictionary = Research.ANOMALIES[int(h["idx"])]
	var known: Array = h["known"]
	var t := "[b]%s[/b]\n" % research.display_name(_selected).to_upper()
	t += "[color=#7d7e79]OBJECT CLASS:[/color] [color=#d9a620]%s[/color]\n\n" % research.object_class(_selected).to_upper()
	for test: int in Research.TEST_ORDER:
		var head := String(Research.TESTS[test]["name"]).to_upper()
		if known.has(test):
			t += "[color=#7d7e79]%s:[/color] %s\n\n" % [head, a["facts"][test]]
		else:
			t += "[color=#7d7e79]%s:[/color] [color=#3a3a3a]%s %s %s[/color]\n\n" % [head, REDACT, REDACT, REDACT]
	t += "[color=#7d7e79]SPECIAL CONTAINMENT PROCEDURES:[/color] "
	t += String(a["containment"]) if known.size() >= Research.TESTS.size() else "[color=#3a3a3a]%s %s[/color]" % [REDACT, REDACT]
	_file.text = t
	for test: int in Research.TEST_ORDER:
		var row := HBoxContainer.new()
		var b := Button.new()
		b.text = String(Research.TESTS[test]["name"]).to_upper()
		b.custom_minimum_size.x = 210
		b.focus_mode = Control.FOCUS_NONE
		var why := research.test_blocker(_selected, test)
		b.disabled = why != ""
		b.tooltip_text = String(Research.TESTS[test]["desc"])
		var slot := _selected
		var tt := test
		b.pressed.connect(func() -> void:
			research.start_test(slot, tt)
			refresh())
		row.add_child(b)
		row.add_child(UiStyle.label("  " + (why if why != "" else String(Research.TESTS[test]["desc"])), 13, DIM,
			UiStyle.FONT_TYPE))
		_test_row.add_child(row)
	if not research.current.has("test"):
		_status.text = "Researchers on site: %d   D-Class: %d" % [research.researchers(), research.dclass_count()]
	else:
		var c := research.current
		_status.text = "RUNNING: %s on %s   %d%%   ~%ds left" % [
			String(Research.TESTS[int(c["test"])]["name"]).to_upper(), research.display_name(int(c["slot"])),
			int(float(c["progress"]) * 100), int(research.test_time_left())]


func _refresh_projects() -> void:
	for c in _projects.get_children():
		c.queue_free()
	_projects.add_child(UiStyle.label("Output: %.1f points/s from %d employees" % [
		research.project_rate(), research.game.staff.count(Defs.Role.EMPLOYEE) if research.game else 0], 14,
		Color(0.95, 0.75, 0.3), UiStyle.FONT_TYPE))
	for p: Dictionary in Research.PROJECTS:
		var id: String = p["id"]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 12)
		var info := VBoxContainer.new()
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.add_child(UiStyle.label(String(p["name"]).to_upper(), 16, WHITE, UiStyle.FONT_TYPE_BOLD))
		info.add_child(UiStyle.label(String(p["desc"]), 13, DIM, UiStyle.FONT_TYPE))
		var bar := ProgressBar.new()
		bar.max_value = float(p["cost"])
		bar.value = float(research.project_points.get(id, 0.0)) if not research.is_done(id) else float(p["cost"])
		bar.show_percentage = false
		bar.custom_minimum_size = Vector2(0, 8)
		info.add_child(bar)
		row.add_child(info)
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size.x = 200
		var why := research.project_blocker(id)
		if research.is_done(id):
			b.text = "COMPLETED"
			b.disabled = true
		elif research.active_project == id:
			b.text = "IN PROGRESS"
			b.disabled = true
		elif why != "":
			b.text = "LOCKED"
			b.disabled = true
			b.tooltip_text = why
			info.add_child(UiStyle.label(why, 12, Color(0.85, 0.35, 0.3), UiStyle.FONT_TYPE))
		else:
			b.text = "START  (%d pts)" % int(p["cost"])
			b.pressed.connect(func() -> void:
				research.start_project(id)
				refresh())
		row.add_child(b)
		_projects.add_child(row)
