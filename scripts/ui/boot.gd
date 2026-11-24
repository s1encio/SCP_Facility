extends Control
## Startup sequence: a secure terminal "boots", then hands over to the main menu.
## Any key or click skips it.

const LINES := [
	["SECURE FACILITY MANAGEMENT TERMINAL  //  BUILD 0.3", 0.0, ""],
	["", 0.1, ""],
	["> ESTABLISHING ENCRYPTED UPLINK", 0.25, "OK"],
	["> VERIFYING OPERATOR CREDENTIALS", 0.35, "CLEARANCE LEVEL 4"],
	["> LOADING SITE MANAGEMENT MODULE", 0.3, "OK"],
	["> SYNCHRONISING CONTAINMENT REGISTRY", 0.4, "OK"],
	["> CHECKING ANOMALOUS ACTIVITY", 0.45, "NOMINAL"],
	["", 0.1, ""],
	["  WARNING: UNAUTHORISED ACCESS IS PUNISHABLE UNDER FOUNDATION PROTOCOL.", 0.2, ""],
	["", 0.3, ""],
	["ACCESS GRANTED", 0.5, ""],
]
const DOTS_TO := 52
const CHARS_PER_SEC := 170.0

var _text: RichTextLabel
var _done := false


func _ready() -> void:
	theme = UiStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.01, 0.012, 0.012)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 90)
	margin.add_theme_constant_override("margin_top", 110)
	add_child(margin)
	_text = RichTextLabel.new()
	_text.bbcode_enabled = true
	_text.scroll_active = false
	_text.add_theme_font_size_override("normal_font_size", 20)
	_text.add_theme_color_override("default_color", UiStyle.TEXT)
	margin.add_child(_text)

	var skip := UiStyle.label("PRESS ANY KEY TO SKIP", 13, UiStyle.MUTED)
	skip.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 24)
	skip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	add_child(skip)
	_run()


func _run() -> void:
	var shown := ""
	for entry: Array in LINES:
		if _done:
			return
		var line: String = entry[0]
		var wait: float = entry[1]
		var result: String = entry[2]
		var shown_chars := 0
		var t := 0.0
		while shown_chars < line.length():
			await get_tree().process_frame
			if _done:
				return
			t += get_process_delta_time()
			shown_chars = mini(line.length(), int(t * CHARS_PER_SEC) + 1)
			_text.text = shown + _style(line.substr(0, shown_chars)) + "[color=#c81c1f]█[/color]"
		await get_tree().create_timer(wait).timeout
		if _done:
			return
		var full := line
		if result != "":
			full += " " + ".".repeat(maxi(DOTS_TO - line.length(), 3)) + " " + result
		shown += _style(full) + "\n"
		_text.text = shown
	await get_tree().create_timer(0.6).timeout
	_finish()


func _style(line: String) -> String:
	if line.begins_with("ACCESS GRANTED"):
		return "[color=#dcd9c9][font_size=34]%s[/font_size][/color]" % line
	if line.contains("WARNING"):
		return "[color=#d64541]%s[/color]" % line
	if line.contains("CLEARANCE"):
		return line.replace("CLEARANCE LEVEL 4", "[color=#d9a620]CLEARANCE LEVEL 4[/color]")
	return line


func _unhandled_input(event: InputEvent) -> void:
	if (event is InputEventKey or event is InputEventMouseButton) and event.is_pressed():
		_finish()


func _finish() -> void:
	if _done:
		return
	_done = true
	GameState.go_to_menu()
