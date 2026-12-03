class_name MtfDispatch
extends Node2D
## Mobile Task Forces. When an anomaly breaches, the Foundation picks the task force that
## suits the situation; once their ETA runs out a squad arrives on site (by the personnel
## lift, or at the edge of the base), hunts the anomaly down, holds it and puts it back in
## its cell, then leaves. The site pays the unit's fee.
##
## Which unit comes:
##   - another breach is already under way          -> Nu-7 "Hammer Down" (heavy, slow, expensive)
##   - the anomaly isn't identified yet (< 2 tests)  -> Epsilon-11 "Nine-Tailed Fox"
##   - visual hazards (SCP-173, SCP-096)            -> Eta-10 "See No Evil"
##   - biological hazards (SCP-049)                 -> Beta-7 "Maz Hatters"
##   - SCP-106 (driven back with fire)              -> Epsilon-9 "Fire Eaters"
##   - anything else                                -> Epsilon-11

const UNITS := {
	"e11": {"name": "Epsilon-11", "nick": "Nine-Tailed Fox", "sprite": "mtf_e11", "eta": 70.0, "cost": 4000, "size": 4,
		"call": "Fox", "weapon": "rifle", "color": Color(0.45, 0.6, 0.95),
		"role": "Internal security. Sent for breaches nobody has identified yet, and anything without a specialist."},
	"eta10": {"name": "Eta-10", "nick": "See No Evil", "sprite": "mtf_eta10", "eta": 60.0, "cost": 4500, "size": 3,
		"call": "Blind", "weapon": "rifle", "color": Color(0.9, 0.9, 0.88),
		"role": "Blacked-out goggles: specialists for anomalies that are dangerous to look at (SCP-173, SCP-096)."},
	"b7": {"name": "Beta-7", "nick": "Maz Hatters", "sprite": "mtf_b7", "eta": 75.0, "cost": 4500, "size": 4,
		"call": "Hatter", "weapon": "rifle", "color": Color(0.9, 0.78, 0.2),
		"role": "Hazmat unit for biological and chemical hazards (SCP-049)."},
	"e9": {"name": "Epsilon-9", "nick": "Fire Eaters", "sprite": "mtf_e9", "eta": 80.0, "cost": 5000, "size": 4,
		"call": "Ember", "weapon": "flame", "color": Color(0.95, 0.5, 0.2),
		"role": "Incendiary unit. Drives SCP-106 back with fire."},
	"n7": {"name": "Nu-7", "nick": "Hammer Down", "sprite": "mtf_n7", "eta": 100.0, "cost": 9000, "size": 6,
		"call": "Hammer", "weapon": "rifle", "color": Color(0.55, 0.65, 0.35),
		"role": "Heavy military force. Called in when more than one anomaly is loose at once."},
}
const UNIT_ORDER := ["e11", "eta10", "b7", "e9", "n7"]
const SPECIALISTS := {"173": "eta10", "096": "eta10", "049": "b7", "106": "e9"}
const ENGAGE_RANGE := 3.0
const SUBDUE_TIME := 4.0     ## sim seconds of holding it down before it's back in its cell
const GIVE_UP := 120.0       ## if a squad can't reach it in this long, they deal with it off-screen

var game: Node
## {"slot", "unit", "members": [Person], "stage": "hunting"|"subduing"|"leaving", "t", "hold", "entry"}
var squads: Array = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 2


static func full_name(unit: String) -> String:
	var u: Dictionary = UNITS.get(unit, UNITS["e11"])
	return "MTF %s \"%s\"" % [u["name"], u["nick"]]


## The unit the Foundation sends for the anomaly in `slot`.
static func pick(cont: Containment, slot: int) -> String:
	for e: Dictionary in cont.entities:
		if not e.is_empty() and int(e["slot"]) != slot and e["state"] == "breach":
			return "n7"
	var game: Node = cont.game
	var held: Array = game.research.held
	if slot >= held.size() or (held[slot]["known"] as Array).size() < 2:
		return "e11"
	var e: Dictionary = cont.entities[slot]
	return SPECIALISTS.get(String(e["id"]), "e11")


