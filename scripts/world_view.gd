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
const TREE_KINDS := {"broadleaf": 0, "conifer": 1, "palm": 2}
const UNDERGROUND_FLOOR := Color(0.25, 0.235, 0.22)
const UNDERGROUND_ROCK := Color(0.3, 0.285, 0.27)
const MATERIALS := {
	"tex_wall_faces": "res://assets/textures/wall_faces.png",
	"tex_wall_cap": "res://assets/textures/wall_cap.png",
	"tex_concrete": "res://assets/textures/floor_concrete.png",
	"tex_tile": "res://assets/textures/floor_tile.png",
	"tex_steel": "res://assets/textures/floor_steel.png",
	"tex_grating": "res://assets/textures/floor_grating.png",
	"tex_carpet": "res://assets/textures/floor_carpet.png",
	"tex_terrazzo": "res://assets/textures/floor_terrazzo.png",
	"tex_vinyl": "res://assets/textures/floor_vinyl.png",
	"tex_hazard": "res://assets/textures/floor_hazard.png",
	"tex_soil": "res://assets/textures/ground_soil.png",
	"tex_rock": "res://assets/textures/terrain_rock.png",
	"tex_foliage": "res://assets/textures/terrain_foliage.png",
}
static var _door_tex: Texture2D
static var _door_fronts := {}
static var _panel_tex: Texture2D
static var _reader_tex: Texture2D
static var _gate_tex: Texture2D
static var _lift_tex: Texture2D
static var _freight_tex: Texture2D
static var _generator_tex: Texture2D
static var _mega_tex: Texture2D
static var _logo_tex: Texture2D
const LOGO_PATH := "res://assets/logo.png"
const MOTTO := "SECURE. CONTAIN. PROTECT."
const EMBLEM_COLOR := Color(0.62, 0.59, 0.56, 0.8)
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
## Power map mode: cables and device power status.
var power_visible := false:
	set(v):
		power_visible = v
		set_process(true)
var _power_view := 0.0
## How far each door is open (cell index -> 0..1), set by the Staff simulation.
var door_open := {}

## Generator fan and exhaust positions inside generator.png (see tools/gen_textures.py).
const GEN_TEX_SIZE := 256.0
const GEN_FAN := Vector3(70, 128, 44)
const GEN_EXHAUST := Vector3(204, 52, 11)
## Mega generator texture (384 px for 3 tiles): two fans, two exhausts, run lamp.
const MEGA_TEX_SIZE := 384.0
const MEGA_FANS := [Vector3(92, 262, 46), Vector3(206, 262, 46)]
const MEGA_EXHAUSTS := [Vector3(330, 62, 14), Vector3(330, 122, 14)]
const MEGA_RUN := Vector2(298, 268)
static var _smoke_tex: Texture2D

## Redraws itself every frame while there is something animated to show.
class AnimLayer extends Node2D:
	var draw_callback: Callable
	## Setting this to false also clears whatever was drawn last.
	var active := false:
		set(v):
			active = v
			queue_redraw()

	func _process(_delta: float) -> void:
		if active:
			queue_redraw()

	func _draw() -> void:
		if active and draw_callback.is_valid():
			draw_callback.call(self)

var _anim: AnimLayer
var _ground: ColorRect
var _material: ShaderMaterial
var _decor: Overlay
## Additive light halos (lamps), drawn above everything else on the map.
var _glow: AnimLayer
var _glow_round: Texture2D
var _glow_fan: Texture2D
var _wall_lamp_on: Texture2D
var _wall_lamp_off: Texture2D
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
	_anim = AnimLayer.new()
	_anim.draw_callback = _draw_anim
	add_child(_anim)
	add_child(_decor)
	_glow = AnimLayer.new()
	_glow.draw_callback = _draw_glow
	var add_mat := CanvasItemMaterial.new()
	add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow.material = add_mat
	add_child(_glow)
	var zone_colors: Array[Color] = []
	for z in Defs.ZONES.size():
		zone_colors.append(Defs.ZONES[z]["color"])
	_material.set_shader_parameter("zone_colors", zone_colors)
	move_child(_anim, -1)   # animated parts draw on top of the generator textures
	move_child(_glow, -1)
	_material.set_shader_parameter("show_grid", show_grid)
	var caps: Array[Color] = []
	for k in 16:
		caps.append(Defs.WALLS[k]["color"] if Defs.WALLS.has(k) else Color(0.4, 0.4, 0.4))
	_material.set_shader_parameter("wall_caps", caps)
	for param: String in MATERIALS:
		_material.set_shader_parameter(param, _mipmapped(MATERIALS[param]))
	if _door_tex == null:
		_door_tex = _mipmapped("res://assets/textures/door_metal.png")
		_door_fronts = {
			Defs.Door.STANDARD: _texture_or_custom("door_standard.png"),
			Defs.Door.KEYCARD: _texture_or_custom("door_standard.png"),
			Defs.Door.SECURITY: _texture_or_custom("door_security.png"),
		}
		_gate_tex = _texture_or_custom("door_gate.png")
		_panel_tex = _texture_or_custom("door_panel.png")
		_reader_tex = _texture_or_custom("door_reader.png")
		_lift_tex = _texture_or_custom("lift_platform.png")
		_freight_tex = _texture_or_custom("lift_freight.png")
		_generator_tex = _texture_or_custom("generator.png")
		_mega_tex = _texture_or_custom("mega_generator.png")
		_smoke_tex = _mipmapped("res://assets/textures/smoke.png")
		_lamp_on_tex = _mipmapped("res://assets/furniture/lamp_on.png")
		_wall_lamp_on = _mipmapped("res://assets/furniture/wall_lamp_on.png")
		_wall_lamp_off = _mipmapped("res://assets/furniture/wall_lamp_off.png")
		_glow_round = _mipmapped("res://assets/textures/glow_round.png")
		_glow_fan = _mipmapped("res://assets/textures/glow_fan.png")
		_lamp_off_tex = _mipmapped("res://assets/furniture/lamp_off.png")
		if ResourceLoader.exists(LOGO_PATH):
			_logo_tex = _mipmapped(LOGO_PATH)
	refresh()


