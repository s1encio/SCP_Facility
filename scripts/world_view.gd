class_name WorldView
extends Node2D
## Draws the facility grid. Redrawn only when the facility changes.

var facility: Facility
var show_grid := true

const GRID_COLOR := Color(1, 1, 1, 0.05)
const LABEL_OK := Color(1, 1, 1, 0.85)
const LABEL_BAD := Color(1, 0.45, 0.4, 0.95)
const OUTLINE_BAD := Color(1, 0.3, 0.25, 0.8)
const HAZARD_BLACK := Color(0.08, 0.08, 0.08)


func _draw() -> void:
	if facility == null:
		return
	var t := float(Defs.TILE)
	var w := facility.width
	var h := facility.height
	draw_rect(Rect2(0, 0, w * t, h * t), Defs.GROUND_COLOR)

	for y in h:
		for x in w:
			var i := y * w + x
			var r := Rect2(x * t, y * t, t, t)
			var f := int(facility.floors[i])
			if f != Defs.Floor.GROUND:
				_draw_floor(r, f, x, y)
			var z := int(facility.zones[i])
			if z != Defs.Zone.NONE:
				draw_rect(r, Defs.ZONES[z]["color"])

	if show_grid:
		for x in w + 1:
			draw_line(Vector2(x * t, 0), Vector2(x * t, h * t), GRID_COLOR)
		for y in h + 1:
			draw_line(Vector2(0, y * t), Vector2(w * t, y * t), GRID_COLOR)

	for y in h:
		for x in w:
			var i := y * w + x
			var r := Rect2(x * t, y * t, t, t)
			if facility.walls[i] != 0:
				_draw_wall(r, int(facility.walls[i]), Vector2i(x, y))
			elif facility.doors[i] != 0:
				_draw_door(r, int(facility.doors[i]), Vector2i(x, y))

	_draw_rooms()

	# Map border
	draw_rect(Rect2(0, 0, w * t, h * t), Color(0.9, 0.75, 0.1, 0.6), false, 3.0)


func _draw_floor(r: Rect2, f: int, x: int, y: int) -> void:
	var base: Color = Defs.FLOORS[f]["color"]
	# Small deterministic variation so large floors don't look flat.
	var noise := float((x * 73 + y * 151) % 7) * 0.006
	draw_rect(r, base.lightened(noise))
	match f:
		Defs.Floor.TILE:
			draw_rect(r.grow(-2), base.darkened(0.08), false, 1.0)
		Defs.Floor.REINFORCED:
			draw_line(r.position, r.end, base.lightened(0.12), 1.0)
			draw_rect(r.grow(-1), base.darkened(0.25), false, 1.0)


func _draw_wall(r: Rect2, wall: int, c: Vector2i) -> void:
	var col: Color = Defs.WALLS[wall]["color"]
	draw_rect(r, col)
	# Darken exposed edges so wall runs read as one solid shape.
	var edge := col.darkened(0.45)
	var e := 3.0
	if not facility.is_solid(c + Vector2i.UP):
		draw_rect(Rect2(r.position, Vector2(r.size.x, e)), edge)
	if not facility.is_solid(c + Vector2i.DOWN):
		draw_rect(Rect2(r.position + Vector2(0, r.size.y - e), Vector2(r.size.x, e)), edge)
	if not facility.is_solid(c + Vector2i.LEFT):
		draw_rect(Rect2(r.position, Vector2(e, r.size.y)), edge)
	if not facility.is_solid(c + Vector2i.RIGHT):
		draw_rect(Rect2(r.position + Vector2(r.size.x - e, 0), Vector2(e, r.size.y)), edge)
	if wall == Defs.Wall.REINFORCED:
		draw_rect(r.grow(-7), col.lightened(0.15), false, 1.0)


func _draw_door(r: Rect2, door: int, c: Vector2i) -> void:
	var col: Color = Defs.DOORS[door]["color"]
	var frame: Color = Defs.WALLS[Defs.Wall.CONCRETE]["color"].darkened(0.3)
	var t := r.size.x
	var slab: Rect2
	if facility.door_is_horizontal(c):
		draw_rect(Rect2(r.position, Vector2(4, t)), frame)
		draw_rect(Rect2(r.position + Vector2(t - 4, 0), Vector2(4, t)), frame)
		slab = Rect2(r.position + Vector2(4, t * 0.36), Vector2(t - 8, t * 0.28))
	else:
		draw_rect(Rect2(r.position, Vector2(t, 4)), frame)
		draw_rect(Rect2(r.position + Vector2(0, t - 4), Vector2(t, 4)), frame)
		slab = Rect2(r.position + Vector2(t * 0.36, 4), Vector2(t * 0.28, t - 8))
	draw_rect(slab, col)
	if door == Defs.Door.CONTAINMENT:
		# Hazard stripes
		var horizontal := slab.size.x > slab.size.y
		var n := 4
		for k in n:
			if horizontal:
				var sw := slab.size.x / (n * 2)
				draw_rect(Rect2(slab.position + Vector2(sw * (k * 2 + 1), 0), Vector2(sw, slab.size.y)), HAZARD_BLACK)
			else:
				var sh := slab.size.y / (n * 2)
				draw_rect(Rect2(slab.position + Vector2(0, sh * (k * 2 + 1)), Vector2(slab.size.x, sh)), HAZARD_BLACK)
	elif door == Defs.Door.SECURITY:
		draw_rect(slab, col.lightened(0.4), false, 1.0)
	draw_rect(slab, col.darkened(0.5), false, 1.0)


func _draw_rooms() -> void:
	var t := float(Defs.TILE)
	var font := ThemeDB.fallback_font
	for room: Dictionary in facility.rooms:
		var zone: int = room["zone"]
		var issues: Array = room["issues"]
		var cells: Array = room["cells"]
		var bad := not issues.is_empty()
		if bad:
			var id: int = room["id"]
			for c: Vector2i in cells:
				for d in Defs.DIRS:
					var n: Vector2i = c + d
					if facility.in_bounds(n) and facility.room_at[facility.idx(n)] == id:
						continue
					_draw_cell_edge(c, d, OUTLINE_BAD)
		if zone == Defs.Zone.CORRIDOR and not bad:
			continue
		var center: Vector2 = room["center"] * t
		var zone_name: String = Defs.ZONES[zone]["name"]
		var label := zone_name if not bad else "%s (!)" % zone_name
		var fs := 14
		var width := 260.0
		draw_string(font, center + Vector2(-width / 2 + 1, 6), label, HORIZONTAL_ALIGNMENT_CENTER, width, fs, Color(0, 0, 0, 0.7))
		draw_string(font, center + Vector2(-width / 2, 5), label, HORIZONTAL_ALIGNMENT_CENTER, width, fs, LABEL_BAD if bad else LABEL_OK)


func _draw_cell_edge(c: Vector2i, d: Vector2i, col: Color) -> void:
	var t := float(Defs.TILE)
	var p := Vector2(c) * t
	match d:
		Vector2i.LEFT:
			draw_line(p, p + Vector2(0, t), col, 2.0)
		Vector2i.RIGHT:
			draw_line(p + Vector2(t, 0), p + Vector2(t, t), col, 2.0)
		Vector2i.UP:
			draw_line(p, p + Vector2(t, 0), col, 2.0)
		Vector2i.DOWN:
			draw_line(p + Vector2(0, t), p + Vector2(t, t), col, 2.0)
