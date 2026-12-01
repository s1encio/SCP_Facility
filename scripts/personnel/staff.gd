class_name Staff
extends Node2D
## Runs and draws all personnel.
##
## Each person picks a goal that fits their role (a lab bench, a cot, a patrol
## point...), walks there along an A* path and does the activity for a while.
## Paths go around walls, blocking furniture and terrain, and through doors the
## role is allowed to open, but only powered ones. Doors slide open as people
## walk through them.

signal died(p: Person)
signal changed
signal alert(text: String)

const DOOR_OPEN_SPEED := 3.5
const DOOR_CLOSE_SPEED := 2.0
const WET_SPOT_LIFE := 30.0

var game: Node                        ## the Game node: levels, level, view
var people: Array[Person] = []
var next_id := 1
var hovered: Person = null

var _rng := RandomNumberGenerator.new()
var _grids := {}                      ## "level:role" -> AStarGrid2D
var _door_open := {}                  ## level -> {cell index: 0..1}
var _door_want := {}                  ## level -> {cell index: true}, rebuilt every frame
var _wet := []                        ## [{level, pos, age}]
var _tex := {}
var _goal := {}                       ## person id -> {"activity", "duration", "look"}
var dirt := {}                        ## level -> {cell index: 0..1}
var _blood := []                      ## [{level, pos, r, seed}]
var _shots := []                      ## [{level, from, to, t}]
const ROGUE_DOORS := [Defs.Door.STANDARD, Defs.Door.KEYCARD, Defs.Door.SECURITY]
const SIGHT := 8.0
const ROGUE_CHANCE := 1.0 / 900.0     ## per D-Class per second
var random_events := true             ## tests turn this off


func _ready() -> void:
	_rng.randomize()


# ---------------------------------------------------------------- map queries

func _levels() -> Array:
	return game.levels


## Map changed (build, erase, power): rebuild paths lazily.
func invalidate() -> void:
	_grids.clear()


func reset() -> void:
	people.clear()
	_grids.clear()
	_door_open.clear()
	_wet.clear()
	_goal.clear()
	_blood.clear()
	_shots.clear()
	hovered = null
	next_id = 1
	changed.emit()


func walkable(f: Facility, c: Vector2i, role: int, rogue: bool = false) -> bool:
	if not f.in_bounds(c) or f.is_blocked(c):
		return false
	var i := f.idx(c)
	if f.walls[i] != 0:
		return false
	var obj := int(f.objects[i])
	if obj == Defs.Obj.GENERATOR or obj == Defs.Obj.GEN_PART:
		return false
	if f.furniture[i] != 0:
		var a := f.furniture_anchor(c)
		if a.x >= 0 and not Defs.WALKABLE_FURNITURE.has(Defs.furn_id(int(f.furniture[f.idx(a)]))):
			return false
	var d := int(f.doors[i])
	if d != 0 and role != Defs.Role.GUARD and game and game.get("containment") and game.containment.lockdown:
		return false
	if d != 0:
		var allowed: Array = ROGUE_DOORS if rogue else Defs.ROLES[role]["doors"]
		return allowed.has(d) and f.power_state[i] == 1
	return true


func _grid(level: int, role: int, rogue: bool = false) -> AStarGrid2D:
	var key := "%d:%d:%s:%s" % [level, role, rogue, game.containment.lockdown if game and game.get("containment") else false]
	if _grids.has(key):
		return _grids[key]
	var f: Facility = _levels()[level]
	var g := AStarGrid2D.new()
	g.region = Rect2i(0, 0, f.width, f.height)
	g.cell_size = Vector2.ONE
	g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	g.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	g.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	g.update()
	for y in f.height:
		for x in f.width:
			var c := Vector2i(x, y)
			if not walkable(f, c, role, rogue):
				g.set_point_solid(c, true)
	_grids[key] = g
	return g


