class_name EthicsVisit
extends Node2D
## A visit from the Ethics Committee. A helicopter lands on open ground on the surface,
## three committee members get out and walk the site: offices and labs, the D-Class
## cells, the medical bay, down the personnel lift to the sublevels and back. Then they
## fly off and file their report.
##
## The visit fails outright on a breach or a death while they're on site. Otherwise
## they note concerns as they go: D-Class cells without a cot or toilet, injured people
## nobody is treating, rooms that don't work, filthy floors. Few concerns: a bonus.
## Too many: a fine.

signal finished(passed: bool)

const BONUS := 3500
const FINE := 2500
const CONCERN_PENALTY := 600
const MAX_CONCERNS := 3
const FLY_TIME := 5.0
const MAX_TIME := 220.0
const PAD := 4                 ## the helicopter needs a clear PAD x PAD patch

var game: Node
## "" (no visit), "inbound", "visiting", "returning", "outbound"
var stage := ""
var pad := Vector2i(-1, -1)
var members: Array[Person] = []
var concerns: PackedStringArray = []
var failed_reason := ""
var _route: Array = []         ## [{"level", "cell", "what"}]
var _leg := 0
var _t := 0.0
var _total := 0.0
var _rotor := 0.0
var _spin := 0.0               ## rotor speed 0-1
var _seen := {}
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()
	z_index = 5


func active() -> bool:
	return stage != ""


func stage_text() -> String:
	match stage:
		"inbound":
			return "helicopter inbound"
		"visiting":
			var w: String = _route[_leg]["what"] if _leg < _route.size() else "the site"
			return "inspecting %s" % w
		"returning":
			return "heading back to the helicopter"
		"outbound":
			return "leaving"
	return ""


# ---------------------------------------------------------------- start

## Starts a visit. Returns false if there's nowhere to land.
func begin() -> bool:
	if active():
		return false
	pad = _find_pad()
	if pad.x < 0:
		return false
	stage = "inbound"
	_t = 0.0
	_total = 0.0
	_spin = 1.0
	concerns = []
	failed_reason = ""
	members.clear()
	_seen.clear()
	return true


## Clear open patch on the surface, as close to the personnel lift (or the middle) as possible.
func _find_pad() -> Vector2i:
	var f: Facility = game.levels[0]
	var target := Vector2i(f.width / 2, f.height / 2)
	for i in f.lifts.size():
		if int(f.lifts[i]) == Defs.LIFT_PERSONNEL:
			target = Vector2i(i % f.width, i / f.width)
			break
	var best := Vector2i(-1, -1)
	var bd := INF
	for y in range(2, f.height - PAD - 2):
		for x in range(2, f.width - PAD - 2):
			var a := Vector2i(x, y)
			var d := Vector2(a - target).length_squared()
			if d >= bd or not _clear(f, a):
				continue
			best = a
			bd = d
	return best


func _clear(f: Facility, a: Vector2i) -> bool:
	for dy in PAD:
		for dx in PAD:
			var c := a + Vector2i(dx, dy)
			var i := f.idx(c)
			if f.is_blocked(c) or f.walls[i] != 0 or f.doors[i] != 0 or f.lifts[i] != 0 or f.objects[i] != 0 \
					or f.furniture[i] != 0 or f.room_at[i] >= 0 and not _is_outdoors(f, c):
				return false
	# Somewhere a person can walk to
	return game.staff.walkable(f, a + Vector2i(PAD / 2, PAD), Defs.Role.ETHICS)


func _is_outdoors(f: Facility, c: Vector2i) -> bool:
	var room := f.room_for_cell(c)
	return room.is_empty() or int(room["zone"]) == Defs.Zone.CORRIDOR


func pad_center() -> Vector2:
	return (Vector2(pad) + Vector2(PAD, PAD) * 0.5) * float(Defs.TILE)


## Rooms worth a look, surface first, then each sublevel, then back to the helicopter.
func _plan_route() -> void:
	_route = []
	var want := [Defs.Zone.DCLASS, Defs.Zone.MEDICAL, Defs.Zone.CONTAINMENT, Defs.Zone.LAB, Defs.Zone.OFFICE,
		Defs.Zone.SECURITY, Defs.Zone.QUARTERS, Defs.Zone.WORKSHOP]
	for li in game.levels.size():
		var f: Facility = game.levels[li]
		var picks: Array = []
		for room: Dictionary in f.rooms:
			if want.has(int(room["zone"])):
				picks.append(room)
		picks.shuffle()
		picks.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return want.find(int(a["zone"])) < want.find(int(b["zone"])))
		var n := 0
		for room: Dictionary in picks:
			if n >= 3:
				break
			var cell := _look_spot(f, room)
			if cell.x < 0:
				continue
			_route.append({"level": li, "cell": cell, "what": String(Defs.ZONES[room["zone"]]["name"]).to_lower(), "room": room})
			n += 1
	# Lower levels are only reachable through the personnel lift
	_route = _route.filter(func(r: Dictionary) -> bool: return int(r["level"]) == 0 or _lift_cell().x >= 0)
	_route.append({"level": 0, "cell": pad + Vector2i(PAD / 2, PAD), "what": "the helicopter", "home": true})


