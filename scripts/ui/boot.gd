extends Control
## Startup: the Foundation logo and a warning fade in on a black screen, a segmented bar
## fills, then the main menu. Any key or click skips it.

const DURATION := 3.2

var _t := 0.0
var _done := false
var _logo: TextureRect
var _texts: Array[Label] = []
var _blocks: Array[ColorRect] = []


func _ready() -> void:
	theme = CbStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.grow_horizontal = Control.GROW_DIRECTION_BOTH
	v.grow_vertical = Control.GROW_DIRECTION_BOTH
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 14)
	add_child(v)
	_logo = TextureRect.new()
	_logo.texture = load("res://assets/logo.png")
	_logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_logo.custom_minimum_size = Vector2(220, 220)
	_logo.modulate = Color(0.85, 0.85, 0.82, 0.0)
	v.add_child(_logo)
	for t: Array in [["SCP FACILITY", 40, CbStyle.WHITE, true],
			["Based on the SCP Foundation (scp-wiki.wikidot.com), CC BY-SA 3.0.", 16, CbStyle.GREY, false],
			["This game contains disturbing themes.", 16, CbStyle.DIM, false]]:
		var l := CbStyle.label(t[0], t[1], t[2], t[3])
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.modulate.a = 0.0
		v.add_child(l)
		_texts.append(l)
	var gap := Control.new()
	gap.custom_minimum_size.y = 20
	v.add_child(gap)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 3)
	v.add_child(row)
	for i in 20:
		var b := ColorRect.new()
		b.custom_minimum_size = Vector2(12, 14)
		b.color = Color(0.85, 0.85, 0.82)
		b.modulate.a = 0.0
		row.add_child(b)
		_blocks.append(b)


func _process(delta: float) -> void:
	_t += delta
	_logo.modulate.a = clampf(_t / 0.9, 0.0, 1.0)
	for i in _texts.size():
		_texts[i].modulate.a = clampf((_t - 0.5 - i * 0.35) / 0.6, 0.0, 1.0)
	var n := int(clampf((_t - 0.6) / (DURATION - 1.0), 0.0, 1.0) * _blocks.size())
	for i in _blocks.size():
		_blocks[i].modulate.a = 1.0 if i < n else 0.0
	if _t >= DURATION:
		_finish()


func _unhandled_input(event: InputEvent) -> void:
	if (event is InputEventKey or event is InputEventMouseButton) and event.is_pressed():
		_finish()


func _finish() -> void:
	if _done:
		return
	_done = true
	GameState.go_to_menu()
