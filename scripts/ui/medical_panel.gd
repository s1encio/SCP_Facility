class_name MedicalPanel
extends PanelContainer
## Medical window (M, or click a person): an X-ray of the patient, their capacities
## (moving, arms, consciousness, blood) and every injury, with the list of everyone
## who is hurt down the side. Also where you decide whether doctors treat D-Class.

const BG := Color(0.02, 0.02, 0.02, 0.94)
const LINE := Color(0.86, 0.86, 0.84, 0.55)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)

var game: Node
var person: Person
var _xray: XRayView
var _title: Label
var _sub: Label
var _stats: RichTextLabel
var _injuries: RichTextLabel
var _patients: VBoxContainer
var _dclass_btn: Button
var _t := 0.0


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 16))
	set_anchors_preset(Control.PRESET_CENTER)
	offset_left = -520
	offset_right = 520
	offset_top = -330
	offset_bottom = 330
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	add_child(v)
	var top := HBoxContainer.new()
	top.add_child(UiStyle.label("MEDICAL  //  PATIENT FILE", 20, WHITE, UiStyle.FONT_TYPE_BOLD))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	_dclass_btn = Button.new()
	_dclass_btn.focus_mode = Control.FOCUS_NONE
	_dclass_btn.tooltip_text = "Whether doctors also treat injured D-Class."
	_dclass_btn.pressed.connect(func() -> void:
		game.treat_dclass = not game.treat_dclass
		game._dirty = true
		refresh())
	top.add_child(_dclass_btn)
	var close := Button.new()
	close.text = "CLOSE  [M]"
	close.focus_mode = Control.FOCUS_NONE
	close.pressed.connect(func() -> void: visible = false)
	top.add_child(close)
	v.add_child(top)
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.2)
	rule.custom_minimum_size.y = 1
	v.add_child(rule)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 16)
	h.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(h)
	# Patients down the left
	var left := VBoxContainer.new()
	left.custom_minimum_size.x = 230
	left.add_child(UiStyle.label("PATIENTS", 13, DIM, UiStyle.FONT_TYPE))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(scroll)
	_patients = VBoxContainer.new()
	_patients.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_patients)
	h.add_child(left)
	# The film
	_xray = XRayView.new()
	h.add_child(_xray)
	# The file
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	_title = UiStyle.label("", 20, WHITE, UiStyle.FONT_TYPE_BOLD)
	right.add_child(_title)
	_sub = UiStyle.label("", 13, DIM, UiStyle.FONT_TYPE)
	right.add_child(_sub)
	_stats = _rich(15)
	right.add_child(_stats)
	right.add_child(UiStyle.label("INJURIES", 13, DIM, UiStyle.FONT_TYPE))
	_injuries = _rich(14)
	_injuries.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_injuries.scroll_active = true
	_injuries.fit_content = false
	right.add_child(_injuries)
	h.add_child(right)


func _rich(sz: int) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.add_theme_font_override("normal_font", UiStyle.FONT_TYPE)
	r.add_theme_font_override("bold_font", UiStyle.FONT_TYPE_BOLD)
	r.add_theme_font_size_override("normal_font_size", sz)
	r.add_theme_font_size_override("bold_font_size", sz)
	return r


func toggle() -> void:
	visible = not visible
	if visible:
		if person == null or not game.staff.people.has(person):
			var pts: Array = game.staff.patients()
			person = pts[0] if not pts.is_empty() else null
		refresh()


func show_person(p: Person) -> void:
	person = p
	visible = true
	refresh()


func _process(delta: float) -> void:
	if not visible:
		return
	_t -= delta
	if _t <= 0.0:
		_t = 0.4
		refresh()


static func _bar(v: float) -> String:
	var n := clampi(int(roundf(v * 10.0)), 0, 10)
	return "■".repeat(n) + "□".repeat(10 - n)


static func _pct_col(v: float) -> String:
	return "#8cd98c" if v >= 0.85 else ("#d9a620" if v >= 0.5 else "#d64541")


