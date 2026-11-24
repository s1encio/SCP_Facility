class_name WorldView
extends Node2D
## Renders the facility.
##
## The ground (terrain, water, floors, walls, shadows, zone tints) is drawn by
## shaders/facility.gdshader on one big rectangle, fed by two data textures with
## one texel per tile. Doors are drawn on top with _draw; room labels and warnings
## only appear in the zones map mode (zones_visible = true).
## Call refresh() after the facility changes.

const SHADER := preload("res://shaders/facility.gdshader")
const GROUND_STYLES := {"grass": 0, "sand": 1, "snow": 2}
const OBSTACLE_STYLES := {"rock": 0, "trees": 1, "ice": 2}

const LABEL_OK := Color(1, 1, 1, 0.92)
const LABEL_BAD := Color(1, 0.55, 0.5)
const OUTLINE_BAD := Color(1, 0.3, 0.25, 0.85)
const HAZARD_BLACK := Color(0.08, 0.08, 0.08)

var facility: Facility
var show_grid := true:
	set(v):
		show_grid = v
		if _material:
			_material.set_shader_parameter("show_grid", v)

## Map mode: false = normal view, true = zones overlay. Transitions smoothly.
var zones_visible := false:
	set(v):
		zones_visible = v
		set_process(true)
var _zone_view := 0.0

var _ground: ColorRect
var _material: ShaderMaterial
var _decor: Overlay
var _cells_tex: ImageTexture
var _mask_tex: ImageTexture
var _cells_bytes := PackedByteArray()
var _mask_bytes := PackedByteArray()


func _ready() -> void:
	_material = ShaderMaterial.new()
	_material.shader = SHADER
	_ground = ColorRect.new()
	_ground.material = _material
	_ground.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_ground)
	_decor = Overlay.new()
	_decor.draw_callback = _draw_decor
	add_child(_decor)
	var zone_colors: Array[Color] = []
	for z in Defs.ZONES.size():
		zone_colors.append(Defs.ZONES[z]["color"])
	_material.set_shader_parameter("zone_colors", zone_colors)
	_material.set_shader_parameter("show_grid", show_grid)
	_material.set_shader_parameter("wall_concrete", Defs.WALLS[Defs.Wall.CONCRETE]["color"])
	_material.set_shader_parameter("wall_reinforced", Defs.WALLS[Defs.Wall.REINFORCED]["color"])
	refresh()


func _process(delta: float) -> void:
	var target := 1.0 if zones_visible else 0.0
	_zone_view = move_toward(_zone_view, target, delta * 5.0)
	_material.set_shader_parameter("zone_view", _zone_view)
	_decor.queue_redraw()
	if is_equal_approx(_zone_view, target):
		set_process(false)


## Re-uploads the facility data to the GPU and redraws doors/labels.
func refresh() -> void:
	if facility == null or _material == null:
		return
	var w := facility.width
	var h := facility.height
	var n := w * h
	_cells_bytes.resize(n * 4)
	_mask_bytes.resize(n * 4)
	for i in n:
		var j := i * 4
		_cells_bytes[j] = facility.floors[i]
		_cells_bytes[j + 1] = facility.walls[i]
		_cells_bytes[j + 2] = facility.doors[i]
		_cells_bytes[j + 3] = facility.zones[i]
		var t := facility.terrain[i]
		_mask_bytes[j] = 255 if t == Defs.Terrain.WATER else 0
		_mask_bytes[j + 1] = 255 if t == Defs.Terrain.OBSTACLE else 0
		_mask_bytes[j + 2] = 0
		_mask_bytes[j + 3] = 255
	var cells_img := Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, _cells_bytes)
	var mask_img := Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, _mask_bytes)
	if _cells_tex and _cells_tex.get_size() == Vector2(w, h):
		_cells_tex.update(cells_img)
		_mask_tex.update(mask_img)
	else:
		_cells_tex = ImageTexture.create_from_image(cells_img)
		_mask_tex = ImageTexture.create_from_image(mask_img)
		_material.set_shader_parameter("cells", _cells_tex)
		_material.set_shader_parameter("mask", _mask_tex)

	var loc := facility.location()
	_material.set_shader_parameter("map_size", Vector2(w, h))
	_material.set_shader_parameter("ground_color", loc["ground"])
	_material.set_shader_parameter("obstacle_color", loc["obstacle_color"])
	_material.set_shader_parameter("water_color", loc["water_color"])
	_material.set_shader_parameter("ground_style", GROUND_STYLES.get(loc.get("ground_style", "grass"), 0))
	_material.set_shader_parameter("obstacle_style", OBSTACLE_STYLES.get(loc.get("style", "rock"), 0))
	_ground.position = Vector2.ZERO
	_ground.size = Vector2(w, h) * Defs.TILE
	_decor.queue_redraw()


