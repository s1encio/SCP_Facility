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
var _tree: ResearchTree
var _detail: RichTextLabel
var _start: Button
var _detail_id := ""
var _hover_id := ""
var _selected := 0
var _refresh_t := 0.0


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 18))
	set_anchors_preset(Control.PRESET_CENTER)
	offset_left = -620
	offset_right = 620
	offset_top = -410
	offset_bottom = 410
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
	v.add_theme_constant_override("separation", 8)
	_projects = VBoxContainer.new()
	v.add_child(_projects)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	_tree = ResearchTree.new()
	_tree.research = research
	_tree.selected.connect(func(id: String) -> void:
		_detail_id = id
		_refresh_detail())
	_tree.hovered.connect(func(id: String) -> void:
		_hover_id = id
		_refresh_detail())
	scroll.add_child(_tree)
	v.add_child(scroll)
	# Details of the hovered (or selected) project, with the button to research it
	var det := PanelContainer.new()
	det.add_theme_stylebox_override("panel", UiStyle.box(Color(0.06, 0.06, 0.06, 1), Color(0.3, 0.3, 0.29), 1, 10))
	det.custom_minimum_size.y = 112
	var dh := HBoxContainer.new()
	dh.add_theme_constant_override("separation", 14)
	det.add_child(dh)
	_detail = RichTextLabel.new()
	_detail.bbcode_enabled = true
	_detail.fit_content = false
	_detail.scroll_active = false
	_detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_detail.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	_detail.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	_detail.add_theme_font_size_override("normal_font_size", 14)
	_detail.add_theme_font_size_override("bold_font_size", 16)
	dh.add_child(_detail)
	_start = Button.new()
	_start.focus_mode = Control.FOCUS_NONE
	_start.custom_minimum_size = Vector2(190, 0)
	_start.add_theme_font_override("font", UiStyle.FONT_TYPE_BOLD)
	_start.pressed.connect(func() -> void:
		if _detail_id == "":
			return
		if research.active_project == _detail_id:
			research.cancel_project()
		else:
			research.start_project(_detail_id)
		refresh())
	dh.add_child(_start)
	v.add_child(det)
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
	if _tree.research == null:
		_tree.research = research
	var n_done := research.done.size()
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 12)
	if research.active_project != "":
		var ap := research.project(research.active_project)
		head.add_child(UiStyle.label("RESEARCHING: %s" % String(ap["name"]).to_upper(), 15, Color(0.95, 0.75, 0.3),
			UiStyle.FONT_TYPE_BOLD))
		var bar := ProgressBar.new()
		bar.max_value = float(ap["time"])
		bar.value = float(research.project_points.get(research.active_project, 0.0))
		bar.show_percentage = false
		bar.custom_minimum_size = Vector2(260, 10)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		head.add_child(bar)
		head.add_child(UiStyle.label("%d s left" % int(ceilf(research.project_time_left())), 14, Color(0.95, 0.75, 0.3),
			UiStyle.FONT_TYPE))
	else:
		head.add_child(UiStyle.label("NO ACTIVE PROJECT. Click a white node, then RESEARCH. One project at a time; it finishes on its own.",
			14, Color(0.95, 0.75, 0.3), UiStyle.FONT_TYPE))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(sp)
	head.add_child(UiStyle.label("%d / %d COMPLETE" % [n_done, Research.PROJECTS.size()], 14, DIM, UiStyle.FONT_TYPE_BOLD))
	_projects.add_child(head)
	_tree.queue_redraw()
	_refresh_detail()


func _refresh_detail() -> void:
	if _detail == null or research == null:
		return
	var id := _hover_id if _hover_id != "" else _detail_id
	if id == "" and research.active_project != "":
		id = research.active_project
	if id == "":
		_detail.text = "[color=#8c8c87]Hover a project to see what it does. Lines run from each prerequisite to what it opens up; [b]NEW[/b] marks projects that add something to the build menu. Green: complete. White: available. Grey: locked.[/color]"
		_start.visible = false
		return
	var p := research.project(id)
	var bc: Color = Research.BRANCH_COLORS.get(p["branch"], WHITE)
	var t := "[b][color=#%s]%s[/color][/b]   [color=#8c8c87]%s  //  %d s[/color]\n" % [bc.to_html(false),
		String(p["name"]).to_upper(), String(p["branch"]).to_upper(), int(p["time"])]
	t += String(p["desc"]) + "\n"
	if p.has("unlocks"):
		t += "[color=#%s]UNLOCKS:[/color] %s\n" % [bc.to_html(false), p["unlocks"]]
	var req: Array = []
	for a: String in p.get("after", []):
		var nm := String(research.project(a)["name"])
		req.append(("[color=#7fd97f]%s[/color]" if research.is_done(a) else "[color=#f0605a]%s[/color]") % nm)
	if String(p.get("needs", "")) != "":
		req.append(("[color=#7fd97f]%s[/color]" if research.documented(p["needs"]) else "[color=#f0605a]%s[/color]")
			% ("SCP-%s fully documented" % p["needs"]))
	var leads: Array = []
	for d: String in research.dependents(id):
		leads.append(String(research.project(d)["name"]))
	var meta: Array = []
	if not req.is_empty():
		meta.append("[color=#8c8c87]REQUIRES:[/color] " + ", ".join(req))
	if not leads.is_empty():
		meta.append("[color=#8c8c87]LEADS TO:[/color] " + ", ".join(leads))
	t += "   ".join(meta)
	_detail.text = t
	# The button acts on the selected project (hovering only previews)
	var sel := _detail_id
	_start.visible = sel != "" and id == sel
	if not _start.visible:
		return
	var why := research.project_blocker(sel)
	_start.disabled = false
	if research.is_done(sel):
		_start.text = "COMPLETE"
		_start.disabled = true
	elif research.active_project == sel:
		_start.text = "PAUSE"
	elif why != "":
		_start.text = "LOCKED"
		_start.disabled = true
	elif research.active_project != "":
		_start.text = "SWITCH TO THIS"
	else:
		_start.text = "RESEARCH"
	_start.tooltip_text = why if why != "" and not research.is_done(sel) else \
		"Progress on a project is kept if you switch away from it."
