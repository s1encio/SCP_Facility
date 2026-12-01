class_name Modules
extends RefCounted
## Ready-made rooms (Prison Architect-style "modules"): one click builds the
## floor, walls, door, zone, lights, an internal cable and the furniture.
##
## Each module is laid out with its door on the bottom wall; R rotates it.
## Coordinates are relative to the module's top-left outer corner. The cable
## runs from just outside the door to every powered thing inside, so linking
## that stub to your network powers the whole room.
##
## Step kinds:
##   ["floor", x0, y0, x1, y1, Floor]     filled rectangle
##   ["walls", x0, y0, x1, y1, Wall]      rectangle outline
##   ["wall", x0, y0, x1, y1, Wall]       straight line (observation glass etc.)
##   ["zone", x0, y0, x1, y1, Zone]
##   ["door", x, y, Door]
##   ["lamp", x, y]   ["wlamp", x, y] (optional: skipped where it can't go)
##   ["gen", x, y]    2x2 generator
##   ["cable", x0, y0, x1, y1]           L-shaped run (horizontal first)
##   ["furn", x, y, Furn, rot]

enum { DCLASS, DCLASS_BLOCK, CONTAINMENT, KETER, HUMANOID, BOX106, LAB, OFFICE, SECURITY, GENERATOR, MEDICAL,
	BREAK_ROOM, QUARTERS, WORKSHOP }

const F := Defs.Floor
const W := Defs.Wall
const Z := Defs.Zone
const D := Defs.Door
const U := Defs.Furn

