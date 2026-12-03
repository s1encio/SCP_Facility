extends Node2D
## Main controller: owns the facility, handles build tools, money, undo and save/load.
## Starts from GameState.pending_new / pending_load (set by the menus).

enum Tool { INSPECT, FLOOR, WALL, DOOR, ZONE, ERASE, LIFT, POWER, FURNITURE, MODULE, FOUNDATION }
enum MapMode { BUILD, ZONES, POWER }
enum Erase { STRUCTURES, ZONES, FLOORS, ALL, TERRAIN, POWER, FURNITURE }

const TOOL_INFO := [
	["Inspect", "1", "inspect"], ["Floor", "2", "floor"], ["Wall", "3", "wall"], ["Door", "4", "door"],
	["Zones", "5", "zones"], ["Erase", "6", "erase"], ["Lift", "7", "lift"], ["Power", "8", "power"],
	["Furniture", "9", "furniture"], ["Modules", "0", "module"], ["Foundation", "F", "foundation"],
]
## Foundations (like a colony builder's "Building" tool): drag a rectangle and get a whole
## shell at once: walls round the edge, floor inside. Existing doors in the edge are kept.
const FOUNDATIONS := [
	{"name": "Concrete Building", "floor": Defs.Floor.CONCRETE, "wall": Defs.Wall.CONCRETE, "group": "Basic"},
	{"name": "Brick Building", "floor": Defs.Floor.CONCRETE, "wall": Defs.Wall.BRICK, "group": "Basic"},
	{"name": "Reinforced Building", "floor": Defs.Floor.REINFORCED, "wall": Defs.Wall.REINFORCED, "group": "Basic"},
	{"name": "Laboratory", "floor": Defs.Floor.TILE, "wall": Defs.Wall.LAB, "group": "Light Containment"},
	{"name": "Containment Block", "floor": Defs.Floor.HAZARD, "wall": Defs.Wall.HEAVY, "group": "Heavy Containment"},
	{"name": "Office Building", "floor": Defs.Floor.CARPET, "wall": Defs.Wall.OFFICE, "group": "Entrance Zone"},
]
const DEFAULT_SUBTYPE := {
	Tool.INSPECT: 0,
	Tool.FLOOR: Defs.Floor.CONCRETE,
	Tool.WALL: Defs.Wall.CONCRETE,
	Tool.DOOR: Defs.Door.STANDARD,
	Tool.ZONE: Defs.Zone.CORRIDOR,
	Tool.ERASE: Erase.STRUCTURES,
	Tool.LIFT: Defs.LIFT_PERSONNEL,
	Tool.POWER: Defs.PowerTool.CABLE,
	Tool.FURNITURE: Defs.Furn.DESK,
	Tool.MODULE: Modules.DCLASS,
	Tool.FOUNDATION: 0,
}
const MAX_UNDO := 100

## All levels of the site: [surface, sublevel 1, ...]. `facility` is the one being viewed.
var levels: Array[Facility] = []
var level := 0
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
## Map mode chosen by the player. The Zones and Power tools switch to their mode while in use.
var map_mode: int = MapMode.BUILD
## Rotation (0-3, quarter turns clockwise) for the furniture tool. R rotates.
var furn_rot := 0

var view: WorldView
var overlay: Overlay
var camera: FacilityCamera
var hud: Hud
var pause_menu: PauseMenu
var staff: Staff
var debug_panel: DebugPanel
## Role being placed with the debug panel (-1 = none).
var debug_spawn_role := -1
var debug_spawn_scp := -1        ## Research.ANOMALIES index being placed loose
var debug_spawn_mtf := ""        ## MTF unit being placed
var _pending_people: Array = []
var research: Research
var research_panel: ResearchPanel
var _pending_research := {}
var staff_panel: StaffPanel
var containment: Containment
var directives: Directives
var events: SiteEvents
var maintenance: Maintenance
var tesla: TeslaGates
var mtf: MtfDispatch
## Lockdown engaged by the Automatic Lockdown research (lifted again by it).
var _auto_lockdown := false
var ethics: EthicsVisit
var medical_panel: MedicalPanel
## Doctors also treat D-Class (Medical window toggle).
var treat_dclass := true
## D-Class are not hired: they are requested from O5 Command and arrive by convoy after a delay.
const DCLASS_DELIVERY := 40.0          # sim seconds
const DCLASS_BATCH := 4                 # most per request
var dclass_pending := 0
var dclass_eta := 0.0
var _pending_maintenance := {}
var directives_panel: DirectivesPanel
var _pending_directives := {}
var _pending_events := {}
var _pending_lockdown := false
## Anomaly under the mouse (inspect)
var _hover_anomaly := {}

## Simulation clock. sim_speed scales people, research and the day clock (0 = paused;
## building still works while paused). day_time is the fraction of the current day.
var sim_speed := 1.0
## Calendar: unix time (midnight UTC) of day 1, set when the site is founded.
var founded := 0
var _speed_before_pause := 1.0
var day := 1
var day_time := Defs.DAY_START_HOUR / 24.0
var last_report := {}
var _pending_clock := {}
var _build_example := false


func _ready() -> void:
	var welcome := _init_from_game_state()

	view = WorldView.new()
	view.facility = facility
	add_child(view)

	staff = Staff.new()
	staff.game = self
	add_child(staff)
	staff.load_list(_pending_people)
	_pending_people = []
	research = Research.new()
	research.game = self
	add_child(research)
	research.load_dict(_pending_research)
	containment = Containment.new()
	containment.game = self
	add_child(containment)
	containment.lockdown = _pending_lockdown
	research.changed.connect(func() -> void: containment.sync())
	directives = Directives.new()
	directives.game = self
	add_child(directives)
	events = SiteEvents.new()
	events.game = self
	add_child(events)
	maintenance = Maintenance.new()
	maintenance.game = self
	add_child(maintenance)
	tesla = TeslaGates.new()
	tesla.game = self
	add_child(tesla)
	mtf = MtfDispatch.new()
	mtf.game = self
	add_child(mtf)
	ethics = EthicsVisit.new()
	ethics.game = self
	add_child(ethics)
	ethics.finished.connect(func(passed: bool) -> void:
		if passed:
			directives.on_inspection_passed())
	containment.breach_started.connect(func(_id: String) -> void:
		directives.on_breach()
		events.on_breach())
	containment.repelled.connect(func(_id: String) -> void: directives.on_repelled())
	staff.died.connect(func(_p: Person) -> void:
		directives.on_death()
		events.on_death())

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

	debug_panel = DebugPanel.new()
	hud.add_child(debug_panel)
	debug_panel.set_money.connect(func(v: int) -> void:
		money = v
		hud.set_money(money)
		hud.flash("Funds set to %s" % UiStyle.format_money(money), Color(0.95, 0.4, 0.3)))
	debug_panel.add_money.connect(func(v: int) -> void:
		money += v
		hud.set_money(money))
	debug_panel.spawn_requested.connect(func(r: int) -> void:
		set_debug_spawn(-1 if debug_spawn_role == r else r))
	debug_panel.clear_requested.connect(func() -> void:
		staff.reset()
		hud.flash("All personnel removed", Color(0.95, 0.4, 0.3)))
	staff.changed.connect(func() -> void:
		debug_panel.update_counts(staff)
		_dirty = true)
	debug_panel.update_counts(staff)
	debug_panel.rogue_requested.connect(func() -> void:
		var d: Person = staff.random_of(Defs.Role.DCLASS)
		if d:
			staff.go_rogue(d)
		else:
			hud.flash("No D-Class on site", UiStyle.DANGER))
	debug_panel.scp_spawn_requested.connect(func(idx: int, loose: bool) -> void:
		if loose:
			set_debug_scp(-1 if debug_spawn_scp == idx else idx)
		else:
			var err: String = containment.debug_spawn(idx, false)
			hud.flash(err if err != "" else "SCP-%s delivered to containment" % Research.ANOMALIES[idx]["id"],
				UiStyle.DANGER if err != "" else Color(0.95, 0.5, 0.4)))
	debug_panel.mtf_spawn_requested.connect(func(unit: String) -> void:
		set_debug_mtf("" if debug_spawn_mtf == unit else unit))
	debug_panel.deliver_requested.connect(func() -> void:
		if not research.deliver():
			hud.flash("Every known anomaly has already been delivered", UiStyle.DANGER))
	debug_panel.dirty_requested.connect(func() -> void:
		var dd := {}
		for i in facility.floors.size():
			if facility.floors[i] != 0 and randf() < 0.25:
				dd[i] = randf_range(0.4, 1.0)
		staff.dirt[level] = dd
		hud.flash("Floors dirtied", Color(0.95, 0.5, 0.4)))
	staff.alert.connect(func(text: String) -> void:
		hud.flash(text, UiStyle.DANGER)
		hud.glitch(0.12))
	research.notify.connect(func(text: String, color: Color) -> void: hud.flash(text, color))
	research_panel = ResearchPanel.new()
	research_panel.research = research
	hud.add_child(research_panel)
	research.reapply()
	directives_panel = DirectivesPanel.new()
	directives_panel.directives = directives
	directives_panel.events = events
	hud.add_child(directives_panel)
	medical_panel = MedicalPanel.new()
	medical_panel.game = self
	hud.add_child(medical_panel)

	staff_panel = StaffPanel.new()
	hud.add_child(staff_panel)
	staff_panel.hire_requested.connect(func(r: int) -> void: hire(r))
	staff_panel.fire_requested.connect(func(r: int) -> void: dismiss(r))
	staff.changed.connect(_refresh_staff_panel)
	_load_clock(_pending_clock)
	directives.load_dict(_pending_directives)
	events.load_dict(_pending_events)
	maintenance.load_dict(_pending_maintenance)
	set_sim_speed(1.0)
	hud.set_lockdown(containment.lockdown)
	containment.breach_started.connect(func(_id: String) -> void: _update_alarm())
	containment.breach_ended.connect(func(_id: String) -> void: _update_alarm())
	# Automatic Lockdown research: seal on a breach, reopen when every breach is over
	containment.breach_started.connect(func(_id: String) -> void:
		if research.is_done("autolockdown") and not containment.lockdown:
			_auto_lockdown = true
			containment.set_lockdown(true)
			hud.set_lockdown(true))
	containment.breach_ended.connect(func(_id: String) -> void:
		if _auto_lockdown and not containment.breach_active():
			_auto_lockdown = false
			if containment.lockdown:
				containment.set_lockdown(false)
				hud.set_lockdown(false))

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
	if _build_example:
		ExampleSite.build(self)
		directives.check(true)      # what the ready-made site already meets isn't paid out
		_dirty = true
		welcome = "%s: an example site. Explore, hire staff (P), research the anomaly (T)." % site_name
	hud.flash(welcome, UiStyle.ACCENT)
	ScreenFX.set_intensity(0.45)


