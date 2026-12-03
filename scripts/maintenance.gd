class_name Maintenance
extends Node2D
## Malfunctions. Now and then a door, generator or light breaks down:
##   door       jams shut: nobody gets through until it's fixed, and a jammed cell door
##              makes the anomaly behind it far more likely to get out. Anyone standing
##              in the doorway when it slams can get hurt.
##   generator  stops producing power until repaired
##   lamp       goes dark
## Engineers walk to the broken thing and repair it (Staff._goal_engineer).

signal changed

## Chance per device per sim second.
const RATES := {"door": 1.0 / 2600.0, "generator": 1.0 / 1700.0, "lamp": 1.0 / 4200.0}
const REPAIR_TIME := {"door": 7.0, "generator": 12.0, "lamp": 4.0}
const NAMES := {"door": "Door", "generator": "Generator", "lamp": "Light"}

var game: Node
## level -> {cell index: {"kind", "t"}}  (t: seconds since it broke)
var broken := {}
var _devices := {}            ## kind -> [[level, index], ...], rebuilt after map changes
var _roll_t := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 2


func to_dict() -> Dictionary:
	var out := []
	for lv: int in broken:
		for i: int in broken[lv]:
			out.append({"level": lv, "i": i, "kind": broken[lv][i]["kind"], "t": broken[lv][i]["t"]})
	return {"broken": out}


func load_dict(d: Dictionary) -> void:
	broken = {}
	for b: Dictionary in d.get("broken", []):
		_put_broken(int(b["level"]), int(b["i"]), String(b["kind"]), float(b.get("t", 0.0)))
	_apply()


func invalidate() -> void:
	_devices.clear()


func is_broken(level: int, i: int) -> bool:
	return broken.has(level) and (broken[level] as Dictionary).has(i)


## A door that's jammed shut.
func is_jammed(level: int, i: int) -> bool:
	return is_broken(level, i) and broken[level][i]["kind"] == "door"


func count() -> int:
	var n := 0
	for lv: int in broken:
		n += (broken[lv] as Dictionary).size()
	return n


## Every broken thing: [{"level", "i", "kind", "t"}], oldest first.
func jobs() -> Array:
	var out := []
	for lv: int in broken:
		for i: int in broken[lv]:
			out.append({"level": lv, "i": i, "kind": broken[lv][i]["kind"], "t": float(broken[lv][i]["t"])})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["t"]) > float(b["t"]))
	return out


func _put_broken(level: int, i: int, kind: String, t: float = 0.0) -> void:
	if not broken.has(level):
		broken[level] = {}
	broken[level][i] = {"kind": kind, "t": t}


## Breaks something (random failure, tests, events). Returns false if it wasn't there.
func break_device(level: int, i: int, kind: String) -> bool:
	if level < 0 or level >= game.levels.size() or is_broken(level, i):
		return false
	_put_broken(level, i, kind)
	var f: Facility = game.levels[level]
	var c := Vector2i(i % f.width, i / f.width)
	var where: String = Defs.LEVEL_NAMES[level] if level < Defs.LEVEL_NAMES.size() else "Sublevel %d" % level
	game.hud.flash("MALFUNCTION: %s broke down on %s%s" % [String(NAMES[kind]).to_lower(), where.to_lower(),
		"" if game.staff.count(Defs.Role.ENGINEER) > 0 else ". Hire an Engineer (P) to repair it"], Color(0.95, 0.7, 0.25))
	if kind == "door":
		# The door slams shut: anyone in the doorway gets caught
		for p: Person in game.staff.people:
			if p.level == level and p.cell() == c:
				var region := "l_leg" if _rng.randf() < 0.5 else ("r_arm" if _rng.randf() < 0.5 else "l_arm")
				Medical.random_injury(p, "fracture" if _rng.randf() < 0.6 else "bruise", _rng.randf_range(0.4, 0.8), _rng, region)
				game.staff.alert.emit("%s was caught by a slamming door" % p.name)
	_apply()
	return true


func repair(level: int, i: int) -> void:
	if not is_broken(level, i):
		return
	var kind: String = broken[level][i]["kind"]
	(broken[level] as Dictionary).erase(i)
	game.hud.flash("%s repaired" % NAMES[kind], UiStyle.GOOD)
	_apply()


