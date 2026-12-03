class_name Containment
extends Node2D
## The anomalies on the map: each one held by Research sits in its own operational
## Containment Cell. Badly kept cells (no power on the door, missing walls,
## dark, unguarded) build up stress, and Euclid/Keter anomalies can breach.
##
## A breached anomaly hunts the nearest person on its level. Guards shoot the ones
## that can be hurt; Mobile Task Force Epsilon-11 arrives after a while and puts it
## back (for a fee). Lockdown (L) seals every door for everyone but guards; most
## anomalies can't get through a sealed door, but some don't care about doors at all.
##
## Behaviour per anomaly:
##   173  moves only while nobody can see it, extremely fast; bullets do nothing
##   106  slow, walks straight through walls; enough fire drives it back to its cell
##   096  calm until someone sees its face (exposure test); then hunts that one person
##        through any door, kills them, and sits down again
##   049  slow; can be shot down
##   others are Safe and never breach

signal changed
signal breach_started(id: String)
signal breach_ended(id: String)
## Security drove a breached anomaly back (not the MTF).
signal repelled(id: String)

const BEHAVIOUR := {
	"173": {"hostile": true, "speed": 9.0, "hp": 0, "rate": 1.0 / 700.0, "unseen": true, "draw": 1.3},
	"106": {"hostile": true, "speed": 1.3, "hp": 30, "rate": 1.0 / 500.0, "walls": true, "draw": 1.35},
	"096": {"hostile": true, "speed": 5.5, "hp": 0, "rate": 1.0 / 2400.0, "doors": true, "draw": 1.9},
	"049": {"hostile": true, "speed": 1.6, "hp": 14, "rate": 1.0 / 1100.0, "draw": 1.35},
	"914": {"hostile": false, "big": true, "draw": 5.6, "hover": 2.4, "fill_room": true},
	"131": {"hostile": false, "speed": 0.8, "wander": true},
	"999": {"hostile": false, "speed": 0.5, "wander": true, "feet": 0.78},
	"500": {"hostile": false},
	"529": {"hostile": false, "speed": 1.1, "wander": true, "draw": 2.4},
}
const MTF_TIME := 70.0            ## sim seconds until the Mobile Task Force arrives
const MTF_COST := 4000
const KILL_RANGE := 0.65
const SEE_RANGE := 12.0

var game: Node
## One entry per held anomaly slot (same index as research.held):
## {"slot", "id", "state": "off"|"contained"|"breach", "level", "pos": Vector2,
##  "room": Array[Vector2i], "hp", "path", "repath", "kill_cd", "mtf", "target",
##  "stress", "facing", "wander", "phase"}
var entities: Array = []
var lockdown := false
var _rng := RandomNumberGenerator.new()
var _grids := {}
var _tex := {}


func _ready() -> void:
	_rng.randomize()
	z_index = 1


## How long the given task force takes to arrive and what it charges
## (MTF Rapid Response research: 40% sooner, 35% cheaper).
func mtf_time(unit: String = "e11") -> float:
	var t := float(MtfDispatch.UNITS.get(unit, MtfDispatch.UNITS["e11"])["eta"])
	return t * (0.6 if game and game.research.is_done("rapidmtf") else 1.0)


func mtf_cost(unit: String = "e11") -> int:
	var c := int(MtfDispatch.UNITS.get(unit, MtfDispatch.UNITS["e11"])["cost"])
	return int(round(c * (0.65 if game and game.research.is_done("rapidmtf") else 1.0)))


func invalidate() -> void:
	_grids.clear()


func behaviour(id: String) -> Dictionary:
	return BEHAVIOUR.get(id, {"hostile": false})


func breaches() -> Array:
	return entities.filter(func(e: Dictionary) -> bool: return e["state"] == "breach")


func breach_active() -> bool:
	return not breaches().is_empty()


# ---------------------------------------------------------------- cells

