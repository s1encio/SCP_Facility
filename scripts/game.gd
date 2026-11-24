extends Node2D
## Main controller: owns the facility, handles build tools, money, undo and save/load.
## Starts from GameState.pending_new / pending_load (set by the menus).

enum Tool { INSPECT, FLOOR, WALL, DOOR, ZONE, ERASE }
enum Erase { STRUCTURES, ZONES, FLOORS, ALL, TERRAIN }

const TOOL_INFO := [
	["Inspect", "1"], ["Floor", "2"], ["Wall", "3"], ["Door", "4"], ["Zones", "5"], ["Erase", "6"],
]
const DEFAULT_SUBTYPE := {
	Tool.INSPECT: 0,
	Tool.FLOOR: Defs.Floor.CONCRETE,
	Tool.WALL: Defs.Wall.CONCRETE,
	Tool.DOOR: Defs.Door.STANDARD,
	Tool.ZONE: Defs.Zone.CORRIDOR,
	Tool.ERASE: Erase.STRUCTURES,
}
const MAX_UNDO := 100

var facility: Facility
var money: int = Defs.START_MONEY
var site_name := "Site-01"
var tool: int = Tool.INSPECT
var subtype: int = 0

var _subtype_memory := DEFAULT_SUBTYPE.duplicate()
var _hover := Vector2i(-1, -1)
var _hover_valid := false
var _dragging := false
var _drag_start := Vector2i.ZERO
var _plan: Dictionary = {}
var _undo: Array[Dictionary] = []
var _dirty := false
## Map mode chosen by the player. The Zones tool always shows zones regardless.
var zones_view := false

var view: WorldView
var overlay: Overlay
var camera: FacilityCamera
var hud: Hud
var pause_menu: PauseMenu


func _ready() -> void:
	var welcome := _init_from_game_state()

	view = WorldView.new()
	view.facility = facility
	add_child(view)

	overlay = Overlay.new()
	overlay.draw_callback = _draw_overlay
	add_child(overlay)

	camera = FacilityCamera.new()
	add_child(camera)
	camera.make_current()

	hud = Hud.new()
	add_child(hud)
	hud.set_tools(TOOL_INFO)
	hud.tool_selected.connect(select_tool)
	hud.subtype_selected.connect(select_subtype)
	hud.action_requested.connect(_on_action)

	pause_menu = PauseMenu.new()
	pause_menu.is_dirty = func() -> bool: return _dirty
	pause_menu.save_requested.connect(func() -> void:
		save_game()
		pause_menu.close())
	add_child(pause_menu)

	Settings.changed.connect(_apply_settings)
	_apply_settings()
	select_tool(Tool.INSPECT)
	_on_facility_replaced()
	hud.flash(welcome, UiStyle.ACCENT)
	ScreenFX.set_intensity(0.45)


## Builds the facility from what the menus asked for. Returns a welcome message.
func _init_from_game_state() -> String:
	var gs := GameState
	if gs.pending_load != "":
		var data := gs.read_save(gs.pending_load)
		gs.pending_load = ""
		var loaded: Facility = Facility.from_dict(data["facility"]) if not data.is_empty() else null
		if loaded:
			facility = loaded
			money = int(data.get("money", Defs.START_MONEY))
			site_name = String(data.get("site_name", "Site"))
			return "%s loaded. Welcome back, Site Director." % site_name
	var opts := gs.pending_new
	gs.pending_new = {}
	var loc := Locations.get_location(String(opts.get("location", Locations.DEFAULT_ID)))
	facility = Facility.generate(loc, int(opts.get("seed", 1)))
	money = int(loc["money"])
	site_name = String(opts.get("name", "Site-01"))
	return "%s established in %s. Build your first containment cell." % [site_name, loc["name"]]


func _apply_settings() -> void:
	view.show_grid = Settings.show_grid
	camera.speed_multiplier = Settings.pan_speed
	camera.edge_scroll = Settings.edge_scroll


# ---------------------------------------------------------------- tools

func select_tool(t: int) -> void:
	_cancel_drag()
	tool = t
	subtype = _subtype_memory[t]
	hud.highlight_tool(t)
	hud.set_subtypes(_subtype_options(t), subtype)
	_update_view_mode()
	_update_plan()


func set_zones_view(on: bool) -> void:
	zones_view = on
	_update_view_mode()


func _update_view_mode() -> void:
	var show := zones_view or tool == Tool.ZONE
	view.zones_visible = show
	hud.set_view_mode(show, tool == Tool.ZONE)


func select_subtype(s: int) -> void:
	subtype = s
	_subtype_memory[tool] = s
	_update_plan()