## Builds the facility from what the menus asked for. Returns a welcome message.
func _init_from_game_state() -> String:
	var gs := GameState
	if gs.pending_load != "":
		var data := gs.read_save(gs.pending_load)
		gs.pending_load = ""
		var loaded := _levels_from_save(data)
		if not loaded.is_empty():
			_set_levels(loaded)
			money = int(data.get("money", Defs.START_MONEY))
			site_name = String(data.get("site_name", "Site"))
			_pending_people = data.get("personnel", [])
			_pending_research = data.get("research", {})
			_pending_clock = data.get("clock", {})
			_pending_lockdown = bool(data.get("lockdown", false))
			_pending_directives = data.get("directives", {})
			_pending_events = data.get("events", {})
			_pending_maintenance = data.get("maintenance", {})
			treat_dclass = bool(data.get("treat_dclass", true))
			founded = int(data.get("founded", 0))
			var dq: Dictionary = data.get("dclass_request", {})
			dclass_pending = int(dq.get("pending", 0))
			dclass_eta = float(dq.get("eta", 0.0))
			return "%s loaded. Welcome back, Site Director." % site_name
	var opts := gs.pending_new
	gs.pending_new = {}
	_build_example = bool(opts.get("example", false))
	var loc := Locations.get_location(String(opts.get("location", Locations.DEFAULT_ID)))
	var surface := Facility.generate(loc, int(opts.get("seed", 1)))
	_set_levels([surface, Facility.make_underground(surface)])
	money = int(loc["money"])
	site_name = String(opts.get("name", "Site-01"))
	return "%s established in %s. Build your first containment cell." % [site_name, loc["name"]]


## Reads the levels from a save. Older saves (one level) get an empty sublevel added.
static func _levels_from_save(data: Dictionary) -> Array[Facility]:
	var out: Array[Facility] = []
	if data.is_empty():
		return out
	if data.has("levels"):
		for d: Dictionary in data["levels"]:
			var f := Facility.from_dict(d)
			if f == null:
				out.clear()
				return out
			out.append(f)
	elif data.has("facility"):
		var surface := Facility.from_dict(data["facility"])
		if surface:
			out.append(surface)
	if out.size() == 1:
		out.append(Facility.make_underground(out[0]))
	return out


func _set_levels(new_levels: Array) -> void:
	levels.clear()
	for f: Facility in new_levels:
		levels.append(f)
	level = 0
	facility = levels[0]


## Switches the view to another level (0 = surface).
func set_level(i: int) -> void:
	i = clampi(i, 0, levels.size() - 1)
	if i == level:
		return
	_cancel_drag()
	level = i
	facility = levels[i]
	view.facility = facility
	view.door_open = {}
	staff.hovered = null
	view.refresh()
	hud.set_level(level, levels.size())
	hud.set_site(site_name, "%s  //  %s" % [facility.location()["name"], Defs.LEVEL_NAMES[level]])
	hud.set_subtypes(_subtype_options(tool), subtype)
	_update_plan()
	hud.flash("Viewing %s" % Defs.LEVEL_NAMES[level], UiStyle.ACCENT)
	hud.glitch(0.18)


func _apply_settings() -> void:
	view.show_grid = Settings.show_grid
	if debug_panel:
		debug_panel.visible = Settings.debug_mode
		if not Settings.debug_mode:
			set_debug_spawn(-1)
	camera.speed_multiplier = Settings.pan_speed
	camera.edge_scroll = Settings.edge_scroll


# ---------------------------------------------------------------- tools

func select_tool(t: int) -> void:
	_cancel_drag()
	if t != Tool.INSPECT and _debug_placing():
		set_debug_spawn(-1)
	tool = t
	subtype = _subtype_memory[t]
	hud.highlight_tool(t)
	hud.set_subtypes(_subtype_options(t), subtype)
	_update_view_mode()
	_update_plan()


func set_map_mode(mode: int) -> void:
	map_mode = mode
	_update_view_mode()


## Kept for older callers/tests: true = Zones mode, false = Build mode.
func set_zones_view(on: bool) -> void:
	set_map_mode(MapMode.ZONES if on else MapMode.BUILD)


func _effective_map_mode() -> int:
	if tool == Tool.ZONE:
		return MapMode.ZONES
	if tool == Tool.POWER:
		return MapMode.POWER
	return map_mode


func _update_view_mode() -> void:
	var mode := _effective_map_mode()
	view.zones_visible = mode == MapMode.ZONES
	view.power_visible = mode == MapMode.POWER
	hud.set_view_mode(mode, mode != map_mode)


func select_subtype(s: int) -> void:
	subtype = s
	_subtype_memory[tool] = s
	hud.select_card(s)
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


## Categories for the build list, per tool: option id -> group heading. Options keep
## this order (groups first, then the order inside each group).
const BUILD_GROUPS := {
	Tool.FOUNDATION: [
		["Basic", [0, 1, 2]], ["Light Containment", [3]], ["Heavy Containment", [4]], ["Entrance Zone", [5]]],
	Tool.FLOOR: [
		["Basic", [Defs.Floor.CONCRETE, Defs.Floor.REINFORCED, Defs.Floor.GRATING]],
		["Light Containment", [Defs.Floor.TILE, Defs.Floor.VINYL]],
		["Heavy Containment", [Defs.Floor.HAZARD]],
		["Entrance Zone", [Defs.Floor.TERRAZZO, Defs.Floor.CARPET]]],
	Tool.WALL: [
		["Basic", [Defs.Wall.CONCRETE, Defs.Wall.BRICK, Defs.Wall.REINFORCED, Defs.Wall.STEEL]],
		["Light Containment", [Defs.Wall.LAB, Defs.Wall.PANEL, Defs.Wall.TILED, Defs.Wall.GLASS]],
		["Heavy Containment", [Defs.Wall.HEAVY, Defs.Wall.BLAST]],
		["Entrance Zone", [Defs.Wall.ENTRANCE, Defs.Wall.OFFICE]]],
	Tool.DOOR: [
		["Doors", [Defs.Door.STANDARD, Defs.Door.KEYCARD]],
		["Secure", [Defs.Door.SECURITY, Defs.Door.CONTAINMENT]]],
	Tool.ZONE: [
		["Containment", [Defs.Zone.CONTAINMENT, Defs.Zone.DCLASS]],
		["Research & Staff", [Defs.Zone.LAB, Defs.Zone.OFFICE, Defs.Zone.SECURITY, Defs.Zone.MEDICAL,
			Defs.Zone.WORKSHOP, Defs.Zone.QUARTERS]],
		["Utility", [Defs.Zone.CORRIDOR, Defs.Zone.STORAGE]]],
	Tool.POWER: [
		["Supply", [Defs.PowerTool.GENERATOR, Defs.PowerTool.MEGA_GENERATOR, Defs.PowerTool.CABLE]],
		["Lighting", [Defs.PowerTool.LAMP, Defs.PowerTool.WALL_LAMP]]],
	Tool.LIFT: [["Lifts", [Defs.LIFT_PERSONNEL, Defs.LIFT_FREIGHT]]],
	Tool.FURNITURE: [
		["Office", [Defs.Furn.DESK, Defs.Furn.CHAIR, Defs.Furn.COMPUTER, Defs.Furn.CABINET]],
		["Research", [Defs.Furn.LAB_BENCH, Defs.Furn.SERVER]],
		["Security", [Defs.Furn.CONSOLE, Defs.Furn.LOCKER, Defs.Furn.TESLA]],
		["Cells", [Defs.Furn.BED, Defs.Furn.TOILET]],
		["Medical", [Defs.Furn.MED_BED, Defs.Furn.MED_CABINET, Defs.Furn.OPERATING_TABLE, Defs.Furn.XRAY]],
		["Engineering", [Defs.Furn.WORKBENCH, Defs.Furn.TOOL_RACK]],
		["Staff Comfort", [Defs.Furn.SOFA, Defs.Furn.TABLE, Defs.Furn.VENDING, Defs.Furn.COOLER, Defs.Furn.PLANT]],
		["Storage", [Defs.Furn.SHELF, Defs.Furn.CRATE, Defs.Furn.BARREL]],
		["Special Containment", [Defs.Furn.BOX106]]],
	Tool.MODULE: [
		["D-Class", [Modules.DCLASS, Modules.DCLASS_BLOCK]],
		["Containment", [Modules.CONTAINMENT, Modules.HUMANOID, Modules.KETER, Modules.BOX106]],
		["Research & Admin", [Modules.LAB, Modules.OFFICE, Modules.SECURITY]],
		["Staff", [Modules.MEDICAL, Modules.BREAK_ROOM, Modules.QUARTERS]],
		["Utility", [Modules.GENERATOR, Modules.WORKSHOP]]],
}


## Sorts the options into their groups and fills in "group", "title" and "price".
func _sorted_options(t: int, opts: Array) -> Array:
	for opt: Dictionary in opts:
		var label := String(opt["label"])
		var dollar := label.find("  $")
		if not opt.has("title"):
			opt["title"] = label.substr(0, dollar) if dollar >= 0 else label
		if not opt.has("price"):
			if dollar >= 0:
				opt["price"] = label.substr(dollar + 2)
			else:
				for row: Array in opt.get("stats", []):
					if String(row[0]) == "Cost":
						opt["price"] = String(row[1]).replace("about ", "~").replace(" / tile", "")
						break
	if not BUILD_GROUPS.has(t):
		return opts
	var out: Array = []
	var used := {}
	for grp: Array in BUILD_GROUPS[t]:
		for id: int in grp[1]:
			for opt: Dictionary in opts:
				if int(opt["id"]) == id and not used.has(id):
					opt["group"] = grp[0]
					out.append(opt)
					used[id] = true
	for opt: Dictionary in opts:
		if not used.has(int(opt["id"])):
			opt["group"] = "Other"
			out.append(opt)
	return out


func _subtype_options(t: int) -> Array:
	return _sorted_options(t, _raw_subtype_options(t))