static var _furn_cache := {}
var _lamp_on_tex: Texture2D
var _lamp_off_tex: Texture2D


## Sprite for a furniture item (the lit variant for powered electronics).
## Furniture sprites are drawn "slightly from the front" (see tools/gen_objects.py):
## one sprite per rotation, footprint plus FURN_TOP tiles of headroom above it.
const FURN_TOP := 1.5


static func furn_tex(id: int, on: bool = false, rot: int = 0) -> Texture2D:
	if not Defs.FURNITURE.has(id):
		return null
	var name: String = Defs.FURNITURE[id]["sprite"]
	if on and int(Defs.FURNITURE[id]["power"]) > 0:
		name += "_on"
	name += "_r%d" % rot
	if not _furn_cache.has(name):
		var path := "res://assets/furniture/%s.png" % name
		_furn_cache[name] = _mipmapped(path) if ResourceLoader.exists(path) else null
	return _furn_cache[name]


## Draws one item with its top-left tile at anchor. ghost = placement preview (no shadow).
func draw_furniture(ci: CanvasItem, anchor: Vector2i, id: int, rot: int, tint: Color = Color.WHITE,
		ghost: bool = false, on: bool = false) -> void:
	var tex := furn_tex(id, on, rot)
	if tex == null:
		return
	var t := float(Defs.TILE)
	var foot := Vector2(Defs.furn_size(id, rot)) * t
	var origin := Vector2(anchor) * t
	if not ghost:
		# Soft contact shadow on the floor under the footprint
		ci.draw_rect(Rect2(origin + Vector2(t * 0.06, t * 0.1), foot - Vector2(t * 0.06, t * 0.06)), Color(0, 0, 0, 0.16))
	var r := Rect2(origin - Vector2(0, FURN_TOP * t), Vector2(foot.x, foot.y + FURN_TOP * t))
	ci.draw_texture_rect(tex, r, false, tint)


## Brightness for objects drawn over the map, matching the lamp light in rooms.
func _furniture_tint(i: int) -> Color:
	var l := float(facility.light[i]) / 255.0
	var lo := 0.3 if facility.depth > 0 else 0.5
	var v := clampf(lo + (1.0 - lo) * l * 1.3, lo, 1.0)
	if facility.depth == 0 and daylight < 0.999:
		var k := lerpf(daylight, 1.0, clampf(l * 1.6, 0.0, 1.0))
		return Color(v * k * lerpf(0.75, 1.0, k), v * k * lerpf(0.85, 1.0, k), v * k * 0.97)
	return Color(v, v, v * 0.97)


## Surface light level from the time of day (1 = full daylight).
var daylight := 1.0


func set_daylight(v: float) -> void:
	if absf(v - daylight) < 0.004:
		return
	daylight = v
	if _material:
		_material.set_shader_parameter("daylight", v if facility.depth == 0 else 1.0)
	_decor.queue_redraw()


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
	var ptarget := 1.0 if power_visible else 0.0
	_zone_view = move_toward(_zone_view, target, delta * 5.0)
	_power_view = move_toward(_power_view, ptarget, delta * 5.0)
	_material.set_shader_parameter("zone_view", _zone_view)
	_material.set_shader_parameter("power_view", _power_view)
	_decor.queue_redraw()
	if is_equal_approx(_zone_view, target) and is_equal_approx(_power_view, ptarget):
		set_process(false)


## Re-uploads the facility data to the GPU and redraws doors/labels.
func redraw_decor() -> void:
	_decor.queue_redraw()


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
		_mask_bytes[j + 2] = facility.light[i]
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
	if facility.depth > 0:
		# Underground: excavated rock floor, solid bedrock, no sky
		_material.set_shader_parameter("ground_color", UNDERGROUND_FLOOR)
		_material.set_shader_parameter("obstacle_color", UNDERGROUND_ROCK)
		_material.set_shader_parameter("water_color", loc["water_color"])
		_material.set_shader_parameter("ground_style", 3)
		_material.set_shader_parameter("rock_snow", 0.0)
		_material.set_shader_parameter("obstacle_style", 0)
		_material.set_shader_parameter("outdoor", false)
		_material.set_shader_parameter("daylight", 1.0)
		_material.set_shader_parameter("ambient", 1.0)
		_material.set_shader_parameter("indoor_dark", 0.22)
		_material.set_shader_parameter("light_boost", 0.95)
	else:
		_material.set_shader_parameter("ground_color", loc["ground"])
		_material.set_shader_parameter("obstacle_color", loc["obstacle_color"])
		_material.set_shader_parameter("water_color", loc["water_color"])
		var gs: String = loc.get("ground_style", "grass")
		_material.set_shader_parameter("ground_style", GROUND_STYLES.get(gs, 0))
		_material.set_shader_parameter("tex_ground", _mipmapped("res://assets/textures/ground_%s.png" % gs))
		_material.set_shader_parameter("rock_snow", float(loc.get("rock_snow", 0.0)))
		_material.set_shader_parameter("tree_kind", TREE_KINDS.get(loc.get("trees", "broadleaf"), 0))
		_material.set_shader_parameter("obstacle_style", OBSTACLE_STYLES.get(loc.get("style", "rock"), 0))
		_material.set_shader_parameter("outdoor", true)
		_material.set_shader_parameter("daylight", daylight)
		_material.set_shader_parameter("ambient", 1.0)
		_material.set_shader_parameter("indoor_dark", 0.55)
		_material.set_shader_parameter("light_boost", 0.6)
	_ground.position = Vector2.ZERO
	_ground.size = Vector2(w, h) * Defs.TILE
	_decor.queue_redraw()
	_anim.active = facility.objects.has(Defs.Obj.GENERATOR) or facility.objects.has(Defs.Obj.MEGA_GEN)
	_glow.active = facility.objects.has(Defs.Obj.LAMP) or facility.objects.has(Defs.Obj.WALL_LAMP)