func _cycle_subtype(step: int) -> void:
	var opts := _subtype_options(tool)
	if opts.is_empty():
		return
	var ids: Array = opts.map(func(o: Dictionary) -> int: return o["id"])
	var i := ids.find(subtype)
	var next: int = ids[(i + step + ids.size()) % ids.size()]
	select_subtype(next)
	hud.set_subtypes(opts, next)


func _subtype_options(t: int) -> Array:
	var out: Array = []
	match t:
		Tool.FLOOR:
			for k: int in [Defs.Floor.CONCRETE, Defs.Floor.TILE, Defs.Floor.REINFORCED]:
				var d: Dictionary = Defs.FLOORS[k]
				out.append({"id": k, "label": "%s  $%d" % [d["name"], d["cost"]], "color": d["color"],
					"tooltip": "Drag to fill a rectangle."})
		Tool.WALL:
			for k: int in [Defs.Wall.CONCRETE, Defs.Wall.REINFORCED]:
				var d: Dictionary = Defs.WALLS[k]
				out.append({"id": k, "label": "%s  $%d" % [d["name"], d["cost"]], "color": d["color"],
					"tooltip": "Drag to build a rectangular outline (or a straight line)."})
		Tool.DOOR:
			for k: int in Defs.DOOR_ORDER:
				var d: Dictionary = Defs.DOORS[k]
				var width: int = d["width"]
				var tip := "Click a wall between two other walls."
				if width > 1:
					tip = "Spans %d wall tiles. Click a straight wall at least %d tiles from a corner." % [width, width]
				tip += "  Control: %s." % ("keycard reader" if d["control"] == "keycard" else "push button")
				out.append({"id": k, "label": "%s  $%d" % [d["name"], int(d["cost"]) * width], "color": d["color"],
					"tooltip": tip})
		Tool.ZONE:
			for k: int in Defs.ZONES:
				if k == Defs.Zone.NONE:
					continue
				var d: Dictionary = Defs.ZONES[k]
				out.append({"id": k, "label": d["name"], "color": d["color"], "tooltip": d["desc"]})
		Tool.ERASE:
			out = [
				{"id": Erase.STRUCTURES, "label": "Walls & Doors", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.ZONES, "label": "Zones", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.FLOORS, "label": "Floors", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.ALL, "label": "Everything", "color": Color(1.0, 0.2, 0.2)},
				{"id": Erase.TERRAIN, "label": "Clear %s  $%d" % [facility.location()["obstacle"], Locations.CLEAR_COST],
					"color": facility.location()["obstacle_color"],
					"tooltip": "Remove natural obstacles so you can build. Water cannot be cleared."},
			]
	return out


# ---------------------------------------------------------------- planning