func squad_for(slot: int) -> Dictionary:
	for s: Dictionary in squads:
		if int(s["slot"]) == slot:
			return s
	return {}


## Squad status for the info panel.
func status(slot: int) -> String:
	var s := squad_for(slot)
	if s.is_empty():
		return ""
	match String(s["stage"]):
		"subduing":
			return "SUBDUING"
		"leaving":
			return "LEAVING"
	return "ON SITE, HUNTING"


## Debug: a squad of `unit` appears at (level, cell) and stands by; it goes after the
## first breach that comes up. Returns the number of operatives placed.
func debug_squad(unit: String, level: int, cell: Vector2i) -> int:
	var u: Dictionary = UNITS.get(unit, UNITS["e11"])
	var members := _spawn_members(unit, {"level": level, "cell": cell}, "Standing by")
	if members.is_empty():
		return 0
	squads.append({"slot": -1, "unit": unit, "members": members, "stage": "standby", "t": 0.0,
		"hold": 0.0, "entry": {"level": level, "cell": cell}})
	game.hud.flash("%s standing by (%d operatives)." % [full_name(unit), members.size()], Color(u["color"]))
	return members.size()


func _spawn_members(unit: String, at: Dictionary, act: String) -> Array:
	var u: Dictionary = UNITS.get(unit, UNITS["e11"])
	var f: Facility = game.levels[int(at["level"])]
	var members: Array = []
	for k in int(u["size"]):
		var c: Vector2i = game.staff.nearest_walkable(f, at["cell"] + Vector2i(k % 3 - 1, k / 3), Defs.Role.MTF, 3)
		if c.x < 0:
			continue
		var p: Person = game.staff.spawn(Defs.Role.MTF, int(at["level"]), c)
		if p == null:
			continue
		p.visitor = true
		p.sprite = String(u["sprite"])
		p.name = "%s-%d (%s)" % [u["call"], k + 1, u["name"]]
		p.activity = act
		members.append(p)
	return members


## The squad arrives for the breach `e`. False if they can't get onto the site.
func deploy(e: Dictionary) -> bool:
	var unit := String(e.get("unit", "e11"))
	var u: Dictionary = UNITS.get(unit, UNITS["e11"])
	var at: Dictionary = game.arrival_point(Defs.Role.MTF)
	if at.is_empty():
		return false
	var f: Facility = game.levels[int(at["level"])]
	var members: Array = []
	for k in int(u["size"]):
		var c: Vector2i = game.staff.nearest_walkable(f, at["cell"] + Vector2i(k % 3 - 1, k / 3), Defs.Role.MTF, 3)
		if c.x < 0:
			continue
		var p: Person = game.staff.spawn(Defs.Role.MTF, int(at["level"]), c)
		if p == null:
			continue
		p.visitor = true
		p.sprite = String(u["sprite"])
		p.name = "%s-%d (%s)" % [u["call"], k + 1, u["name"]]
		p.activity = "Hunting %s" % game.research.display_name(int(e["slot"]))
		members.append(p)
	if members.is_empty():
		return false
	squads.append({"slot": int(e["slot"]), "unit": unit, "members": members, "stage": "hunting", "t": 0.0,
		"hold": 0.0, "entry": at})
	game.hud.flash("%s is on site." % full_name(unit), Color(u["color"]))
	return true


## Breach over (by them or by site security): the squad heads out.
func stand_down(slot: int) -> void:
	var s := squad_for(slot)
	if s.is_empty():
		return
	s["stage"] = "leaving"
	s["t"] = 0.0
	for p: Person in s["members"]:
		p.path.clear()
		p.activity = "Leaving the site"


