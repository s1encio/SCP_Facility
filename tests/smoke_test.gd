extends SceneTree
## Headless smoke test. Run with:
##   godot --headless --path . --script res://tests/smoke_test.gd

var _failures := 0


func _initialize() -> void:
	var game: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	_run(game)
	print("\n%s (%d failure(s))" % ["SMOKE TEST PASSED" if _failures == 0 else "SMOKE TEST FAILED", _failures])
	quit(1 if _failures > 0 else 0)


func check(cond: bool, what: String) -> void:
	if cond:
		print("  ok   ", what)
	else:
		print("  FAIL ", what)
		_failures += 1


func _run(game: Node2D) -> void:
	var GameState: Node = root.get_node("GameState")
	var T = game.Tool
	game.set_facility(Facility.new(), Defs.START_MONEY)
	var f: Facility = game.facility
	var start_money: int = game.money

	print("Containment cell, built correctly:")
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.REINFORCED)
	check(game.build(Vector2i(10, 10), Vector2i(14, 14)), "lay 5x5 reinforced floor")
	check(game.money == start_money - 25 * 30, "floor cost charged")
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.REINFORCED)
	check(game.build(Vector2i(9, 9), Vector2i(15, 15)), "build 7x7 reinforced wall outline")
	check(f.walls[f.idx(Vector2i(12, 12))] == 0, "wall outline leaves interior open")
	check(f.walls[f.idx(Vector2i(9, 12))] == Defs.Wall.REINFORCED, "wall placed on outline")
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.CONTAINMENT)
	check(game.build(Vector2i(10, 10), Vector2i(14, 14)), "paint containment zone")
	var room := f.room_for_cell(Vector2i(12, 12))
	check(not room.is_empty(), "room detected")
	check("Needs a door" in room["issues"], "room without door flags 'Needs a door'")

	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.STANDARD)
	check(not game.build(Vector2i(9, 9), Vector2i(9, 9)), "door rejected on wall corner")
	check(game.build(Vector2i(12, 15), Vector2i(12, 15)), "standard door placed in wall")
	room = f.room_for_cell(Vector2i(12, 12))
	check(room["issues"].size() == 1 and String(room["issues"][0]).begins_with("Doors must be"),
		"weak door flagged: %s" % [room["issues"]])
	game.select_subtype(Defs.Door.CONTAINMENT)
	check(game.build(Vector2i(12, 15), Vector2i(12, 15)), "upgrade to containment gate")
	check(f.doors[f.idx(Vector2i(12, 15))] == Defs.Door.CONTAINMENT and f.doors[f.idx(Vector2i(13, 15))] == Defs.Door.CONTAINMENT,
		"gate spans 2 wall tiles")
	room = f.room_for_cell(Vector2i(12, 12))
	check(room["issues"].is_empty(), "containment cell operational: %s" % [room["issues"]])
	check(not game.build(Vector2i(9, 12), Vector2i(9, 12)) or f.gate_run(Vector2i(9, 12)).size() == 2,
		"gate on a side wall fits vertically")
	game.undo()
	check(not game.build(Vector2i(15, 15), Vector2i(15, 15)), "gate rejected at a corner")

	print("Keycard doors:")
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.CONCRETE)
	game.build(Vector2i(30, 9), Vector2i(36, 15))
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.TILE)
	game.build(Vector2i(31, 10), Vector2i(35, 14))
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.LAB)
	game.build(Vector2i(31, 10), Vector2i(35, 14))
	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.STANDARD)
	game.build(Vector2i(33, 15), Vector2i(33, 15))
	check(not f.room_for_cell(Vector2i(33, 12))["issues"].is_empty(), "lab rejects a standard door")
	game.select_subtype(Defs.Door.KEYCARD)
	game.build(Vector2i(33, 15), Vector2i(33, 15))
	check(f.room_for_cell(Vector2i(33, 12))["issues"].is_empty(), "lab accepts a keycard door: %s" % [f.room_for_cell(Vector2i(33, 12))["issues"]])
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	game.build(Vector2i(12, 15), Vector2i(12, 15))
	check(f.doors[f.idx(Vector2i(13, 15))] == 0, "erasing half a gate removes the whole gate")
	game.undo()
	check(f.doors[f.idx(Vector2i(13, 15))] == Defs.Door.CONTAINMENT, "undo restores the gate")

	print("D-class cell with problems:")
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.CONCRETE)
	game.build(Vector2i(20, 9), Vector2i(23, 12))
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.DCLASS)
	game.build(Vector2i(21, 10), Vector2i(22, 11))
	room = f.room_for_cell(Vector2i(21, 10))
	var issues: Array = room["issues"]
	check(issues.any(func(s: String) -> bool: return s.begins_with("Needs flooring")), "missing floor flagged")
	check("Needs a door" in issues, "missing door flagged")

	print("Open (unenclosed) office:")
	game.select_subtype(Defs.Zone.OFFICE)
	game.build(Vector2i(40, 40), Vector2i(43, 43))
	room = f.room_for_cell(Vector2i(41, 41))
	check("Not enclosed by walls" in room["issues"], "open room flagged")

	print("Undo and refunds:")
	var before_undo: int = game.money
	game.undo()
	check(f.room_for_cell(Vector2i(41, 41)).is_empty(), "undo removes office zone")
	check(game.money == before_undo, "zone undo is free")
	var m: int = game.money
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	game.build(Vector2i(20, 9), Vector2i(23, 12))
	check(game.money > m, "erasing walls refunds money")
	check(f.walls[f.idx(Vector2i(20, 9))] == 0, "walls erased")

	print("Insufficient funds:")
	game.money = 10
	game.select_tool(T.WALL)
	check(not game.build(Vector2i(50, 50), Vector2i(60, 60)), "build refused when broke")
	check(f.walls[f.idx(Vector2i(50, 50))] == 0, "nothing built when broke")
	game.money = 20000

	print("Save slots:")
	game.site_name = "Test Site 99"
	game.save_game()
	var path: String = GameState.slot_path("Test Site 99")
	check(path.ends_with("test_site_99.json"), "slot path is slugified: %s" % path)
	var saves: Array = GameState.list_saves()
	check(saves.any(func(sv: Dictionary) -> bool: return sv["path"] == path), "save appears in slot list")
	var data: Dictionary = GameState.read_save(path)
	var loaded_levels: Array = game._levels_from_save(data)
	check(loaded_levels.size() == 2, "save holds 2 levels")
	var loaded: Facility = loaded_levels[0]
	check(loaded.walls == f.walls, "walls restored")
	check(int(data["money"]) == game.money, "money restored")
	var loaded_room := loaded.room_for_cell(Vector2i(12, 12))
	check(not loaded_room.is_empty() and loaded_room["issues"].is_empty(), "containment cell still operational after load")
	GameState.delete_save(path)
	check(not FileAccess.file_exists(path), "save deleted")

	print("Old single-level saves:")
	var old_save := {"site_name": "Old", "money": 100, "facility": f.to_dict()}
	var migrated: Array = game._levels_from_save(old_save)
	check(migrated.size() == 2 and migrated[1].depth == 1, "old save gets an empty sublevel")

	print("Levels, excavation and lifts:")
	game.set_facility(Facility.new(), 60000)
	f = game.facility
	var b1: Facility = game.levels[1]
	check(b1.depth == 1 and b1.is_blocked(Vector2i(20, 20)), "sublevel starts as solid bedrock")
	game.set_level(1)
	check(game.facility == b1, "switched to sublevel")
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.CONCRETE)
	var m3: int = game.money
	check(game.build(Vector2i(20, 20), Vector2i(23, 23)), "floor underground excavates automatically")
	check(not b1.is_blocked(Vector2i(21, 21)), "bedrock dug out")
	check(m3 - game.money == 16 * (Defs.EXCAVATE_COST + 5), "excavation cost charged")
	game.select_tool(T.WALL)
	game.build(Vector2i(19, 19), Vector2i(24, 24))
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.STORAGE)
	game.build(Vector2i(20, 20), Vector2i(23, 23))
	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.STANDARD)
	game.build(Vector2i(21, 24), Vector2i(21, 24))
	var store: Dictionary = b1.room_for_cell(Vector2i(21, 21))
	check("No lift connection to the surface" in store["issues"], "underground room needs a lift: %s" % [store["issues"]])
	game.select_tool(T.LIFT)
	check(game.build(Vector2i(30, 30), Vector2i(30, 30)), "lift placed")
	check(f.lifts[f.idx(Vector2i(31, 31))] == 2 and b1.lifts[b1.idx(Vector2i(30, 30))] == 1, "lift exists on both levels")
	store = b1.room_for_cell(Vector2i(21, 21))
	check(store["issues"].is_empty(), "underground room OK with a lift: %s" % [store["issues"]])
	game.set_level(0)
	game.select_tool(T.WALL)
	check(not game.build(Vector2i(30, 30), Vector2i(30, 30)), "can't build a wall on a lift")
	game.select_tool(T.LIFT)
	check(not game.build(Vector2i(31, 31), Vector2i(31, 31)), "can't overlap lifts")
	var m4: int = game.money
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	check(game.build(Vector2i(31, 30), Vector2i(31, 30)), "erase one lift tile")
	check(f.lifts.count(0) == f.lifts.size() and b1.lifts.count(0) == b1.lifts.size(), "whole lift removed on both levels")
	check(game.money == m4 + int(Defs.LIFT_COST * Defs.REFUND_RATE), "lift refund")
	game.undo()
	check(b1.lifts.count(1) == 1, "undo restores the lift")
	game.site_name = "Level Test"
	game.save_game()
	var lpath: String = GameState.slot_path("Level Test")
	var ldata: Dictionary = GameState.read_save(lpath)
	var llevels: Array = game._levels_from_save(ldata)
	check(llevels[1].lifts.count(1) == 1 and llevels[1].floors == b1.floors, "levels and lifts survive save/load")
	GameState.delete_save(lpath)

	print("Locations and terrain:")
	for loc: Dictionary in Locations.LIST:
		var g := Facility.generate(loc, 1234)
		var blocked := 0
		for v in g.terrain:
			if v != 0:
				blocked += 1
		var center := Vector2i(g.width / 2, g.height / 2)
		check(not g.is_blocked(center) and blocked > 0 and blocked < g.terrain.size() * 0.6,
			"%s: %dx%d, %d%% blocked, centre clear" % [loc["id"], g.width, g.height, blocked * 100 / g.terrain.size()])
	var g2 := Facility.generate(Locations.get_location("alps"), 7)
	var g3 := Facility.generate(Locations.get_location("alps"), 7)
	check(g2.terrain == g3.terrain, "generation is deterministic per seed")

	var alps := Facility.generate(Locations.get_location("alps"), 99)
	game.set_facility(alps, 50000)
	var rock := Vector2i(-1, -1)
	for i in alps.terrain.size():
		if alps.terrain[i] == Defs.Terrain.OBSTACLE:
			rock = Vector2i(i % alps.width, i / alps.width)
			break
	game.select_tool(T.FLOOR)
	check(not game.build(rock, rock), "cannot build on rock")
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	var m2: int = game.money
	check(game.build(rock, rock), "clear rock with erase tool")
	check(game.money == m2 - Locations.CLEAR_COST, "clearing costs $%d" % Locations.CLEAR_COST)
	check(not alps.is_blocked(rock), "rock removed")
	game.undo()
	check(alps.is_blocked(rock) and game.money == m2, "undo restores rock and money")

	print("Map mode:")
	game.select_tool(T.INSPECT)
	game.set_zones_view(false)
	check(not game.view.zones_visible, "build view hides zones")
	game.select_tool(T.ZONE)
	check(game.view.zones_visible, "zone tool forces zones view")
	game.select_tool(T.INSPECT)
	check(not game.view.zones_visible, "leaving zone tool hides zones again")
	game.set_zones_view(true)
	check(game.view.zones_visible, "zones view toggled on")
	game.set_zones_view(false)

	print("Menus instantiate:")
	for scene_path in ["res://scenes/main_menu.tscn", "res://scenes/new_game.tscn", "res://scenes/boot.tscn"]:
		var sc: Node = load(scene_path).instantiate()
		root.add_child(sc)
		check(sc.is_inside_tree(), scene_path)
		sc.queue_free()
