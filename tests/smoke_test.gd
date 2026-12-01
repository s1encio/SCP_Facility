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
	game.queue_free()
	await process_frame
	await _example_site()
	await _modules()
	await _loading()
	print("\n%s (%d failure(s))" % ["SMOKE TEST PASSED" if _failures == 0 else "SMOKE TEST FAILED", _failures])
	quit(1 if _failures > 0 else 0)


func check(cond: bool, what: String) -> void:
	if cond:
		print("  ok   ", what)
	else:
		print("  FAIL ", what)
		_failures += 1


## Room issues ignoring power and lighting (checked separately in the power tests).
func core(issues: Array) -> Array:
	return issues.filter(func(i: String) -> bool:
		return not (i.begins_with("Door has no power") or i.begins_with("Too dark") \
			or i.begins_with("Needs furniture")))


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
	check(core(room["issues"]).size() == 1 and String(core(room["issues"])[0]).begins_with("Doors must be"),
		"weak door flagged: %s" % [room["issues"]])
	game.select_subtype(Defs.Door.CONTAINMENT)
	check(game.build(Vector2i(12, 15), Vector2i(12, 15)), "upgrade to containment gate")
	check(f.gate_run(Vector2i(12, 15)).size() == 3, "gate spans 3 wall tiles: %s" % [f.gate_run(Vector2i(12, 15))])
	room = f.room_for_cell(Vector2i(12, 12))
	check(core(room["issues"]).is_empty(), "containment cell structurally complete: %s" % [room["issues"]])
	check(not game.build(Vector2i(9, 12), Vector2i(9, 12)) or f.gate_run(Vector2i(9, 12)).size() == 3,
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
	check(core(f.room_for_cell(Vector2i(33, 12))["issues"]).is_empty(), "lab accepts a keycard door: %s" % [f.room_for_cell(Vector2i(33, 12))["issues"]])
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	game.build(Vector2i(12, 15), Vector2i(12, 15))
	check(f.doors[f.idx(Vector2i(14, 15))] == 0, "erasing part of a gate removes the whole gate")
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
	check(not loaded_room.is_empty() and core(loaded_room["issues"]).is_empty(), "containment cell still intact after load")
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
	check("No powered personnel lift to the surface" in store["issues"], "underground room needs a lift: %s" % [store["issues"]])
	game.select_tool(T.LIFT)
	game.select_subtype(Defs.LIFT_PERSONNEL)
	check(game.build(Vector2i(30, 30), Vector2i(30, 30)), "personnel lift placed")
	check(f.lifts[f.idx(Vector2i(31, 31))] == 2 and b1.lifts[b1.idx(Vector2i(30, 30))] == Defs.LIFT_PERSONNEL, "lift exists on both levels")
	store = b1.room_for_cell(Vector2i(21, 21))
	check("No powered personnel lift to the surface" in store["issues"], "an unpowered lift doesn't count")

	print("Power:")
	game.set_level(0)
	game.select_tool(T.POWER)
	game.select_subtype(Defs.PowerTool.GENERATOR)
	check(game.build(Vector2i(34, 30), Vector2i(34, 30)), "generator placed")
	game.select_subtype(Defs.PowerTool.CABLE)
	check(game.build(Vector2i(31, 30), Vector2i(33, 30)), "surface cable from generator into the lift shaft")
	check(f.power_state[f.idx(Vector2i(30, 30))] == 1, "lift powered")
	check(f.cable_status[f.idx(Vector2i(32, 30))] == 1, "cable network powered")
	game.set_level(1)
	game.select_tool(T.POWER)
	game.select_subtype(Defs.PowerTool.LAMP)
	check(game.build(Vector2i(21, 21), Vector2i(21, 21)), "lamp placed in the storage room")
	game.select_subtype(Defs.PowerTool.CABLE)
	check(game.build(Vector2i(31, 30), Vector2i(21, 22)), "underground cable from the lift shaft to the room")
	check(b1.power_state[b1.idx(Vector2i(21, 24))] == 1, "door powered through the lift shaft")
	check(b1.power_state[b1.idx(Vector2i(21, 21))] == 1 and b1.light[b1.idx(Vector2i(22, 22))] > 60, "lamp on and lighting the room")
	game.select_tool(T.FURNITURE)
	game.select_subtype(Defs.Furn.CRATE)
	check(game.build(Vector2i(22, 21), Vector2i(22, 21)), "supply crate placed in the storage room")
	store = b1.room_for_cell(Vector2i(21, 21))
	check(store["issues"].is_empty(), "underground room fully operational: %s" % [store["issues"]])
	check(int(PowerGrid.last_summary["demand"]) == Defs.LIFTS[Defs.LIFT_PERSONNEL]["power"] + 1 + Defs.LAMP_POWER,
		"demand adds up: %s" % [PowerGrid.last_summary])
	game.set_level(0)
	game.select_tool(T.WALL)
	check(not game.build(Vector2i(30, 30), Vector2i(30, 30)), "can't build a wall on a lift")
	game.select_tool(T.LIFT)
	check(not game.build(Vector2i(31, 31), Vector2i(31, 31)), "can't overlap lifts")
	game.select_subtype(Defs.LIFT_FREIGHT)
	check(game.build(Vector2i(40, 40), Vector2i(40, 40)), "freight lift placed")
	check(b1.lifts[b1.idx(Vector2i(42, 42))] == 2 and b1.lift_anchor(Vector2i(42, 42)) == Vector2i(40, 40), "freight lift is 3x3")
	game.undo()
	check(b1.lifts[b1.idx(Vector2i(40, 40))] == 0, "freight lift undone")
	var m4: int = game.money
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	check(game.build(Vector2i(31, 30), Vector2i(31, 30)), "erase one lift tile")
	check(f.lifts.count(0) == f.lifts.size() and b1.lifts.count(0) == b1.lifts.size(), "whole lift removed on both levels")
	check(game.money == m4 + int(Defs.LIFTS[Defs.LIFT_PERSONNEL]["cost"] * Defs.REFUND_RATE) - 0, "lift refund")
	game.undo()
	check(b1.lifts.count(Defs.LIFT_PERSONNEL) == 1, "undo restores the lift")
	game.site_name = "Level Test"
	game.save_game()
	var lpath: String = GameState.slot_path("Level Test")
	var ldata: Dictionary = GameState.read_save(lpath)
	var llevels: Array = game._levels_from_save(ldata)
	check(llevels[1].lifts.count(1) == 1 and llevels[1].floors == b1.floors, "levels and lifts survive save/load")
	check(llevels[0].cables == f.cables and llevels[1].objects == b1.objects, "cables and objects survive save/load")

	print("Overload and wall strength:")
	var grid := Facility.new(30, 20)
	grid.objects[grid.idx(Vector2i(1, 1))] = Defs.Obj.GENERATOR
	for k in 3:
		grid.objects[grid.idx(Vector2i(1 + k % 2, 1 + k / 2))] = Defs.Obj.GENERATOR if k == 0 else Defs.Obj.GEN_PART
	grid.objects[grid.idx(Vector2i(2, 2))] = Defs.Obj.GEN_PART
	for x in range(3, 30):
		grid.cables[grid.idx(Vector2i(x, 1))] = 1
	for x in range(3, 3 + Defs.GENERATOR_OUTPUT + 5):
		if x < 30:
			grid.floors[grid.idx(Vector2i(x, 2))] = 1
			grid.objects[grid.idx(Vector2i(x, 2))] = Defs.Obj.LAMP
	grid.floors.fill(1)
	PowerGrid.compute([grid])
	check(int(PowerGrid.last_summary["overloaded"]) == 0, "27 lamps fit in one generator: %s" % [PowerGrid.last_summary])
	var grid2 := Facility.new(60, 6)
	grid2.objects[grid2.idx(Vector2i(0, 0))] = Defs.Obj.GENERATOR
	for x in range(0, 60):
		grid2.cables[grid2.idx(Vector2i(x, 2))] = 1
		grid2.objects[grid2.idx(Vector2i(x, 3))] = Defs.Obj.LAMP
	PowerGrid.compute([grid2])
	check(int(PowerGrid.last_summary["overloaded"]) == 1 and grid2.power_state[grid2.idx(Vector2i(5, 3))] == 2,
		"60 lamps overload one generator and switch off: %s" % [PowerGrid.last_summary])
	check(Defs.wall_grade(Defs.Wall.BRICK) < Defs.wall_grade(Defs.Wall.CONCRETE)
		and Defs.wall_grade(Defs.Wall.GLASS) < Defs.wall_grade(Defs.Wall.REINFORCED)
		and Defs.wall_grade(Defs.Wall.STEEL) < Defs.wall_grade(Defs.Wall.REINFORCED), "wall grades ordered")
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

	print("Furniture:")
	game.set_facility(Facility.new(), 100000)
	var ff: Facility = game.facility
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.CARPET)
	game.build(Vector2i(10, 10), Vector2i(14, 13))
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.ENTRANCE)
	game.build(Vector2i(9, 9), Vector2i(15, 14))
	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.STANDARD)
	game.build(Vector2i(12, 14), Vector2i(12, 14))
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.OFFICE)
	game.build(Vector2i(10, 10), Vector2i(14, 13))
	var office: Dictionary = ff.room_for_cell(Vector2i(11, 11))
	check((office["issues"] as Array).any(func(i: String) -> bool: return i.begins_with("Needs furniture")),
		"empty office asks for furniture: %s" % [office["issues"]])
	game.select_tool(T.FURNITURE)
	game.select_subtype(Defs.Furn.DESK)
	var fm3: int = game.money
	check(game.build(Vector2i(10, 10), Vector2i(10, 10)), "desk placed")
	check(game.money == fm3 - int(Defs.FURNITURE[Defs.Furn.DESK]["cost"]), "desk costs its price")
	check(ff.furniture[ff.idx(Vector2i(11, 10))] == Defs.FURN_PART, "2-wide desk covers two tiles")
	check(ff.furniture_anchor(Vector2i(11, 10)) == Vector2i(10, 10), "part tile finds its anchor")
	check(not game.build(Vector2i(11, 10), Vector2i(11, 10)), "cannot stack furniture")
	game.select_subtype(Defs.Furn.LAB_BENCH)
	game.rotate_furniture()
	check(game.build(Vector2i(14, 11), Vector2i(14, 11)), "rotated bench fits a 1x2 gap")
	check(ff.furniture_anchor(Vector2i(14, 12)) == Vector2i(14, 11), "rotation turns 2x1 into 1x2")
	check(not game.build(Vector2i(14, 13), Vector2i(14, 13)), "rotated bench blocked by the wall below")
	game.furn_rot = 0
	game.select_subtype(Defs.Furn.COMPUTER)
	game.build(Vector2i(12, 10), Vector2i(12, 10))
	game.select_subtype(Defs.Furn.CHAIR)
	game.build(Vector2i(10, 11), Vector2i(10, 11))
	office = ff.room_for_cell(Vector2i(11, 11))
	check(not (office["issues"] as Array).any(func(i: String) -> bool: return i.begins_with("Needs furniture")),
		"desk + computer + chair furnish an office: %s" % [office["issues"]])
	check(ff.power_state[ff.idx(Vector2i(12, 10))] == 2, "computer without cable is unpowered")
	game.select_tool(T.WALL)
	check(not game.build(Vector2i(10, 11), Vector2i(10, 11)), "walls cannot go on furniture")
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.FURNITURE)
	var fm4: int = game.money
	check(game.build(Vector2i(11, 10), Vector2i(11, 10)), "erasing a part removes the whole desk")
	check(ff.furniture[ff.idx(Vector2i(10, 10))] == 0 and ff.furniture[ff.idx(Vector2i(11, 10))] == 0, "desk gone")
	check(game.money > fm4, "furniture refunds")
	game.undo()
	check(ff.furniture_anchor(Vector2i(11, 10)) == Vector2i(10, 10), "undo brings the desk back")
	var fsaved := ff.to_dict()
	var floaded := Facility.from_dict(fsaved)
	check(floaded.furniture == ff.furniture, "furniture survives save/load")

	print("Wall lights:")
	game.set_facility(Facility.new(), 100000)
	var wf: Facility = game.facility
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.CONCRETE)
	game.build(Vector2i(10, 10), Vector2i(16, 16))
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.CONCRETE)
	game.build(Vector2i(9, 9), Vector2i(17, 17))
	game.select_tool(T.POWER)
	game.select_subtype(Defs.PowerTool.WALL_LAMP)
	check(not game.build(Vector2i(9, 12), Vector2i(9, 12)), "no wall light on a side wall (wall below it, no face)")
	check(game.build(Vector2i(12, 9), Vector2i(12, 9)), "wall light on the top wall (room floor below)")
	check(not game.build(Vector2i(12, 12), Vector2i(12, 12)), "wall light needs a wall")
	game.select_subtype(Defs.PowerTool.GENERATOR)
	game.build(Vector2i(15, 15), Vector2i(15, 15))
	game.select_subtype(Defs.PowerTool.CABLE)
	game.build(Vector2i(15, 14), Vector2i(12, 9))
	check(wf.power_state[wf.idx(Vector2i(12, 9))] == 1, "wall light powered")
	check(wf.light[wf.idx(Vector2i(12, 11))] > 100, "wall light lights the floor in front of it")
	check(wf.light[wf.idx(Vector2i(12, 8))] < 60, "but not the other side of the wall")
	game.select_tool(T.ERASE)
	game.select_subtype(game.Erase.STRUCTURES)
	game.build(Vector2i(12, 9), Vector2i(12, 9))
	check(wf.objects[wf.idx(Vector2i(12, 9))] == 0, "erasing the wall removes its light")

	print("Personnel:")
	game.set_facility(Facility.new(), 100000)
	var pf: Facility = game.facility
	var st: Staff = game.staff
	st.random_events = false
	# Corridor y=20..22 from x=10..30, a lab above (keycard door) and a D-class cell below (security door)
	game.select_tool(T.FLOOR)
	game.select_subtype(Defs.Floor.CONCRETE)
	game.build(Vector2i(10, 20), Vector2i(30, 22))
	game.select_subtype(Defs.Floor.TILE)
	game.build(Vector2i(12, 14), Vector2i(17, 18))
	game.select_subtype(Defs.Floor.CONCRETE)
	game.build(Vector2i(20, 24), Vector2i(23, 27))
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.CONCRETE)
	game.build(Vector2i(11, 13), Vector2i(18, 19))
	game.build(Vector2i(19, 23), Vector2i(24, 28))
	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.KEYCARD)
	game.build(Vector2i(14, 19), Vector2i(14, 19))
	game.select_subtype(Defs.Door.SECURITY)
	game.build(Vector2i(21, 23), Vector2i(21, 23))
	game.select_tool(T.ZONE)
	game.select_subtype(Defs.Zone.LAB)
	game.build(Vector2i(12, 14), Vector2i(17, 18))
	game.select_subtype(Defs.Zone.DCLASS)
	game.build(Vector2i(20, 24), Vector2i(23, 27))
	game.select_tool(T.FURNITURE)
	game.select_subtype(Defs.Furn.LAB_BENCH)
	game.build(Vector2i(12, 14), Vector2i(12, 14))
	game.select_subtype(Defs.Furn.BED)
	game.build(Vector2i(20, 24), Vector2i(20, 24))
	check(st.count() == 0, "no personnel at start")
	var guard := st.spawn(Defs.Role.GUARD, 0, Vector2i(25, 21))
	var dboy := st.spawn(Defs.Role.DCLASS, 0, Vector2i(22, 26))
	var doc := st.spawn(Defs.Role.RESEARCHER, 0, Vector2i(12, 21))
	check(guard != null and dboy != null and doc != null, "spawned a guard, a D-class and a researcher")
	check(st.spawn(Defs.Role.JANITOR, 0, Vector2i(11, 13)) != null, "spawning on a wall moves to the nearest free tile")
	check(st.count() == 4 and st.count(Defs.Role.JANITOR) == 1, "counts by role")
	var clerk := st.spawn(Defs.Role.EMPLOYEE, 0, Vector2i(28, 22))
	check(clerk != null and clerk.name.length() > 3, "spawned an employee (%s)" % (clerk.name if clerk else ""))
	check(st.find_path(clerk, Vector2i(22, 25)).is_empty(), "employees cannot open heavy security doors")
	st.remove(clerk)
	# Doors have no power yet: nobody gets through
	check(st.find_path(guard, Vector2i(22, 25)).is_empty(), "unpowered door blocks even guards")
	game.select_tool(T.POWER)
	game.select_subtype(Defs.PowerTool.GENERATOR)
	game.build(Vector2i(27, 20), Vector2i(27, 20))
	game.select_subtype(Defs.PowerTool.CABLE)
	game.build(Vector2i(27, 22), Vector2i(14, 19))
	game.build(Vector2i(21, 22), Vector2i(21, 23))
	check(pf.power_state[pf.idx(Vector2i(14, 19))] == 1 and pf.power_state[pf.idx(Vector2i(21, 23))] == 1, "doors powered")
	check(not st.find_path(guard, Vector2i(22, 25)).is_empty(), "guard can path into the D-class cell")
	check(st.find_path(dboy, Vector2i(25, 21)).is_empty(), "D-class cannot leave through the security door")
	check(not st.find_path(doc, Vector2i(15, 16)).is_empty(), "researcher can open the keycard lab door")
	check(st.find_path(doc, Vector2i(22, 25)).is_empty(), "researcher cannot open a heavy security door")
	# Run the simulation for a while
	guard.path = st.find_path(guard, Vector2i(22, 25))
	var saw_open := false
	for _i in 900:
		st._process(1.0 / 30.0)
		if float(st._door_open.get(0, {}).get(pf.idx(Vector2i(21, 23)), 0.0)) > 0.7:
			saw_open = true
	check(saw_open, "the security door slid open for the guard")
	var in_cell := pf.room_for_cell(dboy.cell())
	check(not in_cell.is_empty() and int(in_cell["zone"]) == Defs.Zone.DCLASS, "D-class stays in the cell (%s)" % dboy.activity)
	var r_room := pf.room_for_cell(doc.cell())
	check(not r_room.is_empty() and int(r_room["zone"]) == Defs.Zone.LAB, "researcher went to work in the lab (%s)" % doc.activity)
	var saved_people := st.to_list()
	st.reset()
	check(st.count() == 0, "reset clears personnel")
	st.load_list(saved_people)
	check(st.count() == 4 and st.people[0].name == saved_people[0]["name"], "personnel survive save/load")
	game.select_tool(T.WALL)
	game.build(Vector2i(25, 21), Vector2i(25, 21))
	for _i in 5:
		st._process(1.0 / 30.0)
	for pp in st.people:
		check(pf.walls[pf.idx(pp.cell())] == 0, "%s is not stuck inside a wall" % pp.name)

	print("Guards, dirt, research:")
	st.reset()
	var gd2 := st.spawn(Defs.Role.GUARD, 0, Vector2i(12, 21))
	var dc := st.spawn(Defs.Role.DCLASS, 0, Vector2i(20, 21))
	st.go_rogue(dc)
	check(dc.rogue, "D-Class went rogue")
	check(not st.find_path(dc, Vector2i(15, 16)).is_empty(), "rogue D-Class can force doors")
	for _i in 1200:
		st._process(1.0 / 30.0)
	check(st.count(Defs.Role.DCLASS) == 0, "guard shot the escaping D-Class (%s)" % gd2.activity)
	st.reset()
	var jan := st.spawn(Defs.Role.JANITOR, 0, Vector2i(12, 21))
	var dirty_i := pf.idx(Vector2i(18, 21))
	st.dirt[0] = {dirty_i: 0.9}
	for _i in 900:
		st._process(1.0 / 30.0)
	check(float(st.dirt[0].get(dirty_i, 0.0)) < 0.3, "janitor cleaned the dirty floor (%s)" % jan.activity)
	var rs: Research = game.research
	rs.load_dict({})
	check(rs.deliver(), "an unknown anomaly was delivered")
	check(rs.display_name(0).begins_with("Unknown"), "its file starts redacted")
	check(rs.test_blocker(0, Research.Test.OBSERVE) != "", "tests need a researcher")
	st.spawn(Defs.Role.RESEARCHER, 0, Vector2i(14, 21))
	check(rs.start_test(0, Research.Test.OBSERVE), "observation test started")
	for _i in 60:
		rs._process(1.0)
	check((rs.held[0]["known"] as Array).has(Research.Test.OBSERVE), "observation revealed a fact")
	check(rs.test_blocker(0, Research.Test.EXPOSURE) != "", "exposure needs a D-Class")
	st.spawn(Defs.Role.DCLASS, 0, Vector2i(22, 25))
	check(rs.start_test(0, Research.Test.EXPOSURE), "exposure test started")
	for _i in 60:
		rs._process(1.0)
	check(rs.display_name(0).begins_with("SCP-"), "two tests reveal the designation (%s)" % rs.display_name(0))
	check(rs.project_blocker("box106") != "" or rs.documented("106"), "SCP-106 box locked until 106 is documented")
	st.spawn(Defs.Role.EMPLOYEE, 0, Vector2i(16, 21))
	check(rs.start_project("generators"), "generator project started")
	rs.project_points["generators"] = 119.9
	rs._process(1.0)
	check(rs.is_done("generators") and Defs.generator_output() == 60, "high-output generators give 60 power")
	var rsave := rs.to_dict()
	rs.load_dict({})
	rs.load_dict(rsave)
	check(rs.is_done("generators") and rs.held.size() == 1, "research survives save/load")
	rs.load_dict({})
	rs.reapply()
	check(Defs.generator_output() == 40, "bonus cleared for a new game")
	st.reset()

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

	print("Build preview card:")
	game.select_tool(T.WALL)
	check(game.hud.preview_visible(), "wall tool shows the preview card")
	game.select_tool(T.FURNITURE)
	check(game.hud.preview_visible(), "furniture tool shows the preview card")
	game.select_tool(T.ERASE)
	check(not game.hud.preview_visible(), "erase tool has no preview")
	game.select_tool(T.INSPECT)
	var pvf := BuildPreview._build("furniture", Defs.Furn.COMPUTER, 1)
	var pc := 0
	for i in pvf.furniture.size():
		if pvf.furniture[i] != 0 and pvf.furniture[i] != Defs.FURN_PART:
			pc += 1
			check(pvf.power_state[i] == 1, "preview computer is powered")
	check(pc == 1, "preview has exactly one item")
	check(BuildPreview._build("door", Defs.Door.CONTAINMENT, 0).doors.count(Defs.Door.CONTAINMENT) == 3, "preview gate is 3 wide")

	print("Clock, speed and economy:")
	game.set_sim_speed(0.0)
	var t0: float = game.day_time
	game._process(1.0)
	check(game.day_time == t0, "paused clock does not move")
	game.toggle_pause()
	check(game.sim_speed == 1.0, "unpause restores speed")
	game._step_speed(1)
	check(game.sim_speed == 2.0, "speed up")
	game.set_sim_speed(1.0)
	var d0: int = game.day
	game.day_time = 0.999
	var m_before: int = game.money
	game._advance_clock(Defs.DAY_SECONDS * 0.01)
	check(game.day == d0 + 1, "a new day starts at midnight")
	check(game.money == m_before + int(game.last_report["net"]), "daily grant minus wages applied")
	st.reset()
	game.money = 100000
	var hired: Person = game.hire(Defs.Role.JANITOR)
	check(hired != null and st.count(Defs.Role.JANITOR) == 1, "hire a janitor")
	check(game.money == 100000 - int(Defs.ROLES[Defs.Role.JANITOR]["hire"]), "hire cost charged")
	check(game.wages_per_day() == int(Defs.ROLES[Defs.Role.JANITOR]["salary"]), "wages counted")
	game.dismiss(Defs.Role.JANITOR)
	check(st.count() == 0, "dismiss")
	game.money = 0
	check(game.hire(Defs.Role.GUARD) == null, "can't hire without funds")
	st.reset()

	print("Needs: hunger, sleep, night:")
	st.reset()
	var np: Person = Person.make(900, Defs.Role.EMPLOYEE, 0, Vector2i(1, 1), RandomNumberGenerator.new())
	np.hunger = 1.0
	np.energy = 1.0
	st._update_needs(np, Defs.DAY_SECONDS / 3.0)
	check(np.hunger < 0.5 and np.hunger > 0.0, "hunger drops over the day (%.2f)" % np.hunger)
	check(np.energy < 1.0 and np.energy > 0.5, "energy drops over the day (%.2f)" % np.energy)
	np.hunger = 0.05
	np.energy = 0.05
	check(np.efficiency() < 0.3, "starving, exhausted staff work slowly")
	np.activity = "Having a meal"
	st._update_needs(np, 20.0)
	check(np.hunger > 0.9, "eating fills them up")
	np.activity = "Sleeping"
	st._update_needs(np, 40.0)
	check(np.energy > 0.9, "sleeping restores energy")
	var ndc: Person = Person.make(901, Defs.Role.DCLASS, 0, Vector2i(1, 1), RandomNumberGenerator.new())
	ndc.hunger = 0.5
	st._update_needs(ndc, 100.0)
	check(ndc.hunger == 0.5, "D-Class are fed by the Foundation")
	game.day_time = 23.0 / 24.0
	check(game.is_night() and game.daylight() < 0.5, "night time")
	game.day_time = 12.0 / 24.0
	check(not game.is_night() and game.daylight() == 1.0, "midday")

	print("Menus instantiate:")
	for scene_path in ["res://scenes/main_menu.tscn", "res://scenes/new_game.tscn", "res://scenes/boot.tscn"]:
		var sc: Node = load(scene_path).instantiate()
		root.add_child(sc)
		check(sc.is_inside_tree(), scene_path)
		sc.queue_free()


