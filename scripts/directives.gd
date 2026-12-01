class_name Directives
extends Node
## O5 Directives: goals from the O5 Council, three open at a time, each paid out when met.
## Later directives stay classified until earlier ones are done.

signal changed

## stat: what is counted (see stat()); goal: how much of it is needed.
const LIST := [
	{"id": "rooms3", "title": "Open for Business", "stat": "rooms", "goal": 3, "reward": 3000,
		"desc": "Have 3 operational rooms."},
	{"id": "held1", "title": "First Specimen", "stat": "held", "goal": 1, "reward": 2000,
		"desc": "Receive your first anomaly. The Foundation sends one for every operational Containment Cell."},
	{"id": "guards3", "title": "Security First", "stat": "guards", "goal": 3, "reward": 2500,
		"desc": "Employ 3 Security Guards."},
	{"id": "doc1", "title": "Know Your Enemy", "stat": "documented", "goal": 1, "reward": 5000,
		"desc": "Fully document an anomaly (all four tests)."},
	{"id": "staff12", "title": "Staffed Up", "stat": "staff", "goal": 12, "reward": 3000,
		"desc": "Have 12 people on site."},
	{"id": "project1", "title": "Research Programme", "stat": "projects", "goal": 1, "reward": 4000,
		"desc": "Complete a facility research project."},
	{"id": "inspect1", "title": "Passing Grade", "stat": "inspections", "goal": 1, "reward": 4000,
		"desc": "Pass an Ethics Committee visit: no breach, no deaths and few concerns while they walk the site."},
	{"id": "rooms12", "title": "Growing Site", "stat": "rooms", "goal": 12, "reward": 6000,
		"desc": "Have 12 operational rooms."},
	{"id": "repel1", "title": "Hold the Line", "stat": "repelled", "goal": 1, "reward": 5000,
		"desc": "Have your own security drive a breached anomaly back into its cell, before the MTF arrive."},
	{"id": "clean3", "title": "Clean Record", "stat": "clean_days", "goal": 3, "reward": 8000,
		"desc": "Get through 3 days in a row with no breach and no deaths."},
	{"id": "held4", "title": "Containment Specialist", "stat": "held", "goal": 4, "reward": 8000,
		"desc": "Hold 4 anomalies at once."},
	{"id": "doc4", "title": "The Archive", "stat": "documented", "goal": 4, "reward": 15000,
		"desc": "Fully document 4 anomalies."},
	{"id": "staff30", "title": "Site Command", "stat": "staff", "goal": 30, "reward": 10000,
		"desc": "Have 30 people on site."},
	{"id": "keter", "title": "Keter Protocol", "stat": "keter", "goal": 1, "reward": 12000,
		"desc": "Fully document a Keter-class anomaly."},
]
const ACTIVE := 3

var game: Node
var done: Array = []
var clean_days := 0
var repelled := 0
var inspections := 0
var _breach_today := false
var _deaths_today := 0
var _check_t := 0.0


func to_dict() -> Dictionary:
	return {"done": done.duplicate(), "clean": clean_days, "repelled": repelled, "inspections": inspections,
		"breach_today": _breach_today, "deaths_today": _deaths_today}


func load_dict(d: Dictionary) -> void:
	done = d.get("done", []).duplicate()
	clean_days = int(d.get("clean", 0))
	repelled = int(d.get("repelled", 0))
	inspections = int(d.get("inspections", 0))
	_breach_today = bool(d.get("breach_today", false))
	_deaths_today = int(d.get("deaths_today", 0))
	changed.emit()


## The open directives: the first ACTIVE ones not done yet, in order.
func active() -> Array:
	var out: Array = []
	for dv: Dictionary in LIST:
		if not done.has(dv["id"]):
			out.append(dv)
			if out.size() >= ACTIVE:
				break
	return out


func stat(name: String) -> int:
	if game == null:
		return 0
	match name:
		"rooms":
			return game.operational_rooms()
		"held":
			return game.research.held.size()
		"staff":
			return game.staff.count()
		"guards":
			return game.staff.count(Defs.Role.GUARD)
		"documented", "keter":
			var n := 0
			for h: Dictionary in game.research.held:
				var a: Dictionary = Research.ANOMALIES[int(h["idx"])]
				if game.research.documented(String(a["id"])) and (name == "documented" or a["class"] == "Keter"):
					n += 1
			return n
		"projects":
			return game.research.done.size()
		"repelled":
			return repelled
		"clean_days":
			return clean_days
		"inspections":
			return inspections
	return 0


func progress(dv: Dictionary) -> int:
	return mini(stat(String(dv["stat"])), int(dv["goal"]))


## Pays out every open directive that is met. silent: mark them done without paying
## (used when a ready-made site starts with some of them already met).
func check(silent: bool = false) -> void:
	var any := true
	while any:
		any = false
		for dv: Dictionary in active():
			if progress(dv) >= int(dv["goal"]):
				done.append(dv["id"])
				any = true
				if not silent:
					game.money += int(dv["reward"])
					game.hud.set_money(game.money)
					game.hud.flash("O5 DIRECTIVE COMPLETE: %s  (+%s)" % [String(dv["title"]).to_upper(),
						UiStyle.format_money(int(dv["reward"]))], UiStyle.GOOD)
					_sound("chime")
					game._dirty = true
	changed.emit()


func on_breach() -> void:
	_breach_today = true


func on_death() -> void:
	_deaths_today += 1


func on_repelled() -> void:
	repelled += 1
	check()


func on_inspection_passed() -> void:
	inspections += 1
	check()


## Called at midnight before the day number goes up.
func on_day_end() -> void:
	if not _breach_today and _deaths_today == 0 and not game.containment.breach_active():
		clean_days += 1
	else:
		clean_days = 0
	_breach_today = false
	_deaths_today = 0
	check()


func _process(delta: float) -> void:
	_check_t -= delta
	if _check_t <= 0.0 and game:
		_check_t = 1.0
		check()


## The Audio autoload, looked up at run time (class scripts can't name autoloads in tests).
func _sound(what: String) -> void:
	var a := get_node_or_null("/root/Audio")
	if a:
		a.call(what)