func find_path(p: Person, to: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var f: Facility = _levels()[p.level]
	if not f.in_bounds(to):
		return out
	var g := _grid(p.level, p.role, p.rogue)
	var from := p.cell()
	if not g.is_in_boundsv(from) or g.is_point_solid(to):
		return out
	var was_solid := g.is_point_solid(from)
	g.set_point_solid(from, false)
	var ids := g.get_id_path(from, to)
	g.set_point_solid(from, was_solid)
	for c in ids:
		out.append(c)
	if not out.is_empty() and out[0] == from:
		out.remove_at(0)
	return out


## Nearest cell the role can stand on, searching outward from c.
func nearest_walkable(f: Facility, c: Vector2i, role: int, max_r: int = 6) -> Vector2i:
	if walkable(f, c, role):
		return c
	for r in range(1, max_r + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var q := c + Vector2i(dx, dy)
				if walkable(f, q, role) and f.doors[f.idx(q)] == 0:
					return q
	return Vector2i(-1, -1)


# ---------------------------------------------------------------- spawning

func spawn(role: int, level: int, at: Vector2i) -> Person:
	var f: Facility = _levels()[level]
	var c := nearest_walkable(f, at, role, 3)
	if c.x < 0 or f.doors[f.idx(c)] != 0:
		return null
	var p := Person.make(next_id, role, level, c, _rng)
	next_id += 1
	people.append(p)
	changed.emit()
	return p


func remove(p: Person) -> void:
	people.erase(p)
	_goal.erase(p.id)
	if hovered == p:
		hovered = null
	changed.emit()


func count(role: int = -1) -> int:
	if role < 0:
		return people.size()
	var n := 0
	for p in people:
		if p.role == role:
			n += 1
	return n


func random_of(role: int) -> Person:
	var pool: Array[Person] = []
	for p in people:
		if p.role == role:
			pool.append(p)
	return pool[_rng.randi() % pool.size()] if not pool.is_empty() else null


func kill(p: Person, msg: String) -> void:
	died.emit(p)
	_blood.append({"level": p.level, "pos": p.pos, "r": _rng.randf_range(0.3, 0.45), "seed": _rng.randi()})
	if _blood.size() > 80:
		_blood.pop_front()
	remove(p)
	alert.emit(msg)


func go_rogue(p: Person) -> void:
	if p.role != Defs.Role.DCLASS or p.rogue:
		return
	p.rogue = true
	p.path.clear()
	p.wait = 0.0
	_goal.erase(p.id)
	alert.emit("%s has gone rogue and is trying to escape!" % p.name)
	changed.emit()


func person_at(world: Vector2, level: int) -> Person:
	var tp := world / float(Defs.TILE)
	var best: Person = null
	var best_d := 0.5
	for p in people:
		if p.level != level:
			continue
		# The figure stands on the tile and rises above it: test against the body
		var body := p.pos + Vector2(0, -0.2)
		var d := Vector2(body.x - tp.x, (body.y - tp.y) * 0.75).length()
		if d < best_d:
			best_d = d
			best = p
	return best


func to_list() -> Array:
	var out := []
	for p in people:
		out.append(p.to_dict())
	return out


func load_list(list: Array) -> void:
	reset()
	for d: Dictionary in list:
		var p := Person.from_dict(d)
		if p.level < 0 or p.level >= _levels().size():
			continue
		people.append(p)
		next_id = maxi(next_id, p.id + 1)
	changed.emit()


# ---------------------------------------------------------------- behaviour

## Picks what to do next and sets a path to it.
func _plan(p: Person) -> void:
	var goal := {}
	if not p.rogue:
		goal = _goal_needs(p)
	if goal.is_empty():
		match p.role:
			Defs.Role.DCLASS:
				goal = _goal_escape(p) if p.rogue else _goal_dclass(p)
			Defs.Role.RESEARCHER:
				goal = _goal_furniture(p, {
					Defs.Furn.LAB_BENCH: "Running experiments", Defs.Furn.COMPUTER: "Analysing data",
					Defs.Furn.DESK: "Writing reports", Defs.Furn.SERVER: "Checking the database"},
					[Defs.Zone.LAB, Defs.Zone.OFFICE], 0.25)
			Defs.Role.JANITOR:
				goal = _goal_janitor(p)
			Defs.Role.EMPLOYEE:
				if _rng.randf() < 0.15:
					goal = _goal_furniture(p, {Defs.Furn.SOFA: "Taking a break"}, [], 0.0, true)
				if goal.is_empty():
					goal = _goal_furniture(p, {
						Defs.Furn.DESK: "Doing paperwork", Defs.Furn.COMPUTER: "Typing up memos",
						Defs.Furn.CABINET: "Filing documents"}, [Defs.Zone.OFFICE], 0.25)
			Defs.Role.GUARD:
				if _rng.randf() < 0.4:
					goal = _goal_furniture(p, {Defs.Furn.CONSOLE: "Watching the cameras"}, [Defs.Zone.SECURITY], 0.0)
				if goal.is_empty():
					goal = _goal_patrol(p)
	if goal.is_empty():
		goal = _goal_wander(p)
	if goal.is_empty():
		p.activity = "Idle"
		p.wait = _rng.randf_range(1.0, 3.0)
		return
	p.path = goal["path"]
	_goal[p.id] = goal
	p.activity = String(goal.get("walk", "Walking"))
	if p.path.is_empty():
		_arrive(p)


func _arrive(p: Person) -> void:
	var goal: Dictionary = _goal.get(p.id, {})
	p.activity = String(goal.get("activity", "Idle"))
	p.wait = float(goal.get("duration", 2.0))
	if goal.has("look"):
		var look := Vector2(goal["look"]) + Vector2(0.5, 0.5) - p.pos
		if look.length() > 0.01:
			p.facing = look.normalized()
	if p.role == Defs.Role.JANITOR and (p.activity.begins_with("Mopping") or p.activity.begins_with("Cleaning")):
		_wet.append({"level": p.level, "pos": p.pos, "age": 0.0, "r": _rng.randf_range(0.45, 0.7)})
		var r := 2 if game.research and game.research.is_done("mop") else 1
		var d: Dictionary = dirt.get(p.level, {})
		var f: Facility = _levels()[p.level]
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var q := p.cell() + Vector2i(dx, dy)
				if f.in_bounds(q):
					d.erase(f.idx(q))
	_goal.erase(p.id)


func _try_target(p: Person, cell: Vector2i, goal: Dictionary) -> Dictionary:
	var path := find_path(p, cell)
	if path.is_empty() and cell != p.cell():
		return {}
	goal["path"] = path
	return goal


func _goal_dclass(p: Person) -> Dictionary:
	var f: Facility = _levels()[p.level]
	var room := f.room_for_cell(p.cell())
	if room.is_empty() or int(room["zone"]) != Defs.Zone.DCLASS:
		var w := _goal_wander(p, 3)
		if not w.is_empty():
			w["activity"] = "Waiting to be assigned a cell"
		return w
	var cells: Array = room["cells"]
	var r := _rng.randf()
	if r < 0.35:
		for c: Vector2i in cells:
			var fa := f.furniture_anchor(c)
			if fa.x >= 0 and Defs.furn_id(int(f.furniture[f.idx(fa)])) == Defs.Furn.BED and _rng.randf() < 0.5:
				return _try_target(p, c, {"activity": "Lying on the cot", "duration": _rng.randf_range(10, 25)})
	elif r < 0.45:
		for c: Vector2i in cells:
			var fa := f.furniture_anchor(c)
			if fa.x >= 0 and Defs.furn_id(int(f.furniture[f.idx(fa)])) == Defs.Furn.TOILET:
				return _try_target(p, c, {"activity": "Using the toilet", "duration": _rng.randf_range(4, 8)})
	var c: Vector2i = cells[_rng.randi() % cells.size()]
	return _try_target(p, c, {"activity": "Pacing the cell", "duration": _rng.randf_range(2, 6)})


## Goes to a free tile next to one of the given furniture types (in the given room types).
## coffee: chance of a break at a vending machine or water cooler instead.
func _goal_furniture(p: Person, kinds: Dictionary, zones: Array, coffee: float, anywhere: bool = false) -> Dictionary:
	var f: Facility = _levels()[p.level]
	var use := kinds
	var any_room := anywhere
	if coffee > 0.0 and _rng.randf() < coffee:
		use = {Defs.Furn.VENDING: "Getting a snack", Defs.Furn.COOLER: "Getting a drink of water"}
		any_room = true
	var spots := []
	for i in f.furniture.size():
		var fv := int(f.furniture[i])
		if fv == 0 or fv == Defs.FURN_PART:
			continue
		var fid := Defs.furn_id(fv)
		if not use.has(fid):
			continue
		var a := Vector2i(i % f.width, i / f.width)
		if not any_room:
			var room := f.room_for_cell(a)
			if room.is_empty() or not zones.has(int(room["zone"])):
				continue
		for t in f.furniture_tiles(a):
			for d: Vector2i in [Vector2i.DOWN, Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
				var q: Vector2i = t + d
				if walkable(f, q, p.role) and f.doors[f.idx(q)] == 0:
					spots.append([q, t, use[fid]])
	if spots.is_empty():
		# No snack machine or cooler around: get back to work instead
		return _goal_furniture(p, kinds, zones, 0.0) if any_room and not anywhere else {}
	for _i in 5:
		var s: Array = spots[_rng.randi() % spots.size()]
		var g := _try_target(p, s[0], {"activity": s[2], "duration": _rng.randf_range(8, 20), "look": s[1]})
		if not g.is_empty():
			return g
	return {}


## Runs for a far-away spot, ideally toward the edge of the map (the way out).
func _goal_escape(p: Person) -> Dictionary:
	var f: Facility = _levels()[p.level]
	for _i in 20:
		var c := Vector2i(_rng.randi_range(0, f.width - 1), _rng.randi_range(0, f.height - 1))
		if _rng.randf() < 0.5:
			c.x = 1 if _rng.randf() < 0.5 else f.width - 2
		if c.distance_to(p.cell()) < 10.0 or not walkable(f, c, p.role, true) or f.doors[f.idx(c)] != 0:
			continue
		var g := _try_target(p, c, {"activity": "Hiding", "duration": _rng.randf_range(2, 4), "walk": "ESCAPING"})
		if not g.is_empty():
			return g
	var w := _goal_wander(p, 8)
	if not w.is_empty():
		w["walk"] = "ESCAPING"
		w["activity"] = "Looking for a way out"
	return w


func _goal_janitor(p: Person) -> Dictionary:
	var f: Facility = _levels()[p.level]
	# The dirtiest floor nearby first
	var d: Dictionary = dirt.get(p.level, {})
	var best := -1
	var best_score := 0.0
	for i in d:
		var v: float = d[i]
		if v < 0.3:
			continue
		var c := Vector2i(i % f.width, i / f.width)
		var score := v - c.distance_to(p.cell()) * 0.02
		if score > best_score:
			best_score = score
			best = i
	if best >= 0:
		var target := Vector2i(best % f.width, best / f.width)
		var g := _try_target(p, nearest_walkable(f, target, p.role, 2),
			{"activity": "Cleaning a dirty floor", "duration": _rng.randf_range(3, 5)})
		if not g.is_empty():
			return g
	for _i in 12:
		var c := p.cell() + Vector2i(_rng.randi_range(-12, 12), _rng.randi_range(-12, 12))
		if f.in_bounds(c) and f.floors[f.idx(c)] != 0 and walkable(f, c, p.role) and f.doors[f.idx(c)] == 0:
			var g := _try_target(p, c, {"activity": "Mopping the floor", "duration": _rng.randf_range(4, 8)})
			if not g.is_empty():
				return g
	return {}


func _goal_patrol(p: Person) -> Dictionary:
	var f: Facility = _levels()[p.level]
	var spots: Array[Vector2i] = []
	for i in f.doors.size():
		if f.doors[i] == 0:
			continue
		var c := Vector2i(i % f.width, i / f.width)
		for d: Vector2i in [Vector2i.DOWN, Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
			var q := c + d
			if walkable(f, q, p.role) and f.doors[f.idx(q)] == 0:
				spots.append(q)
	if spots.is_empty():
		var w := _goal_wander(p, 10)
		if not w.is_empty():
			w["activity"] = "Patrolling"
		return w
	for _i in 6:
		var s: Vector2i = spots[_rng.randi() % spots.size()]
		if s.distance_to(p.cell()) < 2.0:
			continue
		var g := _try_target(p, s, {"activity": "Standing watch", "duration": _rng.randf_range(2, 6),
			"walk": "Patrolling"})
		if not g.is_empty():
			return g
	return {}


func _goal_wander(p: Person, radius: int = 6) -> Dictionary:
	var f: Facility = _levels()[p.level]
	for _i in 8:
		var c := p.cell() + Vector2i(_rng.randi_range(-radius, radius), _rng.randi_range(-radius, radius))
		if walkable(f, c, p.role) and f.doors[f.idx(c)] == 0:
			var g := _try_target(p, c, {"activity": "Idling", "duration": _rng.randf_range(1.5, 4.0),
				"walk": "Wandering"})
			if not g.is_empty():
				return g
	return {}


# ---------------------------------------------------------------- simulation

func _process(delta: float) -> void:
	if game == null:
		return
	delta *= float(game.get("sim_speed")) if game.get("sim_speed") != null else 1.0
	_door_want.clear()
	for p in people:
		_update_person(p, delta)
	_update_doors(delta)
	for wspot: Dictionary in _wet:
		wspot["age"] = float(wspot["age"]) + delta
	_wet = _wet.filter(func(wspot: Dictionary) -> bool: return float(wspot["age"]) < WET_SPOT_LIFE)
	for sh: Dictionary in _shots:
		sh["t"] = float(sh["t"]) - delta
	_shots = _shots.filter(func(sh: Dictionary) -> bool: return float(sh["t"]) > 0.0)
	queue_redraw()


func _update_person(p: Person, delta: float) -> void:
	var f: Facility = _levels()[p.level]
	_update_needs(p, delta)
	if random_events and p.role == Defs.Role.DCLASS and not p.rogue and _rng.randf() < delta * ROGUE_CHANCE:
		go_rogue(p)
	if p.role == Defs.Role.GUARD and _guard_combat(p, delta):
		return
	if p.role != Defs.Role.GUARD and _flee(p, delta):
		pass
	# Floors get dirty where people walk (and in D-Class cells)
	var ci0 := f.idx(p.cell()) if f.in_bounds(p.cell()) else -1
	if ci0 >= 0 and f.floors[ci0] != 0:
		var amt := delta * (0.02 if p.moving else 0.0)
		if p.role == Defs.Role.DCLASS:
			amt += delta * 0.006
		if amt > 0.0:
			if not dirt.has(p.level):
				dirt[p.level] = {}
			dirt[p.level][ci0] = minf(1.0, float(dirt[p.level].get(ci0, 0.0)) + amt)
	# Something got built on top of them: step aside
	if not walkable(f, p.cell(), p.role, p.rogue) and f.doors[f.idx(p.cell())] == 0:
		var q := nearest_walkable(f, p.cell(), p.role, 8)
		if q.x >= 0:
			p.pos = Vector2(q) + Vector2(0.5, 0.5)
		p.path.clear()
	if p.path.is_empty():
		p.moving = false
		p.wait -= delta
		if p.wait <= 0.0:
			_plan(p)
		return
	var next: Vector2i = p.path[0]
	if not walkable(f, next, p.role, p.rogue):
		# Door lost power, wall went up...: stop and think again
		p.path.clear()
		p.moving = false
		p.wait = 0.5
		p.activity = "Path blocked"
		return
	var ni := f.idx(next)
	if f.doors[ni] != 0:
		_want_door(p.level, ni)
		if _door_amount(p.level, ni) < 0.75:
			p.moving = false
			_turn(p, (Vector2(next) + Vector2(0.5, 0.5) - p.pos), delta)
			return
	var ci := f.idx(p.cell())
	if f.doors[ci] != 0:
		_want_door(p.level, ci)
	var target := Vector2(next) + Vector2(0.5, 0.5)
	var to := target - p.pos
	var dist := to.length()
	var speed: float = Defs.ROLES[p.role]["speed"] * sqrt(p.efficiency())
	if p.rogue:
		speed *= 1.3
	elif p.activity == "Fleeing":
		speed *= 1.5
	elif p.role == Defs.Role.GUARD and p.activity.begins_with("Pursuing"):
		speed *= 1.6      # sprinting after an escapee
	var step := speed * delta
	p.moving = true
	p.walk_phase += delta * speed * 7.0
	_turn(p, to, delta)
	if dist <= step:
		p.pos = target
		p.path.remove_at(0)
		if p.path.is_empty():
			_arrive(p)
	else:
		p.pos += to / dist * step


## Guards: shoot rogue D-Class they can see, otherwise chase the nearest one.
## Returns true while the guard is busy fighting (skips normal movement).
func _guard_combat(p: Person, delta: float) -> bool:
	p.shoot_cd -= delta
	p.scan_t -= delta
	var sight := SIGHT * (1.5 if game.research and game.research.is_done("cameras") else 1.0)
	# Loose anomalies first
	var cont: Containment = game.get("containment")
	if cont and cont.breach_active():
		var th := cont.visible_threat(p, sight)
		if not th.is_empty():
			p.moving = false
			p.path.clear()
			_goal.erase(p.id)
			# Too close: back off while shooting
			var away := p.pos - Vector2(th["pos"])
			if away.length() < 2.5 and away.length() > 0.001:
				var np := p.pos + away.normalized() * float(Defs.ROLES[p.role]["speed"]) * delta
				var fl2: Facility = _levels()[p.level]
				var nc := Vector2i(np.floor())
				if walkable(fl2, nc, p.role) and fl2.doors[fl2.idx(nc)] == 0:
					p.pos = np
					p.moving = true
					p.walk_phase += delta * 7.0
			_turn(p, Vector2(th["pos"]) - p.pos, delta * 2.0)
			p.activity = "Engaging %s" % game.research.display_name(int(th["slot"]))
			if p.shoot_cd <= 0.0:
				p.shoot_cd = 0.45
				_shots.append({"level": p.level, "from": p.pos, "to": th["pos"], "t": 0.12})
				if _rng.randf() < 0.7:
					cont.damage(th, 2)
			return true
		var near := cont.nearest_threat(p.level, p.pos)
		if not near.is_empty() and p.scan_t <= 0.0:
			p.scan_t = 1.0
			var tc := Vector2i(floori(near["pos"].x), floori(near["pos"].y))
			var fl: Facility = _levels()[p.level]
			var q := nearest_walkable(fl, tc, p.role, 4)
			if q.x >= 0:
				var path := find_path(p, q)
				if not path.is_empty():
					p.path = path
					_goal[p.id] = {"activity": "Holding position", "duration": 1.0}
					p.activity = "Responding to breach"
			return false
	var target: Person = null
	var nearest: Person = null
	var nd := INF
	for q in people:
		if not q.rogue or q.level != p.level:
			continue
		var d := p.pos.distance_to(q.pos)
		if d < nd:
			nd = d
			nearest = q
		if d <= sight and _line_of_sight(_levels()[p.level], p.pos, q.pos, p.level):
			if target == null or d < p.pos.distance_to(target.pos):
				target = q
	if target:
		p.moving = false
		p.path.clear()
		_goal.erase(p.id)
		_turn(p, target.pos - p.pos, delta * 2.0)
		p.activity = "Engaging %s" % target.name
		if p.shoot_cd <= 0.0:
			p.shoot_cd = 0.55
			_shots.append({"level": p.level, "from": p.pos, "to": target.pos, "t": 0.12})
			if _rng.randf() < 0.6:
				target.hp -= 1
				if target.hp <= 0:
					kill(target, "%s neutralised the escaping %s" % [p.name, target.name])
		return true
	if nearest and p.scan_t <= 0.0:
		p.scan_t = 0.8
		var path := find_path(p, nearest.cell())
		if not path.is_empty():
			p.path = path
			_goal[p.id] = {"activity": "Searching for %s" % nearest.name, "duration": 1.0}
			p.activity = "Pursuing %s" % nearest.name
	return false


## Hunger and energy run down over the day; eating and sleeping fill them up again.
## D-Class get their meals brought to the cell, so only their energy matters.
func _update_needs(p: Person, delta: float) -> void:
	var night: bool = game.has_method("is_night") and game.is_night()
	if p.role != Defs.Role.DCLASS:
		p.hunger = maxf(0.0, p.hunger - Defs.HUNGER_RATE * delta)
	var resting := p.is_resting() and not p.moving and p.path.is_empty()
	if not resting:
		p.energy = maxf(0.0, p.energy - Defs.ENERGY_RATE * delta * (1.4 if night else 1.0))
	if p.moving or not p.path.is_empty():
		return
	match p.activity:
		"Sleeping", "Sleeping on the cot":
			p.energy = minf(1.0, p.energy + Defs.SLEEP_RATE * delta)
			# Up again when rested (staff at night sleep until morning if they can)
			if p.energy >= 1.0 and not (night and p.role == Defs.Role.DCLASS):
				p.wait = 0.0
		"Napping on the sofa":
			p.energy = minf(1.0, p.energy + Defs.NAP_RATE * delta)
			if p.energy >= 0.9:
				p.wait = 0.0
		"Eating a snack", "Having a meal":
			p.hunger = minf(1.0, p.hunger + Defs.EAT_RATE * delta)
			if p.hunger >= 1.0:
				p.wait = 0.0
		"Getting a snack":
			p.hunger = minf(1.0, p.hunger + Defs.EAT_RATE * 0.5 * delta)


## Food first, then sleep. Empty when nothing is pressing.
func _goal_needs(p: Person) -> Dictionary:
	var night: bool = game.has_method("is_night") and game.is_night()
	if p.role == Defs.Role.DCLASS:
		if night or p.energy < Defs.TIRED:
			var f: Facility = _levels()[p.level]
			var room := f.room_for_cell(p.cell())
			if not room.is_empty() and int(room["zone"]) == Defs.Zone.DCLASS:
				for c: Vector2i in room["cells"]:
					var fa := f.furniture_anchor(c)
					if fa.x >= 0 and Defs.furn_id(int(f.furniture[f.idx(fa)])) == Defs.Furn.BED:
						return _try_target(p, fa, {"activity": "Sleeping on the cot", "duration": 40.0,
							"walk": "Going to bed"})
		return {}
	if p.hunger < Defs.HUNGRY:
		var g := _goal_furniture(p, {Defs.Furn.VENDING: "Eating a snack", Defs.Furn.TABLE: "Having a meal"},
			[], 0.0, true)
		if not g.is_empty():
			g["duration"] = 30.0
			g["walk"] = "Going to eat"
			return g
		if p.hunger < 0.12 and _rng.randf() < 0.05:
			alert.emit("%s is starving: build vending machines or a break room on this level" % p.name)
	var tired := Defs.NIGHT_TIRED if night else Defs.TIRED
	if p.energy < tired and not (p.role == Defs.Role.GUARD and game.get("containment") and game.containment.breach_active()):
		var bed := _goal_bed(p)
		if not bed.is_empty():
			return bed
		if p.energy < Defs.TIRED:
			var g := _goal_furniture(p, {Defs.Furn.SOFA: "Napping on the sofa"}, [], 0.0, true)
			if not g.is_empty():
				g["duration"] = 60.0
				g["walk"] = "Looking for somewhere to lie down"
				return g
	return {}


## A free cot in Staff Quarters on this level.
func _goal_bed(p: Person) -> Dictionary:
	var f: Facility = _levels()[p.level]
	var taken := {}
	for q in people:
		if q != p and q.level == p.level:
			var gq: Dictionary = _goal.get(q.id, {})
			if gq.has("bed"):
				taken[gq["bed"]] = true
			if q.is_resting():
				taken[q.cell()] = true
	var best := {}
	var bd := INF
	for room: Dictionary in f.rooms:
		if int(room["zone"]) != Defs.Zone.QUARTERS:
			continue
		for c: Vector2i in room["cells"]:
			var fv := int(f.furniture[f.idx(c)])
			if fv == 0 or fv == Defs.FURN_PART or Defs.furn_id(fv) != Defs.Furn.BED or taken.has(c):
				continue
			var d := p.pos.distance_squared_to(Vector2(c))
			if d < bd:
				bd = d
				best = {"cell": c}
	if best.is_empty():
		return {}
	return _try_target(p, best["cell"], {"activity": "Sleeping", "duration": 90.0, "walk": "Heading to bed",
		"bed": best["cell"]})


## Everyone but guards runs from a loose anomaly that comes close.
func _flee(p: Person, _delta: float) -> bool:
	var cont: Containment = game.get("containment")
	if cont == null or not cont.breach_active() or p.activity == "Fleeing" and not p.path.is_empty():
		return false
	var th := cont.nearest_threat(p.level, p.pos)
	if th.is_empty() or p.pos.distance_to(th["pos"]) > 7.0:
		return false
	var f: Facility = _levels()[p.level]
	var away := (p.pos - Vector2(th["pos"])).normalized()
	if away == Vector2.ZERO:
		away = Vector2.RIGHT
	for k in 8:
		var dir := away.rotated(_rng.randf_range(-1.0, 1.0))
		var c := Vector2i((p.pos + dir * _rng.randf_range(6.0, 12.0)).floor())
		if walkable(f, c, p.role, p.rogue) and f.doors[f.idx(c)] == 0:
			var path := find_path(p, c)
			if not path.is_empty():
				p.path = path
				p.wait = 0.0
				_goal[p.id] = {"activity": "Hiding", "duration": 4.0}
				p.activity = "Fleeing"
				return true
	return false


func _line_of_sight(f: Facility, a: Vector2, b: Vector2, level: int) -> bool:
	var steps := int(a.distance_to(b) * 4.0) + 1
	for i in range(1, steps):
		var q := a.lerp(b, float(i) / float(steps))
		var c := Vector2i(floori(q.x), floori(q.y))
		if not f.in_bounds(c):
			return false
		var ci := f.idx(c)
		if f.walls[ci] != 0 or f.terrain[ci] == Defs.Terrain.OBSTACLE:
			return false
		if f.doors[ci] != 0 and _door_amount(level, ci) < 0.5:
			return false
	return true


func _turn(p: Person, dir: Vector2, delta: float) -> void:
	if dir.length() < 0.001:
		return
	var want := dir.normalized()
	var a := p.facing.angle()
	var b := want.angle()
	p.facing = Vector2.from_angle(lerp_angle(a, b, clampf(delta * 10.0, 0.0, 1.0)))


func _want_door(level: int, i: int) -> void:
	if not _door_want.has(level):
		_door_want[level] = {}
	_door_want[level][i] = true


func _door_amount(level: int, i: int) -> float:
	return float(_door_open.get(level, {}).get(i, 0.0))


func _update_doors(delta: float) -> void:
	var view_changed := false
	for level in _door_want:
		if not _door_open.has(level):
			_door_open[level] = {}
	for level in _door_open:
		var st: Dictionary = _door_open[level]
		var want: Dictionary = _door_want.get(level, {})
		for i in want:
			if not st.has(i):
				st[i] = 0.0
		for i in st.keys():
			var v: float = st[i]
			var nv := minf(1.0, v + delta * DOOR_OPEN_SPEED) if want.has(i) else maxf(0.0, v - delta * DOOR_CLOSE_SPEED)
			if nv != v:
				if level == game.level:
					view_changed = true
			if nv <= 0.0:
				st.erase(i)
			else:
				st[i] = nv
	if view_changed or game.view.door_open.size() != _door_open.get(game.level, {}).size():
		game.view.door_open = _door_open.get(game.level, {}).duplicate()
		game.view.redraw_decor()


# ---------------------------------------------------------------- drawing

## Facing as one of the sprite directions: "s", "n", "e" (west = "e" mirrored).
## Janitor's mop: handle leaning from the hand, mop head swishing on the floor.
func _draw_mop(p: Person, ground: Vector2, view: String, flip: bool, tint: Color) -> void:
	var t := float(Defs.TILE)
	var swish := sin(Time.get_ticks_msec() / 180.0 + float(p.id)) * t * 0.12
	var side := -1.0 if flip else 1.0
	var head := ground + Vector2(side * t * 0.32 + swish, t * 0.05)
	var hand := ground + Vector2(side * t * (0.2 if view == "e" else 0.27), -t * 0.1)
	if view == "n":
		head.y -= t * 0.15
	draw_line(hand + Vector2(0, -t * 0.25), head, Color(0.1, 0.08, 0.06) * tint, 4.0)
	draw_line(hand + Vector2(0, -t * 0.25), head, Color(0.7, 0.55, 0.35) * tint, 2.0)
	draw_set_transform(head, 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, t * 0.11, Color(0.1, 0.08, 0.06) * tint)
	draw_circle(Vector2.ZERO, t * 0.09, Color(0.85, 0.82, 0.72) * tint)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func view_of(facing: Vector2) -> String:
	if absf(facing.x) > absf(facing.y) * 1.1:
		return "e"
	return "s" if facing.y >= 0.0 else "n"


func _sprite(p: Person, view: String) -> Texture2D:
	var key := "%s_%d_%s" % [Defs.ROLES[p.role]["sprite"], p.variant, view]
	if not _tex.has(key):
		var path := "res://assets/people/%s.png" % key
		_tex[key] = WorldView._mipmapped(path) if ResourceLoader.exists(path) else null
	return _tex[key]


func _draw() -> void:
	if game == null:
		return
	var t := float(Defs.TILE)
	var lvl: int = game.level
	var f: Facility = _levels()[lvl]
	# Grime on dirty floors: a few irregular smudges per tile
	var dl: Dictionary = dirt.get(lvl, {})
	for i in dl:
		var v: float = dl[i]
		if v < 0.12:
			continue
		var cc := Vector2(i % f.width, i / f.width) * t
		var h := int(i) * 2654435761
		for k in 3:
			var hx := float((h >> (k * 5)) & 31) / 31.0
			var hy := float((h >> (k * 5 + 15)) & 31) / 31.0
			var pos := cc + Vector2(hx, hy) * t * 0.8 + Vector2(t, t) * 0.1
			draw_set_transform(pos, hx * 3.0, Vector2(1.0, 0.6))
			draw_circle(Vector2.ZERO, t * (0.16 + 0.12 * hy), Color(0.22, 0.17, 0.1, 0.3 * v))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# Blood where someone was shot
	for bl: Dictionary in _blood:
		if int(bl["level"]) != lvl:
			continue
		var bc := Vector2(bl["pos"]) * t
		var br := float(bl["r"]) * t
		var bseed := int(bl["seed"])
		draw_circle(bc, br, Color(0.35, 0.03, 0.03, 0.85))
		for k in 6:
			var ang := float((bseed >> k) & 63) / 63.0 * TAU
			var dd := br * (0.7 + float((bseed >> (k + 6)) & 15) / 15.0 * 0.6)
			draw_circle(bc + Vector2.from_angle(ang) * dd, br * 0.25, Color(0.32, 0.02, 0.02, 0.8))
	# Wet floor where the janitor mopped
	for wspot: Dictionary in _wet:
		if int(wspot["level"]) != lvl:
			continue
		var a := 1.0 - float(wspot["age"]) / WET_SPOT_LIFE
		var c := Vector2(wspot["pos"]) * t
		var r := float(wspot["r"]) * t
		draw_set_transform(c, 0.3, Vector2(1.0, 0.7))
		draw_circle(Vector2.ZERO, r, Color(0.55, 0.65, 0.75, 0.16 * a))
		draw_circle(Vector2(-r * 0.25, -r * 0.2), r * 0.35, Color(0.9, 0.95, 1.0, 0.12 * a))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var here: Array[Person] = []
	for p in people:
		if p.level == lvl:
			here.append(p)
	here.sort_custom(func(a: Person, b: Person) -> bool: return a.pos.y < b.pos.y)
	for p in here:
		var c := p.pos * t
		# Standing point a little below the tile centre; the figure rises above it
		var ground := c + Vector2(0, t * 0.2)
		var tint: Color = game.view._furniture_tint(f.idx(p.cell())) if f.in_bounds(p.cell()) else Color.WHITE
		draw_set_transform(ground, 0.0, Vector2(1.0, 0.42))
		draw_circle(Vector2.ZERO, t * 0.3, Color(0, 0, 0, 0.22))
		draw_circle(Vector2.ZERO, t * 0.2, Color(0, 0, 0, 0.12))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		var view := view_of(p.facing)
		var flip := view == "e" and p.facing.x < 0.0
		if p.is_resting() and not p.moving and p.path.is_empty():
			# Lying down, with a slow Z drifting up
			var lie := ground + Vector2(t * 0.38, -t * 0.12)
			draw_set_transform(lie, -PI / 2.0, Vector2.ONE)
			var tex0 := _sprite(p, "s")
			if tex0:
				var sz0 := t * 0.95
				draw_texture_rect(tex0, Rect2(-sz0 / 2.0, -sz0 * 0.93, sz0, sz0), false, tint)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			var zt := fmod(float(Time.get_ticks_msec()) / 1000.0 + float(p.id) * 0.37, 2.0) / 2.0
			var zp := c + Vector2(t * 0.1 + zt * t * 0.2, -t * (0.5 + zt * 0.5))
			draw_string(ThemeDB.fallback_font, zp, "z", HORIZONTAL_ALIGNMENT_LEFT, -1, int(t * 0.3),
				Color(0.85, 0.9, 1.0, 0.85 * (1.0 - zt)))
			continue
		# Walk: a bouncy bob and a slight waddle, like the colony sims
		var bob := absf(sin(p.walk_phase)) * t * 0.06 if p.moving else 0.0
		var tilt := sin(p.walk_phase) * 0.05 if p.moving else 0.0
		var sz := t * 1.05
		var mopping := p.role == Defs.Role.JANITOR and not p.moving and p.activity.begins_with("Mopping")
		if mopping:
			_draw_mop(p, ground, view, flip, tint)
		draw_set_transform(ground - Vector2(0, bob), tilt, Vector2(-1.0 if flip else 1.0, 1.0))
		var tex := _sprite(p, view)
		if tex:
			draw_texture_rect(tex, Rect2(-sz / 2.0, -sz * 0.93, sz, sz), false, tint)
		else:
			draw_circle(Vector2(0, -t * 0.4), t * 0.25, Defs.ROLES[p.role]["color"])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		if p.rogue:
			# Red alert marker above escaping D-Class
			var mk := c + Vector2(0, -t * 1.0)
			draw_circle(mk, t * 0.11, Color(0.8, 0.08, 0.06, 0.9))
			draw_rect(Rect2(mk + Vector2(-t * 0.015, -t * 0.07), Vector2(t * 0.03, t * 0.08)), Color.WHITE)
			draw_rect(Rect2(mk + Vector2(-t * 0.015, t * 0.03), Vector2(t * 0.03, t * 0.03)), Color.WHITE)
		if p == hovered:
			var rc: Color = Defs.ROLES[p.role]["color"]
			var g2 := c + Vector2(0, t * 0.2)
			draw_set_transform(g2, 0.0, Vector2(1.0, 0.45))
			draw_arc(Vector2.ZERO, t * 0.42, 0, TAU, 40, Color(0, 0, 0, 0.55), 5.0)
			draw_arc(Vector2.ZERO, t * 0.42, 0, TAU, 40, rc.lightened(0.2), 2.5)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			# Where they are heading
			if not p.path.is_empty():
				var pts := PackedVector2Array([c])
				for q in p.path:
					pts.append((Vector2(q) + Vector2(0.5, 0.5)) * t)
				draw_polyline(pts, Color(rc.r, rc.g, rc.b, 0.45), 2.0)
	for sh: Dictionary in _shots:
		if int(sh["level"]) != lvl:
			continue
		var a2 := clampf(float(sh["t"]) / 0.12, 0.0, 1.0)
		var from := Vector2(sh["from"]) * t + Vector2(0, -t * 0.35)
		var to := Vector2(sh["to"]) * t + Vector2(0, -t * 0.35)
		draw_line(from, to, Color(1.0, 0.85, 0.4, 0.8 * a2), 2.0)
		draw_circle(from + (to - from).normalized() * t * 0.3, t * 0.12 * a2, Color(1.0, 0.9, 0.5, 0.9 * a2))