const MODULES := {
	DCLASS: {"name": "D-Class Cell", "size": Vector2i(5, 6),
		"desc": "Grated floor, HCZ walls, heavy security door, cot and toilet. Holds one D-Class.",
		"steps": [
			["floor", 1, 1, 3, 4, F.GRATING], ["walls", 0, 0, 4, 5, W.HEAVY], ["zone", 1, 1, 3, 4, Z.DCLASS],
			["door", 2, 5, D.SECURITY], ["lamp", 2, 2],
			["furn", 1, 1, U.BED, 0], ["furn", 3, 1, U.TOILET, 0],
			["cable", 2, 6, 2, 2]]},
	DCLASS_BLOCK: {"name": "D-Class Cell Block", "size": Vector2i(9, 6),
		"desc": "Two D-Class cells side by side sharing a wall, each with a cot and a toilet.",
		"steps": [
			["floor", 1, 1, 3, 4, F.GRATING], ["floor", 5, 1, 7, 4, F.GRATING],
			["walls", 0, 0, 4, 5, W.HEAVY], ["walls", 4, 0, 8, 5, W.HEAVY],
			["zone", 1, 1, 3, 4, Z.DCLASS], ["zone", 5, 1, 7, 4, Z.DCLASS],
			["door", 2, 5, D.SECURITY], ["door", 6, 5, D.SECURITY], ["lamp", 2, 2], ["lamp", 6, 2],
			["furn", 1, 1, U.BED, 0], ["furn", 3, 1, U.TOILET, 0], ["furn", 7, 1, U.BED, 0], ["furn", 5, 1, U.TOILET, 0],
			["cable", 2, 6, 6, 6], ["cable", 2, 6, 2, 2], ["cable", 6, 6, 6, 2]]},
	CONTAINMENT: {"name": "Containment Cell", "size": Vector2i(7, 7),
		"desc": "Standard 5x5 cell: reinforced walls and floor, 3-wide containment gate, a lamp.",
		"steps": [
			["floor", 1, 1, 5, 5, F.REINFORCED], ["walls", 0, 0, 6, 6, W.REINFORCED], ["zone", 1, 1, 5, 5, Z.CONTAINMENT],
			["door", 3, 6, D.CONTAINMENT], ["lamp", 3, 3], ["cable", 3, 7, 3, 3]]},
	KETER: {"name": "Heavy Containment Cell", "size": Vector2i(9, 9),
		"desc": "Large 7x7 cell for dangerous anomalies: HCZ blast walls, hazard-marked floor edge, two lamps and wall lights.",
		"steps": [
			["floor", 1, 1, 7, 7, F.REINFORCED], ["walls", 0, 0, 8, 8, W.BLAST], ["zone", 1, 1, 7, 7, Z.CONTAINMENT],
			["door", 4, 8, D.CONTAINMENT], ["lamp", 2, 3], ["lamp", 6, 3],
			["cable", 4, 9, 4, 3], ["cable", 2, 3, 6, 3], ["wlamp", 2, 0], ["wlamp", 6, 0], ["cable", 2, 3, 2, 0],
			["cable", 6, 3, 6, 0]]},
	HUMANOID: {"name": "Humanoid Containment", "size": Vector2i(7, 7),
		"desc": "Containment cell furnished for humanoid anomalies: cot, toilet and a table, watched through glass.",
		"steps": [
			["floor", 1, 1, 5, 5, F.REINFORCED], ["walls", 0, 0, 6, 6, W.REINFORCED], ["zone", 1, 1, 5, 5, Z.CONTAINMENT],
			["door", 3, 6, D.CONTAINMENT], ["lamp", 3, 3],
			["furn", 1, 1, U.BED, 0], ["furn", 5, 1, U.TOILET, 0], ["furn", 4, 3, U.TABLE, 0],
			["cable", 3, 7, 3, 3]]},
	BOX106: {"name": "SCP-106 Containment", "size": Vector2i(9, 9), "research": "box106",
		"desc": "Heavy cell built around the SCP-106 Containment Box. A cell with the box never breaches.",
		"steps": [
			["floor", 1, 1, 7, 7, F.REINFORCED], ["walls", 0, 0, 8, 8, W.BLAST], ["zone", 1, 1, 7, 7, Z.CONTAINMENT],
			["door", 4, 8, D.CONTAINMENT], ["lamp", 2, 6], ["lamp", 6, 6],
			["furn", 3, 2, U.BOX106, 0],
			["cable", 4, 9, 4, 6], ["cable", 2, 6, 6, 6], ["cable", 4, 6, 4, 4]]},
	LAB: {"name": "Research Lab", "size": Vector2i(8, 7),
		"desc": "6x5 lab: clean tile, LCZ walls with an observation window, keycard door, benches, computer, server.",
		"steps": [
			["floor", 1, 1, 6, 5, F.TILE], ["walls", 0, 0, 7, 6, W.LAB], ["wall", 1, 6, 2, 6, W.GLASS],
			["wall", 5, 6, 6, 6, W.GLASS], ["zone", 1, 1, 6, 5, Z.LAB], ["door", 3, 6, D.KEYCARD], ["lamp", 3, 3],
			["furn", 1, 1, U.LAB_BENCH, 0], ["furn", 1, 3, U.LAB_BENCH, 2], ["furn", 6, 1, U.COMPUTER, 0],
			["furn", 6, 2, U.CHAIR, 2], ["furn", 5, 1, U.SERVER, 0], ["furn", 1, 5, U.CABINET, 0],
			["furn", 6, 5, U.PLANT, 0],
			["cable", 3, 7, 3, 3], ["cable", 3, 3, 5, 2], ["cable", 5, 2, 6, 2]]},
	OFFICE: {"name": "Office", "size": Vector2i(7, 6),
		"desc": "5x4 office: carpet, EZ walls, desks, computer, filing cabinet, sofa, water cooler.",
		"steps": [
			["floor", 1, 1, 5, 4, F.CARPET], ["walls", 0, 0, 6, 5, W.OFFICE], ["zone", 1, 1, 5, 4, Z.OFFICE],
			["door", 3, 5, D.STANDARD], ["lamp", 3, 3],
			["furn", 1, 1, U.DESK, 0], ["furn", 3, 1, U.COMPUTER, 0], ["furn", 1, 2, U.CHAIR, 2],
			["furn", 5, 1, U.CABINET, 0], ["furn", 1, 4, U.SOFA, 2], ["furn", 5, 4, U.PLANT, 0], ["furn", 5, 2, U.COOLER, 0],
			["cable", 3, 6, 3, 2]]},
	SECURITY: {"name": "Security Post", "size": Vector2i(6, 5),
		"desc": "4x3 guard post: keycard door, control console, chair and lockers.",
		"steps": [
			["floor", 1, 1, 4, 3, F.VINYL], ["walls", 0, 0, 5, 4, W.REINFORCED], ["zone", 1, 1, 4, 3, Z.SECURITY],
			["door", 2, 4, D.KEYCARD], ["lamp", 3, 2],
			["furn", 1, 1, U.CONSOLE, 0], ["furn", 1, 2, U.CHAIR, 2], ["furn", 4, 1, U.LOCKER, 0],
			["furn", 4, 2, U.LOCKER, 0],
			["cable", 2, 5, 2, 2], ["cable", 2, 2, 3, 2]]},
	GENERATOR: {"name": "Generator Room", "size": Vector2i(6, 6),
		"desc": "Two diesel generators behind steel bulkheads, with shelving. Feeds the cable stub at its door.",
		"steps": [
			["floor", 1, 1, 4, 4, F.CONCRETE], ["walls", 0, 0, 5, 5, W.STEEL], ["zone", 1, 1, 4, 4, Z.STORAGE],
			["door", 2, 5, D.STANDARD], ["gen", 1, 1], ["gen", 3, 1], ["lamp", 2, 3],
			["furn", 3, 4, U.SHELF, 0],
			["cable", 2, 6, 2, 3]]},
	MEDICAL: {"name": "Medical Bay", "size": Vector2i(7, 6),
		"desc": "5x4 infirmary: clean tile, two medical beds, a medical supply cabinet. Doctors work from here.",
		"steps": [
			["floor", 1, 1, 5, 4, F.TILE], ["walls", 0, 0, 6, 5, W.TILED], ["zone", 1, 1, 5, 4, Z.MEDICAL],
			["door", 3, 5, D.STANDARD], ["lamp", 3, 2],
			["furn", 1, 1, U.MED_BED, 0], ["furn", 5, 1, U.MED_BED, 0], ["furn", 1, 4, U.MED_CABINET, 0],
			["furn", 5, 4, U.COOLER, 0],
			["cable", 3, 6, 3, 2]]},
	QUARTERS: {"name": "Staff Quarters", "size": Vector2i(7, 6),
		"desc": "Bunk room for four: cots and lockers. Off-duty staff relax here.",
		"steps": [
			["floor", 1, 1, 5, 4, F.CARPET], ["walls", 0, 0, 6, 5, W.OFFICE], ["zone", 1, 1, 5, 4, Z.QUARTERS],
			["door", 3, 5, D.STANDARD], ["lamp", 3, 3],
			["furn", 1, 1, U.BED, 0], ["furn", 2, 1, U.BED, 0], ["furn", 4, 1, U.BED, 0], ["furn", 5, 1, U.BED, 0],
			["furn", 1, 4, U.LOCKER, 0], ["furn", 5, 4, U.LOCKER, 0],
			["cable", 3, 6, 3, 3]]},
	BREAK_ROOM: {"name": "Break Room", "size": Vector2i(7, 6),
		"desc": "Staff break room: sofa, table, vending machine and water cooler. Staff take breaks here.",
		"steps": [
			["floor", 1, 1, 5, 4, F.TERRAZZO], ["walls", 0, 0, 6, 5, W.ENTRANCE], ["zone", 1, 1, 5, 4, Z.STORAGE],
			["door", 3, 5, D.STANDARD], ["lamp", 3, 2],
			["furn", 1, 1, U.SOFA, 0], ["furn", 1, 2, U.TABLE, 0], ["furn", 5, 1, U.VENDING, 0],
			["furn", 5, 2, U.COOLER, 0], ["furn", 4, 1, U.CRATE, 0], ["furn", 5, 4, U.PLANT, 0],
			["cable", 3, 6, 3, 2], ["cable", 3, 2, 4, 1]]},
	WORKSHOP: {"name": "Engineering Workshop", "size": Vector2i(6, 5),
		"desc": "4x3 workshop: steel walls, workbench, tool rack and shelving. Engineers wait here for repair jobs.",
		"steps": [
			["floor", 1, 1, 4, 3, F.CONCRETE], ["walls", 0, 0, 5, 4, W.STEEL], ["zone", 1, 1, 4, 3, Z.WORKSHOP],
			["door", 2, 4, D.STANDARD], ["lamp", 2, 2],
			["furn", 1, 1, U.WORKBENCH, 0], ["furn", 4, 1, U.TOOL_RACK, 0], ["furn", 3, 3, U.SHELF, 0],
			["cable", 2, 5, 2, 2]]},
}
const ORDER := [DCLASS, DCLASS_BLOCK, CONTAINMENT, HUMANOID, KETER, BOX106, LAB, OFFICE, SECURITY, MEDICAL,
	BREAK_ROOM, QUARTERS, GENERATOR, WORKSHOP]


