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

	# In game, Swiss Alps: a small powered facility on two levels
	gs.pending_new = {"location": "alps", "name": "Site-42", "seed": 4242}
	var game: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.money = 500000
	var T = game.Tool
	var P = Defs.PowerTool
	var c := Vector2i(game.facility.width / 2, game.facility.height / 2)
	# Clear the whole build area of rock first
	_clear(game, c + Vector2i(-15, -8), c + Vector2i(22, 7))
	# Corridor
	_b(game, T.FLOOR, Defs.Floor.TERRAZZO, c + Vector2i(-10, 2), c + Vector2i(10, 4))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(-10, 2), c + Vector2i(10, 4))
	# Containment cell: reinforced walls, 3-wide gate
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, c + Vector2i(-8, -4), c + Vector2i(-4, 0))
	_b(game, T.WALL, Defs.Wall.REINFORCED, c + Vector2i(-9, -5), c + Vector2i(-3, 1))
	_b(game, T.ZONE, Defs.Zone.CONTAINMENT, c + Vector2i(-8, -4), c + Vector2i(-4, 0))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, c + Vector2i(-6, 1), c + Vector2i(-6, 1))
	# Research lab: clean tile walls with an observation window
	_b(game, T.FLOOR, Defs.Floor.TILE, c + Vector2i(0, -4), c + Vector2i(6, 0))
	_b(game, T.WALL, Defs.Wall.LAB, c + Vector2i(-1, -5), c + Vector2i(7, 1))
	_b(game, T.WALL, Defs.Wall.GLASS, c + Vector2i(1, 1), c + Vector2i(2, 1))
	_b(game, T.WALL, Defs.Wall.GLASS, c + Vector2i(4, 1), c + Vector2i(5, 1))
	_b(game, T.ZONE, Defs.Zone.LAB, c + Vector2i(0, -4), c + Vector2i(6, 0))
	_b(game, T.DOOR, Defs.Door.KEYCARD, c + Vector2i(3, 1), c + Vector2i(3, 1))
	# Office: wallpaper and wood panelling, carpet
	_b(game, T.FLOOR, Defs.Floor.CARPET, c + Vector2i(9, -4), c + Vector2i(12, 0))
	_b(game, T.WALL, Defs.Wall.OFFICE, c + Vector2i(8, -5), c + Vector2i(13, 1))
	_b(game, T.ZONE, Defs.Zone.OFFICE, c + Vector2i(9, -4), c + Vector2i(12, 0))
	_b(game, T.DOOR, Defs.Door.STANDARD, c + Vector2i(10, 1), c + Vector2i(10, 1))
	# Generator room: steel bulkheads, two generators
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(16, -4), c + Vector2i(19, 0))
	_b(game, T.WALL, Defs.Wall.STEEL, c + Vector2i(15, -5), c + Vector2i(20, 1))
	_b(game, T.ZONE, Defs.Zone.STORAGE, c + Vector2i(16, -4), c + Vector2i(19, 0))
	_b(game, T.DOOR, Defs.Door.STANDARD, c + Vector2i(17, 1), c + Vector2i(17, 1))
	_b(game, T.FLOOR, Defs.Floor.TERRAZZO, c + Vector2i(11, 2), c + Vector2i(18, 4))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(11, 2), c + Vector2i(18, 4))
	_b(game, T.POWER, P.GENERATOR, c + Vector2i(16, -4), c + Vector2i(16, -4))
	_b(game, T.POWER, P.GENERATOR, c + Vector2i(18, -4), c + Vector2i(18, -4))
	# Lifts: personnel at the east end, freight at the west end
	_b(game, T.LIFT, Defs.LIFT_PERSONNEL, c + Vector2i(19, 2), c + Vector2i(19, 2))
	_b(game, T.LIFT, Defs.LIFT_FREIGHT, c + Vector2i(-13, 2), c + Vector2i(-13, 2))
	# Lamps
	for lp in [Vector2i(-6, -2), Vector2i(3, -2), Vector2i(10, -2), Vector2i(18, -1),
			Vector2i(-8, 3), Vector2i(-2, 3), Vector2i(4, 3), Vector2i(9, 3), Vector2i(15, 3)]:
		_b(game, T.POWER, P.LAMP, c + lp, c + lp)
	# Cables: generators -> trunk along the corridor -> doors, lamps, lifts
	for seg in [[Vector2i(18, -2), Vector2i(17, 4)], [Vector2i(20, 4), Vector2i(-12, 4)],
			[Vector2i(20, 4), Vector2i(20, 3)], [Vector2i(-6, 4), Vector2i(-6, -2)],
			[Vector2i(3, 4), Vector2i(3, -2)], [Vector2i(10, 4), Vector2i(10, -2)],
			[Vector2i(3, -2), Vector2i(6, -4)], [Vector2i(10, -2), Vector2i(11, -4)], [Vector2i(7, 4), Vector2i(7, 3)]]:
		_b(game, T.POWER, P.CABLE, c + seg[0], c + seg[1])
	# Wall lights along the corridor's north wall faces (room south walls face the corridor)
	for wl in [Vector2i(-8, 1), Vector2i(0, 1), Vector2i(6, 1), Vector2i(12, 1), Vector2i(19, 1)]:
		_b(game, T.POWER, P.WALL_LAMP, c + wl, c + wl)
		_b(game, T.POWER, P.CABLE, c + Vector2i(wl.x, 4), c + wl)
	# Furniture: [item, position, rotation]
	for it in [
			# Lab
			[Defs.Furn.LAB_BENCH, Vector2i(0, -4), 0], [Defs.Furn.LAB_BENCH, Vector2i(0, -2), 2],
			[Defs.Furn.COMPUTER, Vector2i(6, -4), 0], [Defs.Furn.CHAIR, Vector2i(6, -3), 2],
			[Defs.Furn.SERVER, Vector2i(5, -4), 0], [Defs.Furn.CABINET, Vector2i(0, 0), 0],
			[Defs.Furn.PLANT, Vector2i(6, 0), 0],
			# Office
			[Defs.Furn.DESK, Vector2i(9, -4), 0], [Defs.Furn.COMPUTER, Vector2i(11, -4), 0],
			[Defs.Furn.CHAIR, Vector2i(9, -3), 2], [Defs.Furn.CHAIR, Vector2i(11, -3), 2],
			[Defs.Furn.CABINET, Vector2i(12, -4), 0], [Defs.Furn.SOFA, Vector2i(9, 0), 2],
			[Defs.Furn.PLANT, Vector2i(12, 0), 0], [Defs.Furn.COOLER, Vector2i(12, -2), 0],
			# Generator room (storage)
			[Defs.Furn.SHELF, Vector2i(18, 0), 2], [Defs.Furn.CRATE, Vector2i(16, -1), 0],
			[Defs.Furn.BARREL, Vector2i(19, -1), 0], [Defs.Furn.BARREL, Vector2i(16, 0), 0],
			# Corridor
			[Defs.Furn.VENDING, Vector2i(7, 2), 0], [Defs.Furn.COOLER, Vector2i(6, 2), 0],
			[Defs.Furn.PLANT, Vector2i(-10, 2), 0], [Defs.Furn.PLANT, Vector2i(14, 2), 0],
			[Defs.Furn.LOCKER, Vector2i(12, 2), 0], [Defs.Furn.LOCKER, Vector2i(13, 2), 0]]:
		game.furn_rot = it[2]
		_b(game, T.FURNITURE, it[0], c + it[1], c + it[1])
	game.furn_rot = 0
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, -1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	await _shot("game_alps.png")
	game.set_map_mode(game.MapMode.POWER)
	await create_timer(0.6).timeout
	await _shot("game_power.png")
	game.set_map_mode(game.MapMode.ZONES)
	await create_timer(0.6).timeout
	await _shot("game_zones.png")
	game.set_map_mode(game.MapMode.BUILD)
	await create_timer(0.6).timeout
	game.camera.position = Vector2(c + Vector2i(1, -1)) * Defs.TILE
	game.camera.zoom = Vector2(1.9, 1.9)
	await _shot("game_closeup.png")
	game.camera.position = Vector2(c + Vector2i(-6, 0)) * Defs.TILE
	game.camera.zoom = Vector2(3.0, 3.0)
	await _shot("game_doors.png")
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE + Vector2(16, 8)
	game.camera.zoom = Vector2(5.0, 5.0)
	await _shot("game_door_zoom.png")
	game.camera.position = Vector2(c + Vector2i(15, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.6, 1.6)
	await _shot("game_generators.png")
	game.camera.position = Vector2(c + Vector2i(18, -3)) * Defs.TILE
	game.camera.zoom = Vector2(4.5, 4.5)
	await _shot("game_generator_zoom.png")
	game.camera.position = Vector2(c + Vector2i(7, -2)) * Defs.TILE
	game.camera.zoom = Vector2(2.6, 2.6)
	await _shot("game_furniture.png")

	# Personnel, spawned with the debug panel's helper; let them walk for a few seconds
	root.get_node("Settings").debug_mode = true
	game.staff.random_events = false
	game._apply_settings()
	for sp in [[Defs.Role.RESEARCHER, Vector2i(2, 3)], [Defs.Role.RESEARCHER, Vector2i(4, 3)],
			[Defs.Role.RESEARCHER, Vector2i(10, 3)], [Defs.Role.GUARD, Vector2i(-4, 3)],
			[Defs.Role.GUARD, Vector2i(14, 3)], [Defs.Role.JANITOR, Vector2i(6, 3)],
			[Defs.Role.JANITOR, Vector2i(-7, 3)], [Defs.Role.EMPLOYEE, Vector2i(11, 3)],
			[Defs.Role.EMPLOYEE, Vector2i(12, 3)]]:
		game.staff.spawn(sp[0], 0, c + sp[1])
	game.camera.position = Vector2(c + Vector2i(5, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.7, 1.7)
	await create_timer(9.0).timeout
	game.staff.hovered = game.staff.people[0]
	game._update_info()
	await _shot("game_personnel.png")
	game.camera.zoom = Vector2(3.2, 3.2)
	game.camera.position = game.staff.people[0].pos * Defs.TILE
	await _shot("game_personnel_zoom.png")
	game.staff.hovered = null
	game.set_debug_spawn(Defs.Role.GUARD)
	game.camera.position = Vector2(c + Vector2i(5, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.7, 1.7)
	await _shot("game_debug_panel.png")
	game.set_debug_spawn(-1)

	# Dirty floors with a janitor at work, then a D-Class breakout
	game.debug_panel.dirty_requested.emit()
	await create_timer(2.5).timeout
	await _shot("game_dirt.png")
	game.staff.reset()
	var shooter: Person = game.staff.spawn(Defs.Role.GUARD, 0, c + Vector2i(3, 3))
	shooter.facing = Vector2.RIGHT
	var runner: Person = game.staff.spawn(Defs.Role.DCLASS, 0, c + Vector2i(9, 3))
	runner.hp = 99
	game.staff.go_rogue(runner)
	for _i in 120:
		await process_frame
		if game.staff._shots.size() >= 1:
			break
	game.camera.position = (shooter.pos + runner.pos) / 2.0 * Defs.TILE
	game.camera.zoom = Vector2(2.2, 2.2)
	game.staff.set_process(false)     # freeze the moment of the shot
	for sh: Dictionary in game.staff._shots:
		sh["t"] = 0.12
	game.staff.queue_redraw()
	await _shot("game_combat.png")
	game.staff.set_process(true)
	await create_timer(3.0).timeout
	# Research: an anomaly with two tests done, and the projects tab
	var rs: Research = game.research
	if rs.held.is_empty():
		rs.deliver()
	rs.held[0]["known"] = [Research.Test.OBSERVE, Research.Test.MATERIAL]
	game.staff.spawn(Defs.Role.RESEARCHER, 0, c + Vector2i(2, -3))
	game.staff.spawn(Defs.Role.EMPLOYEE, 0, c + Vector2i(10, -2))
	if rs.start_test(0, Research.Test.INTERVIEW):
		rs.current["progress"] = 0.4
	game.research_panel.toggle()
	await create_timer(0.6).timeout
	await _shot("game_research.png")
	rs.start_project("generators")
	rs.project_points["generators"] = 70.0
	game.research_panel._tabs.current_tab = 1
	game.research_panel.refresh()
	await create_timer(0.6).timeout
	await _shot("game_research_facility.png")
	game.research_panel.toggle()

	# Underground: same lifts, rooms dug out of bedrock, powered through the lift shafts
	game.set_level(1)
	_b(game, T.FLOOR, Defs.Floor.HAZARD, c + Vector2i(-10, 5), c + Vector2i(20, 7))
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(-10, 5), c + Vector2i(20, 7))
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(-13, 5), c + Vector2i(-11, 7))
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(19, 4), c + Vector2i(20, 4))
	_b(game, T.FLOOR, Defs.Floor.REINFORCED, c + Vector2i(-8, -3), c + Vector2i(-4, 3))
	_b(game, T.WALL, Defs.Wall.BLAST, c + Vector2i(-9, -4), c + Vector2i(-3, 4))
	_b(game, T.ZONE, Defs.Zone.CONTAINMENT, c + Vector2i(-8, -3), c + Vector2i(-4, 3))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, c + Vector2i(-6, 4), c + Vector2i(-6, 4))
	_b(game, T.FLOOR, Defs.Floor.GRATING, c + Vector2i(0, -1), c + Vector2i(3, 3))
	_b(game, T.WALL, Defs.Wall.HEAVY, c + Vector2i(-1, -2), c + Vector2i(4, 4))
	_b(game, T.ZONE, Defs.Zone.DCLASS, c + Vector2i(0, -1), c + Vector2i(3, 3))
	_b(game, T.DOOR, Defs.Door.SECURITY, c + Vector2i(1, 4), c + Vector2i(1, 4))
	# Light-zone style storeroom: white panel walls, clean tile
	_b(game, T.FLOOR, Defs.Floor.VINYL, c + Vector2i(7, -1), c + Vector2i(11, 3))
	_b(game, T.WALL, Defs.Wall.PANEL, c + Vector2i(6, -2), c + Vector2i(12, 4))
	_b(game, T.ZONE, Defs.Zone.STORAGE, c + Vector2i(7, -1), c + Vector2i(11, 3))
	_b(game, T.DOOR, Defs.Door.STANDARD, c + Vector2i(9, 4), c + Vector2i(9, 4))
	for lp in [Vector2i(-6, 0), Vector2i(2, 1), Vector2i(9, 1), Vector2i(-9, 6), Vector2i(-2, 6), Vector2i(5, 6),
			Vector2i(12, 6), Vector2i(18, 6)]:
		_b(game, T.POWER, P.LAMP, c + lp, c + lp)
	for seg in [[Vector2i(20, 3), Vector2i(20, 7)], [Vector2i(20, 7), Vector2i(-12, 7)],
			[Vector2i(-12, 7), Vector2i(-12, 4)], [Vector2i(-6, 7), Vector2i(-6, 0)],
			[Vector2i(1, 7), Vector2i(1, 1)], [Vector2i(9, 7), Vector2i(9, 1)]]:
		_b(game, T.POWER, P.CABLE, c + seg[0], c + seg[1])
	for wl in [Vector2i(1, -2), Vector2i(-6, -4), Vector2i(9, -2)]:
		_b(game, T.POWER, P.WALL_LAMP, c + wl, c + wl)
	_b(game, T.POWER, P.CABLE, c + Vector2i(1, 1), c + Vector2i(1, -2))
	_b(game, T.POWER, P.CABLE, c + Vector2i(-6, 0), c + Vector2i(-6, -4))
	_b(game, T.POWER, P.CABLE, c + Vector2i(9, 1), c + Vector2i(9, -2))
	for it in [
			[Defs.Furn.BED, Vector2i(0, -1), 0], [Defs.Furn.BED, Vector2i(3, -1), 0],
			[Defs.Furn.TOILET, Vector2i(3, 3), 0], [Defs.Furn.BARREL, Vector2i(-8, -3), 0],
			[Defs.Furn.SHELF, Vector2i(7, -1), 0], [Defs.Furn.SHELF, Vector2i(10, -1), 0],
			[Defs.Furn.CRATE, Vector2i(7, 3), 0], [Defs.Furn.CRATE, Vector2i(11, 3), 0],
			[Defs.Furn.CRATE, Vector2i(11, 2), 0], [Defs.Furn.BARREL, Vector2i(7, 2), 0]]:
		_b(game, T.FURNITURE, it[0], c + it[1], c + it[1])
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	for sp in [[Defs.Role.DCLASS, Vector2i(1, 1)], [Defs.Role.DCLASS, Vector2i(2, 2)],
			[Defs.Role.GUARD, Vector2i(2, 6)], [Defs.Role.JANITOR, Vector2i(10, 6)]]:
		game.staff.spawn(sp[0], 1, c + sp[1])
	await create_timer(4.0).timeout
	await _shot("game_underground.png")
	game.camera.position = Vector2(c + Vector2i(5, 2)) * Defs.TILE
	game.camera.zoom = Vector2(2.2, 2.2)
	await _shot("game_underground_walls.png")
	game.select_tool(T.FURNITURE)
	game.select_subtype(Defs.Furn.DESK)
	await _shot("game_furniture_tool.png")
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	game.set_map_mode(game.MapMode.POWER)
	await create_timer(0.6).timeout
	await _shot("game_underground_power.png")
	game.set_map_mode(game.MapMode.BUILD)
	print("power: ", PowerGrid.last_summary)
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
	for id in ["amazon", "atoll", "siberia", "yukon"]:
		gs.pending_new = {"location": id, "name": "Site-%s" % id, "seed": 77}
		var g: Node2D = load("res://scenes/game.tscn").instantiate()
		root.add_child(g)
		await process_frame
		g.camera.position = Vector2(g.facility.width, g.facility.height) * Defs.TILE / 2.0
		g.camera.zoom = Vector2(0.42, 0.42)
		await _shot("game_%s.png" % id)
		# Close-up on the obstacle (trees) nearest the middle of the map
		var mid := Vector2i(g.facility.width / 2, g.facility.height / 2)
		var best := mid
		var best_d := 1e9
		for yy in g.facility.height:
			for xx in g.facility.width:
				var cc := Vector2i(xx, yy)
				if g.facility.get_cell(cc)["terrain"] == Defs.Terrain.OBSTACLE:
					var dd := Vector2(cc - mid).length()
					if dd < best_d:
						best_d = dd
						best = cc
		g.camera.position = Vector2(best) * Defs.TILE
		g.camera.zoom = Vector2(2.6, 2.6)
		await _shot("game_%s_close.png" % id)
		g.queue_free()
	quit()


func _shot(file: String) -> void:
	for i in 8:
		await process_frame
	var img := root.get_texture().get_image()
	img.save_png(out_dir.path_join(file))
	print("saved ", file)


func _clear(game: Node2D, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(game.Tool.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.build(a, b)


func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
