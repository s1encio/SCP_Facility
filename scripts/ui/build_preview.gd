class_name BuildPreview
extends SubViewportContainer
## A small live picture of a build option, rendered by a real WorldView on a
## tiny throw-away underground facility, so the preview always matches the game.
##
## kind: "floor", "wall", "door", "lift", "lamp", "wall_lamp", "generator",
##       "cable", "furniture", "zone"

const VIEW_SIZE := Vector2i(280, 170)
const MAP := Vector2i(14, 10)
## Tiles shown in the picture (x, y, w, h). Everything else (like the hidden
## generator that powers the item) sits outside it.
const REGION := Rect2i(3, 2, 8, 5)

var _vp: SubViewport
var _cam: Camera2D
var _view: WorldView
var _key := ""


func _init() -> void:
	stretch = true
	custom_minimum_size = Vector2(VIEW_SIZE)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vp = SubViewport.new()
	_vp.size = VIEW_SIZE
	_vp.transparent_bg = false
	_vp.disable_3d = true
	_vp.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(_vp)
	_cam = Camera2D.new()
	_vp.add_child(_cam)


## Shows the given option. Rebuilds only when something changed.
func show_item(kind: String, id: int, rot: int = 0) -> void:
	var key := "%s:%d:%d" % [kind, id, rot]
	if key == _key:
		return
	_key = key
	var region := REGION
	var f: Facility
	if kind == "module":
		var ms: Vector2i = Modules.MODULES[id]["size"]
		f = _build_module(id)
		region = Rect2i(2, 2, ms.x, ms.y + 1)
	else:
		f = _build(kind, id, rot)
	if _view:
		_view.queue_free()
	_view = WorldView.new()
	_view.facility = f
	_view.show_grid = false
	_vp.add_child(_view)
	_vp.move_child(_view, 0)
	_view.zones_visible = kind == "zone"
	_view.power_visible = kind == "cable"
	var t := float(Defs.TILE)
	var region_px := Vector2(region.size) * t
	var z := minf(VIEW_SIZE.x / region_px.x, VIEW_SIZE.y / region_px.y)
	_cam.zoom = Vector2(z, z)
	_cam.position = (Vector2(region.position) + Vector2(region.size) / 2.0) * t