static func size(id: int, rot: int) -> Vector2i:
	var s: Vector2i = MODULES[id]["size"]
	return Vector2i(s.y, s.x) if rot % 2 == 1 else s


## Module-local cell -> rotated local cell (rot quarter turns clockwise).
static func turn(c: Vector2i, id: int, rot: int) -> Vector2i:
	var s: Vector2i = MODULES[id]["size"]
	match rot % 4:
		1:
			return Vector2i(s.y - 1 - c.y, c.x)
		2:
			return Vector2i(s.x - 1 - c.x, s.y - 1 - c.y)
		3:
			return Vector2i(c.y, s.x - 1 - c.x)
	return c


## Total price of the module's items (the planner adds excavation and clearing).
static func list_cost(id: int) -> int:
	var cost := 0
	for st: Array in MODULES[id]["steps"]:
		match st[0]:
			"floor":
				cost += (st[3] - st[1] + 1) * (st[4] - st[2] + 1) * int(Defs.FLOORS[st[5]]["cost"])
			"walls":
				var w: int = st[3] - st[1] + 1
				var h: int = st[4] - st[2] + 1
				cost += (2 * w + 2 * h - 4) * int(Defs.WALLS[st[5]]["cost"])
			"door":
				cost += int(Defs.DOORS[st[3]]["cost"]) * int(Defs.DOORS[st[3]]["width"])
			"lamp":
				cost += Defs.LAMP_COST
			"wlamp":
				cost += Defs.WALL_LAMP_COST
			"gen":
				cost += Defs.GENERATOR_COST
			"furn":
				cost += int(Defs.FURNITURE[st[3]]["cost"])
	return cost