## Re-places every held anomaly into the ready containment cells (after building).
func sync() -> void:
	if game == null or game.research == null:
		return
	# Cells that work, plus any cell an anomaly is already sitting in: a cell that loses
	# power (or has its gate jam) doesn't make the anomaly vanish, it makes it restless
	var rooms: Array = []
	for li in game.levels.size():
		var f: Facility = game.levels[li]
		for room: Dictionary in f.rooms:
			if int(room["zone"]) != Defs.Zone.CONTAINMENT:
				continue
			var owner := -1
			for k in entities.size():
				var e: Dictionary = entities[k]
				if not e.is_empty() and e.get("state", "off") == "contained" and int(e["level"]) == li \
						and (room["cells"] as Array).has(Vector2i(floori(e["pos"].x), floori(e["pos"].y))):
					owner = k
			if owner >= 0 or (room["issues"] as Array).is_empty():
				rooms.append({"level": li, "cells": room["cells"], "taken": false, "owner": owner})
	var held: Array = game.research.held
	while entities.size() < held.size():
		entities.append({})
	entities.resize(held.size())
	for slot in held.size():
		var id := String(Research.ANOMALIES[int(held[slot]["idx"])]["id"])
		var e: Dictionary = entities[slot]
		if e.is_empty() or e.get("id", "") != id:
			e.merge({"slot": slot, "id": id, "state": "off", "level": 0, "pos": Vector2.ZERO, "room": [],
				"hp": 0, "path": [], "repath": 0.0, "kill_cd": 0.0, "mtf": 0.0, "target": -1,
				"stress": 0.0, "facing": 1.0, "wander": 0.0, "phase": _rng.randf() * TAU}, true)
			entities[slot] = e
		if e["state"] == "breach":
			continue
		# Stay in the cell it's in, otherwise take the next free one
		var r: Dictionary = {}
		for rr: Dictionary in rooms:
			if int(rr["owner"]) == slot and not rr["taken"]:
				r = rr
		if r.is_empty():
			for rr: Dictionary in rooms:
				if not rr["taken"] and int(rr["owner"]) < 0:
					r = rr
					break
		if not r.is_empty():
			r["taken"] = true
			var moved: bool = e["state"] == "off" or int(e["level"]) != int(r["level"]) \
				or not (r["cells"] as Array).has(Vector2i(floori(e["pos"].x), floori(e["pos"].y)))
			e["room"] = r["cells"]
			e["level"] = r["level"]
			e["state"] = "contained"
			if moved:
				e["pos"] = _rest_spot(e)
		else:
			e["state"] = "off"
	changed.emit()


## Middle-ish walkable floor of the cell.
func _rest_spot(e: Dictionary) -> Vector2:
	var cells: Array = e["room"]
	if cells.is_empty():
		return Vector2.ZERO
	var sum := Vector2.ZERO
	for c: Vector2i in cells:
		sum += Vector2(c)
	var mid := sum / cells.size()
	var best: Vector2i = cells[0]
	var bd := INF
	var f: Facility = game.levels[int(e["level"])]
	for c: Vector2i in cells:
		var i := f.idx(c)
		if f.furniture[i] != 0 or f.doors[i] != 0:
			continue
		var d := Vector2(c).distance_squared_to(mid)
		if d < bd:
			bd = d
			best = c
	return Vector2(best) + Vector2(0.5, 0.5)


## How badly the cell is kept: 1 = fine, more = worse.
func cell_risk(e: Dictionary) -> float:
	var f: Facility = game.levels[int(e["level"])]
	var risk := 1.0
	var has_door := false
	var unpowered := false
	var dark := 0
	for c: Vector2i in e["room"]:
		var i := f.idx(c)
		if f.light[i] < 60:
			dark += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q: Vector2i = c + d
			if f.in_bounds(q) and f.doors[f.idx(q)] != 0:
				has_door = true
				if f.power_state[f.idx(q)] != 1 or (game.maintenance and game.maintenance.is_jammed(int(e["level"]), f.idx(q))):
					unpowered = true
	if not has_door or unpowered:
		risk *= 4.0
	if dark * 2 > (e["room"] as Array).size():
		risk *= 1.5
	# A guard nearby keeps things calm
	var guarded := false
	for p: Person in game.staff.people:
		if p.role == Defs.Role.GUARD and p.level == int(e["level"]) and p.pos.distance_to(e["pos"]) < 9.0:
			guarded = true
	if guarded:
		risk *= 0.4
	if e["id"] == "106" and _has_box(e):
		risk = 0.0
	return risk


func _has_box(e: Dictionary) -> bool:
	var f: Facility = game.levels[int(e["level"])]
	for c: Vector2i in e["room"]:
		var v := int(f.furniture[f.idx(c)])
		if v != 0 and v != Defs.FURN_PART and Defs.furn_id(v) == Defs.Furn.BOX106:
			return true
	return false


# ---------------------------------------------------------------- breaches