func _example_site() -> void:
	print("Example site:")
	var gs: Node = root.get_node("GameState")
	gs.pending_new = {"location": ExampleSite.LOCATION, "name": ExampleSite.NAME, "seed": ExampleSite.SEED, "example": true}
	var g: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(g)
	await process_frame
	check(g.site_name == ExampleSite.NAME, "example site named")
	check(g.money == ExampleSite.START_FUNDS, "example site funds")
	check(g.staff.count() >= 10, "example site staffed (%d)" % g.staff.count())
	check(g.staff.count(Defs.Role.DCLASS) >= 5, "a D-Class in every D-Class cell (%d)" % g.staff.count(Defs.Role.DCLASS))
	check(g.research.held.size() >= 1, "anomalies on site (%d)" % g.research.held.size())
	var rooms_ok: int = g.operational_rooms()
	check(rooms_ok >= 40, "example rooms operational (%d)" % rooms_ok)
	var problem_rooms := 0
	for f: Facility in g.levels:
		for room: Dictionary in f.rooms:
			if not (room["issues"] as Array).is_empty():
				problem_rooms += 1
	check(problem_rooms == 0, "every room on the example site works (%d with issues)" % problem_rooms)
	check(g.research.held.size() >= 6, "anomalies in most cells (%d)" % g.research.held.size())
	var furn := 0
	for f: Facility in g.levels:
		for v in f.furniture:
			if v != 0 and v != Defs.FURN_PART:
				furn += 1
	check(furn >= 30, "example site furnished (%d)" % furn)
	check(int(PowerGrid.last_summary.get("unpowered", 1)) == 0, "everything powered")
	check(g.grant_per_day()["total"] > g.wages_per_day(), "example site turns a profit")

	print("Containment and breaches:")
	var cont: Containment = g.containment
	var idx_of := func(id: String) -> int:
		for i in Research.ANOMALIES.size():
			if Research.ANOMALIES[i]["id"] == id:
				return i
		return -1
	g.staff.random_events = false
	g.research.held = [{"idx": idx_of.call("049"), "known": []}, {"idx": idx_of.call("173"), "known": []}]
	cont.entities.clear()
	cont.sync()
	check(cont.entities.size() == 2 and cont.entities[0]["state"] == "contained" and cont.entities[1]["state"] == "contained",
		"anomalies placed in their cells")
	check(cont.cell_risk(cont.entities[0]) > 0.0, "cell risk computed")
	check(cont.start_breach(0), "049 breaches")
	check(cont.breach_active() and g.hud.breach_visible(), "breach alarm shown")
	var before: int = g.staff.count()
	var steps := 0
	while cont.entities[0]["state"] == "breach" and steps < 1500:
		g.staff._process(0.05)
		cont._process(0.05)
		steps += 1
	check(cont.entities[0]["state"] == "contained", "049 put back (guards or MTF) after %d steps, %d dead" % [steps, before - g.staff.count()])
	check(not g.hud.breach_visible(), "alarm cleared")
	var m0: int = g.money
	cont.start_breach(1)
	cont.entities[1]["mtf"] = 0.2
	cont._process(0.5)
	check(cont.entities[1]["state"] == "contained" and g.money == m0 - Containment.MTF_COST, "MTF recontains 173 for a fee")
	check(not cont.damage(cont.entities[1], 5), "bullets do nothing to 173")
	cont.set_lockdown(true)
	var f0: Facility = g.levels[0]
	var door_i := f0.doors.find(Defs.Door.STANDARD)
	if door_i < 0:
		door_i = f0.doors.find(Defs.Door.KEYCARD)
	var dc := Vector2i(door_i % f0.width, door_i / f0.width)
	check(not g.staff.walkable(f0, dc, Defs.Role.RESEARCHER) and g.staff.walkable(f0, dc, Defs.Role.GUARD),
		"lockdown seals doors for everyone but guards")
	cont.set_lockdown(false)
	check(g.staff.walkable(f0, dc, Defs.Role.RESEARCHER), "lockdown lifted")

	print("New anomalies:")
	g.research.held = [{"idx": idx_of.call("682"), "known": []}, {"idx": idx_of.call("529"), "known": []}]
	cont.entities.clear()
	cont.sync()
	check(cont.entities[0]["state"] == "contained" and cont.entities[1]["state"] == "contained", "682 and 529 contained")
	check(not cont.start_breach(1), "529 never breaches")
	check(cont.start_breach(0), "682 breaches")
	cont.damage(cont.entities[0], 20)
	var hp0 := int(cont.entities[0]["hp"])
	for i in 200:
		cont._update_breach(cont.entities[0], 0.05)
	check(int(cont.entities[0]["hp"]) > hp0 or cont.entities[0]["state"] != "breach", "682 heals while loose (%d -> %d)" % [hp0, int(cont.entities[0]["hp"])])
	var shots := 0
	while cont.entities[0]["state"] == "breach" and shots < 200:
		cont.damage(cont.entities[0], 2)
		shots += 1
	check(cont.entities[0]["state"] == "contained", "sustained fire drives 682 back (%d shots)" % shots)
	check(ResourceLoader.exists("res://assets/anomalies/682.png") and ResourceLoader.exists("res://assets/anomalies/529.png"),
		"682 and 529 sprites exist")

	print("O5 directives:")
	var dirs: Directives = g.directives
	check(dirs.active().size() == Directives.ACTIVE, "three directives open")
	check(dirs.done.size() >= 3, "ready-made site starts with its easy directives done (%d)" % dirs.done.size())
	var m1: int = g.money
	var rep0 := dirs.repelled
	cont.start_breach(0)
	cont.recontain(0, false)
	check(dirs.repelled == rep0 + 1, "security recontainment counted")
	dirs.load_dict({})
	dirs.on_day_end()
	dirs.on_day_end()
	check(dirs.clean_days == 2, "two clean days in a row")
	dirs.on_death()
	dirs.on_day_end()
	check(dirs.clean_days == 0, "a death resets the clean streak")
	check(not dirs.done.is_empty() and g.money > m1, "directives pay out when met (+%s)" % (g.money - m1))
	var dd := dirs.to_dict()
	dirs.load_dict(dd)
	check(dirs.done.size() == (dd["done"] as Array).size(), "directives save and load")

	print("Site events:")
	var ev: SiteEvents = g.events
	var out0 := Defs.generator_output()
	ev.start("brownout")
	check(Defs.generator_output() < out0, "brownout halves generator output (%d -> %d)" % [out0, Defs.generator_output()])
	ev.running[0]["left"] = 0.01
	ev._process(1.0)
	check(Defs.generator_output() == out0 and not ev.is_running("brownout"), "power back after the brownout")
	var rogue0 := 0
	for p: Person in g.staff.people:
		rogue0 += int(p.rogue)
	ev.start("riot")
	var rogue1 := 0
	for p: Person in g.staff.people:
		rogue1 += int(p.rogue)
	check(rogue1 >= rogue0 + 2, "riot: D-Class go rogue (%d)" % (rogue1 - rogue0))
	for p: Person in g.staff.people:
		p.rogue = false
	var m2: int = g.money
	ev.start("inspection")
	ev.running[0]["left"] = 0.01
	ev._process(1.0)
	check(g.money >= m2 + SiteEvents.INSPECTION_BONUS and dirs.inspections == 1, "clean inspection pays a bonus")
	m2 = g.money
	ev.start("inspection")
	cont.start_breach(0)
	check(g.money == m2 - SiteEvents.INSPECTION_FINE, "a breach during an inspection is fined")
	cont.recontain(0, false)
	ev.running.clear()
	var n0: int = g.staff.count()
	ev.start("transfer")
	check(g.staff.count() == n0 + 1, "staff transfer arrives")
	m2 = g.money
	ev.start("surplus")
	check(g.money > m2, "budget surplus paid")
	ev.start("food")
	var hungry := 0
	for p: Person in g.staff.people:
		if p.role != Defs.Role.DCLASS and p.hunger < 0.25:
			hungry += 1
	check(hungry >= 3, "cafeteria incident makes staff hungry (%d)" % hungry)
	check(not ev.possible().is_empty(), "events possible on the example site")
	var ed := ev.to_dict()
	ev.load_dict(ed)
	check(ev.next == float(ed["next"]), "events save and load")
	g.queue_free()
	await process_frame