func _raw_subtype_options(t: int) -> Array:
	var out: Array = []
	match t:
		Tool.FOUNDATION:
			for k in FOUNDATIONS.size():
				var fd: Dictionary = FOUNDATIONS[k]
				var wd: Dictionary = Defs.WALLS[fd["wall"]]
				var fl: Dictionary = Defs.FLOORS[fd["floor"]]
				out.append({"id": k, "label": fd["name"], "color": wd["color"], "title": fd["name"],
					"tooltip": "%s: %s round the edge, %s inside.\nDrag a rectangle to lay out the whole building." % [fd["name"], wd["name"], fl["name"]],
					"preview": ["wall", fd["wall"]],
					"stats": [["Walls", "%s  $%d / tile" % [String(wd["name"]).replace(" Wall", ""), wd["cost"]]],
						["Floor", "%s  $%d / tile" % [fl["name"], fl["cost"]]]],
					"desc": "Drag a rectangle: walls round the edge, floor inside. Doors already in the edge stay."})
		Tool.FLOOR:
			for k: int in Defs.FLOOR_ORDER:
				var d: Dictionary = Defs.FLOORS[k]
				out.append({"id": k, "label": d["name"], "color": d["color"],
					"tooltip": "%s  $%d per tile.  Drag to fill a rectangle." % [d["name"], d["cost"]],
					"preview": ["floor", k], "stats": [["Cost", "$%d / tile" % d["cost"]]],
					"desc": "Drag to fill a rectangle."})
		Tool.WALL:
			for k: int in Defs.WALL_ORDER:
				var d: Dictionary = Defs.WALLS[k]
				out.append({"id": k, "label": String(d["name"]).replace(" Wall", ""), "color": d["color"],
					"tooltip": "%s  $%d per tile, strength %d.\n%s\nDrag to build a rectangular outline (or a straight line)." % [d["name"], d["cost"], d["grade"], d["desc"]],
					"preview": ["wall", k], "title": d["name"],
					"stats": [["Cost", "$%d / tile" % d["cost"]], ["Strength", "%s" % "■".repeat(int(d["grade"])) + "□".repeat(maxi(0, 4 - int(d["grade"])))]],
					"desc": "%s Drag to build an outline." % d["desc"]})
		Tool.DOOR:
			for k: int in Defs.DOOR_ORDER:
				var d: Dictionary = Defs.DOORS[k]
				var width: int = d["width"]
				var tip := "Click a wall between two other walls."
				if width > 1:
					tip = "Spans %d wall tiles. Click a straight wall at least %d tiles from a corner." % [width, width]
				tip += "  Control: %s." % ("keycard reader" if d["control"] == "keycard" else "push button")
				out.append({"id": k, "label": "%s  $%d" % [d["name"], int(d["cost"]) * width], "color": d["color"],
					"tooltip": tip, "preview": ["door", k], "title": d["name"],
					"stats": [["Cost", "$%d" % (int(d["cost"]) * width)], ["Width", "%d tile%s" % [width, "s" if width > 1 else ""]],
						["Security", "■".repeat(int(d["grade"])) + "□".repeat(maxi(0, 4 - int(d["grade"])))],
						["Power", "%d" % d["power"]], ["Control", "Keycard reader" if d["control"] == "keycard" else "Push button"]],
					"desc": tip})
		Tool.ZONE:
			for k: int in Defs.ZONES:
				if k == Defs.Zone.NONE:
					continue
				var d: Dictionary = Defs.ZONES[k]
				out.append({"id": k, "label": d["name"], "color": d["color"], "tooltip": d["desc"],
					"preview": ["zone", k], "stats": [["Min. area", "%d tiles" % d["min_area"]]], "desc": d["desc"]})
		Tool.ERASE:
			out = [
				{"id": Erase.STRUCTURES, "label": "Walls & Doors", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.ZONES, "label": "Zones", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.FLOORS, "label": "Floors", "color": Color(0.8, 0.3, 0.3)},
				{"id": Erase.POWER, "label": "Power", "color": Color(0.95, 0.75, 0.2),
					"tooltip": "Removes cables, lamps and generators."},
				{"id": Erase.FURNITURE, "label": "Furniture", "color": Color(0.6, 0.45, 0.3),
					"tooltip": "Removes furniture and decorations."},
				{"id": Erase.ALL, "label": "Everything", "color": Color(1.0, 0.2, 0.2)},
				_terrain_erase_option(),
			]
		Tool.LIFT:
			for k: int in [Defs.LIFT_PERSONNEL, Defs.LIFT_FREIGHT]:
				var d: Dictionary = Defs.LIFTS[k]
				out.append({"id": k, "label": "%s %dx%d  $%d" % [d["name"], d["size"], d["size"], d["cost"]],
					"color": Color(0.85, 0.65, 0.13) if k == Defs.LIFT_FREIGHT else Color(0.6, 0.62, 0.65),
					"tooltip": "%s Placed on every level at the same spot. Needs power (%d)." % [d["desc"], d["power"]],
					"preview": ["lift", k], "title": d["name"],
					"stats": [["Cost", "$%d" % d["cost"]], ["Size", "%dx%d" % [d["size"], d["size"]]], ["Power", "%d" % d["power"]]],
					"desc": "%s Placed on every level at the same spot." % d["desc"]})
		Tool.POWER:
			out = [
				{"id": Defs.PowerTool.CABLE, "label": "Cable  $%d" % Defs.CABLE_COST, "color": Color(0.95, 0.75, 0.2),
					"tooltip": "Drag to lay cable (L-shaped path). Runs under floors and walls, and between levels through lift shafts.",
					"preview": ["cable", 0], "title": "Power Cable", "stats": [["Cost", "$%d / tile" % Defs.CABLE_COST]],
					"desc": "Drag to lay cable. Runs under floors and walls, and between levels through lift shafts."},
				{"id": Defs.PowerTool.LAMP, "label": "Lamp  $%d" % Defs.LAMP_COST, "color": Color(1.0, 0.92, 0.7),
					"tooltip": "Ceiling light. Place on a built floor and connect a cable. Uses %d power." % Defs.lamp_power,
					"preview": ["lamp", 0], "title": "Ceiling Lamp",
					"stats": [["Cost", "$%d" % Defs.LAMP_COST], ["Power", "%d" % Defs.lamp_power], ["Radius", "%.1f tiles" % Defs.LAMP_RADIUS]],
					"desc": "Place on a built floor and connect a cable. Lit rooms keep staff working."},
				{"id": Defs.PowerTool.WALL_LAMP, "label": "Wall Light  $%d" % Defs.WALL_LAMP_COST,
					"color": Color(1.0, 0.75, 0.45),
					"tooltip": "Caged light mounted on a wall face (a wall with open floor below it). Lights the floor in front. Uses %d power." % Defs.lamp_power,
					"preview": ["wall_lamp", 0], "title": "Wall Light",
					"stats": [["Cost", "$%d" % Defs.WALL_LAMP_COST], ["Power", "%d" % Defs.lamp_power], ["Radius", "%.1f tiles" % Defs.WALL_LAMP_RADIUS]],
					"desc": "Caged light on a wall face (a wall with open floor below it)."},
				{"id": Defs.PowerTool.GENERATOR, "label": "Generator 2x2  $%d" % Defs.GENERATOR_COST,
					"color": Color(0.8, 0.3, 0.2),
					"tooltip": "Produces %d power for the cable network it touches." % Defs.generator_output(),
					"preview": ["generator", 0], "title": "Diesel Generator",
					"stats": [["Cost", "$%d" % Defs.GENERATOR_COST], ["Size", "2x2"], ["Output", "%d power" % Defs.generator_output()]],
					"desc": "Powers the cable network it touches."},
			]
			if research and research.is_done("megagen"):
				out.append({"id": Defs.PowerTool.MEGA_GENERATOR, "label": "Mega Generator 3x3  $%d" % Defs.MEGA_GEN_COST,
					"color": Color(0.85, 0.55, 0.15),
					"tooltip": "Gas turbine plant: %d power, three times a diesel generator." % (Defs.generator_output() * Defs.MEGA_GEN_FACTOR),
					"preview": ["mega_generator", 0], "title": "Mega Generator",
					"stats": [["Cost", "$%d" % Defs.MEGA_GEN_COST], ["Size", "3x3"],
						["Output", "%d power" % (Defs.generator_output() * Defs.MEGA_GEN_FACTOR)]],
					"desc": "A gas turbine plant with three times the output of a diesel generator. Powers the cable network it touches."})
		Tool.FURNITURE:
			for k: int in Defs.FURN_ORDER:
				var d: Dictionary = Defs.FURNITURE[k]
				if d.has("research") and not (research and research.is_done(String(d["research"]))):
					continue
				var sz: Vector2i = d["size"]
				var tip := "%s  %dx%d  $%d\n%s" % [d["name"], sz.x, sz.y, d["cost"], d["desc"]]
				if int(d["power"]) > 0:
					tip += "\nUses %d power (cable on or next to it)." % d["power"]
				tip += "\nR to rotate."
				var st: Array = [["Cost", "$%d" % d["cost"]], ["Size", "%dx%d" % [sz.x, sz.y]]]
				if int(d["power"]) > 0:
					st.append(["Power", "%d" % d["power"]])
				out.append({"id": k, "label": d["name"], "icon": WorldView.furn_tex(k), "tooltip": tip,
					"color": Color(0.6, 0.45, 0.3), "preview": ["furniture", k], "stats": st,
					"desc": "%s  R to rotate." % d["desc"]})
		Tool.MODULE:
			for k: int in Modules.ORDER:
				var md: Dictionary = Modules.MODULES[k]
				if md.has("research") and not (research and research.is_done(String(md["research"]))):
					continue
				var ms: Vector2i = md["size"]
				var price := Modules.list_cost(k)
				out.append({"id": k, "label": "%s  $%d" % [md["name"], price], "color": Color(0.55, 0.85, 0.65),
					"icon": Modules.thumbnail(k),
					"tooltip": "%s\n%dx%d, about $%d. Click to build, R to rotate." % [md["desc"], ms.x, ms.y, price],
					"preview": ["module", k], "title": md["name"],
					"stats": [["Cost", "about $%d" % price], ["Size", "%dx%d" % [ms.x, ms.y]]],
					"desc": "%s Link the cable stub at the door to your power network. R to rotate." % md["desc"]})
	return out


func _terrain_erase_option() -> Dictionary:
	if facility.depth > 0:
		return {"id": Erase.TERRAIN, "label": "Excavate Bedrock  $%d" % Defs.EXCAVATE_COST,
			"color": Color(0.4, 0.38, 0.36),
			"tooltip": "Dig out bedrock. Building floors or walls underground also excavates automatically."}
	return {"id": Erase.TERRAIN, "label": "Clear %s  $%d" % [facility.location()["obstacle"], Locations.CLEAR_COST],
		"color": facility.location()["obstacle_color"],
		"tooltip": "Remove natural obstacles so you can build. Water cannot be cleared."}


## Cost of removing one obstacle tile on the current level.
func _clear_cost() -> int:
	return Defs.EXCAVATE_COST if facility.depth > 0 else Locations.CLEAR_COST


# ---------------------------------------------------------------- planning