# ---------------------------------------------------------------- decor layer

func _draw_decor(ci: CanvasItem) -> void:
	if facility == null:
		return
	var t := float(Defs.TILE)
	var w := facility.width
	for i in facility.doors.size():
		if facility.doors[i] != 0:
			var c := Vector2i(i % w, i / w)
			_draw_door(ci, Rect2(Vector2(c) * t, Vector2(t, t)), int(facility.doors[i]), c)
	if _zone_view > 0.01:
		_draw_rooms(ci, _zone_view)
	ci.draw_rect(Rect2(Vector2.ZERO, Vector2(facility.width, facility.height) * t),
		Color(0.95, 0.78, 0.15, 0.5), false, 3.0)


func _draw_door(ci: CanvasItem, r: Rect2, door: int, c: Vector2i) -> void:
	var t := r.size.x
	var h := t / 2.0
	var horizontal := facility.door_is_horizontal(c)
	# Use the wall type next to the door for the frame colour
	var side := c + (Vector2i.LEFT if horizontal else Vector2i.UP)
	var wall_type := int(facility.walls[facility.idx(side)]) if facility.in_bounds(side) else 1
	var wall_col: Color = Defs.WALLS[maxi(wall_type, 1)]["color"]

	# Shadow (world space, falls bottom-right like everything else)
	ci.draw_rect(Rect2(r.position + Vector2(4, 5), r.size - Vector2(4, 4)), Color(0, 0, 0, 0.18))
	# Draw in door-local space: passage runs along local Y, leaves span local X.
	ci.draw_set_transform(r.get_center(), 0.0 if horizontal else PI / 2.0, Vector2.ONE)

	var thick: float = {Defs.Door.STANDARD: 0.2, Defs.Door.SECURITY: 0.3, Defs.Door.CONTAINMENT: 0.5}[door] * t
	var jamb := 5.0 if door != Defs.Door.CONTAINMENT else 7.0

	# Threshold plate
	var plate := Rect2(-h + jamb, -h, t - jamb * 2, t)
	ci.draw_rect(plate, Color(0.2, 0.21, 0.22))
	for k in 5:
		var y := -h + (k + 0.5) * t / 5.0
		ci.draw_line(Vector2(plate.position.x + 2, y), Vector2(plate.end.x - 2, y), Color(0.27, 0.28, 0.3), 1.0)
	ci.draw_rect(plate, Color(0.1, 0.1, 0.11), false, 1.0)

	# Jambs (wall-coloured posts with a lit top edge)
	var jamb_h := thick + 10.0
	for sx in [-1.0, 1.0]:
		var jr := Rect2(Vector2(-h if sx < 0 else h - jamb, -jamb_h / 2.0), Vector2(jamb, jamb_h))
		ci.draw_rect(jr, wall_col.darkened(0.15))
		ci.draw_rect(Rect2(jr.position, Vector2(jr.size.x, 2)), wall_col.lightened(0.2))
		ci.draw_rect(jr, wall_col.darkened(0.6), false, 1.0)

	var lx := -h + jamb
	var lw := t - jamb * 2.0
	var leaf := Rect2(lx, -thick / 2.0, lw, thick)
	match door:
		Defs.Door.STANDARD:
			var wood := Color(0.5, 0.34, 0.2)
			ci.draw_rect(leaf, wood)
			for k in 3:
				var y := leaf.position.y + (k + 1) * leaf.size.y / 4.0
				ci.draw_line(Vector2(leaf.position.x + 1, y), Vector2(leaf.end.x - 1, y + 0.5), wood.darkened(0.25), 1.0)
			ci.draw_rect(Rect2(leaf.position, Vector2(leaf.size.x, 1.5)), wood.lightened(0.25))
			ci.draw_circle(Vector2(leaf.end.x - 5, 0), 1.8, Color(0.85, 0.8, 0.6))
			ci.draw_rect(leaf, wood.darkened(0.55), false, 1.0)
		Defs.Door.SECURITY:
			var steel := Color(0.48, 0.52, 0.57)
			for half in [Rect2(lx, leaf.position.y, lw / 2.0, thick), Rect2(lx + lw / 2.0, leaf.position.y, lw / 2.0, thick)]:
				ci.draw_rect(half, steel)
				ci.draw_rect(Rect2(half.position, Vector2(half.size.x, 2)), steel.lightened(0.3))
				ci.draw_rect(Rect2(half.position + Vector2(0, half.size.y - 2), Vector2(half.size.x, 2)), steel.darkened(0.35))
				ci.draw_rect(half, steel.darkened(0.6), false, 1.0)
			# Blue status strip and centre seam
			ci.draw_rect(Rect2(lx + 2, -1, lw - 4, 2), Color(0.3, 0.65, 1.0, 0.9))
			ci.draw_line(Vector2(0, -thick / 2.0), Vector2(0, thick / 2.0), Color(0.08, 0.08, 0.1), 1.5)
			# Card reader on the jamb
			var reader := Rect2(Vector2(-h - 1, thick / 2.0 + 3), Vector2(6, 8))
			ci.draw_rect(reader, Color(0.1, 0.1, 0.11))
			ci.draw_rect(reader, Color(0.35, 0.35, 0.38), false, 1.0)
			ci.draw_circle(reader.position + Vector2(3, 2.5), 1.3, Color(0.35, 1.0, 0.45))
		Defs.Door.CONTAINMENT:
			var yellow := Color(0.85, 0.66, 0.1)
			ci.draw_rect(leaf, yellow.darkened(0.1))
			# Diagonal hazard stripes, clipped to the leaf
			var stripe_step := 7.0
			var x := leaf.position.x - leaf.size.y
			while x < leaf.end.x:
				var poly := PackedVector2Array([
					Vector2(x, leaf.end.y), Vector2(x + leaf.size.y, leaf.position.y),
					Vector2(x + leaf.size.y + stripe_step * 0.5, leaf.position.y), Vector2(x + stripe_step * 0.5, leaf.end.y)])
				var clipped := Geometry2D.intersect_polygons(poly, PackedVector2Array([
					leaf.position, Vector2(leaf.end.x, leaf.position.y), leaf.end, Vector2(leaf.position.x, leaf.end.y)]))
				for cp in clipped:
					ci.draw_colored_polygon(cp, Color(0.07, 0.07, 0.07))
				x += stripe_step
			# Interlocking chevron seam between the two leaves
			var zig := PackedVector2Array()
			var n := 4
			for k in n + 1:
				var y := leaf.position.y + k * leaf.size.y / n
				zig.append(Vector2(-2.5 if k % 2 == 0 else 2.5, y))
			ci.draw_polyline(zig, Color(0.05, 0.05, 0.05), 2.0)
			ci.draw_rect(Rect2(leaf.position, Vector2(leaf.size.x, 2)), Color(1, 1, 1, 0.25))
			ci.draw_rect(leaf, Color(0.05, 0.05, 0.05), false, 1.5)
			# Hydraulic housings and a red warning lamp
			for sx in [-1.0, 1.0]:
				var hx := -h + 1.0 if sx < 0 else h - 6.0
				ci.draw_rect(Rect2(hx, -thick / 2.0 - 7, 5, 4), Color(0.25, 0.27, 0.3))
				ci.draw_rect(Rect2(hx, thick / 2.0 + 3, 5, 4), Color(0.25, 0.27, 0.3))
			ci.draw_circle(Vector2(-h + 3.5, thick / 2.0 + 9), 2.2, Color(1.0, 0.18, 0.15))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_rooms(ci: CanvasItem, alpha: float) -> void:
	var t := float(Defs.TILE)
	var font: Font = UiStyle.FONT_MONO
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
					_draw_dashed_edge(ci, c, d, Color(OUTLINE_BAD, OUTLINE_BAD.a * alpha))
		var center: Vector2 = room["center"] * t
		var zone_name: String = Defs.ZONES[zone]["name"]
		var label := zone_name.to_upper() if not bad else "%s  (!)" % zone_name.to_upper()
		var fs := 12
		var text_size := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var pill := Rect2(center - Vector2(text_size.x / 2 + 8, 11), Vector2(text_size.x + 16, 20))
		ci.draw_rect(pill, Color(0.03, 0.035, 0.04, 0.8 * alpha))
		var zc: Color = Defs.ZONES[zone]["color"]
		zc.a = alpha
		ci.draw_rect(Rect2(pill.position, Vector2(3, pill.size.y)), Color(LABEL_BAD, alpha) if bad else zc)
		ci.draw_string(font, Vector2(pill.position.x + 9, center.y + 4), label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs,
			Color(LABEL_BAD, alpha) if bad else Color(LABEL_OK, alpha))


func _draw_dashed_edge(ci: CanvasItem, c: Vector2i, d: Vector2i, col: Color) -> void:
	var t := float(Defs.TILE)
	var p := Vector2(c) * t
	var a: Vector2
	var b: Vector2
	match d:
		Vector2i.LEFT:
			a = p
			b = p + Vector2(0, t)
		Vector2i.RIGHT:
			a = p + Vector2(t, 0)
			b = p + Vector2(t, t)
		Vector2i.UP:
			a = p
			b = p + Vector2(t, 0)
		_:
			a = p + Vector2(0, t)
			b = p + Vector2(t, t)
	ci.draw_dashed_line(a, b, col, 2.0, 6.0)