func start_breach(slot: int, target_id: int = -1) -> bool:
	if slot < 0 or slot >= entities.size():
		return false
	var e: Dictionary = entities[slot]
	if e.is_empty() or e["state"] != "contained" or not behaviour(e["id"]).get("hostile", false):
		return false
	e["state"] = "breach"
	e["hp"] = int(behaviour(e["id"]).get("hp", 0))
	var unit := MtfDispatch.pick(self, slot)
	e["unit"] = unit
	e["squad"] = false
	e["mtf"] = mtf_time(unit)
	e["path"] = []
	e["repath"] = 0.0
	e["target"] = target_id
	e["stress"] = 0.0
	invalidate()
	var name: String = game.research.display_name(slot)
	game.hud.flash("CONTAINMENT BREACH: %s has left its cell. %s dispatched." % [name, MtfDispatch.full_name(unit)], UiStyle.DANGER)
	game.hud.glitch(0.6)
	breach_started.emit(e["id"])
	changed.emit()
	return true


## Debug: brings anomaly `idx` (Research.ANOMALIES) onto the site. loose = it appears at
## (level, cell) already breached (hostile ones only); otherwise it goes into a free cell.
## Returns an error message, or "" on success.
func debug_spawn(idx: int, loose: bool, level: int = 0, cell: Vector2i = Vector2i.ZERO) -> String:
	var held: Array = game.research.held
	var slot := -1
	for k in held.size():
		if int(held[k]["idx"]) == idx:
			slot = k
	if slot < 0:
		held.append({"idx": idx, "known": []})
		slot = held.size() - 1
		game.research.changed.emit()
	sync()
	var e: Dictionary = entities[slot]
	if not loose:
		return "" if e["state"] != "off" else "No free containment cell: it waits in transit"
	if e["state"] == "breach":
		e["level"] = level
		e["pos"] = Vector2(cell) + Vector2(0.5, 0.5)
		e["path"] = []
		return ""
	if not behaviour(e["id"]).get("hostile", false):
		return "Only hostile anomalies can be placed loose"
	if e["state"] == "off":
		e["room"] = []
		e["state"] = "contained"
	if not start_breach(slot):
		return "Could not start a breach"
	e["level"] = level
	e["pos"] = Vector2(cell) + Vector2(0.5, 0.5)
	invalidate()
	return ""


func recontain(slot: int, by_mtf: bool) -> void:
	var e: Dictionary = entities[slot]
	e["state"] = "contained" if not (e["room"] as Array).is_empty() else "off"
	e["path"] = []
	e["target"] = -1
	if not (e["room"] as Array).is_empty():
		e["pos"] = _rest_spot(e)
	var name: String = game.research.display_name(slot)
	var unit := String(e.get("unit", "e11"))
	if by_mtf:
		game.money -= mtf_cost(unit)
		game.hud.set_money(game.money)
		game.hud.flash("%s recontained %s (-%s)" % [MtfDispatch.full_name(unit), name,
			UiStyle.format_money(mtf_cost(unit))], UiStyle.ACCENT)
	else:
		game.hud.flash("Security drove %s back into containment" % name, UiStyle.GOOD)
		repelled.emit(e["id"])
	e["squad"] = false
	if game.get("mtf"):
		game.mtf.stand_down(int(e["slot"]))
	breach_ended.emit(e["id"])
	changed.emit()


## Called by guards. Returns true if the shot did something.
func damage(e: Dictionary, amount: int) -> bool:
	if int(behaviour(e["id"]).get("hp", 0)) <= 0:
		return false
	e["hp"] = int(e["hp"]) - amount
	if int(e["hp"]) <= 0:
		recontain(int(e["slot"]), false)
	return true


## An exposure test went badly (Research): lethal anomalies may get out.
func on_exposure(slot: int, witness: Person) -> void:
	if slot >= entities.size() or entities[slot].is_empty():
		return
	var e: Dictionary = entities[slot]
	if e["id"] == "096":
		start_breach(slot, witness.id if witness else -1)
	elif behaviour(e["id"]).get("hostile", false) and _rng.randf() < 0.2:
		start_breach(slot)


func set_lockdown(on: bool) -> void:
	lockdown = on
	invalidate()
	game.staff.invalidate()
	game.hud.flash("LOCKDOWN ENGAGED: all doors sealed except for security" if on else "Lockdown lifted",
		UiStyle.DANGER if on else UiStyle.GOOD)
	changed.emit()


# ---------------------------------------------------------------- movement