func clear() -> void:
	for s: Dictionary in squads:
		for p: Person in s["members"]:
			if game.staff.people.has(p):
				game.staff.remove(p)
	squads.clear()


func _process(delta: float) -> void:
	if game == null:
		return
	var sd := delta * float(game.sim_speed)
	if sd > 0.0:
		for s: Dictionary in squads.duplicate():
			s["members"] = (s["members"] as Array).filter(func(p: Person) -> bool: return game.staff.people.has(p))
			if (s["members"] as Array).is_empty():
				squads.erase(s)
				continue
			_update(s, sd)
	queue_redraw()


func _update(s: Dictionary, sd: float) -> void:
	s["t"] = float(s["t"]) + sd
	var cont: Containment = game.containment
	var slot := int(s["slot"])
	if String(s["stage"]) == "standby":
		# placed by debug: wait for a breach, then go after it
		for e: Dictionary in cont.entities:
			if not e.is_empty() and e["state"] == "breach":
				s["slot"] = int(e["slot"])
				s["stage"] = "hunting"
				e["squad"] = true
				break
		if String(s["stage"]) == "standby":
			for p: Person in s["members"]:
				if p.path.is_empty():
					p.activity = "Standing by"
			return
		slot = int(s["slot"])
	if String(s["stage"]) == "leaving":
		var entry: Dictionary = s["entry"]
		var gone := true
		for p: Person in s["members"]:
			if _go(p, int(entry["level"]), entry["cell"], "Leaving the site") > 1.5 and float(s["t"]) < 60.0:
				gone = false
			else:
				game.staff.remove(p)
		if gone:
			for p: Person in s["members"]:
				if game.staff.people.has(p):
					game.staff.remove(p)
			squads.erase(s)
		return
	if slot >= cont.entities.size() or (cont.entities[slot] as Dictionary).is_empty() \
			or cont.entities[slot]["state"] != "breach":
		stand_down(slot)
		return
	var e: Dictionary = cont.entities[slot]
	var target := Vector2i(floori(e["pos"].x), floori(e["pos"].y))
	var level := int(e["level"])
	var close := 0
	for p: Person in s["members"]:
		if p.is_downed():
			continue
		var d := _go(p, level, target, "Hunting %s" % game.research.display_name(slot), ENGAGE_RANGE * 0.6)
		if d <= ENGAGE_RANGE:
			close += 1
			_fire(s, p, e, sd)
	if close > 0:
		# Held down while they work: it can't move or attack
		s["stage"] = "subduing"
		e["stun"] = maxf(float(e.get("stun", 0.0)), 0.4)
		s["hold"] = float(s["hold"]) + sd * minf(close, 3)
		for p: Person in s["members"]:
			if p.level == level and p.pos.distance_to(e["pos"]) <= ENGAGE_RANGE:
				p.path.clear()
				p.activity = "Subduing %s" % game.research.display_name(slot)
		if float(s["hold"]) >= SUBDUE_TIME * 2.0:
			cont.recontain(slot, true)
	else:
		s["stage"] = "hunting"
	if float(s["t"]) > GIVE_UP and cont.entities[slot]["state"] == "breach":
		cont.recontain(slot, true)


## Walks p toward (level, cell), taking the personnel lift between levels.
## Returns the remaining distance on that level (INF while on another level).
func _go(p: Person, level: int, cell: Vector2i, act: String, near: float = 0.0) -> float:
	if p.level != level:
		var lc := _lift_cell()
		if lc.x < 0:
			return INF
		if p.cell().distance_to(lc) <= 1.5:
			var dest: Facility = game.levels[level]
			var q: Vector2i = game.staff.nearest_walkable(dest, lc, p.role, 3)
			if q.x >= 0:
				p.level = level
				p.pos = Vector2(q) + Vector2(0.5, 0.5)
				p.path.clear()
		elif p.path.is_empty():
			_send(p, lc, "Taking the lift")
		return INF
	var d := p.pos.distance_to(Vector2(cell) + Vector2(0.5, 0.5))
	if d > maxf(near, 1.0):
		# Re-route now and then: the anomaly moves
		var stale := not p.path.is_empty() and (p.path.back() as Vector2i).distance_to(cell) > 2.0
		if p.path.is_empty() or stale:
			_send(p, cell, act)
	return d