static func _build(kind: String, id: int, rot: int) -> Facility:
	var f := Facility.new(MAP.x, MAP.y)
	f.depth = 1
	f.location_id = "alps"
	f.terrain.fill(Defs.Terrain.OBSTACLE)
	var o := REGION.position
	for y in range(REGION.position.y - 1, REGION.end.y + 1):
		for x in range(REGION.position.x - 1, REGION.end.x + 1):
			_put(f, Vector2i(x, y), "terrain", Defs.Terrain.OPEN)
			_put(f, Vector2i(x, y), "floor", Defs.Floor.CONCRETE)
	var lit := true            # flat light everywhere (false = only lamps light it)
	var target := Vector2i(-1, -1)  # cell the hidden generator should power
	match kind:
		"floor":
			_fill(f, REGION, "floor", id)
		"zone":
			_fill(f, REGION, "floor", Defs.Floor.TILE)
			_fill(f, Rect2i(o.x + 1, o.y, 6, 5), "zone", id)
		"wall":
			_fill(f, REGION, "floor", Defs.Floor.TILE)
			_outline(f, Rect2i(o.x + 1, o.y + 1, 6, 4), id)
		"door":
			var span := int(Defs.DOORS[id]["width"]) if Defs.DOORS.has(id) else 1
			var wall := Defs.Wall.HEAVY if id == Defs.Door.CONTAINMENT else Defs.Wall.CONCRETE
			_fill(f, Rect2i(o.x, o.y + 2, REGION.size.x, 1), "wall", wall)
			var start := o.x + 4 - span / 2
			for k in span:
				_put(f, Vector2i(start + k, o.y + 2), "wall", 0)
				_put(f, Vector2i(start + k, o.y + 2), "door", id)
			target = Vector2i(start, o.y + 2)
		"lift":
			var size := Defs.lift_size(id)
			var a := Vector2i(o.x + 4 - size / 2, o.y + 1 + (3 - size) / 2)
			for dy in size:
				for dx in size:
					var c := a + Vector2i(dx, dy)
					_put(f, c, "lift", id if dx == 0 and dy == 0 else 2)
					_put(f, c, "floor", Defs.Floor.REINFORCED)
			target = a
		"lamp", "wall_lamp":
			_fill(f, REGION, "floor", Defs.Floor.TILE)
			_outline(f, Rect2i(o.x, o.y, REGION.size.x, REGION.size.y + 1), Defs.Wall.LAB)
			target = Vector2i(o.x + 4, o.y + (0 if kind == "wall_lamp" else 2))
			_put(f, target, "object", Defs.Obj.WALL_LAMP if kind == "wall_lamp" else Defs.Obj.LAMP)
			lit = false
		"generator", "mega_generator":
			_outline(f, Rect2i(o.x, o.y, REGION.size.x, REGION.size.y + 1), Defs.Wall.STEEL)
			var mega: bool = kind == "mega_generator"
			var g := Vector2i(o.x + (1 if mega else 2), o.y + (1 if mega else 2))
			var gs := Defs.MEGA_GEN_SIZE if mega else Defs.GENERATOR_SIZE
			for dy in gs:
				for dx in gs:
					_put(f, g + Vector2i(dx, dy), "object", (Defs.Obj.MEGA_GEN if mega else Defs.Obj.GENERATOR) \
						if dx == 0 and dy == 0 else Defs.Obj.GEN_PART)
			var lamp := Vector2i(o.x + 5, o.y + 2)
			_put(f, lamp, "object", Defs.Obj.LAMP)
			for x in range(g.x + gs, lamp.x + 1):
				_put(f, Vector2i(x, g.y), "cable", 1)
			lit = false
		"cable":
			var pts := [Vector2i(o.x + 1, o.y + 1), Vector2i(o.x + 5, o.y + 1), Vector2i(o.x + 5, o.y + 3)]
			for x in range(pts[0].x, pts[1].x + 1):
				_put(f, Vector2i(x, pts[0].y), "cable", 1)
			for y in range(pts[1].y, pts[2].y + 1):
				_put(f, Vector2i(pts[1].x, y), "cable", 1)
			_put(f, pts[2], "object", Defs.Obj.LAMP)
			target = pts[0]
		"furniture":
			_fill(f, REGION, "floor", Defs.Floor.TILE if id != Defs.Furn.BED else Defs.Floor.REINFORCED)
			if Defs.FURNITURE.has(id):
				var fs := Defs.furn_size(id, rot)
				var a := Vector2i(o.x + 4 - (fs.x + 1) / 2, REGION.end.y - 1 - fs.y)
				a.y = maxi(a.y, o.y + 1)
				for dy in fs.y:
					for dx in fs.x:
						_put(f, a + Vector2i(dx, dy), "furniture",
							(rot << 6) | id if dx == 0 and dy == 0 else Defs.FURN_PART)
				target = a
	if target.x >= 0:
		# Hidden generator in the top-left corner, cabled to the item
		_put(f, Vector2i(0, 0), "object", Defs.Obj.GENERATOR)
		for c in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			_put(f, c, "object", Defs.Obj.GEN_PART)
		for x in range(2, target.x + 1):
			_put(f, Vector2i(x, 0), "cable", 1)
		for y in range(0, target.y + 1):
			_put(f, Vector2i(target.x, y), "cable", 1)
	var saved: Dictionary = PowerGrid.last_summary
	PowerGrid.compute([f])
	PowerGrid.last_summary = saved
	if lit:
		for i in f.light.size():
			f.light[i] = maxi(int(f.light[i]), 215)
	f.recompute_rooms()
	return f


## A module at (2, 2) on a dark underground map, powered through its cable stub.
static func _build_module(id: int) -> Facility:
	var ms: Vector2i = Modules.MODULES[id]["size"]
	var f := Facility.new(ms.x + 4, ms.y + 5)
	f.depth = 1
	f.location_id = "alps"
	f.terrain.fill(Defs.Terrain.OBSTACLE)
	for y in range(1, ms.y + 4):
		for x in range(1, ms.x + 3):
			_put(f, Vector2i(x, y), "terrain", Defs.Terrain.OPEN)
			_put(f, Vector2i(x, y), "floor", Defs.Floor.CONCRETE)
	var stub := Modules.apply_raw(f, id, Vector2i(2, 2))
	if stub.x >= 0:
		_put(f, Vector2i(0, 0), "object", Defs.Obj.GENERATOR)
		for c in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			_put(f, c, "object", Defs.Obj.GEN_PART)
		for y in range(0, f.height):
			_put(f, Vector2i(0, y), "cable", 1)
		for x in range(0, stub.x + 1):
			_put(f, Vector2i(x, f.height - 1), "cable", 1)
		for y in range(stub.y, f.height):
			_put(f, Vector2i(stub.x, y), "cable", 1)
	var saved: Dictionary = PowerGrid.last_summary
	PowerGrid.compute([f])
	PowerGrid.last_summary = saved
	for i in f.light.size():
		f.light[i] = maxi(int(f.light[i]), 150)
	f.recompute_rooms()
	return f


static func _put(f: Facility, c: Vector2i, field: String, v: int) -> void:
	if not f.in_bounds(c):
		return
	var arr: PackedByteArray = f.get(field + "s") if field != "terrain" and field != "furniture" else f.get(field)
	arr[f.idx(c)] = v
	f.set(field + "s" if field != "terrain" and field != "furniture" else field, arr)


static func _fill(f: Facility, r: Rect2i, field: String, v: int) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			_put(f, Vector2i(x, y), field, v)


static func _outline(f: Facility, r: Rect2i, wall: int) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if x == r.position.x or x == r.end.x - 1 or y == r.position.y or y == r.end.y - 1:
				_put(f, Vector2i(x, y), "wall", wall)
