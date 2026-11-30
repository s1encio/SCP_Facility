class_name BuildList
extends PanelContainer
## The build menu: a tidy, sorted list on the left of the screen that opens when a
## build tool is chosen. Options are grouped under category headings; each row shows
## a thumbnail, the name and the price. Hovering a row shows it on the preview card.

signal picked(opt: Dictionary)
signal hovered(opt: Dictionary)
signal unhovered

const W := 300
const MAX_H := 560
const BG := Color(0.03, 0.03, 0.03, 0.9)
const LINE := Color(0.86, 0.86, 0.84, 0.4)
const WHITE := Color(0.9, 0.9, 0.87)
const DIM := Color(0.55, 0.55, 0.53)
const ACCENT := Color(0.85, 0.65, 0.13)

var _title: Label
var _hint: Label
var _scroll: ScrollContainer
var _rows: VBoxContainer
var _buttons := {}           ## id -> Button
var _group := ButtonGroup.new()


func _ready() -> void:
	add_theme_stylebox_override("panel", UiStyle.box(BG, LINE, 1, 12))
	set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	grow_vertical = Control.GROW_DIRECTION_BEGIN
	offset_left = 16
	offset_right = 16 + W
	offset_bottom = -132
	offset_top = -132
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	add_child(v)
	_title = UiStyle.label("", 18, WHITE, UiStyle.FONT_TYPE_BOLD)
	v.add_child(_title)
	_hint = UiStyle.label("", 12, DIM, UiStyle.FONT_TYPE)
	v.add_child(_hint)
	var rule := ColorRect.new()
	rule.color = Color(1, 1, 1, 0.18)
	rule.custom_minimum_size.y = 1
	v.add_child(rule)
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.custom_minimum_size = Vector2(W - 24, 0)
	v.add_child(_scroll)
	_rows = VBoxContainer.new()
	_rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_rows.add_theme_constant_override("separation", 2)
	_scroll.add_child(_rows)


## options: the tool's option dictionaries ("group" sorts them under headings).
func show_options(title: String, hint: String, options: Array, selected: int) -> void:
	for c in _rows.get_children():
		c.queue_free()
	_buttons.clear()
	_group = ButtonGroup.new()
	if options.is_empty():
		visible = false
		return
	visible = true
	_title.text = title.to_upper()
	_hint.text = hint.to_upper()
	# Keep the tool's own order inside each group, groups in order of first appearance
	var groups: Array[String] = []
	var by_group := {}
	for opt: Dictionary in options:
		var g := String(opt.get("group", ""))
		if not by_group.has(g):
			by_group[g] = []
			groups.append(g)
		by_group[g].append(opt)
	var count := 0
	for g in groups:
		if g != "":
			var head := UiStyle.label("// " + g.to_upper(), 12, ACCENT, UiStyle.FONT_TYPE_BOLD)
			var m := MarginContainer.new()
			m.add_theme_constant_override("margin_top", 8 if count > 0 else 2)
			m.add_theme_constant_override("margin_bottom", 2)
			m.add_child(head)
			_rows.add_child(m)
			count += 1
		for opt: Dictionary in by_group[g]:
			_rows.add_child(_row(opt, int(opt["id"]) == selected))
			count += 1
	# Height: as much as needed, up to MAX_H (then it scrolls)
	await get_tree().process_frame
	if not is_instance_valid(_rows):
		return
	_scroll.custom_minimum_size.y = minf(_rows.get_combined_minimum_size().y, MAX_H)
	_scroll.scroll_vertical = 0
	await get_tree().process_frame
	if not is_instance_valid(_rows):
		return
	var sel: Button = _buttons.get(selected)
	if sel and sel.position.y + sel.size.y > _scroll.size.y:
		_scroll.scroll_vertical = int(sel.position.y - 60)


func select(id: int) -> void:
	var b: Button = _buttons.get(id)
	if b:
		b.set_pressed_no_signal(true)
		if b.position.y < _scroll.scroll_vertical or b.position.y + b.size.y > _scroll.scroll_vertical + _scroll.size.y:
			_scroll.scroll_vertical = int(b.position.y - 60)


func _row(opt: Dictionary, on: bool) -> Button:
	var b := Button.new()
	b.toggle_mode = true
	b.button_group = _group
	b.focus_mode = Control.FOCUS_NONE
	b.button_pressed = on
	b.tooltip_text = opt.get("tooltip", "")
	b.custom_minimum_size = Vector2(0, 44)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
		var bg := Color(1, 1, 1, 0.0)
		var line := Color(0, 0, 0, 0)
		match state:
			"hover":
				bg = Color(1, 1, 1, 0.07)
			"pressed", "hover_pressed":
				bg = Color(0.85, 0.65, 0.13, 0.16)
				line = ACCENT
		var st := UiStyle.box(bg, line, 1 if line.a > 0 else 0, 0)
		st.border_width_left = 3 if line.a > 0 else 0
		st.border_width_top = 0
		st.border_width_right = 0
		st.border_width_bottom = 0
		b.add_theme_stylebox_override(state, st)
	var h := HBoxContainer.new()
	h.set_anchors_preset(Control.PRESET_FULL_RECT)
	h.offset_left = 8
	h.offset_right = -8
	h.add_theme_constant_override("separation", 10)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(h)
	# Thumbnail: the item's picture if it has one, else a swatch of its colour
	var thumb := PanelContainer.new()
	thumb.custom_minimum_size = Vector2(34, 34)
	thumb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	thumb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var col: Color = opt.get("color", Color(0.5, 0.5, 0.5))
	col.a = 1.0
	var ts := UiStyle.box(Color(0.1, 0.1, 0.1) if opt.get("icon") != null else col, Color(1, 1, 1, 0.25), 1, 0)
	thumb.add_theme_stylebox_override("panel", ts)
	if opt.get("icon") != null:
		var tr := TextureRect.new()
		tr.texture = opt["icon"]
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.custom_minimum_size = Vector2(32, 32)
		tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		if (opt["icon"] as Texture2D).get_width() < 100:
			tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST     # floor-plan pixels stay crisp
		thumb.add_child(tr)
	h.add_child(thumb)
	var name_l := UiStyle.label(String(opt.get("title", opt["label"])).to_upper(), 14, WHITE, UiStyle.FONT_TYPE_BOLD)
	name_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	name_l.clip_text = true
	name_l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	h.add_child(name_l)
	var price := String(opt.get("price", ""))
	if price != "":
		var p := UiStyle.label(price, 13, DIM, UiStyle.FONT_TYPE)
		p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(p)
	b.pressed.connect(func() -> void: picked.emit(opt))
	b.mouse_entered.connect(func() -> void: hovered.emit(opt))
	b.mouse_exited.connect(func() -> void: unhovered.emit())
	_buttons[int(opt["id"])] = b
	return b
