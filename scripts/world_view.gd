class_name WorldView
extends Node2D
## Renders the facility.
##
## The ground (terrain, water, floors, walls, shadows, zone tints) is drawn by
## shaders/facility.gdshader on one big rectangle, fed by two data textures with
## one texel per tile. Doors, room labels and warnings are drawn on top with _draw.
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
	_draw_rooms(ci)
	ci.draw_rect(Rect2(Vector2.ZERO, Vector2(facility.width, facility.height) * t),
		Color(0.95, 0.78, 0.15, 0.5), false, 3.0)


func _draw_door(ci: CanvasItem, r: Rect2, door: int, c: Vector2i) -> void:
	var col: Color = Defs.DOORS[door]["color"]
	var frame := Color(0.2, 0.21, 0.22)
	var t := r.size.x
	var horizontal := facility.door_is_horizontal(c)
	var post_a: Rect2
	var post_b: Rect2
	var slab: Rect2
	var thick := t * 0.3 if door != Defs.Door.CONTAINMENT else t * 0.4
	if horizontal:
		post_a = Rect2(r.position, Vector2(5, t))
		post_b = Rect2(r.position + Vector2(t - 5, 0), Vector2(5, t))
		slab = Rect2(r.position + Vector2(5, (t - thick) / 2), Vector2(t - 10, thick))
	else:
		post_a = Rect2(r.position, Vector2(t, 5))
		post_b = Rect2(r.position + Vector2(0, t - 5), Vector2(t, 5))
		slab = Rect2(r.position + Vector2((t - thick) / 2, 5), Vector2(thick, t - 10))
	# Drop shadow
	ci.draw_rect(Rect2(slab.position + Vector2(3, 4), slab.size), Color(0, 0, 0, 0.35))
	# Track the slab slides in
	var track := slab.grow(1.5)
	ci.draw_rect(track, Color(0.1, 0.1, 0.11))
	# Slab with a simple top-lit gradient
	ci.draw_rect(slab, col.darkened(0.15))
	var hi := slab
	if horizontal:
		hi.size.y *= 0.45
	else:
		hi.size.x *= 0.45
	ci.draw_rect(hi, col.lightened(0.12))
	match door:
		Defs.Door.CONTAINMENT:
			var n := 5
			for k in n:
				if horizontal:
					var sw := slab.size.x / (n * 2)
					ci.draw_rect(Rect2(slab.position + Vector2(sw * (k * 2 + 1), 0), Vector2(sw, slab.size.y)), Color(HAZARD_BLACK, 0.85))
				else:
					var sh := slab.size.y / (n * 2)
					ci.draw_rect(Rect2(slab.position + Vector2(0, sh * (k * 2 + 1)), Vector2(slab.size.x, sh)), Color(HAZARD_BLACK, 0.85))
		Defs.Door.SECURITY:
			ci.draw_circle(slab.get_center(), 2.5, Color(0.4, 1.0, 0.5))
		_:
			var mid := slab.get_center()
			if horizontal:
				ci.draw_line(mid - Vector2(0, slab.size.y / 2), mid + Vector2(0, slab.size.y / 2), col.darkened(0.5), 1.0)
			else:
				ci.draw_line(mid - Vector2(slab.size.x / 2, 0), mid + Vector2(slab.size.x / 2, 0), col.darkened(0.5), 1.0)
	ci.draw_rect(slab, col.darkened(0.55), false, 1.0)
	for post in [post_a, post_b]:
		ci.draw_rect(post, frame)
		ci.draw_rect(post, frame.lightened(0.25), false, 1.0)


func _draw_rooms(ci: CanvasItem) -> void:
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
					_draw_dashed_edge(ci, c, d, OUTLINE_BAD)
		if zone == Defs.Zone.CORRIDOR and not bad:
			continue
		var center: Vector2 = room["center"] * t
		var zone_name: String = Defs.ZONES[zone]["name"]
		var label := zone_name.to_upper() if not bad else "%s  (!)" % zone_name.to_upper()
		var fs := 12
		var text_size := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
		var pill := Rect2(center - Vector2(text_size.x / 2 + 8, 11), Vector2(text_size.x + 16, 20))
		ci.draw_rect(pill, Color(0.04, 0.05, 0.06, 0.72))
		var zc: Color = Defs.ZONES[zone]["color"]
		zc.a = 1.0
		ci.draw_rect(Rect2(pill.position, Vector2(3, pill.size.y)), LABEL_BAD if bad else zc)
		ci.draw_string(font, Vector2(pill.position.x + 9, center.y + 4), label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs,
			LABEL_BAD if bad else LABEL_OK)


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
