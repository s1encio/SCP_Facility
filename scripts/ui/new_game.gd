extends Control
## New facility screen: pick a location on the world map, name the site, start.

var _map: WorldMapView
var _details: VBoxContainer
var _name_edit: LineEdit
var _preview: TextureRect
var _start: Button
var _name_warning: Label
var _location_id := ""
var _seed := 0


class Stamp extends Control:
	## Rotated rubber-stamp text, e.g. "CLASSIFIED".
	var text := "CLASSIFIED"
	var color := UiStyle.RED

	func _init(t: String) -> void:
		text = t
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var font: Font = UiStyle.FONT_HEAD
		var fs := 30
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		draw_set_transform(size / 2.0, deg_to_rad(-12.0))
		var r := Rect2(Vector2(-w / 2 - 12, -24), Vector2(w + 24, 44))
		var c := Color(color, 0.75)
		draw_rect(r, c, false, 3.0)
		draw_rect(r.grow(-5), Color(c, 0.5), false, 1.0)
		draw_string(font, Vector2(-w / 2, 12), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)


func _ready() -> void:
	theme = UiStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(MenuBackground.new(0.2, Vector2(0.5, -0.2)))
	ScreenFX.set_intensity(1.0)
	_seed = randi()

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 22)
	add_child(margin)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	margin.add_child(root)

	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 14)
	var dot := ColorRect.new()
	dot.color = UiStyle.RED
	dot.custom_minimum_size = Vector2(12, 12)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	header.add_child(dot)
	header.add_child(UiStyle.heading("Site selection"))
	header.add_child(UiStyle.label("//  GLOBAL SURVEY NETWORK", 16, UiStyle.MUTED))
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(spacer)
	header.add_child(UiStyle.label("SELECT A CANDIDATE SITE ON THE MAP", 14, UiStyle.MUTED))
	root.add_child(header)
	root.add_child(HazardStripe.new(5, 8))

	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 16)
	root.add_child(body)

	var map_panel := TermPanel.new("Satellite overview  //  live")
	map_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(map_panel)
	_map = WorldMapView.new()
	_map.location_selected.connect(_on_location_selected)
	map_panel.add_child(_map)

	var side := TermPanel.new("Site proposal")
	side.custom_minimum_size.x = 420
	body.add_child(side)
	var side_box := VBoxContainer.new()
	side_box.add_theme_constant_override("separation", 8)
	side.add_child(side_box)

	_details = VBoxContainer.new()
	_details.add_theme_constant_override("separation", 6)
	_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	side_box.add_child(_details)

	side_box.add_child(UiStyle.caption("Site designation"))
	_name_edit = LineEdit.new()
	_name_edit.text = "SITE-%02d" % randi_range(10, 99)
	_name_edit.max_length = 32
	_name_edit.add_theme_font_size_override("font_size", 22)
	_name_edit.add_theme_font_override("font", UiStyle.FONT_HEAD)
	_name_edit.text_changed.connect(func(_t: String) -> void: _update_start())
	side_box.add_child(_name_edit)
	_name_warning = UiStyle.label("", 13, UiStyle.AMBER)
	_name_warning.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side_box.add_child(_name_warning)

	_start = UiStyle.menu_button("Establish facility  >", 0)
	_start.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_start.pressed.connect(_on_start)
	side_box.add_child(_start)
	var back := UiStyle.menu_button("<  Back", 0)
	back.alignment = HORIZONTAL_ALIGNMENT_CENTER
	back.custom_minimum_size.y = 40
	back.add_theme_font_size_override("font_size", 17)
	back.pressed.connect(GameState.go_to_menu)
	side_box.add_child(back)

	_map.select(Locations.LIST[0]["id"])


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and (event as InputEventKey).keycode == KEY_ESCAPE:
		GameState.go_to_menu()


func _on_location_selected(id: String) -> void:
	_location_id = id
	_seed = randi()
	_show_details()
	_update_start()