func _passable(f: Facility, c: Vector2i, b: Dictionary) -> bool:
	if not f.in_bounds(c):
		return false
	var i := f.idx(c)
	if f.terrain[i] == Defs.Terrain.WATER or (f.depth > 0 and f.terrain[i] == Defs.Terrain.OBSTACLE and f.floors[i] == 0 and f.walls[i] == 0):
		return false
	if b.get("walls", false):
		return true
	if f.is_blocked(c) or f.walls[i] != 0:
		return false
	if Defs.is_gen_tile(int(f.objects[i])):
		return false
	if f.doors[i] != 0:
		return b.get("doors", false) or not lockdown
	return true


func _grid(level: int, id: String) -> AStarGrid2D:
	var key := "%d:%s:%s" % [level, id, lockdown]
	if _grids.has(key):
		return _grids[key]
	var f: Facility = game.levels[level]
	var b := behaviour(id)
	var g := AStarGrid2D.new()
	g.region = Rect2i(0, 0, f.width, f.height)
	g.cell_size = Vector2.ONE
	g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	g.update()
	for y in f.height:
		for x in f.width:
			if not _passable(f, Vector2i(x, y), b):
				g.set_point_solid(Vector2i(x, y), true)
	# Its own cell door was forced when it broke out: always open to it
	for e: Dictionary in entities:
		if e.is_empty() or e["id"] != id or int(e["level"]) != level:
			continue
		for c: Vector2i in e["room"]:
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var q: Vector2i = c + d
				if f.in_bounds(q) and f.doors[f.idx(q)] != 0 and f.walls[f.idx(q)] == 0:
					g.set_point_solid(q, false)
	_grids[key] = g
	return g


func _process(delta: float) -> void:
	if game == null:
		return
	delta *= float(game.sim_speed)
	if delta > 0.0:
		for e: Dictionary in entities:
			if e.is_empty():
				continue
			e["phase"] = float(e["phase"]) + delta
			match e["state"]:
				"contained":
					_update_contained(e, delta)
				"breach":
					_update_breach(e, delta)
	queue_redraw()


func _update_contained(e: Dictionary, delta: float) -> void:
	var b := behaviour(e["id"])
	if b.get("hostile", false) and game.staff.random_events:
		var rate := float(b.get("rate", 0.0)) * cell_risk(e) * (0.7 if game.research.is_done("protocols") else 1.0)
		if _rng.randf() < rate * delta:
			start_breach(int(e["slot"]))
			return
	if b.get("wander", false):
		e["wander"] = float(e["wander"]) - delta
		if (e["path"] as Array).is_empty() and float(e["wander"]) <= 0.0:
			e["wander"] = _rng.randf_range(2.0, 6.0)
			var cells: Array = e["room"]
			if not cells.is_empty():
				var c: Vector2i = cells[_rng.randi() % cells.size()]
				var f: Facility = game.levels[int(e["level"])]
				if f.furniture[f.idx(c)] == 0 and f.doors[f.idx(c)] == 0:
					e["path"] = [c]
		_follow(e, float(b.get("speed", 1.0)) * 0.5, delta)


