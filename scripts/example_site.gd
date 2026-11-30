class_name ExampleSite
extends RefCounted
## A ready-made, fully built example facility (Swiss Alps, seed 4242), selectable from the
## main menu, and used by tests/screenshot.gd.
##
## Surface - Entrance Zone: a walled compound with a main gate and access road, and a long
## central corridor lined with generator rooms, offices, a security post, research labs,
## a medical bay, break rooms and staff quarters.
##
## Sublevel 1 - Light and Heavy Containment: the same spine underground, split in two by a
## security checkpoint. Light Containment (west) has the D-Class blocks, a lab, a break room,
## quarters and standard cells; Heavy Containment (east) has heavy and humanoid containment
## cells, a security post and its own generators.
##
## Almost everything is built with the Modules tool, the same way a player would.

const LOCATION := "alps"
const SEED := 4242
const NAME := "Site-19-EX"
const BUILD_FUNDS := 4000000
const START_FUNDS := 60000

## In a row of modules: leave one tile free (so a cell doesn't share a wall with a weaker room).
const GAP := -1

## Spine corridor: y 0..2, x from WEST to EAST (relative to the map centre).
const WEST := -33
const EAST := 32


## Builds everything, hires a staff and delivers anomalies to the ready cells.
static func build(game: Node2D) -> void:
	game.money = BUILD_FUNDS
	build_surface(game)
	build_underground(game)
	populate(game)
	game.money = START_FUNDS
	game.hud.set_money(game.money)
	game.set_level(0)
	game.select_tool(game.Tool.INSPECT)
	var c := center(game)
	game.camera.position = Vector2(c + Vector2i(0, 1)) * Defs.TILE
	game.camera.zoom = Vector2(0.55, 0.55)
	game._undo.clear()


static func center(game: Node2D) -> Vector2i:
	return Vector2i(game.facility.width / 2, game.facility.height / 2)


# ---------------------------------------------------------------- surface

static func build_surface(game: Node2D) -> void:
	var T = game.Tool
	var P = Defs.PowerTool
	var c := center(game)
	game.set_level(0)
	_clear(game, c + Vector2i(-36, -12), c + Vector2i(36, 19))
	# Perimeter wall around the compound, main gate at the bottom
	_b(game, T.WALL, Defs.Wall.CONCRETE, c + Vector2i(-35, -11), c + Vector2i(35, 17))
	_b(game, T.FLOOR, Defs.Floor.CONCRETE, c + Vector2i(-1, 3), c + Vector2i(1, 16))
	_b(game, T.DOOR, Defs.Door.CONTAINMENT, c + Vector2i(0, 17), c + Vector2i(0, 17))
	# Spine corridor
	_spine(game, Defs.Floor.TERRAZZO, WEST, EAST)
	_b(game, T.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(-1, 3), c + Vector2i(1, 16))
	# North side: doors face the corridor
	_row(game, [Modules.GENERATOR, Modules.GENERATOR, Modules.OFFICE, Modules.OFFICE, Modules.SECURITY,
		Modules.LAB, Modules.LAB, Modules.MEDICAL, Modules.BREAK_ROOM, Modules.QUARTERS], -30, true)
	# South side, either side of the access road
	_row(game, [Modules.QUARTERS, Modules.BREAK_ROOM, Modules.OFFICE, Modules.SECURITY], -30, false)
	_row(game, [Modules.OFFICE, Modules.MEDICAL, Modules.GENERATOR, Modules.LAB, Modules.GENERATOR], 3, false)
	# Lifts at both ends of the spine (personnel east, freight west)
	_b(game, T.LIFT, Defs.LIFT_PERSONNEL, c + Vector2i(EAST - 1, 0), c + Vector2i(EAST - 1, 0))
	_b(game, T.LIFT, Defs.LIFT_FREIGHT, c + Vector2i(WEST, 0), c + Vector2i(WEST, 0))
	_power_spine(game)
	# Road: lamps and a cable down to the gate
	_b(game, T.POWER, P.CABLE, c + Vector2i(0, 2), c + Vector2i(0, 17))
	for y in [6, 10, 14]:
		_b(game, T.POWER, P.LAMP, c + Vector2i(0, y), c + Vector2i(0, y))
	# Some life in the corridor
	for it in [[Defs.Furn.PLANT, Vector2i(-2, 0)], [Defs.Furn.PLANT, Vector2i(2, 0)],
			[Defs.Furn.VENDING, Vector2i(-12, 0)], [Defs.Furn.COOLER, Vector2i(-11, 0)],
			[Defs.Furn.VENDING, Vector2i(14, 0)], [Defs.Furn.PLANT, Vector2i(25, 2)], [Defs.Furn.PLANT, Vector2i(-25, 2)]]:
		_b(game, T.FURNITURE, it[0], c + it[1], c + it[1])


# ---------------------------------------------------------------- sublevel 1