func _modules() -> void:
	print("Modules:")
	var gs: Node = root.get_node("GameState")
	gs.pending_new = {"location": "nevada", "name": "Mod", "seed": 7}
	var g: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(g)
	await process_frame
	g.money = 10000000
	g.set_level(1)
	var allowed := ["No powered personnel lift to the surface", "Needs a powered freight lift to bring anomalies down",
		"Door has no power (connect a cable to a generator)", "Too dark: needs powered lamps"]
	var x := 3
	var y := 4
	var all_ok := true
	for id: int in Modules.ORDER:
		for rot in 4:
			g.select_tool(g.Tool.MODULE)
			g.select_subtype(id)
			g.furn_rot = rot
			var sz := Modules.size(id, rot)
			if x + sz.x + 2 >= g.facility.width:
				x = 3
				y += 12
			var cur := Vector2i(x, y) + sz / 2
			var m0: int = g.money
			var built: bool = g.build(cur, cur)
			var room: Dictionary = g.facility.room_for_cell(Vector2i(x, y) + Vector2i(1, 1))
			var bad: Array = (room.get("issues", ["no room"]) as Array).filter(func(i: String) -> bool: return not allowed.has(i))
			if not built or room.is_empty() or not bad.is_empty() or g.money >= m0:
				all_ok = false
				print("    %s rot %d: built %s issues %s" % [Modules.MODULES[id]["name"], rot, built, bad])
			x += sz.x + 3
	check(all_ok, "every module builds a valid room at every rotation")
	# Power: a Generator Room's stub cabled to a Lab's stub powers the lab
	g.set_level(0)
	var base := Vector2i(20, 20)
	g.select_tool(g.Tool.ERASE)
	g.select_subtype(g.Erase.TERRAIN)
	g.build(base - Vector2i(2, 2), base + Vector2i(24, 14))
	g.select_tool(g.Tool.MODULE)
	g.furn_rot = 0
	g.select_subtype(Modules.GENERATOR)
	check(g.build(base + Vector2i(3, 3), base + Vector2i(3, 3)), "generator room placed")
	g.select_subtype(Modules.LAB)
	check(g.build(base + Vector2i(14, 3), base + Vector2i(14, 3)), "lab placed")
	var gen_o: Vector2i = base + Vector2i(3, 3) - Modules.size(Modules.GENERATOR, 0) / 2
	var lab_o: Vector2i = base + Vector2i(14, 3) - Modules.size(Modules.LAB, 0) / 2
	g.select_tool(g.Tool.POWER)
	g.select_subtype(Defs.PowerTool.CABLE)
	g.build(gen_o + Vector2i(2, 6), lab_o + Vector2i(3, 7))
	var lab: Dictionary = g.facility.room_for_cell(lab_o + Vector2i(2, 2))
	var lab_issues: Array = lab["issues"]
	check(not lab_issues.has("Door has no power (connect a cable to a generator)") and not lab_issues.has("Too dark: needs powered lamps"),
		"lab powered and lit through the module stubs %s" % [lab_issues])
	# Every module with powered furniture reaches all of it from its own stub
	var mods_ok := true
	for id: int in Modules.ORDER:
		var tf := Facility.new(24, 24)
		tf.depth = 1
		tf.terrain.fill(Defs.Terrain.OPEN)
		var stub := Modules.apply_raw(tf, id, Vector2i(4, 4))
		if stub.x < 0:
			continue
		var gen := stub + Vector2i(1, 1)
		var objs := tf.objects
		objs[tf.idx(gen)] = Defs.Obj.GENERATOR
		for d in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			objs[tf.idx(gen + d)] = Defs.Obj.GEN_PART
		tf.objects = objs
		var cab := tf.cables
		cab[tf.idx(stub + Vector2i(1, 0))] = 1
		tf.cables = cab
		PowerGrid.compute([tf])
		if int(PowerGrid.last_summary.get("unpowered", 0)) != 0:
			mods_ok = false
			print("    unpowered devices in ", Modules.MODULES[id]["name"])
	check(mods_ok, "module cables reach every lamp, door and device")
	g.undo()
	g.undo()
	check(g.facility.room_for_cell(lab_o + Vector2i(2, 2)).is_empty(), "undo removes a whole module")
	g.queue_free()
	await process_frame


func _loading() -> void:
	print("Loading screen:")
	var ls := LoadingScreen.new()
	ls.target = "res://scenes/main_menu.tscn"
	ls.screen_id = "096"
	root.add_child(ls)
	for k in 40:
		await create_timer(0.1).timeout
		if ls._ready_to_go:
			break
	check(ls._ready_to_go and ls._progress == 1.0 and ls._percent.text == "LOADING - 100 %", "loads, shows 100 percent and waits for a key")
	check(ls._packed != null, "scene ready to switch to")
	ls.set_process(false)
	ls.set_process_input(false)
	ls.queue_free()
	await process_frame
