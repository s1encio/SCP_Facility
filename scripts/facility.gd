class_name Facility
extends RefCounted
## Grid data model of the facility. Pure data, no rendering.
##
## One Facility is one level of the site (surface or a sublevel underground).
## Every cell has these layers: terrain, floor, wall, door, zone, lift, cable and object
## (lamps, generators). Power state and lighting are computed by PowerGrid.
## Terrain (rock, jungle, water...) blocks building until cleared.
## Walls and doors are mutually exclusive; zones only exist on open cells.
## Rooms are connected areas of the same zone, recomputed after edits.

var width: int
var height: int
var floors := PackedByteArray()
var walls := PackedByteArray()
var doors := PackedByteArray()
var zones := PackedByteArray()
var terrain := PackedByteArray()
## Lift shaft tiles: 0 = none, Defs.LIFT_PERSONNEL / LIFT_FREIGHT on the top-left tile, 2 = other tiles.
var lifts := PackedByteArray()
var cables := PackedByteArray()
## Defs.Obj values: lamps, generators (top-left tile) and generator parts.
var objects := PackedByteArray()
## Furniture and decorations: see Defs.FURN_PART / Defs.furn_id / Defs.furn_rot.
var furniture := PackedByteArray()

# Computed by PowerGrid (not saved)
## Per tile: 0 = no powered device here, 1 = device powered, 2 = device without power
var power_state := PackedByteArray()
## Per cable tile: 1 = powered network, 2 = overloaded, 3 = no generator
var cable_status := PackedByteArray()
## Per tile light level 0..255 from powered lamps
var light := PackedByteArray()
var personnel_lift_ok := false   ## a powered personnel lift exists
var freight_lift_ok := false     ## a powered freight lift exists
var location_id: String = Locations.DEFAULT_ID
## 0 = surface, 1 = first sublevel, ...
var depth := 0
## Number of lifts on this level (lifts span all levels, so this is the same everywhere).
var lift_count := 0
var personnel_lifts := 0
var freight_lifts := 0

## Each room: {"id", "zone", "cells": Array[Vector2i], "center": Vector2, "issues": Array[String]}
var rooms: Array[Dictionary] = []
var room_at := PackedInt32Array()


func _init(w: int = Defs.MAP_W, h: int = Defs.MAP_H) -> void:
	width = w
	height = h
	var n := w * h
	floors.resize(n)
	walls.resize(n)
	doors.resize(n)
	zones.resize(n)
	terrain.resize(n)
	terrain.fill(0)
	lifts.resize(n)
	lifts.fill(0)
	cables.resize(n)
	cables.fill(0)
	objects.resize(n)
	objects.fill(0)
	furniture.resize(n)
	furniture.fill(0)
	power_state.resize(n)
	power_state.fill(0)
	cable_status.resize(n)
	cable_status.fill(0)
	light.resize(n)
	light.fill(0)
	floors.fill(0)
	walls.fill(0)
	doors.fill(0)
	zones.fill(0)
	room_at.resize(n)
	room_at.fill(-1)


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < width and c.y < height


func idx(c: Vector2i) -> int:
	return c.y * width + c.x


func get_cell(c: Vector2i) -> Dictionary:
	var i := idx(c)
	return {"floor": floors[i], "wall": walls[i], "door": doors[i], "zone": zones[i], "terrain": terrain[i],
		"lift": lifts[i], "cable": cables[i], "object": objects[i], "furniture": furniture[i]}


func set_cell(c: Vector2i, d: Dictionary) -> void:
	var i := idx(c)
	floors[i] = d["floor"]
	walls[i] = d["wall"]
	doors[i] = d["door"]
	zones[i] = d["zone"]
	terrain[i] = d.get("terrain", terrain[i])
	lifts[i] = d.get("lift", lifts[i])
	cables[i] = d.get("cable", cables[i])
	objects[i] = d.get("object", objects[i])
	furniture[i] = d.get("furniture", furniture[i])