## Cells covered by the current tool for a drag from a to b.
func _cells_for(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	if tool == Tool.INSPECT:
		return cells
	if tool == Tool.DOOR:
		cells.append(b)
		return cells
	if tool == Tool.LIFT:
		var size := Defs.lift_size(subtype)
		for dy in size:
			for dx in size:
				cells.append(b + Vector2i(dx, dy))
		return cells
	if tool == Tool.FURNITURE:
		var fs := Defs.furn_size(subtype, furn_rot)
		for dy in fs.y:
			for dx in fs.x:
				cells.append(b + Vector2i(dx, dy))
		return cells
	if tool == Tool.POWER:
		if subtype == Defs.PowerTool.LAMP or subtype == Defs.PowerTool.WALL_LAMP:
			cells.append(b)
		elif subtype == Defs.PowerTool.GENERATOR or subtype == Defs.PowerTool.MEGA_GENERATOR:
			var gs := Defs.MEGA_GEN_SIZE if subtype == Defs.PowerTool.MEGA_GENERATOR else Defs.GENERATOR_SIZE
			for dy in gs:
				for dx in gs:
					cells.append(b + Vector2i(dx, dy))
		else:
			# Cable: L-shaped path, horizontal first then vertical
			var stepx := 1 if b.x >= a.x else -1
			for x in range(a.x, b.x + stepx, stepx):
				cells.append(Vector2i(x, a.y))
			if b.y != a.y:
				var stepy := 1 if b.y > a.y else -1
				for y in range(a.y + stepy, b.y + stepy, stepy):
					cells.append(Vector2i(b.x, y))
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
## {"changes": [{"level", "cell", "before", "after"}], "cost": int, "blocked": Array[Vector2i]}
func plan_action(a: Vector2i, b: Vector2i) -> Dictionary:
	if tool == Tool.LIFT:
		return _plan_lift(b, subtype)
	if tool == Tool.POWER and subtype == Defs.PowerTool.GENERATOR:
		return _plan_generator(b)
	if tool == Tool.POWER and subtype == Defs.PowerTool.MEGA_GENERATOR:
		return _plan_generator(b, Defs.Obj.MEGA_GEN)
	if tool == Tool.FURNITURE:
		return _plan_furniture(b, subtype, furn_rot)
	if tool == Tool.MODULE:
		return Modules.plan(self, subtype, module_origin(b), furn_rot)
	var changes: Array[Dictionary] = []
	var blocked: Array[Vector2i] = []
	var cost := 0
	var cells := _cells_for(a, b)
	var erasing_structures := tool == Tool.ERASE and (subtype == Erase.STRUCTURES or subtype == Erase.ALL)
	var erasing_power := tool == Tool.ERASE and (subtype == Erase.POWER or subtype == Erase.ALL)
	# Furniture goes with its floor, and with the Furniture / Everything erase modes
	var erasing_furniture := tool == Tool.ERASE and (subtype == Erase.FURNITURE or subtype == Erase.ALL \
		or subtype == Erase.FLOORS)
	if tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT and not cells.is_empty():
		var gate := facility.gate_cells_at(cells[0], int(Defs.DOORS[Defs.Door.CONTAINMENT]["width"]))
		if gate.is_empty():
			blocked.append(cells[0])
			return {"changes": changes, "cost": 0, "blocked": blocked}
		cells = gate
	if erasing_structures or erasing_power or erasing_furniture:
		# Gates and generators are removed as a whole
		var seen := {}
		for c in cells:
			seen[c] = true
		for c in cells.duplicate():
			var extra: Array[Vector2i] = []
			if erasing_structures:
				extra.append_array(facility.gate_run(c))
			if erasing_power:
				var g := facility.generator_anchor(c)
				if g.x >= 0:
					var gs := Defs.gen_size(int(facility.objects[facility.idx(g)]))
					for dy in gs:
						for dx in gs:
							extra.append(g + Vector2i(dx, dy))
			if erasing_furniture:
				var fa := facility.furniture_anchor(c)
				if fa.x >= 0:
					extra.append_array(facility.furniture_tiles(fa))
			for e in extra:
				if not seen.has(e):
					seen[e] = true
					cells.append(e)
	var lift_anchors := {}
	var underground := facility.depth > 0
	for c in cells:
		if not facility.in_bounds(c):
			continue
		var before := facility.get_cell(c)
		var after := before.duplicate()
		var on_lift: bool = before["lift"] != 0
		var obj := int(before["object"])
		var on_generator := Defs.is_gen_tile(obj)
		if tool == Tool.POWER and subtype == Defs.PowerTool.CABLE:
			# Cables can run almost anywhere (under floors, through walls, down lift shafts)
			if before["terrain"] == Defs.Terrain.WATER:
				blocked.append(c)
				continue
			after["cable"] = 1
		elif tool == Tool.POWER and subtype == Defs.PowerTool.LAMP:
			if int(before["floor"]) == 0 or facility.is_solid(c) or on_lift or obj != 0:
				blocked.append(c)
				continue
			after["object"] = Defs.Obj.LAMP
		elif tool == Tool.POWER and subtype == Defs.PowerTool.WALL_LAMP:
			if int(before["wall"]) == 0 or obj != 0 or not facility.has_wall_face(c):
				blocked.append(c)
				continue
			after["object"] = Defs.Obj.WALL_LAMP
		elif tool != Tool.ERASE:
			if on_lift:
				if tool != Tool.ZONE:
					blocked.append(c)
				continue
			var edge := tool == Tool.FOUNDATION and (c.x == mini(a.x, b.x) or c.x == maxi(a.x, b.x)
				or c.y == mini(a.y, b.y) or c.y == maxi(a.y, b.y))
			if (on_generator or int(before["furniture"]) != 0) and (tool == Tool.WALL or tool == Tool.DOOR or edge):
				blocked.append(c)
				continue
			if facility.is_blocked(c):
				# Underground, floors and walls dig out the bedrock automatically
				var can_dig: bool = underground and before["terrain"] == Defs.Terrain.OBSTACLE \
					and (tool == Tool.FLOOR or tool == Tool.WALL or tool == Tool.FOUNDATION)
				if not can_dig:
					blocked.append(c)
					continue
				after["terrain"] = Defs.Terrain.OPEN
		match tool:
			Tool.FOUNDATION:
				var fd: Dictionary = FOUNDATIONS[clampi(subtype, 0, FOUNDATIONS.size() - 1)]
				after["floor"] = fd["floor"]
				var on_edge := c.x == mini(a.x, b.x) or c.x == maxi(a.x, b.x) or c.y == mini(a.y, b.y) or c.y == maxi(a.y, b.y)
				if on_edge and int(before["door"]) == 0:
					after["wall"] = fd["wall"]
					after["zone"] = 0
					if obj == Defs.Obj.LAMP:
						after["object"] = 0
			Tool.FLOOR:
				after["floor"] = subtype
			Tool.WALL:
				after["wall"] = subtype
				after["door"] = 0
				after["zone"] = 0
				if obj == Defs.Obj.LAMP:
					after["object"] = 0
			Tool.DOOR:
				if subtype != Defs.Door.CONTAINMENT and not facility.can_place_door(c):
					blocked.append(c)
					continue
				after["door"] = subtype
				after["wall"] = 0
				after["zone"] = 0
				if obj == Defs.Obj.LAMP or obj == Defs.Obj.WALL_LAMP:
					after["object"] = 0
			Tool.ZONE:
				if facility.is_solid(c):
					continue
				after["zone"] = subtype
			Tool.ERASE:
				if erasing_structures:
					after["wall"] = 0
					after["door"] = 0
					if obj == Defs.Obj.WALL_LAMP:
						after["object"] = 0
					if on_lift:
						lift_anchors[facility.lift_anchor(c)] = true
				if erasing_power:
					after["cable"] = 0
					after["object"] = 0
				if erasing_furniture:
					after["furniture"] = 0
				if subtype == Erase.ZONES or subtype == Erase.ALL:
					after["zone"] = 0
				if (subtype == Erase.FLOORS or subtype == Erase.ALL) and not on_lift:
					after["floor"] = 0
				if subtype == Erase.TERRAIN and before["terrain"] == Defs.Terrain.OBSTACLE:
					after["terrain"] = Defs.Terrain.OPEN
		if _same_cell(before, after):
			continue
		var delta := Defs.cell_value(after) - Defs.cell_value(before)
		cost += delta if delta > 0 else int(delta * Defs.REFUND_RATE)
		if after["terrain"] != before["terrain"]:
			cost += _clear_cost()
		changes.append({"level": level, "cell": c, "before": before, "after": after})
	# Removing a lift removes its whole shaft on every level
	for anchor: Vector2i in lift_anchors:
		if anchor.x < 0:
			continue
		var lift_type := int(facility.lifts[facility.idx(anchor)])
		var size := Defs.lift_size(lift_type)
		cost -= int(int(Defs.LIFTS[lift_type]["cost"]) * Defs.REFUND_RATE)
		for li in levels.size():
			for dy in size:
				for dx in size:
					var c := anchor + Vector2i(dx, dy)
					var existing := -1
					for k in changes.size():
						if changes[k]["level"] == li and changes[k]["cell"] == c:
							existing = k
							break
					if existing >= 0:
						changes[existing]["after"]["lift"] = 0
					else:
						var before := levels[li].get_cell(c)
						var after := before.duplicate()
						after["lift"] = 0
						changes.append({"level": li, "cell": c, "before": before, "after": after})
	return {"changes": changes, "cost": cost, "blocked": blocked}


## A lift shaft of the given type at `anchor`, placed on every level at once.
func _plan_lift(anchor: Vector2i, lift_type: int) -> Dictionary:
	var changes: Array[Dictionary] = []
	var blocked: Array[Vector2i] = []
	var size := Defs.lift_size(lift_type)
	var cost := int(Defs.LIFTS[lift_type]["cost"])
	var ok := true
	for li in levels.size():
		var f := levels[li]
		for dy in size:
			for dx in size:
				var c := anchor + Vector2i(dx, dy)
				if not f.in_bounds(c):
					ok = false
					continue
				var before := f.get_cell(c)
				var bad: bool = before["wall"] != 0 or before["door"] != 0 or before["lift"] != 0 \
					or before["object"] != 0 or before["terrain"] == Defs.Terrain.WATER \
					or (f.depth == 0 and before["terrain"] == Defs.Terrain.OBSTACLE)
				if bad:
					ok = false
					continue
				var after := before.duplicate()
				after["lift"] = lift_type if dx == 0 and dy == 0 else 2
				after["floor"] = Defs.Floor.REINFORCED
				after["zone"] = 0
				if before["terrain"] == Defs.Terrain.OBSTACLE:
					after["terrain"] = Defs.Terrain.OPEN
					cost += Defs.EXCAVATE_COST
				cost += maxi(0, Defs.cell_value(after) - Defs.cell_value(before))
				changes.append({"level": li, "cell": c, "before": before, "after": after})
	if not ok:
		changes.clear()
		for dy in size:
			for dx in size:
				blocked.append(anchor + Vector2i(dx, dy))
		return {"changes": changes, "cost": 0, "blocked": blocked}
	return {"changes": changes, "cost": cost, "blocked": blocked}


## A generator (2x2 diesel or 3x3 mega) at `anchor` on the current level.
func _plan_generator(anchor: Vector2i, kind: int = Defs.Obj.GENERATOR) -> Dictionary:
	var changes: Array[Dictionary] = []
	var blocked: Array[Vector2i] = []
	var cost := 0
	var size := Defs.gen_size(kind)
	for dy in size:
		for dx in size:
			var c := anchor + Vector2i(dx, dy)
			if not facility.in_bounds(c):
				blocked.append(c)
				continue
			var before := facility.get_cell(c)
			if facility.is_blocked(c) or facility.is_solid(c) or before["lift"] != 0 or before["object"] != 0:
				blocked.append(c)
				continue
			var after := before.duplicate()
			after["object"] = kind if dx == 0 and dy == 0 else Defs.Obj.GEN_PART
			cost += Defs.cell_value(after) - Defs.cell_value(before)
			changes.append({"level": level, "cell": c, "before": before, "after": after})
	if not blocked.is_empty():
		changes.clear()
		for dy in size:
			for dx in size:
				blocked.append(anchor + Vector2i(dx, dy))
		return {"changes": changes, "cost": 0, "blocked": blocked}
	return {"changes": changes, "cost": cost, "blocked": blocked}


## A furniture item at `anchor` with the given rotation, on the current level.
func _plan_furniture(anchor: Vector2i, id: int, rot: int) -> Dictionary:
	var changes: Array[Dictionary] = []
	var blocked: Array[Vector2i] = []
	var size := Defs.furn_size(id, rot)
	var cost := int(Defs.FURNITURE[id]["cost"])
	for dy in size.y:
		for dx in size.x:
			var c := anchor + Vector2i(dx, dy)
			if not facility.in_bounds(c):
				blocked.append(c)
				continue
			var before := facility.get_cell(c)
			var obj := int(before["object"])
			if int(before["floor"]) == 0 or facility.is_blocked(c) or facility.is_solid(c) or before["lift"] != 0 \
					or Defs.is_gen_tile(obj) or int(before["furniture"]) != 0:
				blocked.append(c)
				continue
			var after := before.duplicate()
			after["furniture"] = (rot << 6) | id if dx == 0 and dy == 0 else Defs.FURN_PART
			changes.append({"level": level, "cell": c, "before": before, "after": after})
	if not blocked.is_empty():
		changes.clear()
		for dy in size.y:
			for dx in size.x:
				var c := anchor + Vector2i(dx, dy)
				if not blocked.has(c):
					blocked.append(c)
		return {"changes": changes, "cost": 0, "blocked": blocked}
	return {"changes": changes, "cost": cost, "blocked": blocked}


static func _same_cell(a: Dictionary, b: Dictionary) -> bool:
	return a["floor"] == b["floor"] and a["wall"] == b["wall"] \
		and a["door"] == b["door"] and a["zone"] == b["zone"] and a["terrain"] == b["terrain"] \
		and a.get("lift", 0) == b.get("lift", 0) and a.get("cable", 0) == b.get("cable", 0) \
		and a.get("object", 0) == b.get("object", 0) and a.get("furniture", 0) == b.get("furniture", 0)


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
		levels[ch["level"]].set_cell(ch["cell"], ch["after"])
	money -= cost
	_undo.append({"changes": changes, "cost": cost, "level": level})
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
		levels[ch["level"]].set_cell(ch["cell"], ch["before"])
	money += int(entry["cost"])
	if int(entry.get("level", level)) != level:
		set_level(int(entry["level"]))
	_dirty = true
	_after_change()
	hud.flash("Undone")


func _blocked_reason(c: Vector2i) -> String:
	if tool == Tool.LIFT:
		var size := Defs.lift_size(subtype)
		return "A lift needs a clear %dx%d area on every level (no walls, doors, objects, water or surface obstacles)." % [size, size]
	if tool == Tool.FURNITURE:
		return "Furniture goes on built floor, clear of walls, doors, lifts, generators and other furniture."
	if tool == Tool.MODULE:
		return "Modules need clear ground: no rocks, water, lifts or generators in the way."
	if tool == Tool.POWER:
		match subtype:
			Defs.PowerTool.LAMP:
				return "Lamps go on built floors, away from walls, doors, lifts and other objects."
			Defs.PowerTool.WALL_LAMP:
				return "Wall lights go on a wall with a visible face: open floor directly below it."
			Defs.PowerTool.GENERATOR:
				return "A generator needs a clear 2x2 area of open ground or floor."
			Defs.PowerTool.MEGA_GENERATOR:
				return "A mega generator needs a clear 3x3 area of open ground or floor."
		return "Cables can't go through water."
	if facility.is_lift(c):
		return "That's a lift shaft. Remove it with Erase > Walls & Doors."
	if facility.is_blocked(c):
		if facility.terrain[facility.idx(c)] == Defs.Terrain.WATER:
			return "Can't build on water"
		if facility.depth > 0:
			return "Solid bedrock. Excavate it with Erase (6), or build floors/walls to dig automatically."
		return "Blocked by %s. Clear it with Erase (6)." % facility.location()["obstacle"]
	if tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT:
		return "A containment gate needs 2 straight wall tiles, away from corners."
	return "Doors must be placed in a wall, between two wall segments."


func _debug_placing() -> bool:
	return debug_spawn_role >= 0 or debug_spawn_scp >= 0 or debug_spawn_mtf != ""


## Debug: start/stop placing a loose anomaly by clicking the map.
func set_debug_scp(idx: int) -> void:
	set_debug_spawn(-1)
	debug_spawn_scp = idx
	if debug_panel:
		debug_panel.set_spawn_scp(idx)
	if idx >= 0:
		select_tool(Tool.INSPECT)
		debug_spawn_scp = idx
		debug_panel.set_spawn_scp(idx)
		hud.flash("Click to release SCP-%s there (right-click to stop)" % Research.ANOMALIES[idx]["id"], Color(0.95, 0.5, 0.4))


## Debug: start/stop placing an MTF squad by clicking the map.
func set_debug_mtf(unit: String) -> void:
	set_debug_spawn(-1)
	debug_spawn_mtf = unit
	if debug_panel:
		debug_panel.set_spawn_mtf(unit)
	if unit != "":
		select_tool(Tool.INSPECT)
		debug_spawn_mtf = unit
		debug_panel.set_spawn_mtf(unit)
		hud.flash("Click to place a %s squad (shift-click for more, right-click to stop)" % MtfDispatch.full_name(unit),
			Color(0.95, 0.5, 0.4))


## Debug: start/stop placing personnel of a role by clicking the map.
func set_debug_spawn(role: int) -> void:
	debug_spawn_role = role
	if role >= 0 or debug_spawn_scp >= 0 or debug_spawn_mtf != "":
		debug_spawn_scp = -1
		debug_spawn_mtf = ""
		if debug_panel:
			debug_panel.set_spawn_scp(-1)
			debug_panel.set_spawn_mtf("")
	if debug_panel:
		debug_panel.set_spawn_role(role)
	if role >= 0:
		select_tool(Tool.INSPECT)
		debug_spawn_role = role
		debug_panel.set_spawn_role(role)
		hud.flash("Click to place a %s (shift-click for more, right-click to stop)" % Defs.ROLES[role]["name"],
			Color(0.95, 0.5, 0.4))
	else:
		hud.set_cursor_text("", Vector2.ZERO)


## Top-left of the module footprint so the cursor sits at its centre.
func module_origin(cursor: Vector2i) -> Vector2i:
	var sz := Modules.size(subtype, furn_rot)
	return cursor - sz / 2


func rotate_furniture() -> void:
	furn_rot = (furn_rot + 1) % 4
	if tool == Tool.FURNITURE or tool == Tool.MODULE:
		hud.flash("Rotated %d°" % (furn_rot * 90))
	hud.set_preview_rot(furn_rot)
	_update_plan()


func _after_change() -> void:
	if staff:
		staff.invalidate()
	if maintenance:
		maintenance.invalidate()
	if tesla:
		tesla.invalidate()
	PowerGrid.compute(levels)
	var ready_cells := 0
	for f in levels:
		f.recompute_rooms()
		for room: Dictionary in f.rooms:
			if int(room["zone"]) == Defs.Zone.CONTAINMENT and (room["issues"] as Array).is_empty():
				ready_cells += 1
	if research:
		research.check_deliveries(ready_cells)
	if containment:
		containment.invalidate()
		containment.sync()
	_refresh_all()


func _refresh_all() -> void:
	view.refresh()
	hud.set_money(money)
	_update_plan()


# ---------------------------------------------------------------- input

func _process(delta: float) -> void:
	_advance_clock(delta * sim_speed)
	var mp := get_global_mouse_position()
	var cell := Vector2i(floori(mp.x / Defs.TILE), floori(mp.y / Defs.TILE))
	var over_ui := get_viewport().gui_get_hovered_control() != null
	var valid := facility.in_bounds(cell) and (not over_ui or _dragging)
	if cell != _hover or valid != _hover_valid:
		_hover = cell
		_hover_valid = valid
		_update_plan()
	# Personnel under the mouse (inspect)
	var who: Person = staff.person_at(mp, level) if not over_ui and tool == Tool.INSPECT else null
	var an: Dictionary = containment.hovered_entity(level, mp / Defs.TILE) if who == null and not over_ui \
		and tool == Tool.INSPECT else {}
	if an != _hover_anomaly:
		_hover_anomaly = an
		_update_info()
	if who != staff.hovered:
		staff.hovered = who
		_update_info()
	elif who != null and Engine.get_process_frames() % 10 == 0:
		_update_info()   # activity changes while you watch
	if _debug_placing():
		var what := ""
		if debug_spawn_role >= 0:
			what = "Place %s" % Defs.ROLES[debug_spawn_role]["name"]
		elif debug_spawn_scp >= 0:
			what = "Release SCP-%s" % Research.ANOMALIES[debug_spawn_scp]["id"]
		else:
			what = "Place %s" % MtfDispatch.full_name(debug_spawn_mtf)
		hud.set_cursor_text(what if _hover_valid else "", get_viewport().get_mouse_position(), Color(0.95, 0.5, 0.4))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if (debug_spawn_scp >= 0 or debug_spawn_mtf != "") and mb.pressed:
			get_viewport().set_input_as_handled()
			if mb.button_index == MOUSE_BUTTON_LEFT and _hover_valid:
				if debug_spawn_scp >= 0:
					var err: String = containment.debug_spawn(debug_spawn_scp, true, level, _hover)
					if err != "":
						hud.flash(err, UiStyle.DANGER)
					set_debug_spawn(-1)
				else:
					if mtf.debug_squad(debug_spawn_mtf, level, _hover) == 0:
						hud.flash("Can't place a squad there", UiStyle.DANGER)
					if not mb.shift_pressed:
						set_debug_spawn(-1)
			elif mb.button_index == MOUSE_BUTTON_RIGHT:
				set_debug_spawn(-1)
			return
		if debug_spawn_role >= 0 and mb.pressed:
			get_viewport().set_input_as_handled()
			if mb.button_index == MOUSE_BUTTON_LEFT and _hover_valid:
				var p := staff.spawn(debug_spawn_role, level, _hover)
				if p == null:
					hud.flash("Can't place %s there" % Defs.ROLES[debug_spawn_role]["name"], UiStyle.DANGER)
				else:
					hud.flash("%s (%s) arrived" % [p.name, Defs.ROLES[p.role]["name"]], Color(0.95, 0.5, 0.4))
				if not mb.shift_pressed:
					set_debug_spawn(-1)
			elif mb.button_index == MOUSE_BUTTON_RIGHT:
				set_debug_spawn(-1)
			return
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed and tool == Tool.INSPECT and staff.hovered:
			medical_panel.show_person(staff.hovered)
			return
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
		elif k.keycode == KEY_PAGEUP:
			set_level(level - 1)
		elif k.keycode == KEY_PAGEDOWN:
			set_level(level + 1)
		elif k.keycode >= KEY_1 and k.keycode <= KEY_9:
			select_tool(k.keycode - KEY_1)
		elif k.keycode == KEY_0:
			select_tool(Tool.MODULE)
		elif k.keycode == KEY_F and not (k.ctrl_pressed or k.meta_pressed):
			select_tool(Tool.FOUNDATION)
		elif k.keycode == KEY_R:
			rotate_furniture()
		elif k.keycode == KEY_Q:
			_cycle_subtype(-1)
		elif k.keycode == KEY_E:
			_cycle_subtype(1)
		elif k.keycode == KEY_ESCAPE:
			get_viewport().set_input_as_handled()
			if debug_spawn_role >= 0:
				set_debug_spawn(-1)
			elif staff_panel.visible or research_panel.visible or directives_panel.visible or medical_panel.visible:
				staff_panel.visible = false
				research_panel.visible = false
				directives_panel.visible = false
				medical_panel.visible = false
			elif _dragging:
				_cancel_drag()
			elif tool != Tool.INSPECT:
				select_tool(Tool.INSPECT)
			else:
				pause_menu.open(site_name)
		elif k.keycode == KEY_TAB:
			get_viewport().set_input_as_handled()
			set_map_mode((map_mode + 1) % 3)
		elif k.keycode == KEY_G:
			Settings.set_value("show_grid", not Settings.show_grid)
		elif k.keycode == KEY_F5:
			save_game()
		elif k.keycode == KEY_T:
			research_panel.toggle()
		elif k.keycode == KEY_L:
			_auto_lockdown = false
			containment.set_lockdown(not containment.lockdown)
			hud.set_lockdown(containment.lockdown)
		elif k.keycode == KEY_O:
			_on_action("directives")
		elif k.keycode == KEY_M:
			_on_action("medical")
		elif k.keycode == KEY_P:
			staff_panel.toggle()
			_refresh_staff_panel()
		elif k.keycode == KEY_SPACE:
			get_viewport().set_input_as_handled()
			toggle_pause()
		elif k.keycode == KEY_EQUAL or k.keycode == KEY_KP_ADD:
			_step_speed(1)
		elif k.keycode == KEY_MINUS or k.keycode == KEY_KP_SUBTRACT:
			_step_speed(-1)
		elif k.keycode == KEY_F3 and Settings.debug_mode:
			debug_panel.visible = not debug_panel.visible


func _clamped_hover() -> Vector2i:
	return _hover.clamp(Vector2i.ZERO, Vector2i(facility.width - 1, facility.height - 1))


func _cancel_drag() -> void:
	_dragging = false
	_update_plan()


func _on_action(action: String) -> void:
	if action.begins_with("speed:"):
		set_sim_speed(Defs.SIM_SPEEDS[int(action.substr(6))])
		return
	if action.begins_with("level:"):
		set_level(int(action.substr(6)))
		return
	match action:
		"undo":
			undo()
		"save":
			save_game()
		"menu":
			pause_menu.open(site_name)
		"research":
			research_panel.toggle()
		"lockdown":
			_auto_lockdown = false
			containment.set_lockdown(not containment.lockdown)
			hud.set_lockdown(containment.lockdown)
		"directives":
			directives_panel.toggle()
		"medical":
			medical_panel.toggle()
		"staff":
			staff_panel.toggle()
			_refresh_staff_panel()
		"view_build":
			set_map_mode(MapMode.BUILD)
		"view_zones":
			set_map_mode(MapMode.ZONES)
		"view_power":
			set_map_mode(MapMode.POWER)
		"level_up":
			set_level(level - 1)
		"level_down":
			set_level(level + 1)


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
			if tool == Tool.LIFT:
				var size := Defs.lift_size(subtype)
				text = "Needs clear %dx%d on all levels" % [size, size]
			elif tool == Tool.POWER or tool == Tool.FURNITURE or tool == Tool.MODULE:
				text = "Can't place here"
			elif facility.is_lift(blocked[0]):
				text = "Lift shaft"
			elif facility.is_blocked(blocked[0]):
				text = "Blocked"
			elif tool == Tool.DOOR and subtype == Defs.Door.CONTAINMENT:
				text = "Needs 2 straight wall tiles"
			else:
				text = "Needs walls on both sides"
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
			if ch["level"] != level:
				continue
			var c: Vector2i = ch["cell"]
			if tool == Tool.MODULE:
				# Blueprint: walls solid, doors in their colour, floors faint
				var af: Dictionary = ch["after"]
				var col := fill
				if int(af["door"]) != 0:
					col = Defs.DOORS[int(af["door"])]["color"]
					col.a = 0.85
				elif int(af["wall"]) != 0:
					col = Color(0.1, 0.16, 0.14, 0.85)
				else:
					col.a = 0.3
				ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), col)
				if int(af["wall"]) != 0 or int(af["door"]) != 0:
					ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), Color(0.55, 0.95, 0.7, 0.7), false, 1.5)
			else:
				ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), fill)
		if tool == Tool.MODULE:
			for ch: Dictionary in _plan["changes"]:
				var fv := int(ch["after"]["furniture"])
				if ch["level"] == level and fv != 0 and fv != Defs.FURN_PART:
					view.draw_furniture(ci, ch["cell"], Defs.furn_id(fv), Defs.furn_rot(fv), Color(1, 1, 1, 0.7), true)
				var ob := int(ch["after"]["object"])
				if ch["level"] == level and (ob == Defs.Obj.LAMP or ob == Defs.Obj.WALL_LAMP):
					ci.draw_circle((Vector2(ch["cell"]) + Vector2(0.5, 0.5)) * t, t * 0.14, Color(1, 0.9, 0.5, 0.9))
		for c: Vector2i in _plan["blocked"]:
			ci.draw_rect(Rect2(Vector2(c) * t, Vector2(t, t)), Color(1, 0.2, 0.2, 0.35))
		if tool == Tool.MODULE and not (_plan["blocked"] as Array).is_empty():
			var o := module_origin(_clamped_hover())
			var ms := Modules.size(subtype, furn_rot)
			ci.draw_rect(Rect2(Vector2(o) * t, Vector2(ms) * t), Color(1, 0.3, 0.25, 0.15))
			ci.draw_rect(Rect2(Vector2(o) * t, Vector2(ms) * t), Color(1, 0.35, 0.3, 0.8), false, 2.0)
		if tool == Tool.FURNITURE and _hover_valid:
			# Ghost of the item, rotated, so you can see which way it faces
			var ok: bool = not (_plan["changes"] as Array).is_empty()
			view.draw_furniture(ci, _clamped_hover(), subtype, furn_rot, Color(1, 1, 1, 0.75) if ok else Color(1, 0.4, 0.4, 0.5), true)
		if _dragging:
			var a := _drag_start
			var b := _clamped_hover()
			var lo := Vector2(mini(a.x, b.x), mini(a.y, b.y)) * t
			var hi := Vector2(maxi(a.x, b.x) + 1, maxi(a.y, b.y) + 1) * t
			ci.draw_rect(Rect2(lo, hi - lo), Color(1, 1, 1, 0.6), false, 1.5)
	if _hover_valid:
		ci.draw_rect(Rect2(Vector2(_hover) * t, Vector2(t, t)), Color(1, 1, 1, 0.9), false, 2.0)
		if tool == Tool.INSPECT:
			# Outline the room under the cursor (an outline, so it never tints tall objects)
			var room := facility.room_for_cell(_hover)
			if not room.is_empty():
				var id: int = room["id"]
				for c: Vector2i in room["cells"]:
					var p := Vector2(c) * t
					for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
						var n := c + d
						if facility.in_bounds(n) and facility.room_at[facility.idx(n)] == id:
							continue
						var a := p + (Vector2(maxi(d.x, 0), maxi(d.y, 0)) * t)
						var b := a + (Vector2(0, t) if d.x != 0 else Vector2(t, 0))
						ci.draw_line(a, b, Color(1, 1, 1, 0.45), 1.5)