## A walkable spot inside or just outside the room where they can see in.
func _look_spot(f: Facility, room: Dictionary) -> Vector2i:
	var cells: Array = room["cells"]
	if cells.is_empty():
		return Vector2i(-1, -1)
	var lift := _lift_cell()
	for c: Vector2i in cells:
		if game.staff.walkable(f, c, Defs.Role.ETHICS) and f.doors[f.idx(c)] == 0:
			return c
	# Containment cells: stand at the door
	for c: Vector2i in cells:
		for d: Vector2i in [Vector2i.DOWN, Vector2i.UP, Vector2i.LEFT, Vector2i.RIGHT]:
			var q: Vector2i = c + d * 2
			if f.in_bounds(q) and game.staff.walkable(f, q, Defs.Role.ETHICS) and f.doors[f.idx(q)] == 0:
				return q
	return Vector2i(-1, -1) if lift.x < 0 else Vector2i(-1, -1)


## The personnel lift tile everyone uses to change level.
func _lift_cell() -> Vector2i:
	var f: Facility = game.levels[0]
	for i in f.lifts.size():
		if int(f.lifts[i]) == Defs.LIFT_PERSONNEL and f.personnel_lift_ok:
			return Vector2i(i % f.width, i / f.width)
	return Vector2i(-1, -1)


func _land() -> void:
	var f: Facility = game.levels[0]
	var names := ["Adeyemi", "Halvorsen", "Marchetti", "Okonkwo", "Lindgren", "Takahashi", "Duval", "Moreno"]
	names.shuffle()
	for k in 3:
		var c := pad + Vector2i(PAD / 2 - 1 + k, PAD)
		var p: Person = game.staff.spawn(Defs.Role.ETHICS, 0, c)
		if p == null:
			continue
		p.visitor = true
		p.name = "%s (Ethics)" % names[k]
		p.wait = 0.0
		members.append(p)
	if members.is_empty():
		_leave("couldn't get off the helicopter")
		return
	_plan_route()
	_leg = 0
	stage = "visiting"
	game.hud.flash("ETHICS COMMITTEE: the delegation has landed and is starting its inspection.", UiStyle.ACCENT)


# ---------------------------------------------------------------- walking the route

func _process(delta: float) -> void:
	if game == null:
		return
	var sd := delta * float(game.sim_speed)
	_rotor += delta * 40.0 * _spin
	if stage == "":
		return
	_t += sd
	_total += sd
	members = members.filter(func(p: Person) -> bool: return game.staff.people.has(p))
	match stage:
		"inbound":
			if _t >= FLY_TIME:
				_t = 0.0
				_spin = 0.6
				_land()
		"visiting", "returning":
			if members.is_empty():
				_leave("")
				return
			if _total > MAX_TIME and stage == "visiting":
				_head_home()
			_walk(sd)
		"outbound":
			_spin = 1.0
			if _t >= FLY_TIME:
				stage = ""
				_report()
	queue_redraw()


func _head_home() -> void:
	stage = "returning"
	_leg = _route.size() - 1


## Moves the group along the route. Each stop: walk there, look around for a few seconds.
func _walk(_sd: float) -> void:
	if _leg >= _route.size():
		_board()
		return
	var stop: Dictionary = _route[_leg]
	var all_there := true
	for k in members.size():
		var p: Person = members[k]
		if p.is_downed():
			continue
		# Change level by the personnel lift
		if p.level != int(stop["level"]):
			var lc := _lift_cell()
			if lc.x < 0:
				_leg += 1
				return
			if p.cell().distance_to(lc) <= 1.5:
				var dest: Facility = game.levels[int(stop["level"])]
				var q: Vector2i = game.staff.nearest_walkable(dest, lc, p.role, 3)
				if q.x >= 0:
					p.level = int(stop["level"])
					p.pos = Vector2(q) + Vector2(0.5, 0.5)
					p.path.clear()
			elif p.path.is_empty() and p.wait <= 0.0:
				_send(p, lc, "Taking the lift")
			all_there = false
			continue
		var target: Vector2i = stop["cell"] + Vector2i(k - 1, 0)
		var f: Facility = game.levels[p.level]
		if not game.staff.walkable(f, target, p.role):
			target = stop["cell"]
		if p.cell().distance_to(target) > 1.5:
			all_there = false
			if p.path.is_empty() and p.wait <= 0.0:
				if not _send(p, target, "Walking to %s" % stop["what"]):
					# Can't get there: skip this stop
					_leg += 1
					return
	if not all_there:
		return
	if stop.get("home", false):
		_board()
		return
	# Everyone's there: look around for a while, then move on
	if not _seen.has(_leg):
		_seen[_leg] = _total
		for p in members:
			p.activity = "Inspecting %s" % stop["what"]
			p.wait = 5.0
		_observe(stop)
	elif _total - float(_seen[_leg]) > 5.0:
		_leg += 1
		if _leg >= _route.size() - 1:
			stage = "returning"