# ---------------------------------------------------------------- decor layer

func _draw_decor(ci: CanvasItem) -> void:
	if facility == null:
		return
	var t := float(Defs.TILE)
	var w := facility.width
	for i in facility.furniture.size():
		var fv := int(facility.furniture[i])
		if fv == 0 or fv == Defs.FURN_PART:
			continue
		var fid := Defs.furn_id(fv)
		draw_furniture(ci, Vector2i(i % w, i / w), fid, Defs.furn_rot(fv), _furniture_tint(i), false,
			facility.power_state[i] == 1)
	for i in facility.doors.size():
		if facility.doors[i] == 0:
			continue
		var c := Vector2i(i % w, i / w)
		var door := int(facility.doors[i])
		if door == Defs.Door.CONTAINMENT:
			# Gates come in groups of `width` tiles along the wall; the first tile draws the group.
			var gw: int = Defs.DOORS[door]["width"]
			var run := facility.gate_run(c)
			var k := run.find(c)
			if k % gw != 0:
				continue
			var span := mini(gw, run.size() - k)
			var gopen := 0.0
			for k2 in span:
				gopen = maxf(gopen, float(door_open.get(facility.idx(run[k + k2]), 0.0)))
			if gopen > 0.25:
				# Gate raised: just the dark opening and its frame
				for k2 in span:
					var gr := Rect2(Vector2(run[k + k2]) * t, Vector2(t, t))
					ci.draw_rect(gr, Color(0.04, 0.04, 0.045))
					ci.draw_rect(gr, Color(0.5, 0.1, 0.09), false, 2.0)
			else:
				_draw_gate(ci, c, span)
		else:
			_draw_door(ci, Rect2(Vector2(c) * t, Vector2(t, t)), door, c, float(door_open.get(i, 0.0)))
	for i in facility.objects.size():
		match int(facility.objects[i]):
			Defs.Obj.LAMP:
				_draw_lamp(ci, Vector2i(i % w, i / w), facility.power_state[i] == 1)
			Defs.Obj.WALL_LAMP:
				_draw_wall_lamp(ci, Vector2i(i % w, i / w), facility.power_state[i] == 1)
			Defs.Obj.GENERATOR, Defs.Obj.MEGA_GEN:
				_draw_generator(ci, Vector2i(i % w, i / w))
	for i in facility.lifts.size():
		if facility.is_lift_anchor_value(int(facility.lifts[i])):
			_draw_lift(ci, Vector2i(i % w, i / w), int(facility.lifts[i]))
	if _power_view > 0.01:
		_draw_power(ci, _power_view)
	if _zone_view > 0.01:
		_draw_rooms(ci, _zone_view)
	ci.draw_rect(Rect2(Vector2.ZERO, Vector2(facility.width, facility.height) * t),
		Color(0.95, 0.78, 0.15, 0.5), false, 3.0)


const GUNMETAL := Color(0.19, 0.195, 0.2)
const FRAME_METAL := Color(0.14, 0.145, 0.15)
const TRIM_RED := Color(0.5, 0.1, 0.09)


func _draw_door(ci: CanvasItem, r: Rect2, door: int, c: Vector2i, open: float = 0.0) -> void:
	var horizontal := facility.door_is_horizontal(c)
	if horizontal and _door_fronts.has(door):
		_draw_door_front(ci, r, door, c, open)
		return
	# Top-down view (doors in vertical walls): we see the top edge of the door.
	# Local space: the wall runs along local X (length), the passage along local Y.
	var length := r.size.x if horizontal else r.size.y
	var across := r.size.y if horizontal else r.size.x
	var hl := length / 2.0
	var ha := across / 2.0
	ci.draw_rect(Rect2(r.position + Vector2(3, 5), r.size - Vector2(3, 4)), Color(0, 0, 0, 0.2))
	ci.draw_set_transform(r.get_center(), 0.0 if horizontal else PI / 2.0, Vector2.ONE)

	var heavy := door == Defs.Door.CONTAINMENT
	var thick: float = {Defs.Door.STANDARD: 0.22, Defs.Door.KEYCARD: 0.22, Defs.Door.SECURITY: 0.3,
		Defs.Door.CONTAINMENT: 0.5}.get(door, 0.22) * across
	var jamb := 4.0 if not heavy else 7.0

	var plate := Rect2(-hl + jamb, -ha + 2, length - jamb * 2, across - 4)
	ci.draw_rect(plate, Color(0.17, 0.175, 0.18))
	ci.draw_rect(Rect2(plate.position.x, -thick / 2.0 - 3, plate.size.x, thick + 6), Color(0.11, 0.11, 0.115))
	ci.draw_rect(plate, Color(0.08, 0.08, 0.085), false, 1.0)

	var frame_h := thick + (12.0 if heavy else 8.0)
	for sx in [-1.0, 1.0]:
		var jr := Rect2(Vector2(-hl if sx < 0 else hl - jamb, -frame_h / 2.0), Vector2(jamb, frame_h))
		ci.draw_rect(jr, FRAME_METAL)
		ci.draw_rect(Rect2(jr.position, Vector2(jr.size.x, 1.5)), FRAME_METAL.lightened(0.35))
		ci.draw_rect(jr, Color(0.04, 0.04, 0.045), false, 1.0)
	if heavy:
		ci.draw_rect(Rect2(-hl + jamb, -frame_h / 2.0 + 1, length - jamb * 2, 2), TRIM_RED)

	var lx := -hl + jamb
	var lw := length - jamb * 2.0
	var slide := clampf(open, 0.0, 1.0) * 0.9
	if door == Defs.Door.STANDARD or door == Defs.Door.KEYCARD:
		# Slides into the wall on one side
		_draw_leaf(ci, Rect2(lx, -thick / 2.0, lw * (1.0 - slide), thick), GUNMETAL)
	else:
		var half_w := lw / 2.0
		var tone := GUNMETAL if door == Defs.Door.SECURITY else Color(0.12, 0.12, 0.125)
		for side in [-1.0, 1.0]:
			var hw := half_w * (1.0 - slide)
			var hlf := Rect2(lx if side < 0 else lx + lw - hw, -thick / 2.0, hw, thick)
			_draw_leaf(ci, hlf, tone)
			if heavy:
				var inner_x := hlf.end.x - 3.0 if side < 0 else hlf.position.x + 3.0
				var outer_x := hlf.position.x + 4.0 if side < 0 else hlf.end.x - 4.0
				ci.draw_polyline(PackedVector2Array([Vector2(outer_x, -thick / 2.0 + 3), Vector2(inner_x, 0),
					Vector2(outer_x, thick / 2.0 - 3)]), TRIM_RED, 2.0)
		ci.draw_line(Vector2(0, -thick / 2.0), Vector2(0, thick / 2.0), Color(0.02, 0.02, 0.02), 1.5)
	# Control on the wall beside the door
	var keycard: bool = Defs.DOORS[door]["control"] == "keycard"
	var tex := _reader_tex if keycard else _panel_tex
	if tex:
		var pw := 6.0
		var ph := pw * float(tex.get_height()) / float(tex.get_width())
		ci.draw_texture_rect(tex, Rect2(Vector2(hl + 1, frame_h / 2.0 - 2), Vector2(pw, ph)), false)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Door in a horizontal wall: seen from the front, filling the wall-face band of the tile.