## Plans the whole module at origin (top-left of its rotated footprint) by running
## each step through the game's own planner on the live map, applying it, and
## rolling everything back afterwards. Returns the usual plan dictionary.
static func plan(game: Node2D, id: int, origin: Vector2i, rot: int) -> Dictionary:
	var lvl: int = game.level
	var saved := [game.tool, game.subtype, game.furn_rot]
	var applied: Array = []           # [{"level", "cell", "before", "after"}] in order
	var cost := 0
	var blocked: Array[Vector2i] = []
	var T = game.Tool
	var P = Defs.PowerTool
	for st: Array in MODULES[id]["steps"]:
		var kind: String = st[0]
		var a := Vector2i.ZERO
		var b := Vector2i.ZERO
		var t := 0
		var sub := 0
		var optional := false
		match kind:
			"floor", "walls", "wall", "zone":
				a = origin + turn(Vector2i(st[1], st[2]), id, rot)
				b = origin + turn(Vector2i(st[3], st[4]), id, rot)
				t = {"floor": T.FLOOR, "walls": T.WALL, "wall": T.WALL, "zone": T.ZONE}[kind]
				sub = st[5]
			"door":
				a = origin + turn(Vector2i(st[1], st[2]), id, rot)
				b = a
				t = T.DOOR
				sub = st[3]
			"lamp", "wlamp", "gen":
				a = origin + turn(Vector2i(st[1], st[2]), id, rot)
				if kind == "gen":
					# The generator's anchor is its top-left after turning
					var c2 := origin + turn(Vector2i(st[1] + 1, st[2] + 1), id, rot)
					a = Vector2i(mini(a.x, c2.x), mini(a.y, c2.y))
				b = a
				t = T.POWER
				sub = {"lamp": P.LAMP, "wlamp": P.WALL_LAMP, "gen": P.GENERATOR}[kind]
				optional = kind == "wlamp"
			"cable":
				a = origin + turn(Vector2i(st[1], st[2]), id, rot)
				b = origin + turn(Vector2i(st[3], st[4]), id, rot)
				t = T.POWER
				sub = P.CABLE
			"furn":
				var fid: int = st[3]
				var frot: int = (int(st[4]) + rot) % 4
				var fs0 := Defs.furn_size(fid, int(st[4]))
				var c0 := origin + turn(Vector2i(st[1], st[2]), id, rot)
				var c1 := origin + turn(Vector2i(st[1] + fs0.x - 1, st[2] + fs0.y - 1), id, rot)
				a = Vector2i(mini(c0.x, c1.x), mini(c0.y, c1.y))
				b = a
				t = T.FURNITURE
				sub = fid
				game.furn_rot = frot
		game.tool = t
		game.subtype = sub
		var p: Dictionary = game.plan_action(a, b)
		var ch: Array = p["changes"]
		if not (p["blocked"] as Array).is_empty():
			if optional:
				continue
			for c: Vector2i in p["blocked"]:
				if not blocked.has(c):
					blocked.append(c)
			continue
		for c: Dictionary in ch:
			game.levels[int(c["level"])].set_cell(c["cell"], c["after"])
			applied.append(c)
		cost += int(p["cost"])
	# Roll back the live map
	for i in range(applied.size() - 1, -1, -1):
		var c: Dictionary = applied[i]
		game.levels[int(c["level"])].set_cell(c["cell"], c["before"])
	game.tool = saved[0]
	game.subtype = saved[1]
	game.furn_rot = saved[2]
	# Merge per cell: first "before", last "after"
	var merged := {}
	var order: Array = []
	for c: Dictionary in applied:
		var key := "%d:%d:%d" % [c["level"], c["cell"].x, c["cell"].y]
		if merged.has(key):
			merged[key]["after"] = c["after"]
		else:
			merged[key] = {"level": c["level"], "cell": c["cell"], "before": c["before"], "after": c["after"]}
			order.append(key)
	var changes: Array[Dictionary] = []
	if blocked.is_empty():
		for key in order:
			if not game._same_cell(merged[key]["before"], merged[key]["after"]):
				changes.append(merged[key])
	else:
		cost = 0
	return {"changes": changes, "cost": cost, "blocked": blocked, "level": lvl}