func _update_breach(e: Dictionary, delta: float) -> void:
	var b := behaviour(e["id"])
	var level := int(e["level"])
	var f: Facility = game.levels[level]
	if not e.get("squad", false):
		e["mtf"] = float(e["mtf"]) - delta
		if float(e["mtf"]) <= 0.0:
			# The task force arrives on site and goes after it (or, if they can't get in,
			# deals with it off-screen)
			if game.get("mtf") and game.mtf.deploy(e):
				e["squad"] = true
			else:
				recontain(int(e["slot"]), true)
				return
	e["kill_cd"] = maxf(0.0, float(e["kill_cd"]) - delta)
	# Pinned by a Tesla Gate discharge (or held down by the MTF)
	if float(e.get("stun", 0.0)) > 0.0:
		e["stun"] = float(e["stun"]) - delta
		return
	if b.has("regen"):
		e["hp"] = mini(int(b["hp"]), int(e["hp"]) + int(_rng.randf() < float(b["regen"]) * delta))
	# Who to hunt
	var prey: Person = null
	if int(e["target"]) >= 0:
		for p: Person in game.staff.people:
			if p.id == int(e["target"]):
				prey = p
		if prey == null:
			# 096's target is gone: it calms down; MTF are quick to put it back
			e["target"] = -1
			e["mtf"] = minf(float(e["mtf"]), 8.0)
			e["path"] = []
			return
	else:
		var nd := INF
		for p: Person in game.staff.people:
			if p.level != level or p.role == Defs.Role.MTF:
				continue
			var d := p.pos.distance_to(e["pos"])
			if d < nd:
				nd = d
				prey = p
	if b.get("unseen", false) and watched(e):
		return       # frozen while observed
	if prey and prey.level == level:
		if prey.pos.distance_to(e["pos"]) < KILL_RANGE:
			if float(e["kill_cd"]) <= 0.0:
				e["kill_cd"] = 1.2
				_attack(e, prey)
				game.hud.glitch(0.3)
			return
		e["repath"] = float(e["repath"]) - delta
		if float(e["repath"]) <= 0.0 or (e["path"] as Array).is_empty():
			e["repath"] = 0.6
			var g := _grid(level, e["id"])
			var from := Vector2i(floori(e["pos"].x), floori(e["pos"].y))
			var to := prey.cell()
			if g.is_in_boundsv(from) and g.is_in_boundsv(to):
				var fs := g.is_point_solid(from)
				var ts := g.is_point_solid(to)
				g.set_point_solid(from, false)
				g.set_point_solid(to, false)
				var ids := g.get_id_path(from, to)
				g.set_point_solid(from, fs)
				g.set_point_solid(to, ts)
				var path: Array = []
				for c in ids:
					path.append(c)
				if not path.is_empty() and path[0] == from:
					path.remove_at(0)
				e["path"] = path
	_follow(e, float(b.get("speed", 1.0)), delta)
	# Open doors as it goes (unless it walks through walls anyway)
	var ci := Vector2i(floori(e["pos"].x), floori(e["pos"].y))
	if f.in_bounds(ci) and f.doors[f.idx(ci)] != 0 and not b.get("walls", false):
		game.staff._want_door(level, f.idx(ci))
	if not (e["path"] as Array).is_empty():
		var nx: Vector2i = e["path"][0]
		if f.in_bounds(nx) and f.doors[f.idx(nx)] != 0 and not b.get("walls", false):
			game.staff._want_door(level, f.idx(nx))


## What a loose anomaly does to someone it reaches. SCP-106's corrosion burns and tears,
## and not every victim dies on the spot; the others kill.
func _attack(e: Dictionary, prey: Person) -> void:
	var name: String = game.research.display_name(int(e["slot"]))
	if e["id"] == "106":
		e["kill_cd"] = 2.5
		for k in 2:
			Medical.random_injury(prey, "burn", _rng.randf_range(0.4, 0.9), _rng)
		if _rng.randf() < 0.5:
			Medical.random_injury(prey, "laceration", _rng.randf_range(0.3, 0.7), _rng)
		if Medical.is_dead(prey):
			game.staff.kill(prey, "%s was killed by %s" % [prey.name, name])
		else:
			game.staff.alert.emit("%s was mauled by %s" % [prey.name, name])
			if not prey.is_downed():
				prey.blood = minf(prey.blood, 0.55)     # collapses soon after
		return
	game.staff.kill(prey, "%s was killed by %s" % [prey.name, name])


func _follow(e: Dictionary, speed: float, delta: float) -> void:
	var path: Array = e["path"]
	if path.is_empty():
		return
	var target := Vector2(path[0]) + Vector2(0.5, 0.5)
	var to := target - Vector2(e["pos"])
	var step := speed * delta
	if absf(to.x) > 0.01:
		e["facing"] = signf(to.x)
	if to.length() <= step:
		e["pos"] = target
		path.remove_at(0)
	else:
		e["pos"] = Vector2(e["pos"]) + to.normalized() * step


## Someone on the same level has a clear line of sight to it.
func watched(e: Dictionary) -> bool:
	var f: Facility = game.levels[int(e["level"])]
	for p: Person in game.staff.people:
		if p.level != int(e["level"]):
			continue
		var d := p.pos.distance_to(e["pos"])
		if d < SEE_RANGE and (d < 1.2 or game.staff._line_of_sight(f, p.pos, e["pos"], p.level)):
			return true
	return false


## Nearest breached anomaly a guard can see (for Staff._guard_combat).
func visible_threat(p: Person, sight: float) -> Dictionary:
	var best := {}
	var bd := INF
	for e: Dictionary in breaches():
		if int(e["level"]) != p.level:
			continue
		var d := p.pos.distance_to(e["pos"])
		if d < sight and d < bd and game.staff._line_of_sight(game.levels[p.level], p.pos, e["pos"], p.level):
			bd = d
			best = e
	return best