## Cells covered by the current tool for a drag from a to b.
func _cells_for(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	if tool == Tool.INSPECT:
		return cells
	if tool == Tool.DOOR:
		cells.append(b)
		return cells
	var lo := Vector2i(mini(a.x, b.x), mini(a.y, b.y))
	var hi := Vector2i(maxi(a.x, b.x), maxi(a.y, b.y))
	for y in range(lo.y, hi.y + 1):
		for x in range(lo.x, hi.x + 1):
			if tool == Tool.WALL and x != lo.x and x != hi.x and y != lo.y and y != hi.y:
				continue  # walls: outline only
			cells.append(Vector2i(x, y))
	return cells


## Works out what a build action would change. Returns
## {"changes": [{"cell", "before", "after"}], "cost": int, "blocked": Array[Vector2i]}
func plan_action(a: Vector2i, b: Vector2i) -> Dictionary:
	var changes: Array[Dictionary] = []
	var blocked: Array[Vector2i] = []
	var cost := 0
	var cells := _cells_for(a, b)
	if tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT and not cells.is_empty():
		var gate := facility.gate_cells_at(cells[0])
		if gate.is_empty():
			blocked.append(cells[0])
			return {"changes": changes, "cost": 0, "blocked": blocked}
		cells = gate
	elif tool == Tool.ERASE and (subtype == Erase.STRUCTURES or subtype == Erase.ALL):
		# Gates are removed as a whole
		var seen := {}
		for c in cells:
			seen[c] = true
		for c in cells.duplicate():
			for g in facility.gate_run(c):
				if not seen.has(g):
					seen[g] = true
					cells.append(g)
	for c in cells:
		if not facility.in_bounds(c):
			continue
		var before := facility.get_cell(c)
		var after := before.duplicate()
		if tool != Tool.ERASE and facility.is_blocked(c):
			blocked.append(c)
			continue
		match tool:
			Tool.FLOOR:
				after["floor"] = subtype
			Tool.WALL:
				after["wall"] = subtype
				after["door"] = 0
				after["zone"] = 0
			Tool.DOOR:
				if subtype != Defs.Door.CONTAINMENT and not facility.can_place_door(c):
					blocked.append(c)
					continue
				after["door"] = subtype
				after["wall"] = 0
				after["zone"] = 0
			Tool.ZONE:
				if facility.is_solid(c):
					continue
				after["zone"] = subtype
			Tool.ERASE:
				if subtype == Erase.STRUCTURES or subtype == Erase.ALL:
					after["wall"] = 0
					after["door"] = 0
				if subtype == Erase.ZONES or subtype == Erase.ALL:
					after["zone"] = 0
				if subtype == Erase.FLOORS or subtype == Erase.ALL:
					after["floor"] = 0
				if subtype == Erase.TERRAIN and before["terrain"] == Defs.Terrain.OBSTACLE:
					after["terrain"] = Defs.Terrain.OPEN
		if _same_cell(before, after):
			continue
		var delta := Defs.cell_value(after) - Defs.cell_value(before)
		cost += delta if delta > 0 else int(delta * Defs.REFUND_RATE)
		if after["terrain"] != before["terrain"]:
			cost += Locations.CLEAR_COST
		changes.append({"cell": c, "before": before, "after": after})
	return {"changes": changes, "cost": cost, "blocked": blocked}


static func _same_cell(a: Dictionary, b: Dictionary) -> bool:
	return a["floor"] == b["floor"] and a["wall"] == b["wall"] \
		and a["door"] == b["door"] and a["zone"] == b["zone"] and a["terrain"] == b["terrain"]


## Plans and applies an action. Returns true if anything was built.
## Public so tests (and later, AI/scripts) can build without the mouse.
func build(a: Vector2i, b: Vector2i) -> bool:
	var plan := plan_action(a, b)
	var changes: Array = plan["changes"]
	if changes.is_empty():
		var blocked: Array = plan["blocked"]
		if not blocked.is_empty():
			hud.flash(_blocked_reason(blocked[0]), Color(1, 0.5, 0.4))
		return false
	var cost: int = plan["cost"]
	if cost > money:
		hud.flash("Insufficient funds: need $%d, have $%d" % [cost, money], Color(1, 0.4, 0.4))
		return false
	for ch: Dictionary in changes:
		facility.set_cell(ch["cell"], ch["after"])
	money -= cost
	_undo.append({"changes": changes, "cost": cost})
	_dirty = true
	if _undo.size() > MAX_UNDO:
		_undo.pop_front()
	_after_change()
	return true


func undo() -> void:
	if _undo.is_empty():
		hud.flash("Nothing to undo")
		return
	var entry: Dictionary = _undo.pop_back()
	var changes: Array = entry["changes"]
	for i in range(changes.size() - 1, -1, -1):
		var ch: Dictionary = changes[i]
		facility.set_cell(ch["cell"], ch["before"])
	money += int(entry["cost"])
	_dirty = true
	_after_change()
	hud.flash("Undone")


func _blocked_reason(c: Vector2i) -> String:
	if facility.is_blocked(c):
		if facility.terrain[facility.idx(c)] == Defs.Terrain.WATER:
			return "Can't build on water"
		return "Blocked by %s. Clear it with Erase (6)." % facility.location()["obstacle"]
	if tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT:
		return "A containment gate needs 2 straight wall tiles, away from corners."
	return "Doors must be placed in a wall, between two wall segments."


func _after_change() -> void:
	facility.recompute_rooms()
	_refresh_all()


func _refresh_all() -> void:
	view.refresh()
	hud.set_money(money)
	_update_plan()


# ---------------------------------------------------------------- input

func _process(_delta: float) -> void:
	var mp := get_global_mouse_position()
	var cell := Vector2i(floori(mp.x / Defs.TILE), floori(mp.y / Defs.TILE))
	var over_ui := get_viewport().gui_get_hovered_control() != null
	var valid := facility.in_bounds(cell) and (not over_ui or _dragging)
	if cell != _hover or valid != _hover_valid:
		_hover = cell
		_hover_valid = valid
		_update_plan()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed and _hover_valid and tool != Tool.INSPECT:
				_dragging = true
				_drag_start = _hover
				_update_plan()
			elif not mb.pressed and _dragging:
				_dragging = false
				build(_drag_start, _clamped_hover())
				_update_plan()
		elif mb.button_index == MOUSE_BUTTON_RIGHT and mb.pressed:
			if _dragging:
				_cancel_drag()
			else:
				select_tool(Tool.INSPECT)
	elif event is InputEventKey and event.pressed and not event.echo:
		var k := event as InputEventKey
		if k.keycode == KEY_Z and (k.ctrl_pressed or k.meta_pressed):
			undo()
		elif k.keycode >= KEY_1 and k.keycode <= KEY_6:
			select_tool(k.keycode - KEY_1)
		elif k.keycode == KEY_Q:
			_cycle_subtype(-1)
		elif k.keycode == KEY_E:
			_cycle_subtype(1)
		elif k.keycode == KEY_ESCAPE:
			get_viewport().set_input_as_handled()
			if _dragging:
				_cancel_drag()
			elif tool != Tool.INSPECT:
				select_tool(Tool.INSPECT)
			else:
				pause_menu.open(site_name)
		elif k.keycode == KEY_TAB:
			get_viewport().set_input_as_handled()
			set_zones_view(not zones_view)
		elif k.keycode == KEY_G:
			Settings.set_value("show_grid", not Settings.show_grid)
		elif k.keycode == KEY_F5:
			save_game()


func _clamped_hover() -> Vector2i:
	return _hover.clamp(Vector2i.ZERO, Vector2i(facility.width - 1, facility.height - 1))


func _cancel_drag() -> void:
	_dragging = false
	_update_plan()


func _on_action(action: String) -> void:
	match action:
		"undo":
			undo()
		"save":
			save_game()
		"menu":
			pause_menu.open(site_name)
		"view_build":
			set_zones_view(false)
		"view_zones":
			set_zones_view(true)


# ---------------------------------------------------------------- preview / info

func _update_plan() -> void:
	if tool != Tool.INSPECT and (_hover_valid or _dragging):
		var start := _drag_start if _dragging else _hover
		_plan = plan_action(start, _clamped_hover())
	else:
		_plan = {}
	overlay.queue_redraw()
	_update_cursor_text()
	_update_info()


func _update_cursor_text() -> void:
	if _plan.is_empty() or (not _dragging and not _hover_valid):
		hud.set_cursor_text("", Vector2.ZERO)
		return
	var changes: Array = _plan["changes"]
	var cost: int = _plan["cost"]
	var text := ""
	var col := Color.WHITE
	if changes.is_empty():
		var blocked: Array = _plan["blocked"]
		if not blocked.is_empty():
			text = "Blocked" if facility.is_blocked(blocked[0]) else ("Needs 2 straight wall tiles" if tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT else "Needs walls on both sides")
			col = Color(1, 0.5, 0.4)
	elif cost >= 0:
		text = "$%d" % cost
		col = Color(0.6, 1, 0.6) if cost <= money else Color(1, 0.4, 0.4)
	else:
		text = "+$%d refund" % -cost
		col = Color(0.6, 0.85, 1)
	if _dragging:
		var a := _drag_start
		var b := _clamped_hover()
		text = "%dx%d   %s" % [absi(b.x - a.x) + 1, absi(b.y - a.y) + 1, text]
	hud.set_cursor_text(text, get_viewport().get_mouse_position(), col)


func _draw_overlay(ci: CanvasItem) -> void:
	var t := float(Defs.TILE)
	if not _hover_valid and not _dragging:
		return
	if not _plan.is_empty():
		var cost: int = _plan["cost"]
		var fill := _tool_color()
		if cost > money:
			fill = Color(1, 0.2, 0.2)
		fill.a = 0.45
		for ch: Dictionary in _plan["changes"]:
			var c: Vector2i = ch["cell"]
			ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), fill)
		for c: Vector2i in _plan["blocked"]:
			ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), Color(1, 0.2, 0.2, 0.35))
		if _dragging:
			var a := _drag_start
			var b := _clamped_hover()
			var lo := Vector2(mini(a.x, b.x), mini(a.y, b.y)) * t
			var hi := Vector2(maxi(a.x, b.x) + 1, maxi(a.y, b.y) + 1) * t
			ci.draw_rect(Rect2(lo, hi - lo), Color(1, 1, 1, 0.6), false, 1.5)
	if _hover_valid:
		ci.draw_rect(Rect2(Vector2(_hover) * t, Vector2(t, t)), Color(1, 1, 1, 0.9), false, 2.0)
		if tool == Tool.INSPECT:
			var room := facility.room_for_cell(_hover)
			if not room.is_empty():
				for c: Vector2i in room["cells"]:
					ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), Color(1, 1, 1, 0.08))


