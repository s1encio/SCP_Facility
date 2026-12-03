extends SceneTree
## Renders screenshots of each screen. Needs a display (not --headless):
##   godot --path . --script res://tests/screenshot.gd -- <output_dir>

var out_dir := "user://"


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out_dir = args[0]
	var gs: Node = root.get_node("GameState")

	# Boot sequence (captured mid-way, then stopped before it switches scenes)
	var boot: Node = load("res://scenes/boot.tscn").instantiate()
	root.add_child(boot)
	await create_timer(2.6).timeout
	await _shot("menu_boot.png")
	boot.set("_done", true)
	boot.set_process(false)
	boot.queue_free()

	# Loading screen (loads the menu so it stays light)
	var ls := LoadingScreen.new()
	ls.target = "res://scenes/main_menu.tscn"
	ls.screen_id = "173"
	root.add_child(ls)
	await create_timer(3.4).timeout
	await _shot("menu_loading.png")
	ls.set_process(false)
	ls.set_process_input(false)
	ls.queue_free()

	# Main menu
	var menu: Node = load("res://scenes/main_menu.tscn").instantiate()
	root.add_child(menu)
	await create_timer(0.3).timeout
	menu._art.modulate = Color.WHITE
	menu.set_process(false)
	await _shot("menu_main.png")
	menu._show_settings()
	await _shot("menu_settings.png")
	menu.queue_free()

	# New game: world map with a location selected
	var ng: Node = load("res://scenes/new_game.tscn").instantiate()
	root.add_child(ng)
	await process_frame
	ng._map.select("alps")
	await _shot("menu_new_game.png")
	ng.queue_free()

	# In game, Swiss Alps: a small powered facility on two levels
	gs.pending_new = {"location": "alps", "name": "Site-42", "seed": 4242}
	var game: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.money = ExampleSite.BUILD_FUNDS
	var T = game.Tool
	var P = Defs.PowerTool
	var c := Vector2i(game.facility.width / 2, game.facility.height / 2)
	ExampleSite.build_surface(game)
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, -1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	await _shot("game_alps.png")
	game.set_map_mode(game.MapMode.POWER)
	await create_timer(0.6).timeout
	await _shot("game_power.png")
	game.set_map_mode(game.MapMode.ZONES)
	await create_timer(0.6).timeout
	await _shot("game_zones.png")
	game.set_map_mode(game.MapMode.BUILD)
	await create_timer(0.6).timeout
	game.camera.position = Vector2(c + Vector2i(1, -1)) * Defs.TILE
	game.camera.zoom = Vector2(1.9, 1.9)
	await _shot("game_closeup.png")
	game.camera.position = Vector2(c + Vector2i(-6, 0)) * Defs.TILE
	game.camera.zoom = Vector2(3.0, 3.0)
	await _shot("game_doors.png")
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE + Vector2(16, 8)
	game.camera.zoom = Vector2(5.0, 5.0)
	await _shot("game_door_zoom.png")
	game.camera.position = Vector2(c + Vector2i(15, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.6, 1.6)
	await _shot("game_generators.png")
	game.camera.position = Vector2(c + Vector2i(18, -3)) * Defs.TILE
	game.camera.zoom = Vector2(4.5, 4.5)
	await _shot("game_generator_zoom.png")
	game.camera.position = Vector2(c + Vector2i(7, -2)) * Defs.TILE
	game.camera.zoom = Vector2(2.6, 2.6)
	await _shot("game_furniture.png")

	# Personnel, spawned with the debug panel's helper; let them walk for a few seconds
	root.get_node("Settings").debug_mode = true
	game.staff.random_events = false
	game._apply_settings()
	for sp in [[Defs.Role.RESEARCHER, Vector2i(2, 3)], [Defs.Role.RESEARCHER, Vector2i(4, 3)],
			[Defs.Role.RESEARCHER, Vector2i(10, 3)], [Defs.Role.GUARD, Vector2i(-4, 3)],
			[Defs.Role.GUARD, Vector2i(14, 3)], [Defs.Role.JANITOR, Vector2i(6, 3)],
			[Defs.Role.JANITOR, Vector2i(-7, 3)], [Defs.Role.ENGINEER, Vector2i(11, 3)],
			[Defs.Role.DOCTOR, Vector2i(12, 3)]]:
		game.staff.spawn(sp[0], 0, c + sp[1])
	game.camera.position = Vector2(c + Vector2i(5, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.7, 1.7)
	await create_timer(9.0).timeout
	game.staff.hovered = game.staff.people[0]
	game._update_info()
	await _shot("game_personnel.png")
	game.camera.zoom = Vector2(3.2, 3.2)
	game.camera.position = game.staff.people[0].pos * Defs.TILE
	await _shot("game_personnel_zoom.png")
	game.staff.hovered = null
	game.set_debug_spawn(Defs.Role.GUARD)
	game.camera.position = Vector2(c + Vector2i(5, 0)) * Defs.TILE
	game.camera.zoom = Vector2(1.7, 1.7)
	await _shot("game_debug_panel.png")
	game.set_debug_spawn(-1)

	# Dirty floors with a janitor at work, then a D-Class breakout
	game.debug_panel.dirty_requested.emit()
	await create_timer(2.5).timeout
	await _shot("game_dirt.png")
	game.staff.reset()
	var shooter: Person = game.staff.spawn(Defs.Role.GUARD, 0, c + Vector2i(3, 1))
	shooter.facing = Vector2.RIGHT
	var runner: Person = game.staff.spawn(Defs.Role.DCLASS, 0, c + Vector2i(9, 1))
	runner.hp = 99
	game.staff.go_rogue(runner)
	for _i in 120:
		await process_frame
		if game.staff._shots.size() >= 1:
			break
	game.camera.position = (shooter.pos + runner.pos) / 2.0 * Defs.TILE
	game.camera.zoom = Vector2(2.2, 2.2)
	game.staff.set_process(false)     # freeze the moment of the shot
	for sh: Dictionary in game.staff._shots:
		sh["t"] = 0.12
	game.staff.queue_redraw()
	await _shot("game_combat.png")
	game.staff.set_process(true)
	await create_timer(3.0).timeout
	# Research: an anomaly with two tests done, and the projects tab
	var rs: Research = game.research
	if rs.held.is_empty():
		rs.deliver()
	rs.held[0]["known"] = [Research.Test.OBSERVE, Research.Test.MATERIAL]
	game.staff.spawn(Defs.Role.RESEARCHER, 0, c + Vector2i(2, -3))
	game.staff.spawn(Defs.Role.ENGINEER, 0, c + Vector2i(10, -2))
	if rs.start_test(0, Research.Test.INTERVIEW):
		rs.current["progress"] = 0.4
	game.research_panel.toggle()
	await create_timer(0.6).timeout
	await _shot("game_research.png")
	rs.done.append_array(["generators", "megagen", "fieldmed", "imaging", "maintenance", "cameras", "marksman", "mop"])
	rs.reapply()
	rs.start_project("surge")
	rs.project_points["surge"] = 35.0
	rs.project_points["toolkits"] = 20.0
	game.research_panel._tabs.current_tab = 1
	game.research_panel._detail_id = "rifles"
	game.research_panel._tree.selected_id = "rifles"
	game.research_panel.refresh()
	await create_timer(0.6).timeout
	await _shot("game_research_facility.png")
	game.research_panel.toggle()
	game.staff_panel.toggle()
	game._refresh_staff_panel()
	await _shot("game_staff.png")
	game.staff_panel.toggle()
	game.select_tool(T.WALL)
	game.select_subtype(Defs.Wall.HEAVY)
	game.hud.set_subtypes(game._subtype_options(T.WALL), Defs.Wall.HEAVY)
	await _shot("game_preview_wall.png")
	game.select_tool(T.DOOR)
	game.select_subtype(Defs.Door.CONTAINMENT)
	game.hud.set_subtypes(game._subtype_options(T.DOOR), Defs.Door.CONTAINMENT)
	await _shot("game_preview_door.png")
	game.select_tool(T.INSPECT)

	# Underground: same lifts, rooms dug out of bedrock, powered through the lift shafts
	game.set_level(1)
	ExampleSite.build_underground(game)
	game.set_level(1)
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	for sp in [[Defs.Role.DCLASS, Vector2i(1, 1)], [Defs.Role.DCLASS, Vector2i(2, 2)],
			[Defs.Role.GUARD, Vector2i(2, 1)], [Defs.Role.JANITOR, Vector2i(10, 1)]]:
		game.staff.spawn(sp[0], 1, c + sp[1])
	await create_timer(4.0).timeout
	await _shot("game_underground.png")
	game.camera.position = Vector2(c + Vector2i(5, 2)) * Defs.TILE
	game.camera.zoom = Vector2(2.2, 2.2)
	await _shot("game_underground_walls.png")
	game.select_tool(T.FURNITURE)
	game.select_subtype(Defs.Furn.DESK)
	await _shot("game_furniture_tool.png")
	game.select_tool(T.INSPECT)
	game.camera.position = Vector2(c + Vector2i(3, 1)) * Defs.TILE
	game.camera.zoom = Vector2(0.85, 0.85)
	game.set_map_mode(game.MapMode.POWER)
	await create_timer(0.6).timeout
	await _shot("game_underground_power.png")
	game.set_map_mode(game.MapMode.BUILD)
	print("power: ", PowerGrid.last_summary)
	game.set_level(0)
	game.save_game()
	game.pause_menu.open("Site-42")
	await _shot("game_pause.png")
	game.pause_menu.close()
	game.queue_free()

	var menu2: Node = load("res://scenes/main_menu.tscn").instantiate()
	root.add_child(menu2)
	menu2._show_load()
	await _shot("menu_load.png")
	menu2.queue_free()

	# The example site from the main menu
	gs.pending_new = {"location": ExampleSite.LOCATION, "name": ExampleSite.NAME, "seed": ExampleSite.SEED, "example": true}
	var ex: Node2D = load("res://scenes/game.tscn").instantiate()
	root.add_child(ex)
	await process_frame
	ex.staff.random_events = false
	var ids := ["049", "106", "529"]
	ex.research.held = []
	for id in ids:
		for i in Research.ANOMALIES.size():
			if Research.ANOMALIES[i]["id"] == id:
				ex.research.held.append({"idx": i, "known": [0, 1]})
	ex.containment.entities.clear()
	ex.containment.sync()
	var c0: Vector2i = ExampleSite.center(ex)
	await create_timer(5.0).timeout
	await _shot("game_example.png")
	# Sublevel 1 overview, then a close look at an anomaly in its cell
	ex.set_level(1)
	ex.camera.position = Vector2(c0 + Vector2i(0, -1)) * Defs.TILE
	ex.camera.zoom = Vector2(0.55, 0.55)
	await create_timer(1.0).timeout
	await _shot("game_example_b1.png")
	var e0: Dictionary = ex.containment.entities[0]
	ex.set_level(int(e0["level"]))
	ex.camera.position = Vector2(e0["pos"]) * Defs.TILE
	ex.camera.zoom = Vector2(1.6, 1.6)
	await create_timer(0.5).timeout
	await _shot("game_anomaly_cell.png")
	for k in [2]:
		var ek: Dictionary = ex.containment.entities[k]
		ex.set_level(int(ek["level"]))
		ex.camera.position = Vector2(ek["pos"]) * Defs.TILE
		ex.camera.zoom = Vector2(1.6, 1.6)
		await create_timer(0.5).timeout
		await _shot("game_scp%s.png" % ek["id"])
	# Medical: a guard with a broken arm and a gunshot wound, on the x-ray
	var mrng := RandomNumberGenerator.new()
	mrng.seed = 11
	var hurt: Person = ex.staff.random_of(Defs.Role.GUARD)
	Medical.injure(hurt, "r_forearm", "fracture", 0.7, mrng)
	Medical.injure(hurt, "l_femur", "gunshot", 0.6, mrng)
	Medical.injure(hurt, "ribs", "bruise", 0.5, mrng)
	hurt.injuries[0]["treated"] = true
	hurt.blood = 0.72
	ex.medical_panel.show_person(hurt)
	await create_timer(0.8).timeout
	await _shot("game_medical.png")
	ex.medical_panel.visible = false
	# A downed D-Class and a doctor on the way; an engineer fixing a jammed door
	ex.set_level(1)
	var dc0: Person = ex.staff.random_of(Defs.Role.DCLASS)
	Medical.injure(dc0, "ribs", "gunshot", 0.8, mrng)
	dc0.blood = 0.45
	var doc1: Person = null
	for p: Person in ex.staff.people:
		if p.role == Defs.Role.DOCTOR and p.level == 1:
			doc1 = p
	if doc1:
		doc1.level = 1
		doc1.pos = dc0.pos + Vector2(1.2, 0.6)
		doc1.path.clear()
		doc1.wait = 0.0
	for k in 40:
		ex.staff._process(0.1)
	ex.camera.position = dc0.pos * Defs.TILE
	ex.camera.zoom = Vector2(1.9, 1.9)
	await create_timer(0.5).timeout
	await _shot("game_doctor.png")
	ex.set_level(0)
	var fl: Facility = ex.levels[0]
	var eng0: Person = null
	for p: Person in ex.staff.people:
		if p.role == Defs.Role.ENGINEER and p.level == 0:
			eng0 = p
	var di := -1
	var ddist := INF
	for i in fl.doors.size():
		if fl.doors[i] == Defs.Door.STANDARD and eng0 and Vector2(i % fl.width, i / fl.width).distance_to(eng0.pos) < ddist:
			ddist = Vector2(i % fl.width, i / fl.width).distance_to(eng0.pos)
			di = i
	ex.maintenance.break_device(0, di, "door")
	for k in 600:
		ex.staff._process(0.1)
		if eng0 and ex.staff._jobs.has(eng0.id):
			break
	ex.camera.position = Vector2(di % fl.width, di / fl.width) * Defs.TILE
	ex.camera.zoom = Vector2(2.0, 2.0)
	await create_timer(0.5).timeout
	await _shot("game_engineer.png")
	ex.maintenance.repair(0, di)
	# Mega generator next to the compound
	ex.research.done.append_array(["generators", "megagen"])
	ex.research.reapply()
	ex.money = 1000000
	ex.select_tool(ex.Tool.ERASE)
	ex.select_subtype(ex.Erase.TERRAIN)
	ex.build(c0 + Vector2i(38, -4), c0 + Vector2i(44, 4))
	ex.select_tool(ex.Tool.POWER)
	ex.select_subtype(Defs.PowerTool.MEGA_GENERATOR)
	ex.build(c0 + Vector2i(39, -2), c0 + Vector2i(39, -2))
	ex.select_subtype(Defs.PowerTool.CABLE)
	ex.build(c0 + Vector2i(42, -1), c0 + Vector2i(43, -1))
	ex.select_tool(ex.Tool.INSPECT)
	ex.camera.position = Vector2(c0 + Vector2i(40, 0)) * Defs.TILE
	ex.camera.zoom = Vector2(1.6, 1.6)
	await create_timer(0.6).timeout
	await _shot("game_mega_generator.png")
	# Tesla Gate (research unlock) discharging into a rioting D-Class
	ex.research.done.append_array(["cameras", "marksman", "rifles", "tesla"])
	var tcell := c0 + Vector2i(40, 0)
	ex.select_tool(ex.Tool.FLOOR)
	ex.select_subtype(Defs.Floor.HAZARD)
	ex.build(tcell + Vector2i(-1, 2), tcell + Vector2i(3, 7))
	ex.select_tool(ex.Tool.POWER)
	ex.select_subtype(Defs.PowerTool.CABLE)
	ex.build(c0 + Vector2i(42, -1), tcell + Vector2i(0, 4))
	ex.select_tool(ex.Tool.FURNITURE)
	ex.select_subtype(Defs.Furn.TESLA)
	ex.build(tcell + Vector2i(0, 4), tcell + Vector2i(0, 4))
	ex.select_tool(ex.Tool.INSPECT)
	ex.tesla.invalidate()
	var rioter: Person = ex.staff.spawn(Defs.Role.DCLASS, 0, tcell + Vector2i(1, 4))
	var tgates: Array = ex.tesla.gates(0)
	if rioter and not tgates.is_empty():
		rioter.rogue = true
		ex.tesla._trigger(0, tgates[0])
		for a: Dictionary in ex.tesla._arcs:
			a["t"] = 30.0
	ex.camera.position = Vector2(tcell + Vector2i(1, 3)) * Defs.TILE
	ex.camera.zoom = Vector2(2.6, 2.6)
	await create_timer(0.6).timeout
	await _shot("game_tesla.png")
	ex.tesla._arcs.clear()
	# The Ethics Committee lands
	ex.day = 3
	ex.events.start("ethics")
	for k in 60:
		ex.ethics._process(0.1)
	for k in 40:
		ex.staff._process(0.1)
		ex.ethics._process(0.1)
	ex.camera.position = ex.ethics.pad_center()
	ex.camera.zoom = Vector2(1.2, 1.2)
	await create_timer(0.4).timeout
	await _shot("game_ethics.png")
	ex.directives_panel.toggle()
	await create_timer(0.6).timeout
	await _shot("game_directives.png")
	ex.directives_panel.toggle()
	for p in ex.ethics.members.duplicate():
		ex.staff.remove(p)
	ex.ethics.members.clear()
	ex.ethics.stage = ""
	ex.set_level(1)
	ex.camera.position = Vector2(c0 + Vector2i(-24, 1)) * Defs.TILE
	ex.camera.zoom = Vector2(1.0, 1.0)
	await create_timer(0.5).timeout
	await _shot("game_lcz.png")
	ex.camera.position = Vector2(c0 + Vector2i(16, 0)) * Defs.TILE
	await create_timer(0.5).timeout
	await _shot("game_hcz.png")
	# Night: dark surface, lamps on
	ex.set_level(0)
	ex.day_time = 23.0 / 24.0
	for k in 100:
		ex.staff._process(0.1)
	ex._advance_clock(0.01)
	ex.camera.position = Vector2(c0 + Vector2i(-8, 0)) * Defs.TILE
	ex.camera.zoom = Vector2(0.9, 0.9)
	await create_timer(0.6).timeout
	await _shot("game_night.png")
	ex.set_level(1)
	ex.camera.position = Vector2(c0 + Vector2i(-17, 5)) * Defs.TILE
	ex.camera.zoom = Vector2(1.3, 1.3)
	await create_timer(0.6).timeout
	await _shot("game_quarters.png")
	ex.day_time = 7.0 / 24.0
	ex._advance_clock(0.01)
	# Modules tool, outside the compound: two placed modules and a blueprint under the cursor
	ex.set_level(0)
	ex.camera.zoom = Vector2(0.85, 0.85)
	ex.select_tool(ex.Tool.ERASE)
	ex.select_subtype(ex.Erase.TERRAIN)
	ex.money = 1000000
	ex.build(c0 + Vector2i(-32, 19), c0 + Vector2i(6, 31))
	ex.select_tool(ex.Tool.MODULE)
	ex.furn_rot = 0
	var mc: Vector2i = c0 + Vector2i(-26, 25)
	ex.select_subtype(Modules.LAB)
	ex.build(mc, mc)
	ex.select_subtype(Modules.DCLASS_BLOCK)
	ex.build(mc + Vector2i(9, 0), mc + Vector2i(9, 0))
	ex.select_subtype(Modules.CONTAINMENT)
	ex.hud.set_subtypes(ex._subtype_options(ex.Tool.MODULE), Modules.CONTAINMENT)
	# The ghost follows the mouse, which sits in the middle of the window: centre the camera there
	root.get_viewport().warp_mouse(Vector2(800, 450))
	ex.camera.position = (Vector2(mc + Vector2i(19, 0)) + Vector2(0.5, 0.5)) * Defs.TILE
	await create_timer(0.6).timeout
	await _shot("game_modules.png")
	ex._hover_valid = false
	ex.select_tool(ex.Tool.INSPECT)
	# Breach: the first anomaly gets out, lockdown on
	ex.containment.start_breach(0)
	ex.containment.set_lockdown(true)
	ex.hud.set_lockdown(true)
	ex.set_level(int(e0["level"]))
	ex.camera.zoom = Vector2(1.15, 1.15)
	for k in 20:
		ex.camera.position = Vector2(ex.containment.entities[0]["pos"]) * Defs.TILE
		await create_timer(0.11).timeout
	await _shot("game_breach.png")
	# The MTF squad picked for it (Beta-7 for 049) arrives and holds it down
	ex.containment.set_lockdown(false)
	ex.hud.set_lockdown(false)
	ex.containment.entities[0]["hp"] = 9999
	ex.containment.entities[0]["mtf"] = 0.05
	ex.containment._process(0.1)
	var msq: Dictionary = ex.mtf.squad_for(0)
	if not msq.is_empty():
		# Skip the walk from the lift: put them in the corridor next to it
		var ep: Vector2 = ex.containment.entities[0]["pos"]
		var mf: Facility = ex.levels[int(ex.containment.entities[0]["level"])]
		var mi := 0
		for p: Person in msq["members"]:
			var q: Vector2i = ex.staff.nearest_walkable(mf, Vector2i(ep) + Vector2i(mi % 2 * 2 - 1, 2 + mi / 2), Defs.Role.MTF, 4)
			if q.x >= 0:
				p.level = int(ex.containment.entities[0]["level"])
				p.pos = Vector2(q) + Vector2(0.5, 0.5)
				p.path.clear()
			mi += 1
	for k in 3000:
		ex.staff._process(0.05)
		ex.containment._process(0.05)
		ex.mtf._process(0.05)
		var sq: Dictionary = ex.mtf.squad_for(0)
		if not sq.is_empty() and String(sq["stage"]) == "subduing" and float(sq["hold"]) > 2.0:
			break
	ex.sim_speed = 0
	ex.set_level(int(ex.containment.entities[0]["level"]))
	ex.camera.position = Vector2(ex.containment.entities[0]["pos"]) * Defs.TILE
	ex.camera.zoom = Vector2(2.0, 2.0)
	ex.containment.entities[0]["stun"] = 99.0
	await create_timer(0.5).timeout
	await _shot("game_mtf.png")
	ex.sim_speed = 1.0
	# Foundation tool: a whole building shell from one drag
	ex.set_level(0)
	var ff: Facility = ex.levels[0]
	var fo := Vector2i(-1, -1)
	for y in range(4, ff.height - 12):
		for x in range(4, ff.width - 16):
			var ok := true
			for dy in 9:
				for dx in 13:
					var q := Vector2i(x + dx, y + dy)
					if ff.floors[ff.idx(q)] != 0 or ff.is_blocked(q) or ff.lifts[ff.idx(q)] != 0 or ff.objects[ff.idx(q)] != 0:
						ok = false
						break
				if not ok:
					break
			if ok:
				fo = Vector2i(x, y)
				break
		if fo.x >= 0:
			break
	if fo.x >= 0:
		ex.money = 1000000
		ex.select_tool(ex.Tool.FOUNDATION)
		ex.select_subtype(1)
		ex.build(fo, fo + Vector2i(12, 8))
		ex.select_subtype(3)
		ex.camera.position = (Vector2(fo) + Vector2(10, 4)) * Defs.TILE
		ex.camera.zoom = Vector2(1.1, 1.1)
		await create_timer(0.4).timeout
		await _shot("game_foundation.png")
		ex.select_tool(ex.Tool.INSPECT)
	# Line-up: one operative from each task force
	ex.mtf.clear()
	if ex.containment.entities[0]["state"] == "breach":
		ex.containment.recontain(0, true)
	ex.containment.set_lockdown(false)
	ex.hud.set_lockdown(false)
	ex.set_level(0)
	var lf0: Facility = ex.levels[0]
	var lc0: Vector2i = c0 + Vector2i(39, 6)
	var lx := 0
	for unit: String in MtfDispatch.UNIT_ORDER:
		var q: Vector2i = ex.staff.nearest_walkable(lf0, lc0 + Vector2i(lx, 0), Defs.Role.MTF, 2)
		var op: Person = ex.staff.spawn(Defs.Role.MTF, 0, q)
		if op:
			op.visitor = true
			op.sprite = MtfDispatch.UNITS[unit]["sprite"]
			op.name = MtfDispatch.UNITS[unit]["name"]
			op.wait = 999.0
			op.facing = Vector2.DOWN
			op.path.clear()
		lx += 1
	ex.camera.position = (Vector2(lc0) + Vector2(2.5, 0.2)) * Defs.TILE
	ex.camera.zoom = Vector2(3.2, 3.2)
	ex.sim_speed = 0
	await create_timer(0.5).timeout
	await _shot("game_mtf_lineup.png")
	ex.sim_speed = 1.0
	ex.queue_free()

	# Overviews of other locations
	for id in ["amazon", "atoll", "siberia", "yukon"]:
		gs.pending_new = {"location": id, "name": "Site-%s" % id, "seed": 77}
		var g: Node2D = load("res://scenes/game.tscn").instantiate()
		root.add_child(g)
		await process_frame
		g.camera.position = Vector2(g.facility.width, g.facility.height) * Defs.TILE / 2.0
		g.camera.zoom = Vector2(0.42, 0.42)
		await _shot("game_%s.png" % id)
		# Close-up on the obstacle (trees) nearest the middle of the map
		var mid := Vector2i(g.facility.width / 2, g.facility.height / 2)
		var best := mid
		var best_d := 1e9
		for yy in g.facility.height:
			for xx in g.facility.width:
				var cc := Vector2i(xx, yy)
				if g.facility.get_cell(cc)["terrain"] == Defs.Terrain.OBSTACLE:
					var dd := Vector2(cc - mid).length()
					if dd < best_d:
						best_d = dd
						best = cc
		g.camera.position = Vector2(best) * Defs.TILE
		g.camera.zoom = Vector2(2.6, 2.6)
		await _shot("game_%s_close.png" % id)
		g.queue_free()
	quit()


func _shot(file: String) -> void:
	for i in 8:
		await process_frame
	var img := root.get_texture().get_image()
	img.save_png(out_dir.path_join(file))
	print("saved ", file)


func _clear(game: Node2D, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(game.Tool.ERASE)
	game.select_subtype(game.Erase.TERRAIN)
	game.build(a, b)


func _b(game: Node2D, tool: int, sub: int, a: Vector2i, b: Vector2i) -> void:
	game.select_tool(tool)
	game.select_subtype(sub)
	game.build(a, b)