func is_solid(c: Vector2i) -> bool:
	if not in_bounds(c):
		return false
	var i := idx(c)
	return walls[i] != 0 or doors[i] != 0


func is_blocked(c: Vector2i) -> bool:
	return in_bounds(c) and terrain[idx(c)] != Defs.Terrain.OPEN


func location() -> Dictionary:
	return Locations.get_location(location_id)


func is_lift(c: Vector2i) -> bool:
	return in_bounds(c) and lifts[idx(c)] != 0


func is_lift_anchor_value(v: int) -> bool:
	return v == Defs.LIFT_PERSONNEL or v == Defs.LIFT_FREIGHT


## Top-left tile of the lift covering c, or (-1, -1).
func lift_anchor(c: Vector2i) -> Vector2i:
	for dy in range(0, -3, -1):
		for dx in range(0, -3, -1):
			var a := c + Vector2i(dx, dy)
			if not in_bounds(a):
				continue
			var v := int(lifts[idx(a)])
			if is_lift_anchor_value(v):
				var size := Defs.lift_size(v)
				if -dx < size and -dy < size:
					return a
	return Vector2i(-1, -1)


## Top-left tile of the generator (either size) covering c, or (-1, -1).
func generator_anchor(c: Vector2i) -> Vector2i:
	for dy in range(0, -Defs.MEGA_GEN_SIZE, -1):
		for dx in range(0, -Defs.MEGA_GEN_SIZE, -1):
			var a := c + Vector2i(dx, dy)
			if in_bounds(a) and Defs.is_gen_anchor(int(objects[idx(a)])):
				var s := Defs.gen_size(int(objects[idx(a)]))
				if -dx < s and -dy < s:
					return a
	return Vector2i(-1, -1)


## Top-left tile of the furniture item covering c, or (-1, -1).
func furniture_anchor(c: Vector2i) -> Vector2i:
	if not in_bounds(c):
		return Vector2i(-1, -1)
	var v := int(furniture[idx(c)])
	if v == 0:
		return Vector2i(-1, -1)
	if v != Defs.FURN_PART:
		return c
	for dy in range(0, -3, -1):
		for dx in range(0, -3, -1):
			var a := c + Vector2i(dx, dy)
			if not in_bounds(a):
				continue
			var av := int(furniture[idx(a)])
			if av == 0 or av == Defs.FURN_PART:
				continue
			var size := Defs.furn_size(Defs.furn_id(av), Defs.furn_rot(av))
			if -dx < size.x and -dy < size.y:
				return a
	return Vector2i(-1, -1)