func _draw_door_front(ci: CanvasItem, r: Rect2, door: int, c: Vector2i, open: float = 0.0) -> void:
	var t := r.size.x
	# The door fills the whole wall height (top of the wall down to the floor).
	var face_top := r.position.y + t * (1.0 - WALL_FACE_H)   # wall-face line, used for the control box
	var face := r
	ci.draw_rect(Rect2(face.position + Vector2(3, 3), face.size), Color(0, 0, 0, 0.2))
	var tex: Texture2D = _door_fronts[door]
	if open > 0.0:
		# Sliding open to the left: a dark passage appears, the leaf disappears into the wall
		var slide := clampf(open, 0.0, 1.0) * 0.92
		var inset := face.grow_individual(-t * 0.06, -t * 0.04, -t * 0.06, 0.0)
		ci.draw_rect(inset, Color(0.035, 0.035, 0.04))
		ci.draw_rect(Rect2(inset.position.x, inset.end.y - t * 0.18, inset.size.x, t * 0.18), Color(0.09, 0.09, 0.1))
		var vis := face.size.x * (1.0 - slide)
		var src := Rect2(float(tex.get_width()) * slide, 0, float(tex.get_width()) * (1.0 - slide), tex.get_height())
		ci.draw_texture_rect_region(tex, Rect2(face.position, Vector2(vis, face.size.y)), src)
		ci.draw_rect(Rect2(face.position.x, face.position.y, t * 0.06, face.size.y), Color(0.12, 0.12, 0.13))
		ci.draw_rect(Rect2(face.end.x - t * 0.06, face.position.y, t * 0.06, face.size.y), Color(0.12, 0.12, 0.13))
	else:
		ci.draw_texture_rect(tex, face, false)
	if open <= 0.0 and (door == Defs.Door.STANDARD or door == Defs.Door.KEYCARD):
		var em := face.size.y * 0.46
		_draw_emblem(ci, Vector2(face.get_center().x, face.position.y + face.size.y * 0.4), em)
		_draw_small_text(ci, MOTTO, Vector2(face.get_center().x, face.position.y + face.size.y * 0.74),
			face.size.x * 0.74, EMBLEM_COLOR)
	# Control box on the wall face to the right of the door (or left if that side has a door)
	var right := c + Vector2i.RIGHT
	var side := 1.0
	if facility.in_bounds(right) and facility.doors[facility.idx(right)] != 0:
		side = -1.0
	_draw_control(ci, door, r, face_top, side, t * 0.2)


## Wall-mounted control next to a door: push button or keycard reader.
func _draw_control(ci: CanvasItem, door: int, r: Rect2, face_top: float, side: float, pw: float) -> void:
	var t := float(Defs.TILE)
	var keycard: bool = Defs.DOORS[door]["control"] == "keycard"
	var tex := _reader_tex if keycard else _panel_tex
	var ph := pw * float(tex.get_height()) / float(tex.get_width())
	var px := (r.end.x + t * 0.08) if side > 0 else (r.position.x - t * 0.08 - pw)
	var panel := Rect2(px, face_top + t * WALL_FACE_H * 0.16, pw, ph)
	ci.draw_rect(Rect2(panel.position + Vector2(1.5, 2), panel.size), Color(0, 0, 0, 0.35))
	ci.draw_texture_rect(tex, panel, false)


## Foundation-style emblem: your own assets/logo.png if present, otherwise the game's hexagon mark.
func _draw_emblem(ci: CanvasItem, center: Vector2, size: float) -> void:
	if _logo_tex:
		var k := size / maxf(_logo_tex.get_width(), _logo_tex.get_height())
		var sz := Vector2(_logo_tex.get_width(), _logo_tex.get_height()) * k
		ci.draw_texture_rect(_logo_tex, Rect2(center - sz / 2.0, sz), false, EMBLEM_COLOR)
		return
	var r := size / 2.0
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	for i in 7:
		var a := TAU * i / 6.0 - PI / 2.0
		outer.append(center + Vector2.from_angle(a) * r * 0.82)
		inner.append(center + Vector2.from_angle(a) * r * 0.64)
	var lw := maxf(size * 0.035, 0.5)
	ci.draw_polyline(outer, EMBLEM_COLOR, lw, true)
	ci.draw_polyline(inner, Color(EMBLEM_COLOR, EMBLEM_COLOR.a * 0.6), lw * 0.5, true)
	for i in 6:
		var dir := Vector2.from_angle(TAU * i / 6.0 - PI / 2.0)
		ci.draw_line(center + dir * r * 0.84, center + dir * r, EMBLEM_COLOR, lw, true)
	_draw_small_text(ci, "SCP", center + Vector2(0, r * 0.08), size * 0.5, EMBLEM_COLOR, UiStyle.FONT_HEAD)