func _tool_color() -> Color:
	match tool:
		Tool.FOUNDATION:
			return Defs.WALLS[FOUNDATIONS[clampi(subtype, 0, FOUNDATIONS.size() - 1)]["wall"]]["color"].lightened(0.3)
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
		Tool.LIFT:
			return Color(0.95, 0.75, 0.2)
		Tool.POWER:
			return Color(1.0, 0.85, 0.3)
		Tool.FURNITURE:
			return Color(0.75, 0.6, 0.4)
		Tool.MODULE:
			return Color(0.55, 0.85, 0.65)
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
	lines.append(_kv("LEVEL", String(Defs.LEVEL_NAMES[level]).to_upper(), "#d9a620"))
	lines.append(_kv("LIFTS", "%d PERSONNEL  %d FREIGHT" % [facility.personnel_lifts, facility.freight_lifts],
		"#dcd9c9" if facility.lift_count > 0 else "#7d7e79"))
	var ps: Dictionary = PowerGrid.last_summary
	if not ps.is_empty():
		var over: bool = int(ps["overloaded"]) > 0
		lines.append(_kv("POWER", "%d / %d" % [ps["demand"], ps["supply"]], "#d64541" if over else "#d9a620"))
		if int(ps["unpowered"]) > 0:
			lines.append(_kv("UNPOWERED DEVICES", str(ps["unpowered"]), "#d64541"))
		if over:
			lines.append("[color=#d64541]  ! NETWORK OVERLOADED: ADD GENERATORS[/color]")
	hud.set_meters(int(ps.get("demand", 0)), int(ps.get("supply", 0)), int(ps.get("overloaded", 0)) > 0,
		facility.rooms.size() - problems, facility.rooms.size())
	lines.append(_kv("ROOMS", str(facility.rooms.size())))
	lines.append(_kv("CONTAINMENT READY", str(valid_cells), "#d9a620" if valid_cells > 0 else "#7d7e79"))
	lines.append(_kv("ROOMS WITH ISSUES", str(problems), "#d64541" if problems > 0 else "#7d7e79"))
	if staff and staff.count() > 0:
		lines.append(_kv("PERSONNEL", str(staff.count())))
		var wounded := 0
		var down := 0
		for p: Person in staff.people:
			if Medical.needs_treatment(p):
				wounded += 1
			if p.is_downed():
				down += 1
		if wounded > 0:
			lines.append(_kv("NEED A DOCTOR", str(wounded), "#d64541"))
		if down > 0:
			lines.append(_kv("UNCONSCIOUS", str(down), "#d64541"))
	if maintenance and maintenance.count() > 0:
		lines.append(_kv("MALFUNCTIONS", str(maintenance.count()), "#d9a620"))

	var who: Person = staff.hovered if staff else null
	if who == null and not _hover_anomaly.is_empty():
		var e := _hover_anomaly
		var slot := int(e["slot"])
		lines.append("")
		lines.append("[color=#7d7e79]// ANOMALY[/color]")
		lines.append("[b]%s[/b]" % research.display_name(slot).to_upper())
		lines.append(_kv("CLASS", research.object_class(slot).to_upper(), "#d9a620"))
		if e["state"] == "breach":
			lines.append(_kv("STATUS", "BREACHED", "#d64541"))
			var unit := String(e.get("unit", "e11"))
			var uc: Color = MtfDispatch.UNITS.get(unit, MtfDispatch.UNITS["e11"])["color"]
			lines.append(_kv("MTF", "%s \"%s\"" % [MtfDispatch.UNITS[unit]["name"], MtfDispatch.UNITS[unit]["nick"]],
				"#" + uc.to_html(false)))
			var st := mtf.status(slot)
			lines.append(_kv("MTF ETA", st if st != "" else "%ds" % int(ceilf(float(e["mtf"]))), "#d9a620"))
		else:
			var risk := containment.cell_risk(e) if containment.behaviour(e["id"]).get("hostile", false) else 0.0
			lines.append(_kv("STATUS", "CONTAINED", "#8cd98c"))
			lines.append(_kv("CELL SECURITY", "SAFE" if risk == 0.0 else ("GOOD" if risk <= 1.0 else ("POOR" if risk < 4.0 else "CRITICAL")),
				"#8cd98c" if risk <= 1.0 else ("#d9a620" if risk < 4.0 else "#d64541")))
			if risk > 1.0:
				lines.append("[color=#7d7e79]Power the cell door, light the cell and keep a guard near it.[/color]")
	elif who != null:
		var rd: Dictionary = Defs.ROLES[who.role]
		lines.append("")
		lines.append("[color=#7d7e79]// PERSONNEL FILE[/color]")
		lines.append("[b]%s[/b]" % who.name.to_upper())
		lines.append(_kv("ROLE", String(rd["name"]).to_upper(), "#%s" % Color(rd["color"]).lightened(0.2).to_html(false)))
		lines.append(_kv("ACTIVITY", who.activity.to_upper(), "#d9a620"))
		lines.append(_kv("CONDITION", Medical.condition(who).to_upper(), "#%s" % Medical.condition_color(who).to_html(false)))
		if not who.injuries.is_empty() or who.blood < 0.99:
			lines.append(_kv("BLOOD", _need_bar(who.blood), "#8cd98c" if who.blood > 0.8 else "#d64541"))
			lines.append(_kv("MOVING", "%d%%" % int(Medical.moving(who) * 100), "#d9a620"))
			lines.append(_kv("ARMS", "%d%%" % int(Medical.manipulation(who) * 100), "#d9a620"))
			for inj: Dictionary in who.injuries.slice(0, 4):
				lines.append("[color=%s]  %s (%s)%s[/color]" % ["#9a9a94" if inj["treated"] else "#e07a5f",
					Medical.describe(inj), Medical.severity_word(float(inj["sev"])), ", treated" if inj["treated"] else ""])
		lines.append("[color=#5d5e5a]CLICK FOR MEDICAL FILE[/color]")
		var doors: Array = rd["doors"]
		var names: PackedStringArray = []
		for d: int in doors:
			names.append(String(Defs.DOORS[d]["name"]).replace(" Door", "").replace("Heavy ", ""))
		lines.append(_kv("ACCESS", ", ".join(names).to_upper() if not names.is_empty() else "NONE", "#dcd9c9"))
	elif _hover_valid:
		var c := facility.get_cell(_hover)
		lines.append("")
		lines.append("[color=#7d7e79]// TILE %03d-%03d[/color]" % [_hover.x, _hover.y])
		if c["lift"] != 0:
			var anchor := facility.lift_anchor(_hover)
			var lt := int(facility.lifts[facility.idx(anchor)]) if anchor.x >= 0 else Defs.LIFT_PERSONNEL
			var lp := int(facility.power_state[facility.idx(_hover)])
			lines.append("[color=#d9a620]%s[/color]  %s" % [String(Defs.LIFTS[lt]["name"]).to_upper(),
				"[color=#8cd98c]POWERED[/color]" if lp == 1 else "[color=#d64541]NO POWER[/color]"])
		var obj := int(c["object"])
		if obj == Defs.Obj.LAMP or obj == Defs.Obj.WALL_LAMP:
			lines.append(_kv("LAMP", "ON" if facility.power_state[facility.idx(_hover)] == 1 else "OFF (NO POWER)",
				"#8cd98c" if facility.power_state[facility.idx(_hover)] == 1 else "#d64541"))
		elif Defs.is_gen_tile(obj):
			var ga := facility.generator_anchor(_hover)
			var gobj := int(facility.objects[facility.idx(ga)]) if ga.x >= 0 else Defs.Obj.GENERATOR
			var gname := "MEGA GENERATOR" if gobj == Defs.Obj.MEGA_GEN else "GENERATOR"
			if ga.x >= 0 and maintenance and maintenance.is_broken(level, facility.idx(ga)):
				lines.append(_kv(gname, "BROKEN DOWN - ENGINEER NEEDED", "#d64541"))
			else:
				lines.append(_kv(gname, "OUTPUT %d" % Defs.gen_output(gobj), "#d9a620"))
		if c["cable"] != 0:
			var cs := int(facility.cable_status[facility.idx(_hover)])
			lines.append(_kv("CABLE", ["", "POWERED", "OVERLOADED", "NO GENERATOR"][cs],
				["#7d7e79", "#8cd98c", "#d64541", "#d9a620"][cs]))
		if c["door"] != 0:
			var dp := int(facility.power_state[facility.idx(_hover)])
			if maintenance and maintenance.is_jammed(level, facility.idx(_hover)):
				lines.append(_kv("DOOR", "JAMMED - ENGINEER NEEDED", "#d64541"))
			else:
				lines.append(_kv("DOOR POWER", "ON" if dp == 1 else "OFF", "#8cd98c" if dp == 1 else "#d64541"))
		if (obj == Defs.Obj.LAMP or obj == Defs.Obj.WALL_LAMP) and maintenance and maintenance.is_broken(level, facility.idx(_hover)):
			lines.append(_kv("LAMP", "BLOWN - ENGINEER NEEDED", "#d64541"))
		if c["terrain"] == Defs.Terrain.OBSTACLE and facility.depth > 0:
			lines.append("[color=#d9a620]BEDROCK[/color]  [color=#7d7e79](EXCAVATE TO BUILD)[/color]")
		elif c["terrain"] == Defs.Terrain.OBSTACLE:
			lines.append("[color=#d9a620]%s[/color]  [color=#7d7e79](CLEAR TO BUILD)[/color]" % String(facility.location()["obstacle"]).to_upper())
		elif c["terrain"] == Defs.Terrain.WATER:
			lines.append("[color=#6fa8d6]WATER[/color]  [color=#7d7e79](UNBUILDABLE)[/color]")
		lines.append(_kv("FLOOR", String(Defs.FLOORS[c["floor"]]["name"]).to_upper()))
		var fa := facility.furniture_anchor(_hover)
		if fa.x >= 0:
			var fv := int(facility.furniture[facility.idx(fa)])
			var fd: Dictionary = Defs.FURNITURE[Defs.furn_id(fv)]
			var fstate := ""
			if int(fd["power"]) > 0:
				var fps := int(facility.power_state[facility.idx(fa)])
				fstate = "  [color=#7fbf6a]POWERED[/color]" if fps == 1 else "  [color=#d9534f]NO POWER[/color]"
			lines.append(_kv("ITEM", String(fd["name"]).to_upper()) + fstate)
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
	lines.append("[color=#5d5e5a][font_size=13]LMB BUILD  RMB/ESC CANCEL  WASD PAN\nWHEEL ZOOM  Q/E VARIANT  CTRL+Z UNDO\nTAB MAP MODE  PGUP/PGDN LEVEL  G GRID\nR ROTATE  F5 SAVE  ESC MENU[/font_size][/color]")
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
		"levels": levels.map(func(f: Facility) -> Dictionary: return f.to_dict()),
		"personnel": staff.to_list(),
		"research": research.to_dict(),
		"clock": {"day": day, "time": day_time, "report": last_report},
		"lockdown": containment.lockdown,
		"directives": directives.to_dict(),
		"events": events.to_dict(),
		"maintenance": maintenance.to_dict(),
		"treat_dclass": treat_dclass,
		"dclass_request": {"pending": dclass_pending, "eta": dclass_eta},
		"founded": founded,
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
	_set_levels([f, Facility.make_underground(f)])
	money = cash
	if staff:
		staff.reset()
	if research:
		research.load_dict({})
		research.reapply()
	if directives:
		directives.load_dict({})
		events.load_dict({})
		maintenance.load_dict({})
	_undo.clear()
	_dirty = false
	_on_facility_replaced()


