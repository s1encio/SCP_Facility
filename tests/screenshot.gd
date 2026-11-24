extends SceneTree
## Builds a small demo facility and saves a screenshot. Needs a display (not --headless):
##   godot --path . --script res://tests/screenshot.gd -- out.png

func _initialize() -> void:
	var out := "user://screenshot.png"
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out = args[0]
	var game: Node2D = load("res://scenes/main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var T = game.Tool

	# Corridor
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, Vector2i(8, 17), Vector2i(40, 19))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, Vector2i(8, 17), Vector2i(40, 19))
	# Containment cell (valid)
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, Vector2i(10, 10), Vector2i(14, 14))
	_b(game, T.WALL, Defs.Wall.REINFORCED, Vector2i(9, 9), Vector2i(15, 16))
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, Vector2i(10, 15), Vector2i(14, 15))
	_b(game, T.ZONE, Defs.Zone.CONTAINMENT, Vector2i(10, 10), Vector2i(14, 15))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, Vector2i(12, 16), Vector2i(12, 16))
	# D-class cells (one valid, one with standard door)
	for i in 3:
		var x := 17 + i * 4
		_b(game, T.FLOOR, Defs.Floor.CONCRETE, Vector2i(x + 1, 11), Vector2i(x + 3, 15))
		_b(game, T.WALL, Defs.Wall.CONCRETE, Vector2i(x, 10), Vector2i(x + 4, 16))
		_b(game, T.ZONE, Defs.Zone.DCLASS, Vector2i(x + 1, 11), Vector2i(x + 3, 15))
		_b(game, T.DOOR, Defs.Door.SECURITY if i < 2 else Defs.Door.STANDARD, Vector2i(x + 2, 16), Vector2i(x + 2, 16))
	# Lab
	_b(game, T.FLOOR, Defs.Floor.TILE, Vector2i(10, 21), Vector2i(17, 26))
	_b(game, T.WALL, Defs.Wall.CONCRETE, Vector2i(9, 20), Vector2i(18, 27))
	_b(game, T.ZONE, Defs.Zone.LAB, Vector2i(10, 21), Vector2i(17, 26))
	_b(game, T.DOOR, Defs.Door.SECURITY, Vector2i(13, 20), Vector2i(13, 20))
	# Office, unfinished (no door)
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, Vector2i(21, 21), Vector2i(26, 25))
	_b(game, T.WALL, Defs.Wall.CONCRETE, Vector2i(20, 20), Vector2i(27, 26))
	_b(game, T.ZONE, Defs.Zone.OFFICE, Vector2i(21, 21), Vector2i(26, 25))

	game.select_tool(T.WALL)
	game.camera.position = Vector2(24, 18) * Defs.TILE
	game.camera.zoom = Vector2(1.25, 1.25)
	for i in 10:
		await process_frame
	var img := root.get_texture().get_image()
	img.save_png(out)
	print("saved ", out)
	quit()


func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
