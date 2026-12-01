class_name SiteEvents
extends Node
## Things that happen to the site now and then, a few times a day:
##   brownout     generators lose half their output for a while; overloaded networks go dark
##   riot         a group of D-Class try to break out together
##   inspection   an O5 inspector is on site; no breach and no deaths until they leave = bonus,
##                otherwise a fine
##   surplus      another site sends over spare budget
##   food         bad batch in the cafeteria: staff get hungry all at once
##   transfer     a Researcher or Guard is transferred in from another site, free of charge

signal changed

const EVENTS := {
	"brownout": {"title": "Power Fluctuation", "weight": 3.0, "time": 45.0},
	"riot": {"title": "D-Class Unrest", "weight": 2.0},
	"inspection": {"title": "O5 Inspection", "weight": 2.0, "time": 75.0},
	"surplus": {"title": "Budget Surplus", "weight": 1.5},
	"food": {"title": "Cafeteria Incident", "weight": 1.5},
	"transfer": {"title": "Staff Transfer", "weight": 1.5},
}
const INSPECTION_BONUS := 3500
const INSPECTION_FINE := 2500
const FIRST_EVENT := 150.0                ## sim seconds before the first event
const GAP := Vector2(170.0, 320.0)        ## sim seconds between events

var game: Node
var next := FIRST_EVENT
## Running timed events: [{"id", "left", "failed"}]
var running: Array = []
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()


func to_dict() -> Dictionary:
	return {"next": next, "running": running.duplicate(true)}


func load_dict(d: Dictionary) -> void:
	next = float(d.get("next", FIRST_EVENT))
	running = []
	for r: Dictionary in d.get("running", []):
		if EVENTS.has(String(r.get("id", ""))):
			running.append({"id": String(r["id"]), "left": float(r.get("left", 0.0)), "failed": bool(r.get("failed", false))})
	_apply_power()
	changed.emit()


func is_running(id: String) -> bool:
	for r: Dictionary in running:
		if r["id"] == id:
			return true
	return false


## Seconds left on a running event (0 if not running).
func time_left(id: String) -> float:
	for r: Dictionary in running:
		if r["id"] == id:
			return float(r["left"])
	return 0.0


## Events that could happen right now.
func possible() -> Array:
	var out: Array = []
	for id: String in EVENTS:
		if is_running(id):
			continue
		match id:
			"brownout":
				if _generators() == 0:
					continue
			"riot":
				if game.staff.count(Defs.Role.DCLASS) < 3:
					continue
			"inspection":
				if game.day < 2 or game.operational_rooms() < 3:
					continue
			"food":
				if game.staff.count() - game.staff.count(Defs.Role.DCLASS) < 3:
					continue
			"transfer":
				if game.arrival_point(Defs.Role.RESEARCHER).is_empty():
					continue
		out.append(id)
	return out


func _generators() -> int:
	var n := 0
	for f: Facility in game.levels:
		for v in f.objects:
			if v == Defs.Obj.GENERATOR:
				n += 1
	return n


func _process(delta: float) -> void:
	if game == null:
		return
	delta *= float(game.sim_speed)
	if delta <= 0.0:
		return
	for r: Dictionary in running.duplicate():
		r["left"] = float(r["left"]) - delta
		if float(r["left"]) <= 0.0:
			running.erase(r)
			_finish(r)
	if not game.staff.random_events:
		return
	next -= delta
	if next <= 0.0:
		next = _rng.randf_range(GAP.x, GAP.y)
		var pool := possible()
		if not pool.is_empty():
			start(_pick(pool))


func _pick(pool: Array) -> String:
	var total := 0.0
	for id: String in pool:
		total += float(EVENTS[id]["weight"])
	var x := _rng.randf() * total
	for id: String in pool:
		x -= float(EVENTS[id]["weight"])
		if x <= 0.0:
			return id
	return pool[0]