## Tiles covered by the furniture item anchored at a.
func furniture_tiles(a: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var v := int(furniture[idx(a)])
	var size := Defs.furn_size(Defs.furn_id(v), Defs.furn_rot(v))
	for dy in size.y:
		for dx in size.x:
			out.append(a + Vector2i(dx, dy))
	return out


## Builds an empty sublevel under `surface`: same size and location, solid bedrock everywhere.
static func make_underground(surface: Facility, level_depth: int = 1) -> Facility:
	var f := Facility.new(surface.width, surface.height)
	f.location_id = surface.location_id
	f.depth = level_depth
	f.terrain.fill(Defs.Terrain.OBSTACLE)
	return f


## A door must sit in a wall line: solid on both left+right, or both up+down.
func can_place_door(c: Vector2i) -> bool:
	if not in_bounds(c):
		return false
	var horizontal := is_solid(c + Vector2i.LEFT) and is_solid(c + Vector2i.RIGHT)
	var vertical := is_solid(c + Vector2i.UP) and is_solid(c + Vector2i.DOWN)
	return horizontal or vertical


## All gate tiles connected to c along its wall line (gates are placed as 2-tile units).
func gate_run(c: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if not in_bounds(c) or doors[idx(c)] != Defs.Door.CONTAINMENT:
		return out
	var dir := Vector2i.RIGHT if door_is_horizontal(c) else Vector2i.DOWN
	var start := c
	while in_bounds(start - dir) and doors[idx(start - dir)] == Defs.Door.CONTAINMENT:
		start -= dir
	var cur := start
	while in_bounds(cur) and doors[idx(cur)] == Defs.Door.CONTAINMENT:
		out.append(cur)
		cur += dir
	return out


## Where a gate `width` tiles wide would go when placed at c, or [] if it doesn't fit.
## The tiles must currently be wall (or door) and be flanked by solid tiles on both ends.
## Tries the clicked tile as the left/top end first, then shifts so c is in the middle or end.
func gate_cells_at(c: Vector2i, width: int = 3) -> Array[Vector2i]:
	for dir: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
		for back in [width / 2, 0, width - 1]:
			var start: Vector2i = c - dir * back
			var ok := is_solid(start - dir) and is_solid(start + dir * width)
			var cells: Array[Vector2i] = []
			for k in width:
				var t: Vector2i = start + dir * k
				if not is_solid(t) or is_lift(t):
					ok = false
					break
				cells.append(t)
			if ok:
				return cells
	var none: Array[Vector2i] = []
	return none


## True if the door at c sits in a horizontal wall line (walls left and right).
## A wall shows its painted front face when the tile below it is open (not wall or door).
func has_wall_face(c: Vector2i) -> bool:
	var below := c + Vector2i.DOWN
	return in_bounds(c) and walls[idx(c)] != 0 and in_bounds(below) and not is_solid(below)


func door_is_horizontal(c: Vector2i) -> bool:
	return is_solid(c + Vector2i.LEFT) and is_solid(c + Vector2i.RIGHT)


func room_for_cell(c: Vector2i) -> Dictionary:
	if not in_bounds(c):
		return {}
	var r := room_at[idx(c)]
	return rooms[r] if r >= 0 else {}


func recompute_rooms() -> void:
	rooms.clear()
	room_at.fill(-1)
	personnel_lifts = lifts.count(Defs.LIFT_PERSONNEL)
	freight_lifts = lifts.count(Defs.LIFT_FREIGHT)
	lift_count = personnel_lifts + freight_lifts
	for y in height:
		for x in width:
			var i := y * width + x
			if zones[i] == 0 or room_at[i] != -1 or walls[i] != 0 or doors[i] != 0:
				continue
			_flood_room(Vector2i(x, y))


func _flood_room(start: Vector2i) -> void:
	var id := rooms.size()
	var zone := int(zones[idx(start)])
	var cells: Array[Vector2i] = []
	var queue: Array[Vector2i] = [start]
	room_at[idx(start)] = id
	var sum := Vector2.ZERO
	while not queue.is_empty():
		var c: Vector2i = queue.pop_back()
		cells.append(c)
		sum += Vector2(c)
		for d in Defs.DIRS:
			var n := c + d
			if not in_bounds(n):
				continue
			var ni := idx(n)
			if room_at[ni] == -1 and zones[ni] == zone and walls[ni] == 0 and doors[ni] == 0:
				room_at[ni] = id
				queue.append(n)
	var room := {
		"id": id,
		"zone": zone,
		"cells": cells,
		"center": sum / cells.size() + Vector2(0.5, 0.5),
		"issues": [] as Array[String],
	}
	rooms.append(room)
	room["issues"] = _evaluate_room(room)


func _evaluate_room(room: Dictionary) -> Array[String]:
	var def: Dictionary = Defs.ZONES[room["zone"]]
	var cells: Array[Vector2i] = room["cells"]
	var id: int = room["id"]
	var issues: Array[String] = []

	if depth > 0 and not personnel_lift_ok:
		issues.append("No powered personnel lift to the surface")
	if depth > 0 and int(room["zone"]) == Defs.Zone.CONTAINMENT and not freight_lift_ok:
		issues.append("Needs a powered freight lift to bring anomalies down")

	var min_area: int = def["min_area"]
	if cells.size() < min_area:
		issues.append("Too small (%d/%d tiles)" % [cells.size(), min_area])

	var req_floor: int = def["floor"]
	var bad_floor := 0
	for c in cells:
		var f := int(floors[idx(c)])
		if (req_floor == -1 and f == Defs.Floor.GROUND) or (req_floor != -1 and f != req_floor):
			bad_floor += 1
	if bad_floor > 0:
		var floor_name: String = "flooring" if req_floor == -1 else Defs.FLOORS[req_floor]["name"]
		issues.append("Needs %s (%d tiles missing)" % [floor_name, bad_floor])

	if def["enclosed"]:
		var open := false
		var weak_walls := {}
		var door_cells := {}
		var weak_doors := {}
		var unpowered_doors := {}
		var min_wall: int = def["min_wall"]
		var min_door: int = def["min_door"]
		for c in cells:
			for d in Defs.DIRS:
				var n := c + d
				if not in_bounds(n):
					open = true
					continue
				var ni := idx(n)
				if walls[ni] != 0:
					if Defs.wall_grade(walls[ni]) < Defs.wall_grade(min_wall):
						weak_walls[n] = true
				elif doors[ni] != 0:
					door_cells[n] = true
					if Defs.door_grade(doors[ni]) < Defs.door_grade(min_door):
						weak_doors[n] = true
					if power_state[ni] == 2:
						unpowered_doors[n] = true
				elif room_at[ni] != id:
					open = true
		if open:
			issues.append("Not enclosed by walls")
		if door_cells.is_empty():
			issues.append("Needs a door")
		if not weak_walls.is_empty():
			issues.append("Walls must be %s or stronger (%d weak)" % [Defs.WALLS[min_wall]["name"], weak_walls.size()])
		if not weak_doors.is_empty():
			issues.append("Doors must be %s or better" % Defs.DOORS[min_door]["name"])
		if not unpowered_doors.is_empty():
			issues.append("Door has no power (connect a cable to a generator)")
	# Enclosed rooms and everything underground need light
	if def["enclosed"] or depth > 0:
		var brightest := 0
		for c in cells:
			brightest = maxi(brightest, int(light[idx(c)]))
		if brightest < 60:
			issues.append("Too dark: needs powered lamps")
	# Furniture the room type needs (any item touching one of the room's tiles counts)
	var needs: Array = Defs.ROOM_FURNITURE.get(int(room["zone"]), [])
	if not needs.is_empty():
		var present := {}
		for c in cells:
			if furniture[idx(c)] == 0:
				continue
			var fa := furniture_anchor(c)
			if fa.x >= 0:
				present[Defs.furn_id(int(furniture[idx(fa)]))] = true
		var missing: Array[String] = []
		for options: Array in needs:
			var ok := false
			for o: int in options:
				if present.has(o):
					ok = true
			if not ok:
				var names: Array[String] = []
				for o: int in options:
					names.append(String(Defs.FURNITURE[o]["name"]))
				missing.append(" or ".join(names))
		if not missing.is_empty():
			issues.append("Needs furniture: %s" % ", ".join(missing))
	return issues


func to_dict() -> Dictionary:
	return {
		"width": width,
		"location": location_id,
		"depth": depth,
		"height": height,
		"floors": Marshalls.raw_to_base64(floors),
		"walls": Marshalls.raw_to_base64(walls),
		"doors": Marshalls.raw_to_base64(doors),
		"zones": Marshalls.raw_to_base64(zones),
		"terrain": Marshalls.raw_to_base64(terrain),
		"lifts": Marshalls.raw_to_base64(lifts),
		"cables": Marshalls.raw_to_base64(cables),
		"objects": Marshalls.raw_to_base64(objects),
		"furniture": Marshalls.raw_to_base64(furniture),
	}


static func from_dict(d: Dictionary) -> Facility:
	var f := Facility.new(int(d["width"]), int(d["height"]))
	var n := f.width * f.height
	var layers := {
		"floors": Marshalls.base64_to_raw(d["floors"]),
		"walls": Marshalls.base64_to_raw(d["walls"]),
		"doors": Marshalls.base64_to_raw(d["doors"]),
		"zones": Marshalls.base64_to_raw(d["zones"]),
	}
	if d.has("terrain"):
		layers["terrain"] = Marshalls.base64_to_raw(d["terrain"])
	for key: String in ["lifts", "cables", "objects", "furniture"]:
		if d.has(key):
			layers[key] = Marshalls.base64_to_raw(d[key])
	f.depth = int(d.get("depth", 0))
	f.location_id = String(d.get("location", Locations.DEFAULT_ID))
	for key: String in layers:
		var raw: PackedByteArray = layers[key]
		if raw.size() != n:
			push_error("Save layer %s has wrong size" % key)
			return null
	f.floors = layers["floors"]
	f.walls = layers["walls"]
	f.doors = layers["doors"]
	f.zones = layers["zones"]
	if layers.has("terrain"):
		f.terrain = layers["terrain"]
	if layers.has("lifts"):
		f.lifts = layers["lifts"]
	if layers.has("cables"):
		f.cables = layers["cables"]
	if layers.has("objects"):
		f.objects = layers["objects"]
	if layers.has("furniture"):
		f.furniture = layers["furniture"]
	f.recompute_rooms()
	return f


# ---------------------------------------------------------------- terrain generation

## Creates an empty site for a location, with procedurally generated terrain.
static func generate(loc: Dictionary, seed_value: int) -> Facility:
	var size: Vector2i = loc["size"]
	var f := Facility.new(size.x, size.y)
	f.location_id = loc["id"]
	var center := Vector2(size) / 2.0
	var clear_radius := 13.0

	var rock_noise := FastNoiseLite.new()
	rock_noise.seed = seed_value
	rock_noise.frequency = 0.07
	rock_noise.fractal_octaves = 3
	var water_noise := FastNoiseLite.new()
	water_noise.seed = seed_value + 101
	water_noise.frequency = 0.035
	water_noise.fractal_octaves = 2

	var in_clearing := func(x: int, y: int) -> bool:
		return Vector2(x + 0.5, y + 0.5).distance_to(center) < clear_radius

	match String(loc["shape"]):
		"island":
			for y in size.y:
				for x in size.x:
					var d := Vector2((x + 0.5 - center.x) / (size.x * 0.5), (y + 0.5 - center.y) / (size.y * 0.5))
					var edge := 0.8 + water_noise.get_noise_2d(x, y) * 0.25
					if d.length() > edge:
						f.terrain[y * size.x + x] = Defs.Terrain.WATER
		"river":
			var phase := float(seed_value % 628) / 100.0
			for x in size.x:
				var cy := size.y * 0.8 + sin(x * 0.07 + phase) * size.y * 0.1 \
					+ water_noise.get_noise_1d(x) * 6.0
				var half_width := 2.0 + (water_noise.get_noise_1d(x + 500) + 1.0)
				for y in size.y:
					if absf(y + 0.5 - cy) < half_width:
						f.terrain[y * size.x + x] = Defs.Terrain.WATER
		_:
			f._scatter(water_noise, float(loc["water"]), Defs.Terrain.WATER, in_clearing)

	f._scatter(rock_noise, float(loc["rock"]), Defs.Terrain.OBSTACLE, in_clearing)
	return f


## Marks the highest-noise `density` fraction of open cells with `kind`.
func _scatter(noise: FastNoiseLite, density: float, kind: int, excluded: Callable) -> void:
	if density <= 0.0:
		return
	var values := PackedFloat32Array()
	values.resize(width * height)
	var sorted: Array[float] = []
	for y in height:
		for x in width:
			var v := noise.get_noise_2d(x, y)
			values[y * width + x] = v
			sorted.append(v)
	sorted.sort()
	var threshold: float = sorted[clampi(int((1.0 - density) * sorted.size()), 0, sorted.size() - 1)]
	for y in height:
		for x in width:
			var i := y * width + x
			if values[i] > threshold and terrain[i] == Defs.Terrain.OPEN and not excluded.call(x, y):
				terrain[i] = kind