func _tool_color() -> Color:
	match tool:
		Tool.FLOOR:
			return Defs.FLOORS[subtype]["color"].lightened(0.3)
		Tool.WALL:
			return Defs.WALLS[subtype]["color"].lightened(0.3)
		Tool.DOOR:
			return Defs.DOORS[subtype]["color"]
		Tool.ZONE:
			var c: Color = Defs.ZONES[subtype]["color"]
			c.a = 1.0
			return c
		Tool.ERASE:
			return Color(1, 0.35, 0.3)
	return Color.WHITE


func _update_info() -> void:
	var lines: PackedStringArray = []
	var counts := {}
	var valid_cells := 0
	var problems := 0
	for room: Dictionary in facility.rooms:
		var z: int = room["zone"]
		var issues: Array = room["issues"]
		counts[z] = int(counts.get(z, 0)) + 1
		if not issues.is_empty():
			problems += 1
		if z == Defs.Zone.CONTAINMENT and issues.is_empty():
			valid_cells += 1
	lines.append(_kv("ROOMS", str(facility.rooms.size())))
	lines.append(_kv("CONTAINMENT READY", str(valid_cells), "#d9a620" if valid_cells > 0 else "#7d7e79"))
	lines.append(_kv("ROOMS WITH ISSUES", str(problems), "#d64541" if problems > 0 else "#7d7e79"))

	if _hover_valid:
		var c := facility.get_cell(_hover)
		lines.append("")
		lines.append("[color=#7d7e79]// TILE %03d-%03d[/color]" % [_hover.x, _hover.y])
		if c["terrain"] == Defs.Terrain.OBSTACLE:
			lines.append("[color=#d9a620]%s[/color]  [color=#7d7e79](CLEAR TO BUILD)[/color]" % String(facility.location()["obstacle"]).to_upper())
		elif c["terrain"] == Defs.Terrain.WATER:
			lines.append("[color=#6fa8d6]WATER[/color]  [color=#7d7e79](UNBUILDABLE)[/color]")
		lines.append(_kv("FLOOR", String(Defs.FLOORS[c["floor"]]["name"]).to_upper()))
		if c["wall"] != 0:
			lines.append(_kv("WALL", String(Defs.WALLS[c["wall"]]["name"]).to_upper()))
		if c["door"] != 0:
			lines.append(_kv("DOOR", String(Defs.DOORS[c["door"]]["name"]).to_upper()))
		var room := facility.room_for_cell(_hover)
		if not room.is_empty():
			var def: Dictionary = Defs.ZONES[room["zone"]]
			var issues: Array = room["issues"]
			var cells: Array = room["cells"]
			lines.append("")
			lines.append("[b]%s[/b]  [color=#7d7e79]%d TILES[/color]" % [String(def["name"]).to_upper(), cells.size()])
			lines.append("[color=#9a9a94]%s[/color]" % def["desc"])
			if issues.is_empty():
				lines.append("[color=#8cd98c]STATUS: OPERATIONAL[/color]")
			else:
				lines.append("[color=#d64541]STATUS: NON-COMPLIANT[/color]")
				for issue: String in issues:
					lines.append("[color=#e0716c]  ! %s[/color]" % issue)

	lines.append("")
	lines.append("[color=#5d5e5a][font_size=13]LMB BUILD  RMB/ESC CANCEL  WASD PAN\nWHEEL ZOOM  Q/E VARIANT  CTRL+Z UNDO\nTAB ZONES VIEW  G GRID  F5 SAVE  ESC MENU[/font_size][/color]")
	hud.set_info("\n".join(lines))


