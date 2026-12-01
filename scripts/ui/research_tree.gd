class_name ResearchTree
extends Control
## The facility research tree, drawn by hand: one band per branch, columns are tiers,
## lines run from every prerequisite to the projects it opens up (across branches too).
## Hover a node to see it in the details pane; click to select it.

signal selected(id: String)
signal hovered(id: String)

const LABEL_W := 128.0
const COL_W := 236.0
const NODE := Vector2(196, 46)
const LANE_H := 56.0
const BAND_GAP := 14.0
const TOP := 8.0

const C_DONE := Color(0.5, 0.85, 0.5)
const C_ACTIVE := Color(0.95, 0.75, 0.3)
const C_OPEN := Color(0.9, 0.9, 0.87)
const C_LOCKED := Color(0.42, 0.42, 0.4)
const C_BG := Color(0.07, 0.07, 0.07)

var research: Research
var selected_id := ""
var hover_id := ""
var _rects := {}            ## id -> Rect2
var _bands: Array = []      ## [{"branch", "y", "h"}]


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_layout()


func _layout() -> void:
	_rects.clear()
	_bands.clear()
	var y := TOP
	var cols := 0
	for branch: String in Research.BRANCHES:
		var lanes := 1
		for p: Dictionary in Research.PROJECTS:
			if p["branch"] == branch:
				lanes = maxi(lanes, int(p.get("lane", 0)) + 1)
				cols = maxi(cols, int(p.get("col", 0)) + 1)
		_bands.append({"branch": branch, "y": y, "h": lanes * LANE_H})
		for p: Dictionary in Research.PROJECTS:
			if p["branch"] == branch:
				var pos := Vector2(LABEL_W + int(p.get("col", 0)) * COL_W,
					y + int(p.get("lane", 0)) * LANE_H + (LANE_H - NODE.y) * 0.5)
				_rects[p["id"]] = Rect2(pos, NODE)
		y += lanes * LANE_H + BAND_GAP
	custom_minimum_size = Vector2(LABEL_W + cols * COL_W, y)


## done / active / open / locked
func state(id: String) -> String:
	if research.is_done(id):
		return "done"
	if research.active_project == id:
		return "active"
	return "open" if research.project_blocker(id) == "" else "locked"


func _state_color(s: String) -> Color:
	match s:
		"done":
			return C_DONE
		"active":
			return C_ACTIVE
		"open":
			return C_OPEN
	return C_LOCKED


func _id_at(pos: Vector2) -> String:
	for id: String in _rects:
		if (_rects[id] as Rect2).has_point(pos):
			return id
	return ""


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		var id := _id_at(event.position)
		if id != hover_id:
			hover_id = id
			mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if id != "" else Control.CURSOR_ARROW
			hovered.emit(id)
			queue_redraw()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var id := _id_at(event.position)
		if id != "":
			selected_id = id
			selected.emit(id)
			queue_redraw()
			accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and hover_id != "":
		hover_id = ""
		hovered.emit("")
		queue_redraw()