func _on_facility_replaced() -> void:
	view.facility = facility
	camera.world_size = Vector2(facility.width, facility.height) * Defs.TILE
	camera.position = camera.world_size / 2.0
	hud.set_site(site_name, "%s  //  %s" % [facility.location()["name"], Defs.LEVEL_NAMES[level]])
	hud.set_level(level, levels.size())
	hud.set_subtypes(_subtype_options(tool), subtype)
	_after_change()


# ---------------------------------------------------------------- clock and money

func set_sim_speed(v: float) -> void:
	sim_speed = v
	if v > 0.0:
		_speed_before_pause = v
	if hud:
		hud.set_speed(Defs.SIM_SPEEDS.find(v))


func toggle_pause() -> void:
	set_sim_speed(_speed_before_pause if sim_speed == 0.0 else 0.0)


func _step_speed(step: int) -> void:
	var i: int = clampi(Defs.SIM_SPEEDS.find(sim_speed) + step, 0, Defs.SIM_SPEEDS.size() - 1)
	set_sim_speed(Defs.SIM_SPEEDS[i])


func _load_clock(d: Dictionary) -> void:
	day = int(d.get("day", 1))
	day_time = float(d.get("time", Defs.DAY_START_HOUR / 24.0))
	last_report = d.get("report", {})
	_update_clock_display()


