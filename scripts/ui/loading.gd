class_name LoadingScreen
extends Control
## Loading screen in the old-school style: a dark picture of an anomaly with a few lines
## about it, "LOADING - 45 %" over a bar of white blocks, then "PRESS ANY KEY TO CONTINUE".
## Loads the game scene in the background; used both at startup (to the menu) and when a
## game starts.

const SCREENS := [
	["173", "SCP-173", "Animate concrete figure. It moves only while no one is looking at it, and then faster than the eye can follow. Personnel entering its chamber work in threes, keep it in sight at all times, and announce every blink."],
	["106", "SCP-106", "An elderly humanoid in an advanced state of decay. It passes through solid matter, leaving a black corrosive residue behind, and takes its victims somewhere of its own."],
	["096", "SCP-096", "A pale, emaciated humanoid about 2.4 metres tall. It is docile until someone sees its face, by any means. It will then reach that person, wherever they are."],
	["049", "SCP-049", "A humanoid in the dress of a medieval plague doctor. It speaks of \"the Pestilence\" and is convinced it can cure it. Its touch is lethal."],
	["914", "SCP-914", "A large clockwork device: an Intake booth, an Output booth and a dial between them. Whatever goes in comes out refined: Rough, Coarse, 1:1, Fine or Very Fine."],
	["682", "SCP-682", "A large, reptile-like creature that hates all life. It regrows from almost any injury and adapts to whatever hurt it. Kept weakened in a tank of acid; destroy it if that ever becomes possible."],
]
const BLOCKS := 24
const MIN_TIME := 2.2

## Scene to load and switch to.
var target := GameState.GAME_SCENE
## Wait for a key when done (game) or go straight on (startup).
var wait_for_key := true
## Pick a specific screen ("" = random).
var screen_id := ""

var _t := 0.0
var _progress := 0.0
var _blocks: Array[ColorRect] = []
var _percent: Label
var _press: Label
var _body: Label
var _chars := 0.0
var _ready_to_go := false
var _packed: PackedScene


func _ready() -> void:
	theme = CbStyle.theme()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var pick: Array = SCREENS[randi() % SCREENS.size()]
	for s: Array in SCREENS:
		if s[0] == screen_id:
			pick = s
	var art := CbStyle.art("res://assets/ui/portrait_%s.png" % pick[0])
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.anchor_left = 0.06
	art.anchor_right = 0.46
	art.anchor_top = 0.08
	art.anchor_bottom = 0.78
	add_child(art)
	var text := VBoxContainer.new()
	text.anchor_left = 0.5
	text.anchor_right = 0.92
	text.anchor_top = 0.22
	text.anchor_bottom = 0.78
	text.add_theme_constant_override("separation", 18)
	add_child(text)
	text.add_child(CbStyle.label(pick[1], 64, CbStyle.WHITE, true))
	_body = CbStyle.label(pick[2], 21, CbStyle.GREY)
	_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body.visible_characters = 0
	text.add_child(_body)

	# LOADING - xx %  and the bar of blocks
	var bottom := VBoxContainer.new()
	bottom.anchor_left = 0.5
	bottom.anchor_right = 0.5
	bottom.anchor_top = 0.84
	bottom.anchor_bottom = 0.84
	bottom.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bottom.offset_left = -250
	bottom.offset_right = 250
	bottom.add_theme_constant_override("separation", 8)
	add_child(bottom)
	_percent = CbStyle.label("LOADING - 0 %", 20, CbStyle.WHITE, true)
	_percent.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bottom.add_child(_percent)
	var frame := PanelContainer.new()
	var fs := StyleBoxFlat.new()
	fs.bg_color = Color.BLACK
	fs.border_color = Color(0.75, 0.75, 0.72)
	fs.set_border_width_all(2)
	fs.set_content_margin_all(4)
	frame.add_theme_stylebox_override("panel", fs)
	bottom.add_child(frame)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 3)
	frame.add_child(row)
	for i in BLOCKS:
		var b := ColorRect.new()
		b.custom_minimum_size = Vector2(17, 20)
		b.color = Color(0.88, 0.88, 0.85)
		b.visible = false
		row.add_child(b)
		_blocks.append(b)
	_press = CbStyle.label("PRESS ANY KEY TO CONTINUE", 20, CbStyle.WHITE, true)
	_press.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_press.modulate.a = 0.0
	bottom.add_child(_press)
	ResourceLoader.load_threaded_request(target)


func _process(delta: float) -> void:
	_t += delta
	_chars += delta * 60.0
	_body.visible_characters = int(_chars)
	var loaded := 1.0
	if not _ready_to_go:
		var real := []
		var st := ResourceLoader.load_threaded_get_status(target, real)
		loaded = 1.0 if st == ResourceLoader.THREAD_LOAD_LOADED else (float(real[0]) if real.size() > 0 else 0.0)
	# Never faster than MIN_TIME, never ahead of the real load
	_progress = minf(loaded, minf(_t / MIN_TIME, 1.0))
	var n := int(_progress * BLOCKS)
	for i in BLOCKS:
		_blocks[i].visible = i < n
	_percent.text = "LOADING - %d %%" % int(_progress * 100.0)
	if _progress >= 1.0 and not _ready_to_go:
		_ready_to_go = true
		_packed = ResourceLoader.load_threaded_get(target)
		_body.visible_characters = -1
		if not wait_for_key:
			_go()
	if _ready_to_go:
		_press.modulate.a = 0.55 + 0.45 * sin(_t * 4.0)


func _input(event: InputEvent) -> void:
	if not _ready_to_go:
		return
	if (event is InputEventKey and event.pressed) or (event is InputEventMouseButton and event.pressed):
		get_viewport().set_input_as_handled()
		_go()


func _go() -> void:
	set_process(false)
	set_process_input(false)
	get_tree().change_scene_to_packed(_packed)
