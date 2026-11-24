class_name Facility
extends RefCounted
## Grid data model of the facility. Pure data, no rendering.
##
## Every cell has four layers: floor, wall, door and zone.
## Walls and doors are mutually exclusive; zones only exist on open cells.
## Rooms are connected areas of the same zone, recomputed after edits.

var width: int
var height: int
var floors := PackedByteArray()
var walls := PackedByteArray()
var doors := PackedByteArray()
var zones := PackedByteArray()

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
	return {"floor": floors[i], "wall": walls[i], "door": doors[i], "zone": zones[i]}


func set_cell(c: Vector2i, d: Dictionary) -> void:
	var i := idx(c)
	floors[i] = d["floor"]
	walls[i] = d["wall"]
	doors[i] = d["door"]
	zones[i] = d["zone"]


func is_solid(c: Vector2i) -> bool:
	if not in_bounds(c):
		return false
	var i := idx(c)
	return walls[i] != 0 or doors[i] != 0


## A door must sit in a wall line: solid on both left+right, or both up+down.
func can_place_door(c: Vector2i) -> bool:
	if not in_bounds(c):
		return false
	var horizontal := is_solid(c + Vector2i.LEFT) and is_solid(c + Vector2i.RIGHT)
	var vertical := is_solid(c + Vector2i.UP) and is_solid(c + Vector2i.DOWN)
	return horizontal or vertical


## True if the door at c sits in a horizontal wall line (walls left and right).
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
					if walls[ni] < min_wall:
						weak_walls[n] = true
				elif doors[ni] != 0:
					door_cells[n] = true
					if doors[ni] < min_door:
						weak_doors[n] = true
				elif room_at[ni] != id:
					open = true
		if open:
			issues.append("Not enclosed by walls")
		if door_cells.is_empty():
			issues.append("Needs a door")
		if not weak_walls.is_empty():
			issues.append("Walls must be %s (%d weak)" % [Defs.WALLS[min_wall]["name"], weak_walls.size()])
		if not weak_doors.is_empty():
			issues.append("Doors must be %s or better" % Defs.DOORS[min_door]["name"])
	return issues


func to_dict() -> Dictionary:
	return {
		"version": 1,
		"width": width,
		"height": height,
		"floors": Marshalls.raw_to_base64(floors),
		"walls": Marshalls.raw_to_base64(walls),
		"doors": Marshalls.raw_to_base64(doors),
		"zones": Marshalls.raw_to_base64(zones),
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
	for key: String in layers:
		var raw: PackedByteArray = layers[key]
		if raw.size() != n:
			push_error("Save layer %s has wrong size" % key)
			return null
	f.floors = layers["floors"]
	f.walls = layers["walls"]
	f.doors = layers["doors"]
	f.zones = layers["zones"]
	f.recompute_rooms()
	return f
