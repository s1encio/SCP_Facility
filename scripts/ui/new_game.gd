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


func _ready() -> void:
	theme = UiStyle.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(MenuBackground.new())
	_seed = randi()

	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 24)
	add_child(margin)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	margin.add_child(root)

	var header := HBoxContainer.new()
	header.add_child(UiStyle.heading("SELECT SITE LOCATION"))
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(spacer)
	header.add_child(UiStyle.label("Click a marker on the map", 15, UiStyle.MUTED))
	root.add_child(header)

	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", 16)
	root.add_child(body)

	var map_panel := PanelContainer.new()
	map_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map_panel.add_theme_stylebox_override("panel", UiStyle.box(UiStyle.BG_DEEP, Color(UiStyle.ACCENT, 0.35), 1, 4))
	body.add_child(map_panel)
	_map = WorldMapView.new()
	_map.location_selected.connect(_on_location_selected)
	map_panel.add_child(_map)

	var side := PanelContainer.new()
	side.custom_minimum_size.x = 400
	body.add_child(side)
	var side_box := VBoxContainer.new()
	side_box.add_theme_constant_override("separation", 10)
	side.add_child(side_box)

	_details = VBoxContainer.new()
	_details.add_theme_constant_override("separation", 6)
	_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	side_box.add_child(_details)

	side_box.add_child(UiStyle.label("SITE DESIGNATION", 13, UiStyle.ACCENT))
	_name_edit = LineEdit.new()
	_name_edit.text = "Site-%02d" % randi_range(10, 99)
	_name_edit.max_length = 32
	_name_edit.add_theme_font_size_override("font_size", 18)
	_name_edit.text_changed.connect(func(_t: String) -> void: _update_start())
	side_box.add_child(_name_edit)
	_name_warning = UiStyle.label("", 13, Color(1, 0.65, 0.35))
	_name_warning.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side_box.add_child(_name_warning)

	_start = UiStyle.menu_button("Establish Facility", 0)
	_start.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_start.pressed.connect(_on_start)
	side_box.add_child(_start)
	var back := UiStyle.menu_button("Back", 0)
	back.alignment = HORIZONTAL_ALIGNMENT_CENTER
	back.custom_minimum_size.y = 40
	back.add_theme_font_size_override("font_size", 18)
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

	var name_label := UiStyle.label(loc["name"], 28, UiStyle.TEXT)
	_details.add_child(name_label)
	var sub := "%s   ·   %.1f°%s  %.1f°%s" % [loc["region"],
		absf(loc["lat"]), "N" if loc["lat"] >= 0 else "S", absf(loc["lon"]), "E" if loc["lon"] >= 0 else "W"]
	_details.add_child(UiStyle.label(sub, 14, UiStyle.MUTED))

	var desc := UiStyle.label(loc["desc"], 15, UiStyle.TEXT)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size.x = 360
	_details.add_child(desc)

	var stats := GridContainer.new()
	stats.columns = 2
	stats.add_theme_constant_override("h_separation", 20)
	var site_size: Vector2i = loc["size"]
	var rows := [
		["Difficulty", loc["difficulty"], Locations.difficulty_color(loc["difficulty"])],
		["Starting budget", UiStyle.format_money(loc["money"]), UiStyle.GOOD],
		["Site size", "%d × %d tiles" % [site_size.x, site_size.y], UiStyle.TEXT],
		["Terrain", loc["obstacle"], UiStyle.TEXT],
	]
	for r: Array in rows:
		stats.add_child(UiStyle.label(r[0], 15, UiStyle.MUTED))
		stats.add_child(UiStyle.label(r[1], 15, r[2]))
	_details.add_child(stats)

	var preview_row := HBoxContainer.new()
	preview_row.add_child(UiStyle.label("TERRAIN SURVEY", 13, UiStyle.ACCENT))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	preview_row.add_child(sp)
	var reroll := Button.new()
	reroll.text = "New survey"
	reroll.focus_mode = Control.FOCUS_NONE
	reroll.tooltip_text = "Generate a different terrain layout for this location"
	reroll.pressed.connect(func() -> void:
		_seed = randi()
		_update_preview())
	preview_row.add_child(reroll)
	_details.add_child(preview_row)

	_preview = TextureRect.new()
	_preview.custom_minimum_size = Vector2(360, 230)
	_preview.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_preview.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_details.add_child(_preview)
	_update_preview()


## Renders a small top-down image of the generated terrain.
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
			img.set_pixel(x, y, c)
	_preview.texture = ImageTexture.create_from_image(img)


func _update_start() -> void:
	var site_name := _name_edit.text.strip_edges()
	_start.disabled = _location_id == "" or site_name == ""
	var exists := site_name != "" and FileAccess.file_exists(GameState.slot_path(site_name))
	_name_warning.text = "A save with this name exists. Saving will overwrite it." if exists else ""


func _on_start() -> void:
	var site_name := _name_edit.text.strip_edges()
	if site_name == "" or _location_id == "":
		return
	GameState.start_new(_location_id, site_name, _seed)
