extends SceneTree
## Renders screenshots of each screen. Needs a display (not --headless):
##   godot --path . --script res://tests/screenshot.gd -- <output_dir>

var out_dir := "user://"


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out_dir = args[0]
	var gs: Node = root.get_node("GameState")

	# Boot sequence (captured mid-way, then stopped before it switches scenes)
	var boot: Node = load("res://scenes/boot.tscn").instantiate()
	root.add_child(boot)
	await create_timer(3.0).timeout
	await _shot("menu_boot.png")
	boot.set("_done", true)
	boot.queue_free()

	# Main menu
	var menu: Node = load("res://scenes/main_menu.tscn").instantiate()
	root.add_child(menu)
	await _shot("menu_main.png")
	menu._show_settings()
	await _shot("menu_settings.png")
	menu.queue_free()

	# New game: world map with a location selected
	var ng: Node = load("res://scenes/new_game.tscn").instantiate()
	root.add_child(ng)
	await process_frame
	ng._map.select("alps")
	await _shot("menu_new_game.png")
	ng.queue_free()

	# In game, Swiss Alps with a few rooms
	gs.pending_new = {"location": "alps", "name": "Site-42", "seed": 4242}
	var game: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var T = game.Tool
	var c := Vector2i(game.facility.width / 2, game.facility.height / 2)
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(-10, 2), c + Vector2i(10, 4))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(-10, 2), c + Vector2i(10, 4))
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, c + Vector2i(-8, -4), c + Vector2i(-4, 0))
	_b(game, T.WALL, Defs.Wall.REINFORCED, c + Vector2i(-9, -5), c + Vector2i(-3, 1))
	_b(game, T.ZONE, Defs.Zone.CONTAINMENT, c + Vector2i(-8, -4), c + Vector2i(-4, 0))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, c + Vector2i(-6, 1), c + Vector2i(-6, 1))
	_b(game, T.FLOOR, Defs.Floor.TILE, c + Vector2i(0, -4), c + Vector2i(6, 0))
	_b(game, T.WALL, Defs.Wall.CONCRETE, c + Vector2i(-1, -5), c + Vector2i(7, 1))
	_b(game, T.ZONE, Defs.Zone.LAB, c + Vector2i(0, -4), c + Vector2i(6, 0))
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.camera.position = Vector2(c) * Defs.TILE
	game.camera.zoom = Vector2(0.8, 0.8)
	await _shot("game_alps.png")
	_b(game, T.DOOR, Defs.Door.KEYCARD, c + Vector2i(3, 1), c + Vector2i(3, 1))
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(9, -4), c + Vector2i(12, 0))
	_b(game, T.WALL, Defs.Wall.CONCRETE, c + Vector2i(8, -5), c + Vector2i(13, 1))
	_b(game, T.ZONE, Defs.Zone.DCLASS, c + Vector2i(9, -4), c + Vector2i(12, 0))
	_b(game, T.DOOR, Defs.Door.STANDARD, c + Vector2i(10, 1), c + Vector2i(10, 1))
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(1, -1)) * Defs.TILE
	game.camera.zoom = Vector2(1.9, 1.9)
	await _shot("game_closeup.png")
	game.set_zones_view(true)
	await create_timer(0.6).timeout
	await _shot("game_zones.png")
	game.set_zones_view(false)
	await create_timer(0.6).timeout
	game.camera.position = Vector2(c + Vector2i(-1, 1)) * Defs.TILE
	game.camera.zoom = Vector2(3.0, 3.0)
	await _shot("game_doors.png")
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE + Vector2(16, 8)
	game.camera.zoom = Vector2(3.0, 3.0) * 2.0
	await _shot("game_door_zoom.png")

	# Lift at the end of the corridor, then an underground wing
	_b(game, T.LIFT, 0, c + Vector2i(11, 2), c + Vector2i(11, 2))
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(4, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.1, 1.1)
	await _shot("game_surface_lift.png")
	game.set_level(1)
	var u := c + Vector2i(11, 2)
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, u + Vector2i(-12, 2), u + Vector2i(1, 4))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, u + Vector2i(-12, 2), u + Vector2i(1, 4))
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, u + Vector2i(-11, -5), u + Vector2i(-7, -1))
	_b(game, T.WALL, Defs.Wall.REINFORCED, u + Vector2i(-12, -6), u + Vector2i(-6, 1))
	_b(game, T.ZONE, Defs.Zone.CONTAINMENT, u + Vector2i(-11, -5), u + Vector2i(-7, -1))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, u + Vector2i(-10, 1), u + Vector2i(-10, 1))
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, u + Vector2i(-4, -4), u + Vector2i(-1, -1))
	_b(game, T.WALL, Defs.Wall.CONCRETE, u + Vector2i(-5, -5), u + Vector2i(0, 1))
	_b(game, T.ZONE, Defs.Zone.DCLASS, u + Vector2i(-4, -4), u + Vector2i(-1, -1))
	_b(game, T.DOOR, Defs.Door.SECURITY, u + Vector2i(-3, 1), u + Vector2i(-3, 1))
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(u + Vector2i(-5, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.1, 1.1)
	await _shot("game_underground.png")
	game.set_level(0)
	game.save_game()
	game.pause_menu.open("Site-42")
	await _shot("game_pause.png")
	game.pause_menu.close()
	game.queue_free()

	var menu2: Node = load("res://scenes/main_menu.tscn").instantiate()
	root.add_child(menu2)
	menu2._show_load()
	await _shot("menu_load.png")
	menu2.queue_free()

	# Overviews of other locations
	for id in ["amazon", "atoll", "siberia"]:
		gs.pending_new = {"location": id, "name": "Site-%s" % id, "seed": 77}
		var g: Node2D = load("res://scenes/game.tscn").instantiate()
		root.add_child(g)
		await process_frame
		g.camera.position = Vector2(g.facility.width, g.facility.height) * Defs.TILE / 2.0
		g.camera.zoom = Vector2(0.42, 0.42)
		await _shot("game_%s.png" % id)
		g.queue_free()
	quit()


func _shot(file: String) -> void:
	for i in 8:
		await process_frame
	var img := root.get_texture().get_image()
	img.save_png(out_dir.path_join(file))
	print("saved ", file)


func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	# Clear terrain first so the demo layout always fits
	game.select_tool(game.Tool.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.build(a, b)
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