## Nearest breached anomaly on a level (people flee from it).
func nearest_threat(level: int, pos: Vector2) -> Dictionary:
	var best := {}
	var bd := INF
	for e: Dictionary in breaches():
		if int(e["level"]) == level and pos.distance_to(e["pos"]) < bd:
			bd = pos.distance_to(e["pos"])
			best = e
	return best


func hovered_entity(level: int, world_tile: Vector2) -> Dictionary:
	for e: Dictionary in entities:
		if e.is_empty() or e["state"] == "off" or int(e["level"]) != level:
			continue
		var d := world_tile - (Vector2(e["pos"]) + Vector2(0, -0.3))
		var hw := float(behaviour(e["id"]).get("hover", 0.5))
		if absf(d.x) < hw and absf(d.y) < 0.7:
			return e
	return {}


# ---------------------------------------------------------------- drawing

## Width in tiles of an entity's containment room.
func _room_width(e: Dictionary) -> float:
	var lo := 1 << 20
	var hi := -(1 << 20)
	for c: Vector2i in e["room"]:
		lo = mini(lo, c.x)
		hi = maxi(hi, c.x)
	return float(hi - lo + 1) if hi >= lo else 5.0


func _sprite(id: String) -> Texture2D:
	if not _tex.has(id):
		var path := "res://assets/anomalies/%s.png" % id
		_tex[id] = load(path) if ResourceLoader.exists(path) else null
	return _tex[id]


func _draw() -> void:
	if game == null:
		return
	var t := float(Defs.TILE)
	var lvl: int = game.level
	var f: Facility = game.levels[lvl]
	for e: Dictionary in entities:
		if e.is_empty() or e["state"] == "off" or int(e["level"]) != lvl:
			continue
		var b := behaviour(e["id"])
		var c := Vector2(e["pos"]) * t
		var ground := c + Vector2(0, t * 0.2)
		var sz := t * float(b.get("draw", 1.55))
		if b.get("fill_room", false):
			# Huge machines span almost the whole width of their cell
			sz = t * _room_width(e) * 1.1
		var ci := Vector2i(floori(e["pos"].x), floori(e["pos"].y))
		var tint: Color = game.view._furniture_tint(f.idx(ci)) if f.in_bounds(ci) else Color.WHITE
		var breach: bool = e["state"] == "breach"
		# Corrosion around 106, a red halo around anything loose
		draw_set_transform(ground, 0.0, Vector2(1.0, 0.42))
		if breach:
			var pulse := 0.5 + 0.5 * sin(float(e["phase"]) * 6.0)
			draw_arc(Vector2.ZERO, t * 0.55, 0, TAU, 40, Color(0.9, 0.1, 0.08, 0.5 + 0.4 * pulse), 4.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		var wob := 0.0
		if e["id"] == "999":
			wob = sin(float(e["phase"]) * 3.0) * 0.06
		var moving := not (e["path"] as Array).is_empty()
		var bob := absf(sin(float(e["phase"]) * 9.0)) * t * 0.05 if moving and e["id"] != "173" else 0.0
		draw_set_transform(ground - Vector2(0, bob), 0.0, Vector2(float(e["facing"]) * (1.0 + wob), 1.0 - wob))
		var tex := _sprite(e["id"])
		if tex:
			var feet := float(b.get("feet", 0.93))     # where the ground line sits in the sprite
			draw_texture_rect(tex, Rect2(-sz / 2.0, -sz * feet, sz, sz), false, tint)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		if breach:
			var mk := c + Vector2(0, -sz * 0.95)
			var font := ThemeDB.fallback_font
			var label: String = game.research.display_name(int(e["slot"])).to_upper()
			var w := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
			draw_rect(Rect2(mk + Vector2(-w / 2.0 - 6, -22), Vector2(w + 12, 28)), Color(0.5, 0.02, 0.02, 0.85))
			draw_string(font, mk + Vector2(-w / 2.0, -2), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color.WHITE)
			var maxhp := int(b.get("hp", 0))
			if maxhp > 0:
				var frac := clampf(float(e["hp"]) / maxhp, 0.0, 1.0)
				draw_rect(Rect2(mk + Vector2(-t * 0.4, 10), Vector2(t * 0.8, 6)), Color(0, 0, 0, 0.7))
				draw_rect(Rect2(mk + Vector2(-t * 0.4, 10), Vector2(t * 0.8 * frac, 6)), Color(0.9, 0.2, 0.15))
			if b.get("unseen", false) and watched(e):
				draw_string(font, mk + Vector2(-40, 34), "OBSERVED", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1, 0.85, 0.3))