func refresh() -> void:
	if game == null:
		return
	_dclass_btn.text = "TREAT D-CLASS: %s" % ("ON" if game.treat_dclass else "OFF")
	if person != null and not game.staff.people.has(person):
		person = null
	_xray.person = person
	# Patient list
	for c in _patients.get_children():
		c.queue_free()
	var pts: Array = game.staff.patients()
	if pts.is_empty():
		_patients.add_child(UiStyle.label("Nobody is hurt.", 13, DIM, UiStyle.FONT_TYPE))
	for q: Person in pts:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.clip_text = true
		b.text = "%s  %s" % [q.name, Medical.condition(q).to_upper()]
		b.add_theme_color_override("font_color", Medical.condition_color(q))
		b.add_theme_font_size_override("font_size", 13)
		if q == person:
			b.add_theme_color_override("font_color", Color.WHITE)
		var qq := q
		b.pressed.connect(func() -> void: show_person(qq))
		_patients.add_child(b)
	if person == null:
		_title.text = "NO PATIENT SELECTED"
		_sub.text = "Click someone on the map, or pick a patient on the left."
		_stats.text = ""
		_injuries.text = ""
		return
	var p := person
	_title.text = p.name.to_upper()
	_sub.text = "%s  //  %s" % [String(Defs.ROLES[p.role]["name"]).to_upper(), p.activity.to_upper()]
	var mv := Medical.moving(p)
	var mp := Medical.manipulation(p)
	var cs := Medical.consciousness(p)
	var L: PackedStringArray = []
	L.append("[color=#7d7e79]CONDITION[/color]      [color=#%s]%s[/color]" % [Medical.condition_color(p).to_html(false), Medical.condition(p).to_upper()])
	L.append("[color=#7d7e79]BLOOD[/color]          [color=%s]%s %d%%[/color]" % [_pct_col(p.blood), _bar(p.blood), int(p.blood * 100)])
	var bl := Medical.bleeding(p)
	if bl > 0.0:
		L.append("[color=#d64541]  BLEEDING  -%d%% per minute[/color]" % int(bl * 60.0 * 100.0))
	L.append("[color=#7d7e79]CONSCIOUSNESS[/color]  [color=%s]%s %d%%[/color]" % [_pct_col(cs), _bar(cs), int(cs * 100)])
	L.append("[color=#7d7e79]MOVING[/color]         [color=%s]%s %d%%[/color]" % [_pct_col(mv), _bar(mv), int(mv * 100)])
	L.append("[color=#7d7e79]ARMS / HANDS[/color]   [color=%s]%s %d%%[/color]" % [_pct_col(mp), _bar(mp), int(mp * 100)])
	L.append("[color=#7d7e79]PAIN[/color]           [color=%s]%s[/color]" % [_pct_col(1.0 - Medical.pain(p)), _bar(Medical.pain(p))])
	# What that means for their job
	var fx: PackedStringArray = []
	if mv < 0.85:
		fx.append("walks at %d%% speed" % int(maxf(mv, 0.12) * 100))
	if mp < 0.85:
		match p.role:
			Defs.Role.GUARD:
				fx.append("shoots %d%% as accurately" % int(lerpf(0.35, 1.0, mp) * 100))
			Defs.Role.DCLASS:
				fx.append("hits %d%% as hard" % int(lerpf(0.3, 1.0, mp) * 100))
			_:
				fx.append("works at %d%% speed" % int(p.efficiency() * 100))
	if p.is_downed():
		fx.append("unconscious until treated")
	if not fx.is_empty():
		L.append("[color=#d9a620]EFFECT: %s[/color]" % ", ".join(fx))
	_stats.text = "\n".join(L)
	var I: PackedStringArray = []
	if p.injuries.is_empty():
		I.append("[color=#8cd98c]No injuries.[/color]")
	var n := 0
	for inj: Dictionary in p.injuries:
		n += 1
		var sev := float(inj["sev"])
		var state := "[color=#d9a620]treated, healing[/color]" if inj["treated"] else "[color=#d64541]needs treatment[/color]"
		if inj["kind"] == "organ" and inj["treated"] and not inj.get("surgery", false):
			state = "[color=#d9a620]stabilised; needs surgery to heal properly[/color]"
		I.append("[b]%d.[/b] %s  [color=#9a9a94](%s, %d%%)[/color]\n     %s" % [n, Medical.describe(inj),
			Medical.severity_word(sev), int(sev * 100), state])
	if Medical.needs_treatment(p):
		var hint := "A doctor will come to them." if game.staff.count(Defs.Role.DOCTOR) > 0 else "No doctor on site: hire one (P)."
		if p.role == Defs.Role.DCLASS and not game.treat_dclass:
			hint = "D-Class treatment is switched off."
		I.append("\n[color=#7d7e79]%s[/color]" % hint)
	_injuries.text = "\n".join(I)