## Draws text centred at `pos`, scaled to fit `width` world pixels (stays crisp when zoomed in).
func _draw_small_text(ci: CanvasItem, text: String, pos: Vector2, width: float, color: Color, font: Font = null) -> void:
	if font == null:
		font = UiStyle.FONT_MONO
	var fs := 32
	var tw := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var k := width / tw
	ci.draw_set_transform(pos, 0.0, Vector2(k, k))
	ci.draw_string(font, Vector2(-tw / 2.0, fs * 0.35), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, color)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Containment gate spanning `span` tiles from `c` along its wall.
func _draw_gate(ci: CanvasItem, c: Vector2i, span: int) -> void:
	var t := float(Defs.TILE)
	var horizontal := facility.door_is_horizontal(c)
	var origin := Vector2(c) * t
	if horizontal:
		# Front view: 2 tiles wide, taller than the wall so it reads as a big gate
		var w := t * span
		var hgt := t * 1.7 * float(span) / 3.0 if span < 3 else t * 1.7
		var rect := Rect2(origin.x, origin.y + t - hgt, w, hgt)
		ci.draw_rect(Rect2(rect.position + Vector2(4, 4), rect.size), Color(0, 0, 0, 0.25))
		ci.draw_texture_rect(_gate_tex, rect, false)
		var r := Rect2(origin, Vector2(w, t))
		var right := c + Vector2i(span, 0)
		var side := -1.0 if facility.in_bounds(right) and facility.doors[facility.idx(right)] != 0 else 1.0
		_draw_control(ci, Defs.Door.CONTAINMENT, r, origin.y + t * (1.0 - WALL_FACE_H), side, t * 0.3)
	else:
		_draw_door(ci, Rect2(origin, Vector2(t, t * span)), Defs.Door.CONTAINMENT, c)


## 2x2 lift shaft: grated platform in a hazard-striped frame, guide rails,
## a call panel and an arrow showing where the lift goes.
func _draw_lift(ci: CanvasItem, anchor: Vector2i, lift_type: int = Defs.LIFT_PERSONNEL) -> void:
	var t := float(Defs.TILE)
	var size := Defs.lift_size(lift_type)
	var r := Rect2(Vector2(anchor) * t, Vector2(t, t) * size)
	var freight := lift_type == Defs.LIFT_FREIGHT
	ci.draw_rect(Rect2(r.position + Vector2(4, 5), r.size), Color(0, 0, 0, 0.3))
	var tex := _freight_tex if freight else _lift_tex
	if tex:
		ci.draw_texture_rect(tex, r, false)
	var powered := facility.power_state[facility.idx(anchor)] == 1
	# Direction marker: down on the surface, up underground
	var font: Font = UiStyle.FONT_HEAD
	var going_down := facility.depth == 0
	var c := r.get_center()
	var s := t * 0.28
	var tri := PackedVector2Array()
	if going_down:
		tri = PackedVector2Array([c + Vector2(-s, -s * 0.45), c + Vector2(s, -s * 0.45), c + Vector2(0, s * 0.75)])
	else:
		tri = PackedVector2Array([c + Vector2(-s, s * 0.45), c + Vector2(s, s * 0.45), c + Vector2(0, -s * 0.75)])
	ci.draw_colored_polygon(tri, Color(0.85, 0.65, 0.13, 0.9))
	var label := "B1" if going_down else "SURFACE"
	_draw_small_text(ci, label, c + Vector2(0, t * 0.62), t * (0.38 if going_down else 0.9),
		Color(0.85, 0.65, 0.13, 0.95), font)
	_draw_small_text(ci, "FREIGHT" if freight else "LIFT", c - Vector2(0, t * 0.6),
		t * (0.95 if freight else 0.55), Color(0.9, 0.88, 0.82, 0.85), font)
	if not powered:
		_draw_small_text(ci, "NO POWER", c + Vector2(0, t * (0.95 if freight else 0.0)) - Vector2(0, t * 0.05),
			t * 0.9, Color(1, 0.3, 0.25, 0.95), UiStyle.FONT_MONO)
	# Call panel on the frame
	if _panel_tex:
		var pw := t * 0.18
		ci.draw_texture_rect(_panel_tex, Rect2(r.end - Vector2(pw + 3, pw * 1.42 + 3), Vector2(pw, pw * 1.42)), false)


## Ceiling lamp seen from above: a long fluorescent fitting, glowing when powered.
## Centre of a wall light on its wall face.
func _wall_lamp_pos(c: Vector2i) -> Vector2:
	var t := float(Defs.TILE)
	var face_top := (float(c.y) + 1.0 - WALL_FACE_H) * t
	return Vector2((c.x + 0.5) * t, face_top + WALL_FACE_H * t * 0.32)


func _draw_wall_lamp(ci: CanvasItem, c: Vector2i, on: bool) -> void:
	var t := float(Defs.TILE)
	var pos := _wall_lamp_pos(c)
	var size := Vector2(t, t) * 0.78
	var tex := _wall_lamp_on if on else _wall_lamp_off
	if tex == null:
		return
	ci.draw_texture_rect(tex, Rect2(pos - size / 2.0 + Vector2(t * 0.02, t * 0.05), size), false, Color(0, 0, 0, 0.4))
	ci.draw_texture_rect(tex, Rect2(pos - size / 2.0, size), false)