## Writes a module straight into a facility (no checks, rotation 0). Used for the
## build preview card. Returns the cell of the cable stub outside the door.
static func apply_raw(f: Facility, id: int, o: Vector2i) -> Vector2i:
	var stub := Vector2i(-1, -1)
	for st: Array in MODULES[id]["steps"]:
		match st[0]:
			"floor", "zone":
				for y in range(st[2], st[4] + 1):
					for x in range(st[1], st[3] + 1):
						_put(f, o + Vector2i(x, y), "floors" if st[0] == "floor" else "zones", st[5])
						if st[0] == "floor":
							_put(f, o + Vector2i(x, y), "terrain", Defs.Terrain.OPEN)
			"walls", "wall":
				for y in range(st[2], st[4] + 1):
					for x in range(st[1], st[3] + 1):
						var edge: bool = st[0] == "wall" or x == st[1] or x == st[3] or y == st[2] or y == st[4]
						if edge:
							_put(f, o + Vector2i(x, y), "walls", st[5])
							_put(f, o + Vector2i(x, y), "floors", Defs.Floor.CONCRETE)
			"door":
				var w := int(Defs.DOORS[st[3]]["width"])
				for k in w:
					var c := o + Vector2i(st[1] - w / 2 + k, st[2])
					_put(f, c, "walls", 0)
					_put(f, c, "doors", st[3])
			"lamp":
				_put(f, o + Vector2i(st[1], st[2]), "objects", Defs.Obj.LAMP)
			"wlamp":
				_put(f, o + Vector2i(st[1], st[2]), "objects", Defs.Obj.WALL_LAMP)
			"gen":
				var g := o + Vector2i(st[1], st[2])
				_put(f, g, "objects", Defs.Obj.GENERATOR)
				for c in [g + Vector2i(1, 0), g + Vector2i(0, 1), g + Vector2i(1, 1)]:
					_put(f, c, "objects", Defs.Obj.GEN_PART)
			"cable":
				var a := o + Vector2i(st[1], st[2])
				var b := o + Vector2i(st[3], st[4])
				if stub.x < 0:
					stub = a
				var sx := 1 if b.x >= a.x else -1
				for x in range(a.x, b.x + sx, sx):
					_put(f, Vector2i(x, a.y), "cables", 1)
				var sy := 1 if b.y >= a.y else -1
				for y in range(a.y, b.y + sy, sy):
					_put(f, Vector2i(b.x, y), "cables", 1)
			"furn":
				var fs := Defs.furn_size(st[3], st[4])
				for dy in fs.y:
					for dx in fs.x:
						_put(f, o + Vector2i(st[1] + dx, st[2] + dy), "furniture",
							(int(st[4]) << 6) | int(st[3]) if dx == 0 and dy == 0 else Defs.FURN_PART)
	return stub


