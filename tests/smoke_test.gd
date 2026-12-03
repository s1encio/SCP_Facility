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
	check(int(PowerGrid.last_summary["demand"]) == Defs.LIFTS[Defs.LIFT_PERSONNEL]["power"] + 1 + Defs.lamp_power,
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
	var clerk := st.spawn(Defs.Role.JANITOR, 0, Vector2i(28, 22))
	check(clerk != null and clerk.name.length() > 3, "spawned a janitor (%s)" % (clerk.name if clerk else ""))
	check(st.find_path(clerk, Vector2i(22, 25)).is_empty(), "janitors cannot open heavy security doors")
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
	check(st.count(Defs.Role.DCLASS) == 0 or not dc.rogue, "guard stopped the escaping D-Class: shot dead or wounded and subdued (%s)" % gd2.activity)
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
	check(rs.project_blocker("megagen") != "", "mega generator needs the generator project first")
	check(rs.start_project("generators"), "generator project started (no staff needed)")
	rs._process(1.0)
	check(float(rs.project_points["generators"]) > 0.0 and rs.project_time_left() < 60.0, "research progresses on its own")
	rs.project_points["generators"] = 59.9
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

	print("Medical:")
	st.reset()
	var mrng := RandomNumberGenerator.new()
	mrng.seed = 7
	var mp: Person = Person.make(900, Defs.Role.GUARD, 0, Vector2i(1, 1), mrng)
	check(Medical.moving(mp) == 1.0 and Medical.manipulation(mp) == 1.0 and Medical.condition(mp) == "Healthy", "healthy guard")
	Medical.injure(mp, "l_femur", "fracture", 0.7, mrng)
	check(Medical.moving(mp) < 0.6, "broken leg slows them down (%.2f)" % Medical.moving(mp))
	Medical.injure(mp, "r_forearm", "fracture", 0.7, mrng)
	check(Medical.manipulation(mp) < 0.7, "broken arm weakens their hands (%.2f)" % Medical.manipulation(mp))
	check(st._accuracy(mp, 0.7) < 0.6, "and spoils their aim")
	check(Medical.needs_treatment(mp), "needs a doctor")
	Medical.tick(mp, 600.0, false, mrng)
	check(not Medical.has_fracture(mp, "l_femur").is_empty(), "untreated fractures don't heal")
	for inj: Dictionary in mp.injuries:
		Medical.treat(inj, false)
	var mv_set := Medical.moving(mp)
	check(mv_set > 0.4 and not Medical.needs_treatment(mp), "a set bone works better (%.2f)" % mv_set)
	Medical.tick(mp, 500.0, true, mrng)
	check(mp.injuries.is_empty() and Medical.moving(mp) > 0.95, "treated fractures heal, faster in a medical bed")
	var bl: Person = Person.make(901, Defs.Role.RESEARCHER, 0, Vector2i(1, 1), mrng)
	Medical.injure(bl, "ribs", "gunshot", 0.9, mrng)
	check(Medical.bleeding(bl) > 0.0, "gunshot wounds bleed")
	var died := false
	for k in 120:
		if Medical.tick(bl, 1.0, false, mrng):
			died = true
			break
	check(died or bl.is_downed(), "bleeding out leaves them down or dead (blood %.2f)" % bl.blood)
	var dd := bl.to_dict()
	var bl2 := Person.from_dict(dd)
	check(bl2.injuries.size() == bl.injuries.size() and is_equal_approx(bl2.blood, bl.blood), "injuries saved and loaded")
	check(XRayView.spot("l_femur").x > 150.0 and XRayView.spot("r_femur").x < 150.0, "x-ray is drawn front-on (patient's left on the right)")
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
		g.mtf._process(0.05)
		steps += 1
	check(cont.entities[0]["state"] == "contained", "049 put back (guards or MTF) after %d steps, %d dead" % [steps, before - g.staff.count()])
	check(not g.hud.breach_visible(), "alarm cleared")
	var m0: int = g.money
	cont.start_breach(1)
	cont.recontain(1, true)
	check(cont.entities[1]["state"] == "contained" and g.money == m0 - Containment.MTF_COST, "MTF Epsilon-11 recontains the unknown 173 for a fee")
	cont.start_breach(1)
	check(not cont.damage(cont.entities[1], 5), "bullets do nothing to 173")
	cont.recontain(1, true)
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
	g.research.held = [{"idx": idx_of.call("049"), "known": []}, {"idx": idx_of.call("529"), "known": []}]
	cont.entities.clear()
	cont.sync()
	check(cont.entities[0]["state"] == "contained" and cont.entities[1]["state"] == "contained", "049 and 529 contained")
	check(not cont.start_breach(1), "529 never breaches")
	check(ResourceLoader.exists("res://assets/anomalies/529.png") and not ResourceLoader.exists("res://assets/anomalies/682.png"),
		"529 sprite exists, 682 is gone")
	var ids: Array = []
	for a: Dictionary in Research.ANOMALIES:
		ids.append(a["id"])
	check(not ids.has("682"), "SCP-682 removed from the game")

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
	var ddict := dirs.to_dict()
	dirs.load_dict(ddict)
	check(dirs.done.size() == (ddict["done"] as Array).size(), "directives save and load")

	print("Malfunctions and engineers:")
	var mt: Maintenance = g.maintenance
	var eng: Person = null
	for p: Person in g.staff.people:
		if p.role == Defs.Role.ENGINEER and p.level == 0:
			eng = p
	check(eng != null, "the example site has an engineer on the surface")
	# The nearest door to the engineer jams
	var fl0: Facility = g.levels[0]
	var jd := -1
	var jdd := INF
	for i in fl0.doors.size():
		if fl0.doors[i] != 0 and fl0.doors[i] != Defs.Door.CONTAINMENT:
			var dc2 := Vector2i(i % fl0.width, i / fl0.width)
			if dc2.distance_to(eng.cell()) < jdd:
				jdd = dc2.distance_to(eng.cell())
				jd = i
	check(mt.break_device(0, jd, "door"), "a door jams")
	var jc := Vector2i(jd % fl0.width, jd / fl0.width)
	check(not g.staff.walkable(fl0, jc, Defs.Role.GUARD), "nobody gets through a jammed door")
	check(mt.jobs().size() == 1, "repair job listed")
	var steps2 := 0
	while mt.is_broken(0, jd) and steps2 < 2500:
		g.staff._process(0.1)
		mt._process(0.1)
		steps2 += 1
	check(not mt.is_broken(0, jd), "an engineer repaired the door (%.0f s)" % (steps2 * 0.1))
	check(g.staff.walkable(fl0, jc, Defs.Role.GUARD), "door works again")
	var sup0 := int(PowerGrid.last_summary.get("supply", 0))
	var gen_i := -1
	for i in fl0.objects.size():
		if Defs.is_gen_anchor(int(fl0.objects[i])):
			gen_i = i
			break
	mt.break_device(0, gen_i, "generator")
	check(int(PowerGrid.last_summary.get("supply", 0)) < sup0, "a broken generator produces nothing")
	mt.repair(0, gen_i)
	check(int(PowerGrid.last_summary.get("supply", 0)) == sup0, "repaired generator back on")
	var msave := mt.to_dict()
	mt.load_dict(msave)
	check(mt.count() == 0, "maintenance saves and loads")

	print("Doctors:")
	var patient: Person = null
	var docs := 0
	for p: Person in g.staff.people:
		if p.role == Defs.Role.DOCTOR and p.level == 0:
			docs += 1
		if patient == null and p.role == Defs.Role.RESEARCHER and p.level == 0:
			patient = p
	check(docs >= 1 and patient != null, "a doctor and a researcher on the surface")
	var hrng := RandomNumberGenerator.new()
	hrng.seed = 3
	Medical.injure(patient, "l_femur", "fracture", 0.6, hrng)
	Medical.injure(patient, "r_humerus", "laceration", 0.5, hrng)
	var steps3 := 0
	while Medical.needs_treatment(patient) and g.staff.people.has(patient) and steps3 < 3000:
		g.staff._process(0.1)
		steps3 += 1
	check(g.staff.people.has(patient) and not Medical.needs_treatment(patient), "a doctor treated the researcher (%.0f s)" % (steps3 * 0.1))
	check(not Medical.has_fracture(patient, "l_femur").is_empty() and Medical.has_fracture(patient, "l_femur")["treated"],
		"the broken leg was set")
	var dpat: Person = g.staff.random_of(Defs.Role.DCLASS)
	Medical.injure(dpat, "ribs", "bruise", 0.9, hrng)
	g.treat_dclass = false
	check(not g.staff._treatable(dpat), "D-Class not treated when switched off")
	g.treat_dclass = true
	check(g.staff._treatable(dpat), "D-Class treated when allowed")
	dpat.injuries.clear()
	var fresh: Person = g.staff.random_of(Defs.Role.GUARD)
	fresh.blood = 0.3
	check(fresh.is_downed() or Medical.consciousness(fresh) < 0.5, "heavy blood loss knocks them out")
	fresh.blood = 1.0
	g.medical_panel.show_person(patient)
	check(g.medical_panel.visible and g.medical_panel._xray.person == patient, "medical file opens with the x-ray")
	g.medical_panel.visible = false

	print("Mega generator:")
	check(g._raw_subtype_options(g.Tool.POWER).filter(func(o: Dictionary) -> bool: return int(o["id"]) == Defs.PowerTool.MEGA_GENERATOR).is_empty(),
		"mega generator locked before research")
	g.research.done.append("generators")
	g.research.done.append("megagen")
	g.research.reapply()
	check(not g._raw_subtype_options(g.Tool.POWER).filter(func(o: Dictionary) -> bool: return int(o["id"]) == Defs.PowerTool.MEGA_GENERATOR).is_empty(),
		"mega generator unlocked by research")
	check(Defs.gen_output(Defs.Obj.MEGA_GEN) == 3 * Defs.gen_output(Defs.Obj.GENERATOR), "mega generator gives three times the power")
	var mplan: Dictionary = g._plan_generator(ExampleSite.center(g) + Vector2i(-34, 22), Defs.Obj.MEGA_GEN)
	check((mplan["changes"] as Array).size() == 9 or (mplan["blocked"] as Array).size() > 0, "mega generator is 3x3")
	g.research.done.erase("generators")
	g.research.done.erase("megagen")
	g.research.reapply()

	print("Foundations:")
	g.set_level(0)
	var ff: Facility = g.levels[0]
	var fo := Vector2i(-1, -1)
	for y in range(2, ff.height - 9):
		for x in range(2, ff.width - 11):
			var ok := true
			for dy in 7:
				for dx in 9:
					var q := Vector2i(x + dx, y + dy)
					if ff.floors[ff.idx(q)] != 0 or ff.is_blocked(q) or ff.lifts[ff.idx(q)] != 0 or ff.objects[ff.idx(q)] != 0 \
							or ff.cables[ff.idx(q)] != 0:
						ok = false
						break
				if not ok:
					break
			if ok:
				fo = Vector2i(x, y)
				break
		if fo.x >= 0:
			break
	check(fo.x >= 0, "found open ground for a foundation")
	if fo.x >= 0:
		g.money = 1000000
		g.select_tool(g.Tool.FOUNDATION)
		g.select_subtype(1)
		var fp: Dictionary = g.plan_action(fo, fo + Vector2i(8, 6))
		check(int(fp["cost"]) > 0 and (fp["blocked"] as Array).is_empty(), "foundation plan costs money ($%d)" % int(fp["cost"]))
		check(g.build(fo, fo + Vector2i(8, 6)), "foundation builds")
		var edge_ok := true
		var inside_ok := true
		for dy in 7:
			for dx in 9:
				var q := fo + Vector2i(dx, dy)
				var on_edge := dx == 0 or dx == 8 or dy == 0 or dy == 6
				if on_edge and int(ff.walls[ff.idx(q)]) != Defs.Wall.BRICK:
					edge_ok = false
				if not on_edge and (int(ff.walls[ff.idx(q)]) != 0 or int(ff.floors[ff.idx(q)]) != Defs.Floor.CONCRETE):
					inside_ok = false
		check(edge_ok and inside_ok, "brick building: brick walls round the edge, concrete floor inside")
		g.undo()
		check(int(ff.walls[ff.idx(fo)]) == 0 and int(ff.floors[ff.idx(fo + Vector2i(3, 3))]) == 0, "foundation undoes in one step")
		g.select_tool(g.Tool.INSPECT)

	print("Research tree:")
	var rsch: Research = g.research
	var pids := {}
	for p: Dictionary in Research.PROJECTS:
		pids[p["id"]] = p
	var tree_ok := true
	for p: Dictionary in Research.PROJECTS:
		if not Research.BRANCHES.has(p["branch"]) or not p.has("col") or not p.has("lane"):
			tree_ok = false
		for a: String in p.get("after", []):
			# Every prerequisite exists and sits in an earlier column, so lines always run left to right
			if not pids.has(a) or int(pids[a]["col"]) >= int(p["col"]):
				tree_ok = false
				print("  bad prerequisite ", a, " -> ", p["id"])
	check(tree_ok and Research.PROJECTS.size() >= 30, "research tree is well formed (%d projects)" % Research.PROJECTS.size())
	var cross := 0
	for p: Dictionary in Research.PROJECTS:
		for a: String in p.get("after", []):
			cross += int(pids[a]["branch"] != p["branch"])
	check(cross >= 4, "branches feed into each other (%d cross-branch links)" % cross)
	var tv := ResearchTree.new()
	tv.research = rsch
	g.add_child(tv)
	var overlap := false
	var rk: Array = tv._rects.keys()
	for i in rk.size():
		for j in range(i + 1, rk.size()):
			if (tv._rects[rk[i]] as Rect2).grow(2).intersects(tv._rects[rk[j]]):
				overlap = true
	check(not overlap and tv._rects.size() == Research.PROJECTS.size(), "tree view lays every node out without overlaps")
	tv.queue_free()
	check(rsch.missing_prereqs("turbo").size() == 2 and rsch.project_blocker("turbo").begins_with("Requires"),
		"turbo generators wait on two prerequisites")
	check(rsch.dependents("generators").has("megagen") and rsch.dependents("generators").has("led"), "generators lead to two projects")
	# Switching keeps progress
	rsch.start_project("cameras")
	rsch._process(10.0)
	rsch.start_project("fieldmed")
	check(float(rsch.project_points.get("cameras", 0.0)) >= 9.9 and rsch.active_project == "fieldmed", "switching projects keeps progress")
	rsch.cancel_project()
	rsch.project_points.clear()
	# Upgrades of what exists
	rsch.done.append_array(["generators", "megagen", "surge", "maintenance", "toolkits"])
	rsch.reapply()
	var o1 := Defs.generator_output()
	check(rsch.start_project("turbo"), "turbo available once both prerequisites are done")
	rsch.project_points["turbo"] = 1000.0
	rsch._process(0.1)
	check(rsch.is_done("turbo") and Defs.generator_output() == 80 and o1 == 60, "turbocharged generators: 40 -> 60 -> 80 power")
	var d0 := int(PowerGrid.last_summary["demand"])
	rsch.done.append("led")
	rsch.reapply()
	check(Defs.lamp_power == 0 and int(PowerGrid.last_summary["demand"]) < d0, "LED lamps draw no power (%d -> %d)" % [d0, int(PowerGrid.last_summary["demand"])])
	# Emergency lighting: an unpowered lamp still glows
	var lf: Facility = g.levels[0]
	var lamp_i := lf.objects.find(Defs.Obj.LAMP)
	lf.power_state[lamp_i] = 2
	PowerGrid._compute_light(lf)
	var dark := int(lf.light[lamp_i])
	PowerGrid.emergency_light = 0.3
	PowerGrid._compute_light(lf)
	check(dark == 0 and int(lf.light[lamp_i]) > 30, "emergency lighting keeps unpowered lamps glowing (%d)" % lf.light[lamp_i])
	PowerGrid.emergency_light = 0.0
	g._after_change()
	# Medical upgrades
	var pk: Person = g.staff.random_of(Defs.Role.RESEARCHER)
	var pk_inj: Array = pk.injuries.duplicate(true)
	pk.injuries = [{"part": "l_femur", "kind": "fracture", "sev": 0.8, "treated": false, "bleed": 0.0}]
	var pain0 := Medical.pain(pk)
	rsch.done.append("painkillers")
	rsch.reapply()
	check(is_equal_approx(Medical.pain(pk), pain0 * 0.5), "analgesics halve pain")
	pk.injuries = pk_inj
	var gd: Person = g.staff.random_of(Defs.Role.GUARD)
	var gd_inj: Array = gd.injuries.duplicate(true)
	rsch.done.append("armor")
	rsch.reapply()
	var rr := RandomNumberGenerator.new()
	var ai := Medical.injure(gd, "ribs", "bruise", 0.5, rr)
	check(is_equal_approx(float(ai["sev"]), 0.3), "body armour softens hits on guards")
	gd.injuries = gd_inj
	# Economy
	var gr0: int = g.grant_per_day()["total"]
	rsch.done.append("grants")
	check(g.grant_per_day()["total"] == int(round(gr0 * 1.2)), "liaison office: grant +20%")
	var mh: int = g.money
	rsch.done.append("recruiting")
	var hired: Person = g.hire(Defs.Role.JANITOR)
	check(hired != null and mh - g.money == 225, "recruitment pipeline: janitor hire $300 -> $%d" % (mh - g.money))
	# Automatic lockdown and rapid MTF
	rsch.done.append_array(["cameras", "autodoors", "autolockdown", "rapidmtf"])
	g.research.held = [{"idx": idx_of.call("049"), "known": []}, {"idx": idx_of.call("173"), "known": []}]
	cont.entities.clear()
	cont.sync()
	cont.set_lockdown(false)
	cont.start_breach(0)
	check(cont.lockdown and is_equal_approx(float(cont.entities[0]["mtf"]), 42.0), "breach seals the site automatically; MTF due 40% sooner")
	var mm1: int = g.money
	cont.recontain(0, true)
	check(not cont.lockdown and mm1 - g.money == 2600, "lockdown lifts itself after the breach; rapid MTF fee $2600")
	# Tesla Gate: unlocked by research, staff walk through, loose things get zapped
	check(Defs.FURNITURE[Defs.Furn.TESLA]["research"] == "tesla" and Defs.FURNITURE[Defs.Furn.TESLA]["name"] == "Tesla Gate"
		and ResourceLoader.exists("res://assets/furniture/tesla_gate_on_r0.png"), "tesla gate is a research unlock with a sprite")
	var tg: TeslaGates = g.tesla
	var tl: Facility = g.levels[0]
	var gate_c := Vector2i(-1, -1)
	for i in tl.floors.size():
		var c0g := Vector2i(i % tl.width, i / tl.width)
		var ok3 := true
		for k in 3:
			var q := c0g + Vector2i(k, 0)
			if not tl.in_bounds(q) or tl.floors[tl.idx(q)] == 0 or tl.furniture[tl.idx(q)] != 0 or tl.objects[tl.idx(q)] != 0 \
					or tl.doors[tl.idx(q)] != 0 or tl.walls[tl.idx(q)] != 0:
				ok3 = false
		if ok3:
			gate_c = c0g
			break
	tl.furniture[tl.idx(gate_c)] = Defs.Furn.TESLA
	tl.furniture[tl.idx(gate_c + Vector2i(1, 0))] = Defs.FURN_PART
	tl.furniture[tl.idx(gate_c + Vector2i(2, 0))] = Defs.FURN_PART
	tg.invalidate()
	g.staff._grids.clear()
	check(tg.gates(0).size() == 1 and g.staff.walkable(tl, gate_c + Vector2i(1, 0), Defs.Role.RESEARCHER),
		"gate is found on the map and staff can walk through it")
	var gmid := Vector2(gate_c) + Vector2(1.5, 0.5)
	var gate: Dictionary = tg.gates(0)[0]
	var walker: Person = g.staff.random_of(Defs.Role.RESEARCHER)
	var wpos := walker.pos
	var wlvl := walker.level
	walker.level = 0
	walker.pos = gmid
	check(not tg._trigger(0, gate), "staff walking through don't set it off")
	walker.pos = wpos
	walker.level = wlvl
	cont.start_breach(0)
	var e0: Dictionary = cont.entities[0]
	var hp0 := int(e0["hp"])
	e0["level"] = 0
	e0["pos"] = gmid + Vector2(0.3, 0.1)
	check(tg._trigger(0, gate), "a loose anomaly in the gate sets it off")
	check(int(e0["hp"]) == hp0 - TeslaGates.DAMAGE and float(e0["stun"]) > 0.0, "the discharge hurts and pins 049")
	var pos0: Vector2 = e0["pos"]
	cont._process(0.5)
	check(Vector2(e0["pos"]) == pos0, "a stunned anomaly stays put")
	e0["pos"] = gmid + Vector2(0, 3)
	check(not tg._trigger(0, gate), "nothing outside the gate is hit")
	cont.recontain(0, false)
	var dx: Person = g.staff.random_of(Defs.Role.DCLASS)
	var dpos := dx.pos
	var dlvl := dx.level
	dx.rogue = true
	dx.level = 0
	dx.pos = gmid
	var n_inj := dx.injuries.size()
	check(tg._trigger(0, gate) and dx.injuries.size() > n_inj and not dx.rogue, "a rioting D-Class who runs into it is burned and stops")
	dx.pos = dpos
	dx.level = dlvl
	dx.injuries = []
	dx.blood = 1.0
	for k in 3:
		tl.furniture[tl.idx(gate_c + Vector2i(k, 0))] = 0
	tg.invalidate()
	g.staff._grids.clear()

	print("Mobile Task Forces:")
	var mtfd: MtfDispatch = g.mtf
	g.research.held = [{"idx": idx_of.call("049"), "known": []}, {"idx": idx_of.call("173"), "known": []},
		{"idx": idx_of.call("106"), "known": []}, {"idx": idx_of.call("096"), "known": []}]
	cont.entities.clear()
	cont.sync()
	check(MtfDispatch.pick(cont, 0) == "e11", "unidentified anomaly: Epsilon-11")
	for h: Dictionary in g.research.held:
		h["known"] = [Research.Test.OBSERVE, Research.Test.MATERIAL]
	check(MtfDispatch.pick(cont, 0) == "b7" and MtfDispatch.pick(cont, 1) == "eta10" and MtfDispatch.pick(cont, 2) == "e9"
		and MtfDispatch.pick(cont, 3) == "eta10", "specialists: Beta-7 for 049, Eta-10 for 173 and 096, Epsilon-9 for 106")
	var placed := 0
	for e: Dictionary in cont.entities:
		placed += int(not e.is_empty() and e["state"] == "contained")
	if placed >= 2:
		cont.start_breach(0)
		check(String(cont.entities[0]["unit"]) == "b7", "049 breach: Beta-7 dispatched")
		var other := -1
		for k in range(1, cont.entities.size()):
			if not cont.entities[k].is_empty() and cont.entities[k]["state"] == "contained" \
					and cont.behaviour(cont.entities[k]["id"]).get("hostile", false):
				other = k
				break
		if other > 0:
			cont.start_breach(other)
			check(String(cont.entities[other]["unit"]) == "n7" and cont.mtf_time("n7") > cont.mtf_time("b7"),
				"second breach at once: Nu-7 (heavier, slower)")
			cont.recontain(other, true)
		# The squad arrives, hunts it down and puts it back
		cont.entities[0]["mtf"] = 0.05
		cont._process(0.1)
		var sq := mtfd.squad_for(0)
		check(not sq.is_empty() and (sq["members"] as Array).size() == 4 and (sq["members"][0] as Person).sprite == "mtf_b7",
			"Beta-7 squad of 4 arrives on site in hazmat")
		var mfee: int = g.money
		cont.entities[0]["hp"] = 9999      # so the site's own guards can't finish it first
		var msteps := 0
		while cont.entities[0]["state"] == "breach" and msteps < 3000:
			g.staff._process(0.05)
			cont._process(0.05)
			mtfd._process(0.05)
			msteps += 1
		check(cont.entities[0]["state"] == "contained" and mfee - g.money == cont.mtf_cost("b7"),
			"squad recontains 049 (%d steps, fee $%d)" % [msteps, mfee - g.money])
		var lsteps := 0
		while not mtfd.squads.is_empty() and lsteps < 2000:
			g.staff._process(0.05)
			mtfd._process(0.05)
			lsteps += 1
		var left := 0
		for p: Person in g.staff.people:
			left += int(p.role == Defs.Role.MTF)
		check(mtfd.squads.is_empty() and left == 0, "squad leaves the site afterwards")
	else:
		check(false, "not enough containment cells for the MTF test (%d)" % placed)
	g.research.held = [{"idx": idx_of.call("049"), "known": []}, {"idx": idx_of.call("173"), "known": []}]
	cont.entities.clear()
	cont.sync()
	rsch.done.clear()
	rsch.reapply()
	check(Defs.generator_output() == 40 and Defs.lamp_power == 1 and Medical.pain_factor == 1.0, "effects cleared when research is reset")
	cont.set_lockdown(false)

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
	var n0: int = g.staff.count()
	ev.start("transfer")
	check(g.staff.count() == n0 + 1, "staff transfer arrives")
	var m2: int = g.money
	ev.start("surplus")
	check(g.money > m2, "budget surplus paid")
	check(not SiteEvents.EVENTS.has("food"), "no cafeteria event any more")
	var ed := ev.to_dict()
	ev.load_dict(ed)
	check(ev.next == float(ed["next"]), "events save and load")

	print("Ethics Committee:")
	var visit: EthicsVisit = g.ethics
	g.day = 3
	m2 = g.money
	ev.start("ethics")
	check(visit.active() and visit.pad.x >= 0, "helicopter found somewhere to land")
	var steps4 := 0
	while visit.stage == "inbound" and steps4 < 200:
		visit._process(0.1)
		steps4 += 1
	check(visit.members.size() == 3 and g.staff.count() == n0 + 1, "three inspectors got out (not counted as staff)")
	var levels_seen := {}
	var passed := [false]
	visit.finished.connect(func(ok: bool) -> void: passed[0] = ok)
	steps4 = 0
	while visit.active() and steps4 < 5000:
		g.staff._process(0.1)
		visit._process(0.1)
		for p: Person in visit.members:
			levels_seen[p.level] = true
		steps4 += 1
	check(not visit.active(), "the visit finished (%.0f s)" % (steps4 * 0.1))
	check(levels_seen.size() >= 2, "they went down the lift to the sublevel")
	check(g.staff.people.filter(func(p: Person) -> bool: return p.visitor).is_empty(), "they flew off again")
	check(g.money != m2, "the report paid a bonus or a fine (%+d, concerns: %s)" % [g.money - m2, ", ".join(visit.concerns)])
	# A breach during the visit fails it
	ev.start("ethics")
	steps4 = 0
	while visit.stage == "inbound" and steps4 < 200:
		visit._process(0.1)
		steps4 += 1
	cont.start_breach(0)
	check(visit.failed_reason != "", "a breach ends the visit")
	cont.recontain(0, false)
	steps4 = 0
	while visit.active() and steps4 < 3000:
		g.staff._process(0.1)
		visit._process(0.1)
		steps4 += 1
	check(not visit.active(), "they leave after a failed visit")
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
	check(g.dclass_capacity() == 0 and g.request_dclass() == 0 and g.dclass_pending == 0, "no D-Class without a D-Class cell")
	check(g.hire(Defs.Role.DCLASS) == null and g.staff.count(Defs.Role.DCLASS) == 0, "D-Class can't be hired")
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
	print("D-Class requests:")
	var dcap: int = g.dclass_capacity()
	var dm0: int = g.money
	var dreq: int = g.request_dclass()
	check(dcap > 0 and dreq == mini(g.DCLASS_BATCH, dcap) and g.dclass_pending == dreq, "request D-Class from O5 (cap %d)" % dcap)
	check(g.money == dm0 and g.staff.count(Defs.Role.DCLASS) == 0, "free, and not there yet")
	g._advance_clock(g.DCLASS_DELIVERY + 1.0)
	check(g.dclass_pending == 0 and g.staff.count(Defs.Role.DCLASS) == dreq, "convoy delivers them")
	var dok := true
	for p: Person in g.staff.people:
		if p.role == Defs.Role.DCLASS and (g.levels[p.level] as Facility).zones[(g.levels[p.level] as Facility).idx(Vector2i(floori(p.pos.x), floori(p.pos.y)))] != Defs.Zone.DCLASS:
			dok = false
	check(dok, "D-Class arrive in a D-Class cell")
	while g.request_dclass() > 0:
		g._advance_clock(g.DCLASS_DELIVERY + 1.0)
	check(g.staff.count(Defs.Role.DCLASS) == dcap and g.request_dclass() == 0, "can't exceed D-Class beds")
	print("Debug spawning:")
	var dp: Person = g.staff.random_of(Defs.Role.DCLASS)
	var dcell := Vector2i(floori(dp.pos.x), floori(dp.pos.y))
	var i173 := -1
	var i914 := -1
	for ai in Research.ANOMALIES.size():
		if Research.ANOMALIES[ai]["id"] == "173":
			i173 = ai
		if Research.ANOMALIES[ai]["id"] == "914":
			i914 = ai
	var serr: String = g.containment.debug_spawn(i173, true, dp.level, dcell)
	var e173: Dictionary = {}
	for ce: Dictionary in g.containment.entities:
		if not ce.is_empty() and ce["id"] == "173":
			e173 = ce
	check(serr == "" and not e173.is_empty() and e173["state"] == "breach" and int(e173["level"]) == dp.level
		and e173["pos"].distance_to(Vector2(dcell) + Vector2(0.5, 0.5)) < 0.01, "debug: SCP-173 released where clicked (%s)" % serr)
	check(g.containment.debug_spawn(i914, true, dp.level, dcell) != "", "debug: a safe SCP can't be released loose")
	var nsq: int = g.mtf.squads.size()
	var placed: int = g.mtf.debug_squad("e9", dp.level, dcell)
	var sq: Dictionary = g.mtf.squads.back()
	check(placed > 0 and g.mtf.squads.size() == nsq + 1 and sq["unit"] == "e9", "debug: Epsilon-9 squad placed (%d)" % placed)
	g.mtf._update(sq, 0.1)
	check(sq["stage"] in ["hunting", "subduing"] and int(sq["slot"]) == int(e173["slot"]), "debug squad goes after the breach (%s %s %s %s)" % [sq["stage"], sq["slot"], e173["slot"], e173["state"]])
	g.containment.recontain(int(e173["slot"]), false)
	g.mtf.clear()
	print("Clock:")
	check(Defs.SIM_SPEEDS == [0.0, 1.0, 2.0, 3.0, 4.0], "speeds pause, 1x, 2x, 3x, 4x")
	g.founded = Time.get_unix_time_from_datetime_string("2026-12-03T00:00:00")
	g.day = 1
	check(g.date_string() == "THU 03 DEC 2026", "date on day 1: %s" % g.date_string())
	g.day = 30
	check(g.date_string() == "FRI 01 JAN 2027", "date rolls over months and years: %s" % g.date_string())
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
