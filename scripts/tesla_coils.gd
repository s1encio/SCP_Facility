class_name TeslaCoils
extends Node2D
## Tesla Coils (Security research "Tesla Gate"). A powered coil charges up and arcs
## lightning into the nearest loose anomaly or rioting D-Class within RANGE tiles on
## its level: the shock pins an anomaly in place for a moment and hurts the ones that
## can be hurt; a D-Class gets burned and usually gives up.

const RANGE := 3.0
const RECHARGE := 1.6        ## sim seconds between discharges
const STUN := 1.3
const DAMAGE := 3
## How high the toroid sits above the footprint centre, in tiles (see gen_objects tesla()).
const TOP := 1.06

var game: Node
var _coils := {}             ## level -> Array of {"i": int, "pos": Vector2 (tile units)}
var _dirty := true
var _charge := {}            ## level * 100000 + i -> seconds until ready
var _arcs: Array = []        ## {"level", "from", "to", "t", "seed"}
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 2


func invalidate() -> void:
	_dirty = true


func coils(level: int) -> Array:
	if _dirty:
		_rebuild()
	return _coils.get(level, [])


func _rebuild() -> void:
	_dirty = false
	_coils.clear()
	for li in game.levels.size():
		var f: Facility = game.levels[li]
		var list: Array = []
		for i in f.furniture.size():
			var v := int(f.furniture[i])
			if v != 0 and v != Defs.FURN_PART and Defs.furn_id(v) == Defs.Furn.TESLA:
				list.append({"i": i, "pos": Vector2(i % f.width, i / f.width) + Vector2(0.5, 0.5)})
		if not list.is_empty():
			_coils[li] = list


func _process(delta: float) -> void:
	if game == null:
		return
	delta *= float(game.sim_speed)
	for a: Dictionary in _arcs:
		a["t"] = float(a["t"]) - get_process_delta_time()
	_arcs = _arcs.filter(func(a: Dictionary) -> bool: return float(a["t"]) > 0.0)
	if _dirty:
		_rebuild()
	if delta > 0.0:
		for li: int in _coils:
			var f: Facility = game.levels[li]
			for c: Dictionary in _coils[li]:
				var key := li * 100000 + int(c["i"])
				var cd := float(_charge.get(key, 0.0)) - delta
				if cd <= 0.0 and f.power_state[int(c["i"])] == 1 and _discharge(li, c["pos"]):
					cd = RECHARGE
				_charge[key] = maxf(cd, 0.0)
	queue_redraw()


## Zaps the nearest target in range. Returns true if it fired.
func _discharge(level: int, at: Vector2) -> bool:
	var best_d := RANGE
	var anomaly: Dictionary = {}
	var person: Person = null
	var cont: Containment = game.get("containment")
	if cont:
		for e: Dictionary in cont.breaches():
			if int(e["level"]) == level and at.distance_to(e["pos"]) <= best_d:
				best_d = at.distance_to(e["pos"])
				anomaly = e
	for p: Person in game.staff.people:
		if p.rogue and p.level == level and at.distance_to(p.pos) <= best_d:
			best_d = at.distance_to(p.pos)
			person = p
			anomaly = {}
	if anomaly.is_empty() and person == null:
		return false
	var to: Vector2 = anomaly["pos"] if not anomaly.is_empty() else person.pos
	# The bolt follows its target while it fades
	for life: float in [0.22, 0.14]:
		_arcs.append({"level": level, "from": at, "to": to, "t": life, "seed": _rng.randi(),
			"e": anomaly, "p": person})
	_sound()
	if not anomaly.is_empty():
		anomaly["stun"] = STUN
		cont.damage(anomaly, DAMAGE)
	else:
		Medical.random_injury(person, "burn", _rng.randf_range(0.2, 0.45), _rng)
		if Medical.is_dead(person):
			game.staff.kill(person, "%s was electrocuted by a Tesla Coil" % person.name)
		elif _rng.randf() < 0.6:
			person.rogue = false
			person.path.clear()
			game.staff.alert.emit("%s was shocked by a Tesla Coil and gave up" % person.name)
	return true


func _sound() -> void:
	var audio := get_node_or_null("/root/Audio")
	if audio and audio.has_method("warn"):
		audio.call("warn")


## Jagged lightning: a random walk between the two points, redrawn every frame.
func _bolt(a: Vector2, b: Vector2, seed: int, frame: int) -> PackedVector2Array:
	var r := RandomNumberGenerator.new()
	r.seed = seed + frame * 7919
	var pts := PackedVector2Array([a])
	var n := 9
	var side := (b - a).orthogonal().normalized()
	for k in range(1, n):
		var u := float(k) / n
		pts.append(a.lerp(b, u) + side * r.randf_range(-1.0, 1.0) * (b - a).length() * 0.09 * sin(u * PI))
	pts.append(b)
	return pts


func _draw() -> void:
	if game == null:
		return
	var t := float(Defs.TILE)
	var lvl: int = game.level
	var frame := Engine.get_process_frames() / 2
	# Charged coils hum with a faint corona
	var now := Time.get_ticks_msec() / 1000.0
	if not _dirty:
		var f: Facility = game.levels[lvl]
		for c: Dictionary in _coils.get(lvl, []):
			if f.power_state[int(c["i"])] != 1:
				continue
			var top := (Vector2(c["pos"]) - Vector2(0, TOP)) * t
			var pulse := 0.5 + 0.5 * sin(now * 7.0 + float(c["i"]))
			draw_circle(top, t * (0.42 + 0.04 * pulse), Color(0.55, 0.75, 1.0, 0.08 + 0.06 * pulse))
			for k in 2:
				var ang := now * 3.0 + k * PI + float(c["i"])
				var tip := top + Vector2.from_angle(ang) * t * Vector2(0.48, 0.2)
				draw_polyline(_bolt(top + Vector2.from_angle(ang) * t * Vector2(0.3, 0.12), tip, int(c["i"]) + k, frame),
					Color(0.75, 0.88, 1.0, 0.55), 1.2)
	for a: Dictionary in _arcs:
		if int(a["level"]) != lvl:
			continue
		var from := (Vector2(a["from"]) - Vector2(0, TOP)) * t
		var tp: Vector2 = a["to"]
		if a["p"] != null and is_instance_valid(a["p"]):
			tp = (a["p"] as Person).pos
		elif not (a["e"] as Dictionary).is_empty():
			tp = a["e"]["pos"]
		var to := (tp - Vector2(0, 0.45)) * t
		var pts := _bolt(from, to, int(a["seed"]), frame)
		draw_polyline(pts, Color(0.45, 0.6, 1.0, 0.35), 7.0)
		draw_polyline(pts, Color(0.75, 0.88, 1.0, 0.9), 3.0)
		draw_polyline(pts, Color(1, 1, 1, 1), 1.2)
		draw_circle(to, t * 0.22, Color(0.7, 0.85, 1.0, 0.35))
		draw_circle(from, t * 0.18, Color(0.85, 0.95, 1.0, 0.6))