static func _put(f: Facility, c: Vector2i, field: String, v: int) -> void:
	if not f.in_bounds(c):
		return
	var arr: PackedByteArray = f.get(field)
	arr[f.idx(c)] = v
	f.set(field, arr)


static var _thumbs := {}


## Small floor-plan icon of a module for the build list: floors, walls, door, furniture.
static func thumbnail(id: int) -> Texture2D:
	if _thumbs.has(id):
		return _thumbs[id]
	var ms: Vector2i = MODULES[id]["size"]
	var f := Facility.new(ms.x, ms.y)
	apply_raw(f, id, Vector2i.ZERO)
	var px := 6
	var img := Image.create(ms.x * px, ms.y * px, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	for y in ms.y:
		for x in ms.x:
			var i := f.idx(Vector2i(x, y))
			var col := Color(0, 0, 0, 0)
			if f.floors[i] != 0:
				col = (Defs.FLOORS[int(f.floors[i])]["color"] as Color).lightened(0.1)
			if f.walls[i] != 0:
				col = (Defs.WALLS[int(f.walls[i])]["color"] as Color).darkened(0.35)
			if f.doors[i] != 0:
				col = Defs.DOORS[int(f.doors[i])]["color"]
			if f.furniture[i] != 0:
				col = Color(0.62, 0.45, 0.28)
			if int(f.objects[i]) == Defs.Obj.GENERATOR or int(f.objects[i]) == Defs.Obj.GEN_PART:
				col = Color(0.85, 0.7, 0.2)
			col.a = 1.0 if col.a > 0 else 0.0
			img.fill_rect(Rect2i(x * px, y * px, px, px), col)
	var tex := ImageTexture.create_from_image(img)
	_thumbs[id] = tex
	return tex
