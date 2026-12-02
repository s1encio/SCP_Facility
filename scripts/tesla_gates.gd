class_name TeslaGates
extends Node2D
## Tesla Gates (Security research "Tesla Gate"): a 3-tile gate set across a corridor.
## Staff walk through it safely (it reads their badges); when a loose anomaly or a
## rioting D-Class steps into it, the two pylons discharge across the gap. The shock
## pins an anomaly for a moment and hurts the ones that can be hurt; a D-Class is
## badly burned. Then the gate needs a few seconds to recharge.

const RECHARGE := 4.0        ## sim seconds between discharges
const STUN := 2.0
const DAMAGE := 5
const REACH := 0.7           ## how close to the gate line counts as "in the gate", tiles
const HORN_Z := 0.74         ## screen lift of the discharge horns, tiles (see gen_objects tesla_gate())

var game: Node
var _gates := {}             ## level -> Array of {"i", "a": Vector2 horn, "b": Vector2 horn, "cells": Array}
var _dirty := true
var _charge := {}            ## level * 100000 + anchor -> seconds until ready
var _arcs: Array = []        ## {"level", "a", "b", "t", "seed", "e", "p", "to"}
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 2


func invalidate() -> void:
	_dirty = true


func gates(level: int) -> Array:
	if _dirty:
		_rebuild()
	return _gates.get(level, [])


func _rebuild() -> void:
	_dirty = false
	_gates.clear()
	for li in game.levels.size():
		var f: Facility = game.levels[li]
		var list: Array = []
		for i in f.furniture.size():
			var v := int(f.furniture[i])
			if v == 0 or v == Defs.FURN_PART or Defs.furn_id(v) != Defs.Furn.TESLA:
				continue
			var at := Vector2(i % f.width, i / f.width)
			var size := Defs.furn_size(Defs.Furn.TESLA, Defs.furn_rot(v))
			var a: Vector2
			var b: Vector2
			if size.x >= size.y:
				a = at + Vector2(0.45, 0.5)
				b = at + Vector2(size.x - 0.45, 0.5)
			else:
				a = at + Vector2(0.5, 0.45)
				b = at + Vector2(0.5, size.y - 0.45)
			list.append({"i": i, "a": a, "b": b, "cells": f.furniture_tiles(Vector2i(at))})
		if not list.is_empty():
			_gates[li] = list


## Distance from a point to the gate's line between the horns.
static func _dist(g: Dictionary, p: Vector2) -> float:
	var a: Vector2 = g["a"]
	var b: Vector2 = g["b"]
	var u := clampf((p - a).dot(b - a) / (b - a).length_squared(), 0.0, 1.0)
	return p.distance_to(a.lerp(b, u))


func _process(delta: float) -> void:
	if game == null:
		return
	var sd := delta * float(game.sim_speed)
	for a: Dictionary in _arcs:
		a["t"] = float(a["t"]) - delta
	_arcs = _arcs.filter(func(a: Dictionary) -> bool: return float(a["t"]) > 0.0)
	if _dirty:
		_rebuild()
	if sd > 0.0:
		for li: int in _gates:
			var f: Facility = game.levels[li]
			for g: Dictionary in _gates[li]:
				var key := li * 100000 + int(g["i"])
				var cd := float(_charge.get(key, 0.0)) - sd
				if cd <= 0.0 and f.power_state[int(g["i"])] == 1 and _trigger(li, g):
					cd = RECHARGE
				_charge[key] = maxf(cd, 0.0)
	queue_redraw()


## Fires if something it should stop is inside the gate. Returns true if it fired.
func _trigger(level: int, g: Dictionary) -> bool:
	var cont: Containment = game.get("containment")
	if cont:
		for e: Dictionary in cont.breaches():
			if int(e["level"]) == level and _dist(g, e["pos"]) <= REACH:
				_zap(level, g, e, null)
				return true
	for p: Person in game.staff.people:
		if p.rogue and p.level == level and _dist(g, p.pos) <= REACH:
			_zap(level, g, {}, p)
			return true
	return false