func _draw() -> void:
	if research == null:
		return
	var font: Font = UiStyle.FONT_TYPE_BOLD
	var small: Font = UiStyle.FONT_TYPE
	# Branch bands
	for band: Dictionary in _bands:
		var col: Color = Research.BRANCH_COLORS.get(band["branch"], C_OPEN)
		var r := Rect2(0, float(band["y"]), size.x, float(band["h"]))
		draw_rect(r, Color(col.r, col.g, col.b, 0.035))
		draw_rect(Rect2(r.position, Vector2(3, r.size.y)), Color(col.r, col.g, col.b, 0.8))
		draw_string(font, Vector2(12, r.position.y + 24), String(band["branch"]).to_upper(), HORIZONTAL_ALIGNMENT_LEFT,
			LABEL_W - 16, 13, col)
		var done := 0
		var total := 0
		for p: Dictionary in Research.PROJECTS:
			if p["branch"] == band["branch"]:
				total += 1
				done += int(research.is_done(p["id"]))
		draw_string(small, Vector2(12, r.position.y + 42), "%d / %d" % [done, total], HORIZONTAL_ALIGNMENT_LEFT,
			LABEL_W - 16, 12, Color(0.55, 0.55, 0.53))
	# Connections: prerequisite -> project. Highlight the chain of the hovered/selected node.
	var focus := hover_id if hover_id != "" else selected_id
	var lit := {}
	if focus != "":
		lit[focus] = true
		for a: String in research.project(focus).get("after", []):
			lit[a] = true
		for d: String in research.dependents(focus):
			lit[d] = true
	for p: Dictionary in Research.PROJECTS:
		var to: Rect2 = _rects[p["id"]]
		for a: String in p.get("after", []):
			if not _rects.has(a):
				continue
			var from: Rect2 = _rects[a]
			var c := C_DONE if research.is_done(a) else C_LOCKED
			c.a = 0.55
			var w := 2.0
			if focus != "" and (p["id"] == focus or a == focus):
				c = C_ACTIVE
				w = 3.0
			_connector(from, to, c, w)
	# Nodes
	for p: Dictionary in Research.PROJECTS:
		var id: String = p["id"]
		var r: Rect2 = _rects[id]
		var s := state(id)
		var sc := _state_color(s)
		var bcol: Color = Research.BRANCH_COLORS.get(p["branch"], C_OPEN)
		var bg := C_BG
		if s == "done":
			bg = Color(0.06, 0.12, 0.06)
		elif s == "active":
			bg = Color(0.14, 0.11, 0.04)
		if id == hover_id:
			bg = bg.lightened(0.08)
		draw_rect(r, bg)
		draw_rect(Rect2(r.position, Vector2(4, r.size.y)), bcol if s != "locked" else bcol.darkened(0.55))
		var border := sc if s != "locked" else Color(0.3, 0.3, 0.29)
		if id == selected_id:
			draw_rect(r.grow(3), C_ACTIVE, false, 2.0)
		draw_rect(r, border, false, 2.0 if s in ["open", "active"] else 1.0)
		var name_col := sc if s != "open" else C_OPEN
		draw_string(font, r.position + Vector2(12, 19), String(p["name"]).to_upper(), HORIZONTAL_ALIGNMENT_LEFT,
			r.size.x - 18, 12, name_col)
		var line := ""
		match s:
			"done":
				line = "COMPLETE"
			"active":
				line = "RESEARCHING  %d s" % int(ceilf(research.project_time_left()))
			"open":
				var got := float(research.project_points.get(id, 0.0))
				line = "%d s" % int(ceilf(float(p["time"]) - got)) + ("  (paused)" if got > 0.0 else "")
			_:
				line = "LOCKED"
		draw_string(small, r.position + Vector2(12, 37), line, HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 50, 12,
			sc.darkened(0.1) if s != "open" else Color(0.65, 0.65, 0.62))
		# Unlocks something new to build: a small tag
		if p.has("unlocks"):
			var tag := Rect2(r.end - Vector2(40, 19), Vector2(34, 14))
			draw_rect(tag, Color(bcol.r, bcol.g, bcol.b, 0.85 if s != "locked" else 0.3))
			draw_string(font, tag.position + Vector2(4, 11), "NEW", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0.05, 0.05, 0.05))
		elif String(p.get("needs", "")) != "":
			pass
		# Progress bar along the bottom
		var got2 := float(research.project_points.get(id, 0.0))
		if s != "done" and got2 > 0.0:
			var u := clampf(got2 / float(p["time"]), 0.0, 1.0)
			draw_rect(Rect2(r.position + Vector2(4, r.size.y - 4), Vector2((r.size.x - 4) * u, 3)), C_ACTIVE)


## Elbow line from the right side of `from` to the left side of `to`, with an arrow head.
func _connector(from: Rect2, to: Rect2, c: Color, w: float) -> void:
	var a := Vector2(from.end.x, from.get_center().y)
	var b := Vector2(to.position.x, to.get_center().y)
	var mid := b.x - 18.0
	var pts: PackedVector2Array
	if b.x - a.x > COL_W:
		# Skips a column: run through the gaps between nodes, never across one
		var x1 := a.x + 14.0
		var yg := to.position.y - (LANE_H - NODE.y) * 0.5
		pts = PackedVector2Array([a, Vector2(x1, a.y), Vector2(x1, yg), Vector2(mid, yg), Vector2(mid, b.y), b])
	elif absf(a.y - b.y) < 1.0:
		pts = PackedVector2Array([a, b])
	else:
		pts = PackedVector2Array([a, Vector2(mid, a.y), Vector2(mid, b.y), b])
	draw_polyline(pts, c, w, true)
	draw_colored_polygon(PackedVector2Array([b, b + Vector2(-8, -5), b + Vector2(-8, 5)]), c)
