class_name ResearchPanel
extends PanelContainer
## Research window (T): SCP research (tests on anomalies) and facility research
## (a tree of projects researched over time). Styled like a terminal dossier.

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
	v.add_child(UiStyle.label("Research tree. Each project unlocks the one to its right. Hover a project for details.", 14,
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
	# What's being researched now
	var head := VBoxContainer.new()
	if research.active_project != "":
		var ap := research.project(research.active_project)
		head.add_child(UiStyle.label("RESEARCHING: %s   %d s left" % [String(ap["name"]).to_upper(),
			int(ceilf(research.project_time_left()))], 15, Color(0.95, 0.75, 0.3), UiStyle.FONT_TYPE_BOLD))
		var bar := ProgressBar.new()
		bar.max_value = float(ap["time"])
		bar.value = float(research.project_points.get(research.active_project, 0.0))
		bar.show_percentage = false
		bar.custom_minimum_size = Vector2(0, 8)
		head.add_child(bar)
	else:
		head.add_child(UiStyle.label("Pick a project to research. It completes on its own over time; one at a time.",
			14, Color(0.95, 0.75, 0.3), UiStyle.FONT_TYPE))
	_projects.add_child(head)
	# The tree: one row per branch, prerequisites to the left
	for branch: String in Research.BRANCHES:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		var bl := UiStyle.label(branch.to_upper(), 13, DIM, UiStyle.FONT_TYPE_BOLD)
		bl.custom_minimum_size.x = 118
		bl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		row.add_child(bl)
		var first := true
		for p: Dictionary in Research.PROJECTS:
			if p["branch"] != branch:
				continue
			if not first:
				var arrow := UiStyle.label("->", 14, DIM, UiStyle.FONT_MONO)
				arrow.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
				row.add_child(arrow)
			first = false
			row.add_child(_project_node(p))
		_projects.add_child(row)


## One node of the tree: name, time and state; click to start.
func _project_node(p: Dictionary) -> Button:
	var id: String = p["id"]
	var b := Button.new()
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(212, 50)
	b.clip_text = true
	var why := research.project_blocker(id)
	var state := ""
	var col := WHITE
	if research.is_done(id):
		state = "DONE"
		col = Color(0.55, 0.85, 0.55)
		b.disabled = true
	elif research.active_project == id:
		state = "%d s LEFT" % int(ceilf(research.project_time_left()))
		col = Color(0.95, 0.75, 0.3)
		b.disabled = true
	elif why != "":
		state = "LOCKED"
		col = Color(0.5, 0.5, 0.48)
		b.disabled = true
	else:
		state = "%d s" % int(p["time"])
		b.pressed.connect(func() -> void:
			research.start_project(id)
			refresh())
	b.text = "%s\n%s" % [String(p["name"]).to_upper(), state]
	b.add_theme_color_override("font_color", col)
	b.add_theme_color_override("font_disabled_color", col)
	b.add_theme_font_size_override("font_size", 13)
	b.tooltip_text = String(p["desc"]) + ("\n" + why if why != "" and not research.is_done(id) else "")
	return b