static func build_underground(game: Node2D) -> void:
	var T = game.Tool
	var c := center(game)
	game.set_level(1)
	# Light Containment (west) and Heavy Containment (east) corridors
	_spine(game, Defs.Floor.VINYL, WEST, -1)
	_spine(game, Defs.Floor.HAZARD, 1, EAST)
	# The checkpoint: a wall across the corridor with a heavy security door
	_b(game, T.FLOOR, Defs.Floor.HAZARD, c + Vector2i(0, 0), c + Vector2i(0, 2))
	_b(game, T.WALL, Defs.Wall.BLAST, c + Vector2i(0, -1), c + Vector2i(0, 3))
	_b(game, T.DOOR, Defs.Door.SECURITY, c + Vector2i(0, 1), c + Vector2i(0, 1))
	# Light Containment
	_row(game, [Modules.DCLASS_BLOCK, Modules.DCLASS_BLOCK, Modules.DCLASS, Modules.CONTAINMENT], -30, true)
	_row(game, [Modules.LAB, Modules.BREAK_ROOM, Modules.QUARTERS, Modules.CONTAINMENT, GAP, Modules.GENERATOR], -30, false)
	# Heavy Containment
	_row(game, [Modules.KETER, Modules.KETER, GAP, Modules.GENERATOR, GAP, Modules.CONTAINMENT], 2, true)
	_row(game, [Modules.HUMANOID, Modules.CONTAINMENT, Modules.SECURITY, Modules.GENERATOR, Modules.QUARTERS], 2, false)
	_power_spine(game)


# ---------------------------------------------------------------- helpers

## Corridor floor and zone along the spine, from x0 to x1.
static func _spine(game: Node2D, floor: int, x0: int, x1: int) -> void:
	var c := center(game)
	_b(game, game.Tool.FLOOR, floor, c + Vector2i(x0, 0), c + Vector2i(x1, 2))
	_b(game, game.Tool.ZONE, Defs.Zone.CORRIDOR, c + Vector2i(x0, 0), c + Vector2i(x1, 2))


## Cables along both edges of the spine (every module's stub sits on one of them),
## joined every few tiles through a corridor lamp.
static func _power_spine(game: Node2D) -> void:
	var P = Defs.PowerTool
	var T = game.Tool
	var c := center(game)
	_b(game, T.POWER, P.CABLE, c + Vector2i(WEST, 0), c + Vector2i(EAST, 0))
	_b(game, T.POWER, P.CABLE, c + Vector2i(WEST, 2), c + Vector2i(EAST, 2))
	for x in range(WEST + 4, EAST - 2, 6):
		_b(game, T.POWER, P.CABLE, c + Vector2i(x, 0), c + Vector2i(x, 2))
		_b(game, T.POWER, P.LAMP, c + Vector2i(x, 1), c + Vector2i(x, 1))
	_b(game, T.POWER, P.CABLE, c + Vector2i(0, 0), c + Vector2i(0, 2))


## A row of modules sharing walls, starting at x. North rows sit above the spine with
## their doors at the bottom; south rows sit below it, turned round, doors at the top.
static func _row(game: Node2D, ids: Array, x: int, north: bool) -> void:
	var c := center(game)
	var rot := 0 if north else 2
	for id: int in ids:
		if id == GAP:
			x += 1
			continue
		var sz := Modules.size(id, rot)
		var origin := Vector2i(x, -sz.y) if north else Vector2i(x, 3)
		_module(game, id, c + origin, rot)
		x += sz.x - 1


static func _module(game: Node2D, id: int, origin: Vector2i, rot: int) -> void:
	game.select_tool(game.Tool.MODULE)
	game.select_subtype(id)
	game.furn_rot = rot
	var cur: Vector2i = origin + Modules.size(id, rot) / 2
	if not game.build(cur, cur):
		push_warning("Example site: %s did not fit at %s" % [Modules.MODULES[id]["name"], origin])
	game.furn_rot = 0


## Staff on both levels, D-Class in every D-Class cell; anomalies arrive for each ready cell.
static func populate(game: Node2D) -> void:
	var c := center(game)
	var crew := [
		[0, Defs.Role.RESEARCHER, -2], [0, Defs.Role.RESEARCHER, 6], [0, Defs.Role.EMPLOYEE, -16],
		[0, Defs.Role.EMPLOYEE, -10], [0, Defs.Role.EMPLOYEE, 10], [0, Defs.Role.GUARD, -6], [0, Defs.Role.GUARD, 0],
		[0, Defs.Role.GUARD, 20], [0, Defs.Role.JANITOR, -20], [0, Defs.Role.JANITOR, 16],
		[1, Defs.Role.RESEARCHER, -26], [1, Defs.Role.RESEARCHER, 8], [1, Defs.Role.RESEARCHER, 14],
		[1, Defs.Role.GUARD, -4], [1, Defs.Role.GUARD, 4], [1, Defs.Role.GUARD, 18], [1, Defs.Role.GUARD, -18],
		[1, Defs.Role.JANITOR, -12], [1, Defs.Role.JANITOR, 22], [1, Defs.Role.EMPLOYEE, -22]]
	for cr: Array in crew:
		game.staff.spawn(cr[1], cr[0], c + Vector2i(cr[2], 1))
	var f: Facility = game.levels[1]
	for room: Dictionary in f.rooms:
		if int(room["zone"]) == Defs.Zone.DCLASS:
			for cell: Vector2i in room["cells"]:
				if game.staff.walkable(f, cell, Defs.Role.DCLASS) and f.furniture[f.idx(cell)] == 0:
					game.staff.spawn(Defs.Role.DCLASS, 1, cell)
					break
	game._after_change()


static func _clear(game: Node2D, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(game.Tool.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.build(a, b)


static func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