func _zap(level: int, g: Dictionary, e: Dictionary, p: Person) -> void:
	var to: Vector2 = e["pos"] if not e.is_empty() else p.pos
	for life: float in [0.35, 0.25, 0.18]:
		_arcs.append({"level": level, "a": g["a"], "b": g["b"], "t": life, "seed": _rng.randi(), "e": e, "p": p, "to": to})
	var audio := get_node_or_null("/root/Audio")
	if audio and audio.has_method("warn"):
		audio.call("warn")
	if not e.is_empty():
		e["stun"] = STUN
		game.containment.damage(e, DAMAGE)
		return
	Medical.random_injury(p, "burn", _rng.randf_range(0.5, 0.85), _rng)
	p.rogue = false
	p.path.clear()
	if Medical.is_dead(p):
		game.staff.kill(p, "%s was killed by a Tesla Gate" % p.name)
	else:
		game.staff.alert.emit("%s ran into a Tesla Gate" % p.name)


## Jagged lightning between two points, re-randomised every couple of frames.
func _bolt(a: Vector2, b: Vector2, seed: int, frame: int, jag: float = 0.12) -> PackedVector2Array:
	var r := RandomNumberGenerator.new()
	r.seed = seed + frame * 7919
	var pts := PackedVector2Array([a])
	var n := maxi(int(a.distance_to(b) / 9.0), 4)
	var side := (b - a).orthogonal().normalized()
	for k in range(1, n):
		var u := float(k) / n
		pts.append(a.lerp(b, u) + side * r.randf_range(-1.0, 1.0) * a.distance_to(b) * jag * sin(u * PI))
	pts.append(b)
	return pts


func _draw_bolt(pts: PackedVector2Array, alpha: float) -> void:
	draw_polyline(pts, Color(0.4, 0.55, 1.0, 0.3 * alpha), 8.0)
	draw_polyline(pts, Color(0.72, 0.86, 1.0, 0.85 * alpha), 3.2)
	draw_polyline(pts, Color(1, 1, 1, alpha), 1.3)


func _draw() -> void:
	if game == null or _dirty:
		return
	var t := float(Defs.TILE)
	var lvl: int = game.level
	var frame := Engine.get_process_frames() / 2
	var now := Time.get_ticks_msec() / 1000.0
	var lift := Vector2(0, HORN_Z)
	var f: Facility = game.levels[lvl]
	# Powered and charged gates crackle faintly at the horns
	for g: Dictionary in _gates.get(lvl, []):
		var i := int(g["i"])
		if f.power_state[i] != 1:
			continue
		var ready := float(_charge.get(lvl * 100000 + i, 0.0)) <= 0.0
		for h: Vector2 in [g["a"], g["b"]]:
			var hp := (h - lift) * t
			var pulse := 0.5 + 0.5 * sin(now * 9.0 + float(i) + h.x)
			draw_circle(hp, t * (0.16 + 0.04 * pulse), Color(0.55, 0.75, 1.0, (0.18 if ready else 0.06) + 0.08 * pulse))
			if ready:
				var dir: Vector2 = (Vector2(g["b"]) - Vector2(g["a"])).normalized() * (1.0 if h == g["a"] else -1.0)
				var tip := hp + dir * t * 0.32 + dir.orthogonal() * t * 0.1 * sin(now * 13.0 + h.y)
				draw_polyline(_bolt(hp, tip, i + int(h.x * 10), frame, 0.3), Color(0.78, 0.9, 1.0, 0.6), 1.2)
	# Discharges: horn to horn, kinked through whatever set it off
	for a: Dictionary in _arcs:
		if int(a["level"]) != lvl:
			continue
		var tp: Vector2 = a["to"]
		if a["p"] != null:
			tp = (a["p"] as Person).pos
		elif not (a["e"] as Dictionary).is_empty():
			tp = a["e"]["pos"]
		var ha := (Vector2(a["a"]) - lift) * t
		var hb := (Vector2(a["b"]) - lift) * t
		var mid := (tp - Vector2(0, 0.5)) * t
		var al := clampf(float(a["t"]) / 0.2, 0.0, 1.0)
		_draw_bolt(_bolt(ha, mid, int(a["seed"]), frame), al)
		_draw_bolt(_bolt(mid, hb, int(a["seed"]) + 1, frame), al)
		draw_circle(mid, t * 0.3, Color(0.7, 0.85, 1.0, 0.3 * al))
		draw_circle(ha, t * 0.2, Color(0.85, 0.95, 1.0, 0.6 * al))
		draw_circle(hb, t * 0.2, Color(0.85, 0.95, 1.0, 0.6 * al))