func _advance_clock(sim_delta: float) -> void:
	view.set_daylight(daylight())
	if sim_delta <= 0.0:
		return
	if dclass_pending > 0:
		dclass_eta -= sim_delta
		if dclass_eta <= 0.0:
			deliver_dclass()
	var before := int(day_time * 24.0 * 60.0)
	day_time += sim_delta / Defs.DAY_SECONDS
	if day_time >= 1.0:
		day_time -= 1.0
		end_of_day()
		day += 1
	if int(day_time * 24.0 * 60.0) != before:
		_update_clock_display()


## Ten-block text meter for the personnel file.
static func _need_bar(v: float) -> String:
	var n := clampi(int(roundf(v * 10.0)), 0, 10)
	return "■".repeat(n) + "□".repeat(10 - n)


## 22:00 to 06:00.
func is_night() -> bool:
	var h := day_time * 24.0
	return h >= 22.0 or h < 6.0


## Surface light from the time of day: full by day, dim at night, dawn and dusk in between.
func daylight() -> float:
	var h := day_time * 24.0
	var dawn := smoothstep(5.0, 7.5, h)
	var dusk := 1.0 - smoothstep(19.0, 21.5, h)
	return lerpf(0.32, 1.0, minf(dawn, dusk))


func _update_clock_display() -> void:
	if hud == null:
		return
	var mins := int(day_time * 24.0 * 60.0)
	hud.set_clock(day, mins / 60, mins % 60, date_string())


