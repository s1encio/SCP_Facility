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
const MATERIALS := {
	"tex_wall_face": "res://assets/textures/wall_face.png",
	"tex_wall_cap": "res://assets/textures/wall_cap.png",
	"tex_concrete": "res://assets/textures/floor_concrete.png",
	"tex_tile": "res://assets/textures/floor_tile.png",
	"tex_steel": "res://assets/textures/floor_steel.png",
}
static var _door_tex: Texture2D
static var _door_fronts := {}
static var _panel_tex: Texture2D
## Must match FACE_H in shaders/facility.gdshader: share of a tile taken by a wall's front face.
const WALL_FACE_H := 0.68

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
	_decor.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	_decor.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(_decor)
	var zone_colors: Array[Color] = []
	for z in Defs.ZONES.size():
		zone_colors.append(Defs.ZONES[z]["color"])
	_material.set_shader_parameter("zone_colors", zone_colors)
	_material.set_shader_parameter("show_grid", show_grid)
	_material.set_shader_parameter("wall_concrete", Defs.WALLS[Defs.Wall.CONCRETE]["color"])
	_material.set_shader_parameter("wall_reinforced", Defs.WALLS[Defs.Wall.REINFORCED]["color"])
	for param: String in MATERIALS:
		_material.set_shader_parameter(param, _mipmapped(MATERIALS[param]))
	if _door_tex == null:
		_door_tex = _mipmapped("res://assets/textures/door_metal.png")
		_door_fronts = {
			Defs.Door.STANDARD: _texture_or_custom("door_standard.png"),
			Defs.Door.SECURITY: _texture_or_custom("door_security.png"),
			Defs.Door.CONTAINMENT: _texture_or_custom("door_gate.png"),
		}
		_panel_tex = _texture_or_custom("door_panel.png")
	refresh()


## Uses assets/textures/custom/<file> if you put your own image there, else the built-in one.
static func _texture_or_custom(file: String) -> Texture2D:
	var custom := "res://assets/textures/custom/" + file
	if ResourceLoader.exists(custom):
		return _mipmapped(custom)
	return _mipmapped("res://assets/textures/" + file)


## Loads a texture and rebuilds it with mipmaps so it stays clean when zoomed out.
static func _mipmapped(path: String) -> Texture2D:
	var tex: Texture2D = load(path)
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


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


const GUNMETAL := Color(0.19, 0.195, 0.2)
const FRAME_METAL := Color(0.14, 0.145, 0.15)
const TRIM_RED := Color(0.5, 0.1, 0.09)


func _draw_door(ci: CanvasItem, r: Rect2, door: int, c: Vector2i) -> void:
	var t := r.size.x
	var h := t / 2.0
	var horizontal := facility.door_is_horizontal(c)
	if horizontal and _door_fronts.has(door):
		_draw_door_front(ci, r, door, c)
		return

	# Shadow (world space, falls bottom-right like everything else)
	ci.draw_rect(Rect2(r.position + Vector2(3, 5), r.size - Vector2(3, 4)), Color(0, 0, 0, 0.2))
	# Draw in door-local space: the passage runs along local Y, the leaves span local X.
	ci.draw_set_transform(r.get_center(), 0.0 if horizontal else PI / 2.0, Vector2.ONE)

	var heavy := door == Defs.Door.CONTAINMENT
	var thick: float = {Defs.Door.STANDARD: 0.22, Defs.Door.SECURITY: 0.28, Defs.Door.CONTAINMENT: 0.46}[door] * t
	var jamb := 4.0 if not heavy else 6.0

	# Floor threshold: worn dark steel strip
	var plate := Rect2(-h + jamb, -h + 2, t - jamb * 2, t - 4)
	ci.draw_rect(plate, Color(0.17, 0.175, 0.18))
	ci.draw_rect(Rect2(plate.position.x, -thick / 2.0 - 3, plate.size.x, thick + 6), Color(0.11, 0.11, 0.115))
	ci.draw_rect(plate, Color(0.08, 0.08, 0.085), false, 1.0)

	# Frame: dark metal jambs and, for the heavy gate, a header with a red trim band
	var frame_h := thick + (12.0 if heavy else 8.0)
	for sx in [-1.0, 1.0]:
		var jr := Rect2(Vector2(-h if sx < 0 else h - jamb, -frame_h / 2.0), Vector2(jamb, frame_h))
		ci.draw_rect(jr, FRAME_METAL)
		ci.draw_rect(Rect2(jr.position, Vector2(jr.size.x, 1.5)), FRAME_METAL.lightened(0.35))
		ci.draw_rect(jr, Color(0.04, 0.04, 0.045), false, 1.0)
	if heavy:
		var header := Rect2(-h, -frame_h / 2.0, t, 4)
		ci.draw_rect(header, FRAME_METAL.lightened(0.05))
		ci.draw_rect(Rect2(-h + jamb, -frame_h / 2.0 + 1, t - jamb * 2, 2), TRIM_RED)

	var lx := -h + jamb
	var lw := t - jamb * 2.0
	var leaf := Rect2(lx, -thick / 2.0, lw, thick)
	match door:
		Defs.Door.STANDARD:
			_draw_leaf(ci, leaf, GUNMETAL)
			# Recessed panel line and a small lever handle
			ci.draw_rect(leaf.grow(-2.0), GUNMETAL.darkened(0.25), false, 1.0)
			ci.draw_line(Vector2(leaf.end.x - 6, 0), Vector2(leaf.end.x - 3, 0), Color(0.55, 0.55, 0.56), 1.5)
			_draw_button_panel(ci, Vector2(h + 1, frame_h / 2.0 - 2), false)
		Defs.Door.SECURITY:
			var half_w := lw / 2.0
			_draw_leaf(ci, Rect2(lx, leaf.position.y, half_w, thick), GUNMETAL)
			_draw_leaf(ci, Rect2(lx + half_w, leaf.position.y, half_w, thick), GUNMETAL)
			ci.draw_line(Vector2(0, -thick / 2.0), Vector2(0, thick / 2.0), Color(0.03, 0.03, 0.035), 1.5)
			# Thin red trim along the leading edge
			ci.draw_rect(Rect2(lx + 2, -thick / 2.0 + 1.5, lw - 4, 1.2), Color(TRIM_RED, 0.9))
			_draw_button_panel(ci, Vector2(h + 1, frame_h / 2.0 - 3), true)
		Defs.Door.CONTAINMENT:
			var half_w := lw / 2.0
			var dark := Color(0.12, 0.12, 0.125)
			for side in [-1.0, 1.0]:
				var hl := Rect2(lx if side < 0 else lx + half_w, leaf.position.y, half_w, thick)
				_draw_leaf(ci, hl, dark)
				# Angled red trim converging on the centre seam
				var inner_x := hl.end.x - 2.0 if side < 0 else hl.position.x + 2.0
				var outer_x := hl.position.x + 3.0 if side < 0 else hl.end.x - 3.0
				var top := hl.position.y + 3.0
				var bot := hl.end.y - 3.0
				var mid := 0.0
				ci.draw_polyline(PackedVector2Array([Vector2(outer_x, top), Vector2(inner_x, mid), Vector2(outer_x, bot)]), TRIM_RED, 2.0)
				ci.draw_line(Vector2(outer_x, top), Vector2(outer_x, bot), Color(TRIM_RED, 0.6), 1.0)
			ci.draw_line(Vector2(0, -thick / 2.0), Vector2(0, thick / 2.0), Color(0.02, 0.02, 0.02), 2.0)
			_draw_button_panel(ci, Vector2(h + 1, frame_h / 2.0 - 3), true)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Door in a horizontal wall: seen from the front, filling the wall-face band of the tile.
