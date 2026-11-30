class_name ExampleSite
extends RefCounted
## A ready-made example facility (Swiss Alps, seed 4242), selectable from the main menu.
## Two levels: an entrance-zone surface complex with a containment cell, lab, office and
## generator room, and a sublevel with a heavy containment cell, D-Class block and storage,
## all powered and furnished. Also used by tests/screenshot.gd.

const LOCATION := "alps"
const SEED := 4242
const NAME := "Site-19-EX"
const BUILD_FUNDS := 1000000
const START_FUNDS := 45000


## Builds everything, hires a starting crew and delivers a first anomaly.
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
	game.camera.position = Vector2(c + Vector2i(3, -1)) * Defs.TILE
	game.camera.zoom = Vector2(0.9, 0.9)
	game._undo.clear()


static func center(game: Node2D) -> Vector2i:
	return Vector2i(game.facility.width / 2, game.facility.height / 2)


static func build_surface(game: Node2D) -> void:
	var T = game.Tool
	var P = Defs.PowerTool
	var c := center(game)
	game.set_level(0)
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


static func build_underground(game: Node2D) -> void:
	var T = game.Tool
	var P = Defs.PowerTool
	var c := center(game)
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
	# Staff Quarters and a Break Room below the corridor, built from modules (doors facing up)
	game.furn_rot = 2
	for mod in [[Modules.GENERATOR, Vector2i(-6, 8)], [Modules.BREAK_ROOM, Vector2i(3, 8)],
			[Modules.QUARTERS, Vector2i(12, 8)]]:
		var origin: Vector2i = c + mod[1]
		game.select_tool(T.MODULE)
		game.select_subtype(mod[0])
		var cur: Vector2i = origin + Modules.size(mod[0], 2) / 2
		game.build(cur, cur)
	game.furn_rot = 0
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
	game.set_level(0)


## Starting crew and two D-Class below; anomalies arrive for the ready containment cells.
static func populate(game: Node2D) -> void:
	var c := center(game)
	for sp in [[Defs.Role.RESEARCHER, Vector2i(2, 3)], [Defs.Role.RESEARCHER, Vector2i(4, 3)],
			[Defs.Role.GUARD, Vector2i(-4, 3)], [Defs.Role.GUARD, Vector2i(14, 3)],
			[Defs.Role.JANITOR, Vector2i(6, 3)], [Defs.Role.EMPLOYEE, Vector2i(11, 3)],
			[Defs.Role.EMPLOYEE, Vector2i(12, 3)]]:
		game.staff.spawn(sp[0], 0, c + sp[1])
	for sp in [Vector2i(1, 1), Vector2i(2, 2)]:
		game.staff.spawn(Defs.Role.DCLASS, 1, c + sp)
	game.staff.spawn(Defs.Role.GUARD, 1, c + Vector2i(2, 6))
	game.staff.spawn(Defs.Role.JANITOR, 1, c + Vector2i(10, 6))
	# Each ready containment cell receives an anomaly
	game._after_change()


static func _clear(game: Node2D, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(game.Tool.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.build(a, b)


static func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