func _send(p: Person, cell: Vector2i, act: String) -> void:
	var path: Array[Vector2i] = game.staff.find_path(p, cell)
	if path.is_empty():
		# Get as close as possible: try the neighbours
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			path = game.staff.find_path(p, cell + d)
			if not path.is_empty():
				break
	p.path = path
	p.activity = act


func _lift_cell() -> Vector2i:
	var f: Facility = game.levels[0]
	for i in f.lifts.size():
		if int(f.lifts[i]) == Defs.LIFT_PERSONNEL and f.personnel_lift_ok:
			return Vector2i(i % f.width, i / f.width)
	return Vector2i(-1, -1)


## Shooting (or burning) at the anomaly while they hold it.
func _fire(s: Dictionary, p: Person, e: Dictionary, sd: float) -> void:
	p.shoot_cd -= sd
	if p.shoot_cd > 0.0:
		return
	var u: Dictionary = UNITS.get(String(s["unit"]), UNITS["e11"])
	if u["weapon"] == "flame":
		p.shoot_cd = 0.12
		return       # drawn as a continuous jet in _draw
	p.shoot_cd = _rng.randf_range(0.35, 0.7)
	game.staff._shots.append({"level": p.level, "from": p.pos, "to": Vector2(e["pos"]) + Vector2(
		_rng.randf_range(-0.2, 0.2), _rng.randf_range(-0.3, 0.1)), "t": 0.1})


func _draw() -> void:
	if game == null:
		return
	var t := float(Defs.TILE)
	var lvl: int = game.level
	var now := Time.get_ticks_msec() / 1000.0
	var cont: Containment = game.containment
	for s: Dictionary in squads:
		var u: Dictionary = UNITS.get(String(s["unit"]), UNITS["e11"])
		var slot := int(s["slot"])
		if String(s["stage"]) != "subduing" or slot >= cont.entities.size():
			continue
		var e: Dictionary = cont.entities[slot]
		if e.is_empty() or int(e["level"]) != lvl:
			continue
		var ep: Vector2 = (Vector2(e["pos"]) - Vector2(0, 0.5)) * t
		# Ring of the unit's colour around what they are holding
		var col: Color = u["color"]
		draw_arc(ep + Vector2(0, t * 0.5), t * 0.75, 0, TAU, 40, Color(col.r, col.g, col.b, 0.7), 2.5)
		var prog := clampf(float(s["hold"]) / (SUBDUE_TIME * 2.0), 0.0, 1.0)
		draw_arc(ep - Vector2(0, t * 1.2), t * 0.28, -PI / 2.0, -PI / 2.0 + TAU * prog, 24, col, 4.0)
		if u["weapon"] != "flame":
			continue
		for p: Person in s["members"]:
			if p.level != lvl or p.pos.distance_to(e["pos"]) > ENGAGE_RANGE:
				continue
			# Flame jet: overlapping puffs from the nozzle to the target, flickering
			var a := (p.pos - Vector2(0, 0.35)) * t
			var dir := ep - a
			for k in 12:
				var u2 := fmod(float(k) / 12.0 + now * 2.2, 1.0)
				var c := a + dir * u2 + dir.orthogonal().normalized() * sin(now * 17.0 + k) * t * 0.08 * u2
				var r := t * (0.08 + 0.22 * u2)
				draw_circle(c, r, Color(1.0, lerpf(0.85, 0.35, u2), 0.15, 0.55 * (1.0 - u2 * 0.6)))