## Additive halos: a soft pool around ceiling lights, a fan of light down from wall lights.
## Flickers very slightly, like old fluorescent tubes.
func _draw_glow(ci: CanvasItem) -> void:
	if facility == null or _glow_round == null:
		return
	var t := float(Defs.TILE)
	var w := facility.width
	var now := Time.get_ticks_msec() / 1000.0
	for i in facility.objects.size():
		var obj := int(facility.objects[i])
		if (obj != Defs.Obj.LAMP and obj != Defs.Obj.WALL_LAMP) or facility.power_state[i] != 1:
			continue
		var c := Vector2i(i % w, i / w)
		var fl := 0.92 + 0.08 * sin(now * 13.0 + float(i) * 1.7) * sin(now * 3.1 + float(i))
		if obj == Defs.Obj.LAMP:
			var center := (Vector2(c) + Vector2(0.5, 0.5)) * t
			var r := t * 1.7
			ci.draw_texture_rect(_glow_round, Rect2(center - Vector2(r, r), Vector2(r, r) * 2.0), false,
				Color(1.0, 0.93, 0.78, 0.3 * fl))
			var r2 := t * 0.55
			ci.draw_texture_rect(_glow_round, Rect2(center - Vector2(r2 * 1.2, r2 * 0.8), Vector2(r2 * 2.4, r2 * 1.6)),
				false, Color(1.0, 0.97, 0.9, 0.35 * fl))
		else:
			var pos := _wall_lamp_pos(c)
			var fan := Vector2(t * 3.6, t * 3.0)
			ci.draw_texture_rect(_glow_fan, Rect2(pos - Vector2(fan.x / 2.0, t * 0.1), fan), false,
				Color(1.0, 0.76, 0.48, 0.5 * fl))
			var r3 := t * 0.5
			ci.draw_texture_rect(_glow_round, Rect2(pos - Vector2(r3, r3), Vector2(r3, r3) * 2.0), false,
				Color(1.0, 0.8, 0.55, 0.6 * fl))


func _draw_lamp(ci: CanvasItem, c: Vector2i, on: bool) -> void:
	var t := float(Defs.TILE)
	var center := (Vector2(c) + Vector2(0.5, 0.5)) * t
	if on:
		for k in 4:
			ci.draw_circle(center, t * (0.55 - k * 0.1), Color(1.0, 0.92, 0.7, 0.05 + k * 0.03))
	var tex := _lamp_on_tex if on else _lamp_off_tex
	var r := Rect2(center - Vector2(t, t) / 2.0, Vector2(t, t))
	# Ceiling fittings hang above the room: barely there in the normal view (you mostly
	# see their light), fully drawn in the power view where you work with them.
	var vis := lerpf(0.18, 1.0, _power_view)
	if tex:
		ci.draw_texture_rect(tex, Rect2(r.position + Vector2(t * 0.04, t * 0.06), r.size), false,
			Color(0, 0, 0, 0.35 * vis))
		ci.draw_texture_rect(tex, r, false, Color(1, 1, 1, vis))
	else:
		ci.draw_rect(Rect2(center - Vector2(t * 0.32, t * 0.11), Vector2(t * 0.64, t * 0.22)),
			Color(1.0, 0.96, 0.85) if on else Color(0.32, 0.33, 0.33))