func _draw_door_front(ci: CanvasItem, r: Rect2, door: int, c: Vector2i) -> void:
	var t := r.size.x
	var face_top := r.position.y + t * (1.0 - WALL_FACE_H)
	var face := Rect2(r.position.x, face_top, t, t * WALL_FACE_H)
	ci.draw_texture_rect(_door_fronts[door], face, false)
	# Thin dark line where the header meets the door frame
	ci.draw_line(Vector2(face.position.x, face_top), Vector2(face.end.x, face_top), Color(0, 0, 0, 0.5), 1.0)
	# Control box on the wall face to the right of the door (or left if that side has a door)
	var right := c + Vector2i.RIGHT
	var side := 1.0
	if facility.in_bounds(right) and facility.doors[facility.idx(right)] != 0:
		side = -1.0
	var pw := t * 0.2
	var ph := pw * 68.0 / 48.0
	var px := (r.end.x + t * 0.08) if side > 0 else (r.position.x - t * 0.08 - pw)
	var panel := Rect2(px, face_top + t * WALL_FACE_H * 0.18, pw, ph)
	ci.draw_rect(Rect2(panel.position + Vector2(1.5, 2), panel.size), Color(0, 0, 0, 0.35))
	ci.draw_texture_rect(_panel_tex, panel, false)


## A door leaf: worn metal with a lit top edge, dark bottom edge and grime.
func _draw_leaf(ci: CanvasItem, r: Rect2, col: Color) -> void:
	ci.draw_rect(r, col)
	if _door_tex:
		# Worn metal texture, tinted to the leaf colour, at 4x density
		var tint := Color(col.r * 2.1, col.g * 2.1, col.b * 2.1)
		ci.draw_texture_rect_region(_door_tex, r, Rect2(r.position * 4.0, r.size * 4.0), tint)
	ci.draw_rect(Rect2(r.position, Vector2(r.size.x, 1.5)), col.lightened(0.3))
	ci.draw_rect(Rect2(r.position + Vector2(0, r.size.y - 1.5), Vector2(r.size.x, 1.5)), col.darkened(0.45))
	var seed_x := int(r.position.x * 7.0 + r.size.y * 3.0)
	for k in 3:
		var gx := r.position.x + fmod(float((seed_x + k * 37) % 97), maxf(r.size.x - 4.0, 1.0)) + 1.0
		ci.draw_rect(Rect2(gx, r.position.y + 2, 2, r.size.y - 4), Color(0, 0, 0, 0.12))
	ci.draw_rect(r, Color(0.03, 0.03, 0.035), false, 1.0)


## Small wall-mounted control box with a red push button (and a reader screen).
func _draw_button_panel(ci: CanvasItem, pos: Vector2, with_screen: bool) -> void:
	var box := Rect2(pos, Vector2(6, 9 if with_screen else 7))
	ci.draw_rect(Rect2(box.position + Vector2(1, 1.5), box.size), Color(0, 0, 0, 0.35))
	ci.draw_rect(box, Color(0.1, 0.1, 0.105))
	ci.draw_rect(box, Color(0.3, 0.3, 0.31), false, 1.0)
	if with_screen:
		ci.draw_rect(Rect2(box.position + Vector2(1.5, 1.5), Vector2(3, 2.5)), Color(0.32, 0.38, 0.34))
	ci.draw_circle(box.position + Vector2(3, box.size.y - 2.5), 1.4, Color(0.75, 0.12, 0.1))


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
