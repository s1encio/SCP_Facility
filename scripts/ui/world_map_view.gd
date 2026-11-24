class_name WorldMapView
extends Control
## Interactive world map (equirectangular projection) with selectable site markers.
## Land outlines: Natural Earth 1:110m (public domain), see tools/build_world_map.py.

signal location_selected(id: String)

const DATA_PATH := "res://data/world_map.json"
const LAT_TOP := 84.0
const LAT_BOTTOM := -85.0
const OCEAN := Color(0.035, 0.06, 0.08)
const LAND := Color(0.13, 0.17, 0.15)
const LAND_EDGE := Color(0.95, 0.78, 0.15, 0.35)
const BORDER := Color(0.95, 0.78, 0.15, 0.10)
const GRATICULE := Color(0.5, 0.7, 0.8, 0.06)

static var _data: Dictionary = {}

var selected_id := ""
var _hover_id := ""
var _t := 0.0
var _map_rect := Rect2()
## Cached projected geometry, rebuilt on resize.
var _land: Array[PackedVector2Array] = []
var _land_fillable: Array[bool] = []
var _holes: Array[PackedVector2Array] = []
var _borders: Array[PackedVector2Array] = []


func _ready() -> void:
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	_load_data()
	resized.connect(_rebuild)
	_rebuild()


static func _load_data() -> void:
	if not _data.is_empty():
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	if parsed is Dictionary:
		_data = parsed
	else:
		push_error("Could not load %s" % DATA_PATH)
		_data = {"land": [], "holes": [], "borders": []}


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


## Fits the map into the control, keeping the projection's aspect ratio.
func _rebuild() -> void:
	var aspect := 360.0 / (LAT_TOP - LAT_BOTTOM)
	var w := size.x
	var h := w / aspect
	if h > size.y:
		h = size.y
		w = h * aspect
	_map_rect = Rect2((size - Vector2(w, h)) / 2.0, Vector2(w, h))
	_land = _project_all(_data.get("land", []))
	_holes = _project_all(_data.get("holes", []))
	_borders = _project_all(_data.get("borders", []))
	_land_fillable.clear()
	for poly in _land:
		_land_fillable.append(not Geometry2D.triangulate_polygon(poly).is_empty())


func project(lon: float, lat: float) -> Vector2:
	var x := (lon + 180.0) / 360.0
	var y := (LAT_TOP - lat) / (LAT_TOP - LAT_BOTTOM)
	return _map_rect.position + Vector2(x, y) * _map_rect.size


func _project_all(rings: Array) -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	for ring: Array in rings:
		var pts := PackedVector2Array()
		for i in range(0, ring.size() - 1, 2):
			pts.append(project(ring[i], clampf(ring[i + 1], LAT_BOTTOM, LAT_TOP)))
		if pts.size() >= 3:
			out.append(pts)
	return out


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), UiStyle.BG_DEEP)
	draw_rect(_map_rect, OCEAN)
	# Graticule every 30 degrees
	for lon in range(-180, 181, 30):
		draw_line(project(lon, LAT_TOP), project(lon, LAT_BOTTOM), GRATICULE)
	for lat in range(-60, 91, 30):
		draw_line(project(-180, lat), project(180, lat), GRATICULE)

	for i in _land.size():
		if _land_fillable[i]:
			draw_colored_polygon(_land[i], LAND)
	for poly in _holes:
		if not Geometry2D.triangulate_polygon(poly).is_empty():
			draw_colored_polygon(poly, OCEAN)
	for line in _borders:
		draw_polyline(line, BORDER, 1.0)
	for poly in _land:
		var closed := poly.duplicate()
		closed.append(poly[0])
		draw_polyline(closed, LAND_EDGE, 1.0, true)

	draw_rect(_map_rect, Color(UiStyle.ACCENT, 0.4), false, 1.0)
	_draw_markers()


func _draw_markers() -> void:
	var font := ThemeDB.fallback_font
	var pulse := fmod(_t, 2.0) / 2.0
	for loc: Dictionary in Locations.LIST:
		var p := project(loc["lon"], loc["lat"])
		var id: String = loc["id"]
		var is_sel := id == selected_id
		var is_hover := id == _hover_id
		var col := Locations.difficulty_color(loc["difficulty"])
		if is_sel:
			draw_arc(p, 10 + pulse * 26, 0, TAU, 40, Color(UiStyle.ACCENT, 1.0 - pulse), 2.0, true)
			draw_line(Vector2(p.x, _map_rect.position.y), Vector2(p.x, _map_rect.end.y), Color(UiStyle.ACCENT, 0.18))
			draw_line(Vector2(_map_rect.position.x, p.y), Vector2(_map_rect.end.x, p.y), Color(UiStyle.ACCENT, 0.18))
			draw_arc(p, 13, 0, TAU, 32, UiStyle.ACCENT, 2.0, true)
		draw_circle(p, 7.0 if (is_sel or is_hover) else 5.0, UiStyle.ACCENT if is_sel else col)
		draw_arc(p, 7.0 if (is_sel or is_hover) else 5.0, 0, TAU, 20, Color(0, 0, 0, 0.8), 1.5, true)
		var label: String = loc["name"]
		var fs := 15 if (is_sel or is_hover) else 12
		var text_col := UiStyle.ACCENT if is_sel else (Color.WHITE if is_hover else Color(1, 1, 1, 0.6))
		var pos := p + Vector2(12, 5)
		if p.x > _map_rect.end.x - 160:
			pos.x = p.x - 12 - font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		draw_string_outline(font, pos, label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(0, 0, 0, 0.85))
		draw_string(font, pos, label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, text_col)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var id := _marker_at((event as InputEventMouseMotion).position)
		if id != _hover_id:
			_hover_id = id
			mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if id != "" else Control.CURSOR_ARROW
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			var id := _marker_at(mb.position)
			if id != "":
				select(id)


func select(id: String) -> void:
	selected_id = id
	location_selected.emit(id)


func _marker_at(pos: Vector2) -> String:
	var best := ""
	var best_d := 18.0
	for loc: Dictionary in Locations.LIST:
		var d := pos.distance_to(project(loc["lon"], loc["lat"]))
		if d < best_d:
			best_d = d
			best = loc["id"]
	return best