func _send(p: Person, cell: Vector2i, act: String) -> bool:
	var path: Array[Vector2i] = game.staff.find_path(p, cell)
	if path.is_empty() and p.cell() != cell:
		return false
	p.path = path
	p.activity = act
	return true


## Notes anything the committee won't like at a stop.
func _observe(stop: Dictionary) -> void:
	var li := int(stop["level"])
	var f: Facility = game.levels[li]
	var room: Dictionary = stop.get("room", {})
	if room.is_empty():
		return
	var zone := int(room["zone"])
	if not (room["issues"] as Array).is_empty():
		_concern("a %s that doesn't meet standards" % stop["what"])
	if zone == Defs.Zone.DCLASS:
		var bed := false
		var toilet := false
		for c: Vector2i in room["cells"]:
			var fv := int(f.furniture[f.idx(c)])
			if fv != 0 and fv != Defs.FURN_PART:
				bed = bed or Defs.furn_id(fv) == Defs.Furn.BED
				toilet = toilet or Defs.furn_id(fv) == Defs.Furn.TOILET
		if not toilet:
			_concern("D-Class cells without toilets")
	# Hurt people nobody is looking after, anywhere on this level
	for q: Person in game.staff.people:
		if q.level == li and not q.visitor and Medical.needs_treatment(q) and (q.is_downed() or Medical.bleeding(q) > 0.0):
			_concern("injured %s left untreated" % ("D-Class" if q.role == Defs.Role.DCLASS else "staff"))
			break
	var d: Dictionary = game.staff.dirt.get(li, {})
	var filthy := 0
	for c: Vector2i in room["cells"]:
		if float(d.get(f.idx(c), 0.0)) > 0.6:
			filthy += 1
	if filthy * 3 > (room["cells"] as Array).size():
		_concern("filthy floors")


func _concern(text: String) -> void:
	if concerns.has(text):
		return
	concerns.append(text)
	game.hud.flash("Ethics Committee notes: %s" % text, Color(0.95, 0.75, 0.3))


## A breach or a death while they're here.
func fail(reason: String) -> void:
	if not active() or failed_reason != "" or stage == "outbound":
		return
	failed_reason = reason
	game.hud.flash("ETHICS COMMITTEE: the inspection is over after %s. The delegation is leaving." % reason, UiStyle.DANGER)
	if stage == "inbound":
		stage = ""
		_report()
	elif stage == "visiting":
		_head_home()


func _board() -> void:
	for p in members:
		game.staff.remove(p)
	members.clear()
	_leave("")


func _leave(_why: String) -> void:
	for p in members:
		if game.staff.people.has(p):
			game.staff.remove(p)
	members.clear()
	stage = "outbound"
	_t = 0.0


func _report() -> void:
	var passed := failed_reason == "" and concerns.size() <= MAX_CONCERNS
	if passed:
		var bonus := maxi(BONUS - concerns.size() * CONCERN_PENALTY, 500)
		game.money += bonus
		game.hud.set_money(game.money)
		var notes := "no concerns" if concerns.is_empty() else "concerns: %s" % ", ".join(concerns)
		game.hud.flash("ETHICS COMMITTEE REPORT: PASSED (+%s). %s" % [UiStyle.format_money(bonus), notes.capitalize() if concerns.is_empty() else notes], UiStyle.GOOD)
	else:
		game.money -= FINE
		game.hud.set_money(game.money)
		var why := failed_reason if failed_reason != "" else ", ".join(concerns)
		game.hud.flash("ETHICS COMMITTEE REPORT: FAILED (-%s): %s" % [UiStyle.format_money(FINE), why], UiStyle.DANGER)
	finished.emit(passed)


# ---------------------------------------------------------------- the helicopter