## Generators and lights feed through to the power grid; jammed doors change paths.
func _apply() -> void:
	var b := {}
	if game and not game.levels.is_empty():
		var n: int = game.levels[0].width * game.levels[0].height
		for lv: int in broken:
			for i: int in broken[lv]:
				if broken[lv][i]["kind"] != "door":
					b[lv * n + i] = true
	PowerGrid.broken = b
	if game and not game.levels.is_empty():
		game._after_change()
	changed.emit()
	queue_redraw()


func _rebuild_devices() -> void:
	_devices = {"door": [], "generator": [], "lamp": []}
	for li in game.levels.size():
		var f: Facility = game.levels[li]
		for i in f.doors.size():
			if f.doors[i] != 0:
				_devices["door"].append([li, i])
			var o := int(f.objects[i])
			if Defs.is_gen_anchor(o):
				_devices["generator"].append([li, i])
			elif o == Defs.Obj.LAMP or o == Defs.Obj.WALL_LAMP:
				_devices["lamp"].append([li, i])


## Fewer breakdowns after Facility research.
func rate_factor(kind: String) -> float:
	var f := 1.0
	if game.research:
		if game.research.is_done("maintenance"):
			f *= 0.6
		if kind == "generator" and game.research.is_done("surge"):
			f *= 0.5
		if kind == "door" and game.research.is_done("servos"):
			f *= 0.5
	return f


func _process(delta: float) -> void:
	if game == null:
		return
	delta *= float(game.sim_speed)
	if delta <= 0.0:
		return
	for lv: int in broken:
		for i: int in broken[lv]:
			broken[lv][i]["t"] = float(broken[lv][i]["t"]) + delta
	_roll_t += delta
	if _roll_t < 1.0:
		return
	var dt := _roll_t
	_roll_t = 0.0
	if not game.staff.random_events:
		return
	if _devices.is_empty():
		_rebuild_devices()
	# A breakdown changes the map, which clears _devices: work from a snapshot
	var devs := _devices.duplicate()
	for kind: String in RATES:
		var list: Array = devs.get(kind, [])
		if list.is_empty():
			continue
		if _rng.randf() < float(list.size()) * float(RATES[kind]) * rate_factor(kind) * dt:
			var d: Array = list[_rng.randi() % list.size()]
			# Only things that are actually running can break (no point breaking a dead lamp)
			var f: Facility = game.levels[int(d[0])]
			if kind == "generator" or f.power_state[int(d[1])] == 1:
				break_device(int(d[0]), int(d[1]), kind)


func _draw() -> void:
	if game == null or not broken.has(game.level):
		return
	var t := float(Defs.TILE)
	var f: Facility = game.levels[game.level]
	var now := Time.get_ticks_msec() / 1000.0
	for i: int in broken[game.level]:
		var kind: String = broken[game.level][i]["kind"]
		var c := Vector2(i % f.width, i / f.width)
		var size := float(Defs.gen_size(int(f.objects[i]))) if kind == "generator" else 1.0
		var center := (c + Vector2(size, size) * 0.5) * t
		# Sparks
		for k in 4:
			var ph := fmod(now * 1.7 + k * 0.29 + float(i % 13) * 0.11, 1.0)
			if ph > 0.35:
				continue
			var dir := Vector2.from_angle(float((i * 7 + k * 53) % 360) * 0.0174533 + now)
			var a := center + dir * ph * t * 0.9
			draw_line(a, a + dir * t * 0.12, Color(1.0, 0.85, 0.3, 1.0 - ph * 2.5), 1.5)
		# Warning sign: yellow triangle with "!"
		var mk := center + Vector2(0, -t * (0.55 if size < 2.0 else size * 0.45))
		var pulse := 0.75 + 0.25 * sin(now * 5.0)
		var r := t * 0.22
		var tri := PackedVector2Array([mk + Vector2(0, -r), mk + Vector2(r * 0.95, r * 0.7), mk + Vector2(-r * 0.95, r * 0.7)])
		draw_colored_polygon(tri, Color(0.05, 0.05, 0.05, 0.8))
		var tri2 := PackedVector2Array([mk + Vector2(0, -r * 0.78), mk + Vector2(r * 0.75, r * 0.56), mk + Vector2(-r * 0.75, r * 0.56)])
		draw_colored_polygon(tri2, Color(1.0, 0.78, 0.15, pulse))
		draw_rect(Rect2(mk + Vector2(-t * 0.018, -r * 0.4), Vector2(t * 0.036, r * 0.62)), Color(0.05, 0.05, 0.05))
		draw_rect(Rect2(mk + Vector2(-t * 0.018, r * 0.32), Vector2(t * 0.036, t * 0.036)), Color(0.05, 0.05, 0.05))