## Starts an event now (also used by tests and the debug panel).
func start(id: String) -> void:
	var ev: Dictionary = EVENTS[id]
	if ev.has("time"):
		running.append({"id": id, "left": float(ev["time"]), "failed": false})
	match id:
		"brownout":
			_apply_power()
			_say("POWER FLUCTUATION: generator output halved for %d s. Overloaded networks will go dark." % int(ev["time"]), true)
		"riot":
			var n := mini(_rng.randi_range(2, 4), game.staff.count(Defs.Role.DCLASS))
			var pool: Array = game.staff.people.filter(func(p: Person) -> bool: return p.role == Defs.Role.DCLASS and not p.rogue)
			pool.shuffle()
			for i in mini(n, pool.size()):
				game.staff.go_rogue(pool[i])
			_say("D-CLASS UNREST: %d D-Class have rushed the guards and are trying to escape!" % mini(n, pool.size()), true)
		"inspection":
			_say("O5 INSPECTION: an inspector is on site for %d s. No breaches, no deaths: +%s. Otherwise a fine of %s." % [
				int(ev["time"]), UiStyle.format_money(INSPECTION_BONUS), UiStyle.format_money(INSPECTION_FINE)], false)
			if game.containment.breach_active():
				_fail_inspection("an anomaly is loose")
		"surplus":
			var amount := _rng.randi_range(3, 8) * 500
			game.money += amount
			game.hud.set_money(game.money)
			_say("BUDGET SURPLUS: Site-19 has passed on %s of unspent funds." % UiStyle.format_money(amount), false, true)
		"food":
			for p: Person in game.staff.people:
				if p.role != Defs.Role.DCLASS:
					p.hunger = minf(p.hunger, _rng.randf_range(0.05, 0.2))
			_say("CAFETERIA INCIDENT: a bad batch went out. Staff are starving and heading for food.", true)
		"transfer":
			var role: int = Defs.Role.RESEARCHER if _rng.randf() < 0.5 else Defs.Role.GUARD
			var at: Dictionary = game.arrival_point(role)
			var p: Person = game.staff.spawn(role, int(at["level"]), at["cell"]) if not at.is_empty() else null
			if p:
				_say("STAFF TRANSFER: %s %s has been transferred to the site (no hiring fee)." % [Defs.ROLES[role]["name"], p.name], false, true)
	changed.emit()


func _finish(r: Dictionary) -> void:
	match String(r["id"]):
		"brownout":
			_apply_power()
			_say("Generator output back to normal.", false, true)
		"inspection":
			if not bool(r["failed"]):
				game.money += INSPECTION_BONUS
				game.hud.set_money(game.money)
				_say("O5 INSPECTION PASSED. The inspector was impressed: +%s" % UiStyle.format_money(INSPECTION_BONUS), false, true)
				if game.directives:
					game.directives.on_inspection_passed()
	changed.emit()


## Breaches and deaths during an inspection fail it straight away.
func on_breach() -> void:
	_fail_inspection("a containment breach")


func on_death() -> void:
	_fail_inspection("a death on site")


func _fail_inspection(why: String) -> void:
	for r: Dictionary in running:
		if r["id"] == "inspection" and not bool(r["failed"]):
			r["failed"] = true
			r["left"] = minf(float(r["left"]), 3.0)
			game.money -= INSPECTION_FINE
			game.hud.set_money(game.money)
			_say("O5 INSPECTION FAILED: the inspector witnessed %s. Fine: -%s" % [why, UiStyle.format_money(INSPECTION_FINE)], true)


func _apply_power() -> void:
	var want := 0.5 if is_running("brownout") else 0.0
	if Defs.power_penalty != want:
		Defs.power_penalty = want
		if game and game.levels.size() > 0:
			game._after_change()


func _say(text: String, bad: bool, good: bool = false) -> void:
	game.hud.flash(text, UiStyle.DANGER if bad else (UiStyle.GOOD if good else UiStyle.ACCENT))
	if bad:
		game.hud.glitch(0.25)
		_sound("warn")
	elif good:
		_sound("chime")
	game._dirty = true


## The Audio autoload, looked up at run time (class scripts can't name autoloads in tests).
func _sound(what: String) -> void:
	var a := get_node_or_null("/root/Audio")
	if a:
		a.call(what)