static func _kv(key: String, value: String, color: String = "#dcd9c9") -> String:
	return "[color=#7d7e79]%s[/color]  [color=%s]%s[/color]" % [key, color, value]


# ---------------------------------------------------------------- save / load

func save_game() -> void:
	var data := {
		"version": Defs.SAVE_VERSION,
		"site_name": site_name,
		"money": money,
		"saved_at": Time.get_unix_time_from_system(),
		"facility": facility.to_dict(),
	}
	var err := GameState.write_save(GameState.slot_path(site_name), data)
	if err != OK:
		hud.flash("Save failed: %s" % error_string(err), UiStyle.DANGER)
		return
	_dirty = false
	hud.flash("%s saved" % site_name, UiStyle.GOOD)


## Replaces the facility (used by tests and future scenario loading).
func set_facility(f: Facility, cash: int) -> void:
	_cancel_drag()
	facility = f
	money = cash
	_undo.clear()
	_dirty = false
	_on_facility_replaced()


func _on_facility_replaced() -> void:
	view.facility = facility
	camera.world_size = Vector2(facility.width, facility.height) * Defs.TILE
	camera.position = camera.world_size / 2.0
	hud.set_site(site_name, facility.location()["name"])
	hud.set_subtypes(_subtype_options(tool), subtype)
	_after_change()