func _draw() -> void:
	if stage == "" or game.level != 0:
		return
	var t := float(Defs.TILE)
	var land := pad_center()
	var height := 0.0          # 0 on the ground, 1 at cruising height
	var pos := land
	var heading := -0.35
	match stage:
		"inbound":
			var k := clampf(_t / FLY_TIME, 0.0, 1.0)
			var e := 1.0 - pow(1.0 - k, 3.0)
			pos = land + Vector2(-t * 40.0, -t * 26.0) * (1.0 - e)
			height = 1.0 - smoothstep(0.55, 1.0, k)
		"outbound":
			var k := clampf(_t / FLY_TIME, 0.0, 1.0)
			var e := k * k
			pos = land + Vector2(t * 44.0, -t * 30.0) * e
			height = smoothstep(0.0, 0.35, k)
			heading = 0.55
	_draw_heli(pos, height, heading, t)


const HELI_SIZE := 6.4         ## tiles across the helicopter sprite (rotor mast in the middle)
const BLADE_SPAN := 2.4        ## tiles the rotor blade sprite covers (hub at its left edge)
const BLADE_LEN := 2.22        ## tiles from the hub to the blade tip in that sprite
static var _heli_tex: Texture2D
static var _blade_tex: Texture2D


func _draw_heli(at: Vector2, height: float, heading: float, t: float) -> void:
	if _heli_tex == null and ResourceLoader.exists("res://assets/fx/helicopter.png"):
		_heli_tex = load("res://assets/fx/helicopter.png")
		_blade_tex = load("res://assets/fx/rotor_blade.png") if ResourceLoader.exists("res://assets/fx/rotor_blade.png") else null
	var sc := 1.0 + height * 0.3
	var sz := HELI_SIZE * t
	# Shadow on the ground: further off and fainter the higher it is
	var sh := at + Vector2(t * 0.7, t * 1.0) * (0.3 + height * 3.0)
	var sha := 0.4 * (1.0 - height * 0.5)
	var shx := Transform2D(heading, Vector2(sc, sc) * (1.0 - height * 0.15), 0.0, sh)
	draw_set_transform_matrix(shx)
	if _heli_tex:
		draw_texture_rect(_heli_tex, Rect2(-Vector2(sz, sz) / 2.0, Vector2(sz, sz)), false, Color(0, 0, 0, sha))
	_draw_rotor(shx, t, true, sha)
	# The machine itself
	var body := Transform2D(heading, Vector2(sc, sc), 0.0, at - Vector2(0, height * t * 1.5))
	draw_set_transform_matrix(body)
	if _heli_tex:
		draw_texture_rect(_heli_tex, Rect2(-Vector2(sz, sz) / 2.0, Vector2(sz, sz)), false)
	_draw_rotor(body, t, false, 1.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Main rotor (four rendered blades, smeared into a disc when spinning fast) and tail rotor.
func _draw_rotor(base: Transform2D, t: float, shadow: bool, alpha: float) -> void:
	var blur := clampf(_spin, 0.0, 1.0)
	var r := t * 2.55
	draw_set_transform_matrix(base)
	if blur > 0.1:
		for k in 4:
			draw_circle(Vector2.ZERO, r * (1.0 - k * 0.22), Color(0, 0, 0, 0.07 * blur * alpha) if shadow else Color(0.08, 0.09, 0.1, 0.08 * blur))
		if not shadow:
			draw_arc(Vector2.ZERO, r * 0.97, 0, TAU, 64, Color(0.85, 0.85, 0.8, 0.14 * blur), 2.0, true)
	var span := r * BLADE_SPAN / BLADE_LEN
	for k in 4:
		var a := _rotor + k * PI * 0.5
		for s in (4 if blur > 0.3 else 1):
			var fade := (1.0 - 0.5 * blur) / (1.0 + s * 1.2)
			draw_set_transform_matrix(base * Transform2D(a - s * 0.07 * blur, Vector2.ZERO))
			if _blade_tex:
				draw_texture_rect(_blade_tex, Rect2(0, -span / 2.0, span, span), false,
					Color(0, 0, 0, alpha * fade * 0.8) if shadow else Color(1, 1, 1, fade))
			else:
				draw_rect(Rect2(0, -t * 0.1, r, t * 0.2), Color(0.1, 0.1, 0.11, fade))
	draw_set_transform_matrix(base)
	if not shadow:
		draw_circle(Vector2.ZERO, t * 0.17, Color(0.14, 0.14, 0.15))
		draw_circle(Vector2.ZERO, t * 0.07, Color(0.5, 0.5, 0.52))
		# Tail rotor on the left of the fin
		var tr := Vector2(-2.98, -0.1) * t
		draw_circle(tr, t * 0.4, Color(0.1, 0.1, 0.11, 0.2 * blur))
		for k in 2:
			var d := Vector2.from_angle(_rotor * 2.3 + k * PI * 0.5) * t * 0.4
			draw_line(tr - d, tr + d, Color(0.08, 0.08, 0.09, 0.9 - 0.6 * blur), 2.5)