const WEEKDAYS := ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
const MONTHS := ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


## Calendar date of the current game day, e.g. "THU 03 DEC 2026".
func date_string() -> String:
	if founded == 0:
		founded = int(Time.get_unix_time_from_system()) / 86400 * 86400
	var d := Time.get_datetime_dict_from_unix_time(founded + (day - 1) * 86400)
	return "%s %02d %s %d" % [WEEKDAYS[int(d["weekday"])], int(d["day"]), MONTHS[int(d["month"]) - 1], int(d["year"])]


## Rooms without issues, over all levels.
func operational_rooms() -> int:
	var n := 0
	for f: Facility in levels:
		for room: Dictionary in f.rooms:
			if (room["issues"] as Array).is_empty():
				n += 1
	return n


func wages_per_day() -> int:
	var w := 0
	for p: Person in staff.people:
		w += int(Defs.ROLES[p.role]["salary"])
	return w


## What the Foundation will pay at the end of today.
func grant_per_day() -> Dictionary:
	var rooms := operational_rooms()
	var held := research.held.size()
	var documented := 0
	for h: Dictionary in research.held:
		if research.documented(String(Research.ANOMALIES[int(h["idx"])]["id"])):
			documented += 1
	var total := Defs.DAILY_GRANT + rooms * Defs.GRANT_PER_ROOM + held * Defs.GRANT_PER_HELD \
		+ documented * Defs.GRANT_PER_DOCUMENTED
	if research.is_done("grants"):
		total = int(round(total * 1.2))
	return {"total": total, "rooms": rooms, "held": held, "documented": documented}


## Pays the daily grant and the wages, and shows the report.
func end_of_day() -> void:
	if directives:
		directives.on_day_end()
	var g := grant_per_day()
	var wages := wages_per_day()
	var net: int = int(g["total"]) - wages
	money += net
	hud.set_money(money)
	last_report = {"day": day, "grant": g["total"], "wages": wages, "net": net,
		"text": "grant +$%d (%d rooms, %d anomalies, %d documented)   wages -$%d   net %s$%d" % [
			g["total"], g["rooms"], g["held"], g["documented"], wages, "+" if net >= 0 else "-", absi(net)]}
	hud.flash("END OF DAY %d  //  Foundation grant +%s, wages -%s  =  %s%s" % [day, UiStyle.format_money(int(g["total"])),
		UiStyle.format_money(wages), "+" if net >= 0 else "-", UiStyle.format_money(absi(net))],
		UiStyle.GOOD if net >= 0 else UiStyle.DANGER)
	if money < 0:
		hud.flash("FUNDS NEGATIVE. The O5 Council is watching. Dismiss staff or document anomalies.", UiStyle.DANGER)
		hud.glitch(0.4)
	_dirty = true
	_refresh_staff_panel()


func _refresh_staff_panel() -> void:
	if staff_panel and staff_panel.visible:
		staff_panel.refresh(staff, {"grant": grant_per_day()["total"], "wages": wages_per_day(), "hire_factor": hire_factor(),
			"dclass_cap": dclass_capacity(), "dclass_pending": dclass_pending, "dclass_eta": dclass_eta}, last_report)


## Where new hires walk in: the surface personnel lift, else any surface floor near the middle.
func arrival_point(role: int) -> Dictionary:
	if role == Defs.Role.DCLASS:
		# Delivered straight to a working D-Class cell, preferring one with a cot
		var best := {}
		var zone := Defs.Zone.DCLASS
		for li in levels.size():
			var f := levels[li]
			for room: Dictionary in f.rooms:
				if int(room["zone"]) != zone:
					continue
				var cells: Array = room["cells"]
				var has_bed := false
				for c: Vector2i in cells:
					var fv := int(f.furniture[f.idx(c)])
					if fv != 0 and fv != Defs.FURN_PART and Defs.furn_id(fv) == Defs.Furn.BED:
						has_bed = true
				for c: Vector2i in cells:
					if staff.walkable(f, c, role):
						if has_bed or best.is_empty():
							best = {"level": li, "cell": c}
						break
				if has_bed and not best.is_empty():
					return best
		return best
	var f0 := levels[0]
	var mid := Vector2i(f0.width / 2, f0.height / 2)
	var bestd := 1e9
	var out := {}
	for i in f0.lifts.size():
		if f0.is_lift_anchor_value(int(f0.lifts[i])) and int(f0.lifts[i]) == Defs.LIFT_PERSONNEL:
			var c := Vector2i(i % f0.width, i / f0.width)
			for li in levels.size():
				if staff.walkable(levels[li], c, role):
					return {"level": li, "cell": c}
	for i in f0.floors.size():
		if f0.floors[i] == 0:
			continue
		var c := Vector2i(i % f0.width, i / f0.width)
		var d := Vector2(c - mid).length_squared()
		if d < bestd and staff.walkable(f0, c, role):
			bestd = d
			out = {"level": 0, "cell": c}
	return out


## Recruitment Pipeline research: hiring is cheaper.
func hire_factor() -> float:
	return 0.75 if research and research.is_done("recruiting") else 1.0


## Beds in D-Class cells (a cell without cots still holds one).
func dclass_capacity() -> int:
	var cap := 0
	for f: Facility in levels:
		for room: Dictionary in f.rooms:
			if int(room["zone"]) != Defs.Zone.DCLASS:
				continue
			var beds := 0
			for c: Vector2i in room["cells"]:
				var fv := int(f.furniture[f.idx(c)])
				if fv != 0 and fv != Defs.FURN_PART and Defs.furn_id(fv) == Defs.Furn.BED:
					beds += 1
			cap += maxi(beds, 1)
	return cap


## Ask O5 Command for D-Class. Needs a D-Class cell with free beds; they arrive by
## convoy after DCLASS_DELIVERY sim seconds. Returns how many were requested.
func request_dclass(n: int = DCLASS_BATCH) -> int:
	var cap := dclass_capacity()
	if cap == 0:
		hud.flash("O5 Command only sends D-Class to a site with a D-Class cell.", UiStyle.DANGER)
		return 0
	var free := cap - staff.count(Defs.Role.DCLASS) - dclass_pending
	if free <= 0:
		hud.flash("D-Class cells are full (%d beds). Build more cells first." % cap, UiStyle.DANGER)
		return 0
	var k := mini(n, free)
	if dclass_pending == 0:
		dclass_eta = DCLASS_DELIVERY
	dclass_pending += k
	_dirty = true
	hud.flash("Requested %d D-Class from O5 Command. Convoy arrives in ~%ds." % [k, int(ceilf(dclass_eta))], UiStyle.ACCENT)
	return k


func deliver_dclass() -> void:
	var n := dclass_pending
	dclass_pending = 0
	dclass_eta = 0.0
	var got := 0
	for i in n:
		var at := arrival_point(Defs.Role.DCLASS)
		if at.is_empty() or staff.spawn(Defs.Role.DCLASS, int(at["level"]), at["cell"]) == null:
			break
		got += 1
	if got > 0:
		_dirty = true
		hud.flash("O5 convoy delivered %d D-Class to the cells." % got, UiStyle.GOOD)
	if got < n:
		hud.flash("%d D-Class sent back: no room in the D-Class cells." % (n - got), UiStyle.DANGER)


func hire(role: int) -> Person:
	if role == Defs.Role.DCLASS:
		request_dclass()
		return null
	var d: Dictionary = Defs.ROLES[role]
	var cost := int(round(float(d["hire"]) * hire_factor()))
	if cost > money:
		hud.flash("Insufficient funds to hire a %s ($%d)" % [d["name"], cost], UiStyle.DANGER)
		return null
	var at := arrival_point(role)
	if at.is_empty():
		hud.flash("Build some floor (or a personnel lift) for new staff to arrive on.", UiStyle.DANGER)
		return null
	var p := staff.spawn(role, int(at["level"]), at["cell"])
	if p == null:
		hud.flash("No room for new arrivals there", UiStyle.DANGER)
		return null
	money -= cost
	hud.set_money(money)
	_dirty = true
	hud.flash("%s %s hired (-$%d, $%d/day)" % [d["name"], p.name, cost, d["salary"]], UiStyle.GOOD)
	return p


func dismiss(role: int) -> void:
	var p: Person = staff.random_of(role)
	if p == null:
		return
	staff.remove(p)
	_dirty = true
	hud.flash("%s %s dismissed" % [Defs.ROLES[role]["name"], p.name], UiStyle.ACCENT)


## Alarm, banner and siren follow the breach state.
func _update_alarm() -> void:
	var b := containment.breaches()
	var names: PackedStringArray = []
	for e: Dictionary in b:
		names.append(research.display_name(int(e["slot"])).to_upper())
	hud.set_breach(", ".join(names))
	Audio.set_alarm(not b.is_empty())


func _exit_tree() -> void:
	Audio.set_alarm(false)
	Defs.power_penalty = 0.0
	PowerGrid.broken = {}
	Research.reset_effects()