## 0 = no cable, 1 = running, 2 = running but its network is overloaded
func _generator_state(anchor: Vector2i) -> int:
	var best := 0
	var gs := Defs.gen_size(int(facility.objects[facility.idx(anchor)]))
	if game_broken(anchor):
		return 0
	for dy in gs:
		for dx in gs:
			var cc := anchor + Vector2i(dx, dy)
			for d: Vector2i in [Vector2i.ZERO, Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
				var n := cc + d
				if not facility.in_bounds(n) or facility.cables[facility.idx(n)] == 0:
					continue
				var cs := int(facility.cable_status[facility.idx(n)])
				if cs == 2:
					return 2
				best = maxi(best, 1)
	return best


func _draw_generator(ci: CanvasItem, anchor: Vector2i) -> void:
	var t := float(Defs.TILE)
	var obj := int(facility.objects[facility.idx(anchor)])
	var r := Rect2(Vector2(anchor) * t, Vector2(t, t) * Defs.gen_size(obj))
	var tex := _mega_tex if obj == Defs.Obj.MEGA_GEN else _generator_tex
	if tex:
		ci.draw_texture_rect(tex, r, false)
	if game_broken(anchor):
		_draw_small_text(ci, "BROKEN DOWN", r.get_center() + Vector2(0, t * 0.75), t * 1.1, Color(1, 0.4, 0.3), UiStyle.FONT_MONO)
	elif _generator_state(anchor) == 0:
		_draw_small_text(ci, "NO CABLE", r.get_center() + Vector2(0, t * 0.75), t * 1.1, Color(1, 0.75, 0.2), UiStyle.FONT_MONO)


## A broken-down generator (Maintenance), by its anchor tile on this level.
func game_broken(anchor: Vector2i) -> bool:
	return PowerGrid.broken.has(facility.depth * facility.width * facility.height + facility.idx(anchor))


## Mega generator: two radiator fans, two stacks, a run lamp.
func _draw_mega_anim(ci: CanvasItem, anchor: Vector2i, now: float, seed_offset: float) -> void:
	var t := float(Defs.TILE)
	var k := t * Defs.MEGA_GEN_SIZE / MEGA_TEX_SIZE
	var origin := Vector2(anchor) * t
	var running := _generator_state(anchor) > 0
	for f in MEGA_FANS:
		var fan: Vector3 = f
		var fc := origin + Vector2(fan.x, fan.y) * k
		var fr := fan.z * k
		var angle := now * (11.0 if running else 0.0) + seed_offset + fan.x
		for b in 6:
			var a0 := angle + TAU * b / 6.0
			var blade := PackedVector2Array([
				fc + Vector2.from_angle(a0 - 0.08) * fr * 0.18, fc + Vector2.from_angle(a0 - 0.2) * fr * 0.92,
				fc + Vector2.from_angle(a0 + 0.26) * fr * 0.95, fc + Vector2.from_angle(a0 + 0.1) * fr * 0.18])
			ci.draw_colored_polygon(blade, Color(0.34, 0.36, 0.38))
			ci.draw_polyline(blade, Color(0.12, 0.12, 0.13), 0.8, true)
		ci.draw_circle(fc, fr * 0.2, Color(0.22, 0.22, 0.23))
		var gcol := Color(0.6, 0.62, 0.64, 0.85)
		for ring in [0.35, 0.62, 0.9]:
			ci.draw_arc(fc, fr * ring, 0, TAU, 40, gcol, maxf(k * 1.6, 0.6), true)
	for e in MEGA_EXHAUSTS:
		var ex: Vector3 = e
		var ec := origin + Vector2(ex.x, ex.y) * k
		_draw_rain_flap(ci, ec, ex.z * k, now * 13.0 + seed_offset + ex.y if running else -1.0)
		if running and _smoke_tex:
			var wind := Vector2(0.9, -0.55)
			for p in 7:
				var life := fmod(now * 0.36 + p / 7.0 + seed_offset * 0.137 + ex.y * 0.01, 1.0)
				var pos := ec + wind * life * t * 1.8 + Vector2(0, -life * t * 0.3)
				var size := t * (0.35 + life * 1.4)
				var shade := lerpf(0.4, 0.78, life)
				var a := 0.65 * smoothstep(0.0, 0.06, life) * (1.0 - life) * (1.0 - life * 0.6)
				ci.draw_set_transform(pos, life * 1.8 + p, Vector2.ONE)
				ci.draw_texture_rect(_smoke_tex, Rect2(Vector2(-size, -size) / 2.0, Vector2(size, size)), false,
					Color(shade, shade, shade * 0.97, a))
			ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if running:
		var lamp := origin + MEGA_RUN * k
		var glow := 0.55 + 0.25 * sin(now * 2.3 + seed_offset)
		ci.draw_circle(lamp, t * 0.1, Color(0.3, 1.0, 0.4, 0.2 * glow))
		ci.draw_circle(lamp, t * 0.04, Color(0.5, 1.0, 0.6, glow))


## Animated parts: generator fans spin and exhaust smokes while running.
func _draw_anim(ci: CanvasItem) -> void:
	if facility == null:
		return
	var t := float(Defs.TILE)
	var k := t * Defs.GENERATOR_SIZE / GEN_TEX_SIZE   # texture px -> world px
	var now := Time.get_ticks_msec() / 1000.0
	var w := facility.width
	for i in facility.objects.size():
		if facility.objects[i] == Defs.Obj.MEGA_GEN:
			_draw_mega_anim(ci, Vector2i(i % w, i / w), now, float(i % 97))
			continue
		if facility.objects[i] != Defs.Obj.GENERATOR:
			continue
		var anchor := Vector2i(i % w, i / w)
		var origin := Vector2(anchor) * t
		var state := _generator_state(anchor)
		var running := state > 0
		var seed_offset := float(i % 97)
		# Fan: five blades under a protective grille
		var fc := origin + Vector2(GEN_FAN.x, GEN_FAN.y) * k
		var fr := GEN_FAN.z * k
		var angle := (now * (9.0 if running else 0.0)) + seed_offset
		for b in 5:
			var a0 := angle + TAU * b / 5.0
			var blade := PackedVector2Array([
				fc + Vector2.from_angle(a0 - 0.08) * fr * 0.18,
				fc + Vector2.from_angle(a0 - 0.22) * fr * 0.92,
				fc + Vector2.from_angle(a0 + 0.3) * fr * 0.95,
				fc + Vector2.from_angle(a0 + 0.12) * fr * 0.18])
			ci.draw_colored_polygon(blade, Color(0.34, 0.35, 0.36))
			ci.draw_polyline(blade, Color(0.12, 0.12, 0.13), 0.8, true)
		ci.draw_circle(fc, fr * 0.2, Color(0.22, 0.22, 0.23))
		ci.draw_circle(fc, fr * 0.08, Color(0.45, 0.45, 0.46))
		# Grille: rings and spokes
		var gcol := Color(0.6, 0.6, 0.58, 0.85)
		for ring in [0.35, 0.62, 0.9]:
			ci.draw_arc(fc, fr * ring, 0, TAU, 40, gcol, maxf(k * 1.6, 0.6), true)
		for sp in 4:
			var d := Vector2.from_angle(PI / 4 + sp * PI / 2)
			ci.draw_line(fc + d * fr * 0.2, fc + d * fr * 0.98, gcol, maxf(k * 1.6, 0.6), true)
		var ec := origin + Vector2(GEN_EXHAUST.x, GEN_EXHAUST.y) * k
		var er := GEN_EXHAUST.z * k
		_draw_rain_flap(ci, ec, er, now * 11.0 + seed_offset if running else -1.0)
		if not running:
			continue
		# "RUN" lamp on the panel glows softly
		var run_lamp := origin + Vector2(216, 190) * k
		var glow := 0.55 + 0.25 * sin(now * 2.3 + seed_offset)
		ci.draw_circle(run_lamp, t * 0.09, Color(0.3, 1.0, 0.4, 0.18 * glow))
		ci.draw_circle(run_lamp, t * 0.035, Color(0.5, 1.0, 0.6, glow))
		# Diesel smoke: soft puffs that start dark and dense, then grow, drift and thin out
		if _smoke_tex:
			var wind := Vector2(0.9, -0.55)
			for p in 9:
				var life := fmod(now * 0.32 + p / 9.0 + seed_offset * 0.137, 1.0)
				var wobble := Vector2(sin(now * 1.3 + p * 2.1), cos(now * 1.1 + p * 1.7)) * t * 0.06 * life
				var pos := ec + wind * life * t * 1.6 + wobble + Vector2(0, -life * t * 0.3)
				var size := t * (0.3 + life * 1.3)
				var shade := lerpf(0.3, 0.72, life)
				var a := 0.8 * smoothstep(0.0, 0.06, life) * (1.0 - life) * (1.0 - life * 0.6)
				ci.draw_set_transform(pos, life * 1.8 + p, Vector2.ONE)
				ci.draw_texture_rect(_smoke_tex, Rect2(Vector2(-size, -size) / 2.0, Vector2(size, size)), false,
					Color(shade, shade, shade * 0.97, a))
			ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		# Overload: flashing red warning light on the control panel
		if state == 2 and fmod(now, 0.8) < 0.4:
			var lp := origin + Vector2(216, 202) * k
			ci.draw_circle(lp, t * 0.16, Color(1, 0.15, 0.1, 0.35))
			ci.draw_circle(lp, t * 0.06, Color(1, 0.3, 0.2))
			_draw_small_text(ci, "OVERLOAD", origin + Vector2(t, t * 2.2), t * 1.2, Color(1, 0.3, 0.25), UiStyle.FONT_MONO)


## Power map mode: cables coloured by network state and a status mark on every device.
## Hinged rain flap on top of the exhaust stack. `phase` < 0 means the engine is off (flap shut).
func _draw_rain_flap(ci: CanvasItem, center: Vector2, r: float, phase: float) -> void:
	# Opening angle: shut when off, fluttering 25..65 degrees when running
	var open := 0.0
	if phase >= 0.0:
		open = deg_to_rad(45.0 + 14.0 * sin(phase) + 6.0 * sin(phase * 2.7))
	var hinge := center + Vector2(r * 1.05, 0)
	var width := r * 2.3 * cos(open)          # foreshortened as it tilts up
	var disc := Rect2(hinge - Vector2(width, r * 1.1), Vector2(width, r * 2.2))
	# Shadow of the flap on the flange
	ci.draw_rect(Rect2(disc.position + Vector2(r * 0.25, r * 0.3), disc.size), Color(0, 0, 0, 0.3))
	var pts := PackedVector2Array()
	for i in 17:
		var a := PI / 2.0 + PI * i / 16.0
		pts.append(hinge + Vector2(cos(a) * width, sin(a) * r * 1.1))
	pts.append(hinge + Vector2(0, -r * 1.1))
	var lit := 0.42 + 0.22 * sin(open)
	ci.draw_colored_polygon(pts, Color(lit, lit * 0.98, lit * 0.95))
	ci.draw_polyline(pts, Color(0.12, 0.12, 0.12), maxf(r * 0.12, 0.6), true)
	# Hinge pin
	ci.draw_rect(Rect2(hinge - Vector2(r * 0.15, r * 0.7), Vector2(r * 0.3, r * 1.4)), Color(0.2, 0.2, 0.21))


func _draw_power(ci: CanvasItem, alpha: float) -> void:
	var t := float(Defs.TILE)
	var w := facility.width
	var colors := [Color(0.5, 0.5, 0.5), Color(0.35, 0.95, 0.45), Color(1.0, 0.3, 0.25), Color(1.0, 0.75, 0.2)]
	for i in facility.cables.size():
		if facility.cables[i] == 0:
			continue
		var c := Vector2i(i % w, i / w)
		var center := (Vector2(c) + Vector2(0.5, 0.5)) * t
		var col: Color = colors[facility.cable_status[i]]
		col.a = alpha
		var linked := false
		for d: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
			var n := c + d
			if facility.in_bounds(n) and facility.cables[facility.idx(n)] != 0:
				linked = true
				if d == Vector2i.RIGHT or d == Vector2i.DOWN:
					ci.draw_line(center, center + Vector2(d) * t, Color(0, 0, 0, 0.6 * alpha), 6.0)
					ci.draw_line(center, center + Vector2(d) * t, col, 3.0)
		ci.draw_circle(center, 3.5 if not linked else 2.5, col)
	# Device marks
	for i in facility.power_state.size():
		var ps := int(facility.power_state[i])
		if ps == 0:
			continue
		var c := Vector2i(i % w, i / w)
		var center := (Vector2(c) + Vector2(0.5, 0.5)) * t
		var on := ps == 1
		var col := Color(0.35, 0.95, 0.45, alpha) if on else Color(1.0, 0.3, 0.25, alpha)
		ci.draw_rect(Rect2(Vector2(c) * t + Vector2(2, 2), Vector2(t - 4, t - 4)), Color(col, 0.18 * alpha))
		ci.draw_rect(Rect2(Vector2(c) * t + Vector2(2, 2), Vector2(t - 4, t - 4)), col, false, 1.5)
		if not on:
			ci.draw_line(center - Vector2(5, 5), center + Vector2(5, 5), col, 2.0)
			ci.draw_line(center + Vector2(-5, 5), center + Vector2(5, -5), col, 2.0)
	# Generators
	for i in facility.objects.size():
		if Defs.is_gen_anchor(int(facility.objects[i])):
			var a := Vector2i(i % w, i / w)
			var obj := int(facility.objects[i])
			var r := Rect2(Vector2(a) * t, Vector2(t, t) * Defs.gen_size(obj))
			var broken := game_broken(a)
			ci.draw_rect(r, Color(1.0, 0.3, 0.25, alpha) if broken else Color(1.0, 0.75, 0.2, alpha), false, 2.0)
			_draw_small_text(ci, "OFF" if broken else "+%d" % Defs.gen_output(obj), r.get_center(), t * 0.8,
				Color(1.0, 0.4, 0.3, alpha) if broken else Color(1.0, 0.85, 0.3, alpha), UiStyle.FONT_HEAD)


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