func _show_details() -> void:
	for c in _details.get_children():
		c.queue_free()
	var loc := Locations.get_location(_location_id)

	var top := Control.new()
	top.custom_minimum_size = Vector2(380, 70)
	var name_label := UiStyle.label(String(loc["name"]).to_upper(), 34, UiStyle.ACCENT, UiStyle.FONT_HEAD)
	top.add_child(name_label)
	var coords := "%s  //  %.1f°%s %.1f°%s" % [String(loc["region"]).to_upper(),
		absf(loc["lat"]), "N" if loc["lat"] >= 0 else "S", absf(loc["lon"]), "E" if loc["lon"] >= 0 else "W"]
	var sub := UiStyle.label(coords, 14, UiStyle.MUTED)
	sub.position = Vector2(0, 46)
	top.add_child(sub)
	var stamp := Stamp.new("CLASSIFIED")
	stamp.position = Vector2(222, -14)
	stamp.size = Vector2(160, 70)
	top.add_child(stamp)
	_details.add_child(top)

	_details.add_child(UiStyle.document(loc["desc"], 380, 15))

	var stats := VBoxContainer.new()
	stats.add_theme_constant_override("separation", 1)
	var site_size: Vector2i = loc["size"]
	var rows := [
		["THREAT ASSESSMENT", String(loc["difficulty"]).to_upper(), Locations.difficulty_color(loc["difficulty"])],
		["ALLOCATED FUNDING", UiStyle.format_money(loc["money"]), UiStyle.AMBER],
		["SITE FOOTPRINT", "%d x %d" % [site_size.x, site_size.y], UiStyle.ACCENT],
		["TERRAIN", String(loc["obstacle"]).to_upper(), UiStyle.ACCENT],
	]
	for r: Array in rows:
		var row := HBoxContainer.new()
		row.add_child(UiStyle.label(r[0], 14, UiStyle.MUTED))
		var dots := UiStyle.label(" " + ".".repeat(60), 14, Color(UiStyle.MUTED, 0.4))
		dots.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		dots.clip_text = true
		row.add_child(dots)
		row.add_child(UiStyle.label(" " + r[1], 14, r[2]))
		stats.add_child(row)
	_details.add_child(stats)

	var preview_row := HBoxContainer.new()
	preview_row.add_child(UiStyle.caption("Terrain survey"))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	preview_row.add_child(sp)
	var reroll := Button.new()
	reroll.text = "RESURVEY"
	reroll.focus_mode = Control.FOCUS_NONE
	reroll.tooltip_text = "Generate a different terrain layout for this location"
	reroll.pressed.connect(func() -> void:
		_seed = randi()
		_update_preview())
	preview_row.add_child(reroll)
	_details.add_child(preview_row)

	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", UiStyle.box(Color(0, 0, 0), UiStyle.LINE, 1, 2))
	_preview = TextureRect.new()
	_preview.custom_minimum_size = Vector2(380, 210)
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_preview.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	frame.add_child(_preview)
	_details.add_child(frame)
	_update_preview()


## Renders a small top-down survey image of the generated terrain.
func _update_preview() -> void:
	var loc := Locations.get_location(_location_id)
	var f := Facility.generate(loc, _seed)
	var img := Image.create(f.width, f.height, false, Image.FORMAT_RGB8)
	var ground: Color = loc["ground"]
	var obstacle: Color = loc["obstacle_color"]
	var water: Color = loc["water_color"]
	for y in f.height:
		for x in f.width:
			var t := f.terrain[y * f.width + x]
			var c := ground
			if t == Defs.Terrain.OBSTACLE:
				c = obstacle
			elif t == Defs.Terrain.WATER:
				c = water
			# Desaturated "survey photo" look
			var g := c.get_luminance()
			c = c.lerp(Color(g, g, g), 0.35).darkened(0.1)
			img.set_pixel(x, y, c)
	img.resize(f.width * 4, f.height * 4, Image.INTERPOLATE_BILINEAR)
	_preview.texture = ImageTexture.create_from_image(img)


func _update_start() -> void:
	var site_name := _name_edit.text.strip_edges()
	_start.disabled = _location_id == "" or site_name == ""
	var exists := site_name != "" and FileAccess.file_exists(GameState.slot_path(site_name))
	_name_warning.text = "AN ARCHIVED RECORD WITH THIS DESIGNATION EXISTS. SAVING WILL OVERWRITE IT." if exists else ""


func _on_start() -> void:
	var site_name := _name_edit.text.strip_edges()
	if site_name == "" or _location_id == "":
		return
	GameState.start_new(_location_id, site_name, _seed)
