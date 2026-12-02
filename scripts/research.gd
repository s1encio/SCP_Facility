class_name Research
extends Node
## Anomaly research and facility research.
##
## SCP research: the Foundation delivers unknown anomalies when the site has
## operational containment cells. Researchers run tests on them; each test type
## uncovers one part of the file. Exposure tests need a D-Class and can go badly.
##
## Facility research: a tree of projects that improve or unlock things in the facility.
## Click one and it is researched over time; no staff needed.
##
## Anomaly summaries are paraphrased from the SCP Wiki (CC BY-SA 3.0).

signal changed
signal notify(text: String, color: Color)

enum Test { OBSERVE, MATERIAL, EXPOSURE, INTERVIEW }

const TESTS := {
	Test.OBSERVE: {"name": "Observation", "time": 35.0, "dclass": false,
		"desc": "Watch the object through cameras and log its behaviour."},
	Test.MATERIAL: {"name": "Material Analysis", "time": 45.0, "dclass": false,
		"desc": "Take samples and run them through the lab."},
	Test.EXPOSURE: {"name": "D-Class Exposure", "time": 30.0, "dclass": true,
		"desc": "Send a D-Class in and record what happens. Risky."},
	Test.INTERVIEW: {"name": "Interview", "time": 40.0, "dclass": false,
		"desc": "Attempt to communicate with the anomaly."},
}
const TEST_ORDER := [Test.OBSERVE, Test.MATERIAL, Test.EXPOSURE, Test.INTERVIEW]

## lethal: exposure kills the D-Class. panic: chance the D-Class goes rogue afterwards.
const ANOMALIES := [
	{"id": "173", "name": "The Sculpture", "class": "Euclid", "lethal": true, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Concrete statue with crude spray-painted features. It never moves while anyone is looking at it.",
			Test.MATERIAL: "Concrete and rebar. The floor of its cell keeps collecting a mix of blood and faeces of unknown origin.",
			Test.EXPOSURE: "The moment the D-Class blinked, the statue was behind them and their neck was broken.",
			Test.INTERVIEW: "No response. Not sentient in any way we can measure, but clearly hostile.",
		},
		"containment": "Locked container; three staff at a time, at least two keeping eye contact and announcing every blink."},
	{"id": "106", "name": "The Old Man", "class": "Keter", "lethal": true, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Humanoid that looks badly decayed. Walks through solid walls, leaving a black corrosive residue.",
			Test.MATERIAL: "The residue rots any material it touches. Only layered, suspended containment slows it down.",
			Test.EXPOSURE: "The D-Class was dragged through the floor into a 'pocket dimension'. Not recovered.",
			Test.INTERVIEW: "It only laughs. Appears to enjoy hunting prey for days.",
		},
		"containment": "Requires a special containment box: layered shielding, suspended so it touches no surface."},
	{"id": "096", "name": "The Shy Guy", "class": "Euclid", "lethal": true, "panic": 0.3,
		"facts": {
			Test.OBSERVE: "Very thin, pale humanoid, about 2.4 m tall. Spends most of its time crying in a corner.",
			Test.MATERIAL: "No samples obtained; its skin shows almost no pigment.",
			Test.EXPOSURE: "The D-Class glimpsed its face on a monitor. It screamed, ran to them and tore them apart.",
			Test.INTERVIEW: "Only sobbing. Do not show it pictures, not even photos.",
		},
		"containment": "Airtight steel cube, no cameras inside. Never allow anyone to see its face."},
	{"id": "049", "name": "The Plague Doctor", "class": "Euclid", "lethal": true, "panic": 0.2,
		"facts": {
			Test.OBSERVE: "Humanoid in the robes and beaked mask of a medieval plague doctor.",
			Test.MATERIAL: "The 'mask' appears to be part of its body. Carries a black bag of surgical tools.",
			Test.EXPOSURE: "A touch killed the D-Class. It then 'operated' and the body got up again.",
			Test.INTERVIEW: "Polite and articulate. Claims it is curing 'the Pestilence' in everyone it meets.",
		},
		"containment": "Standard humanoid cell; armed guards at all times. Talk to it through glass."},
	{"id": "914", "name": "The Clockworks", "class": "Safe", "lethal": false, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Huge machine of gears, pulleys and springs: an intake booth, an output booth and a dial.",
			Test.MATERIAL: "Dial settings: Rough, Coarse, 1:1, Fine, Very Fine. It 'refines' what goes in.",
			Test.EXPOSURE: "D-Class sent through on 'Very Fine'. What came out was not human anymore. Living tests suspended.",
			Test.INTERVIEW: "No response. It is a machine.",
		},
		"containment": "Locked room; experiments only with approval."},
	{"id": "131", "name": "The Eye Pods", "class": "Safe", "lethal": false, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Two small teardrop creatures with one big eye each, rolling about on a wheel-like base.",
			Test.MATERIAL: "Soft, warm and harmless. They follow people they like.",
			Test.EXPOSURE: "They followed the D-Class around and kept watch over them. No harm done.",
			Test.INTERVIEW: "Answers with happy chirps. Very friendly.",
		},
		"containment": "Small room with toys; they may visit staff under supervision."},
	{"id": "999", "name": "The Tickle Monster", "class": "Safe", "lethal": false, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Large orange gelatinous blob. Moves slowly toward the nearest person.",
			Test.MATERIAL: "Smells of whatever the observer likes most. Its gel improves mood.",
			Test.EXPOSURE: "It 'tickled' the D-Class, who laughed for minutes and left in a great mood.",
			Test.INTERVIEW: "Wiggles happily. Seems to want to make everyone laugh.",
		},
		"containment": "Pen with a soft floor. Popular with staff."},
	{"id": "500", "name": "Panacea", "class": "Safe", "lethal": false, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "Small container of red pills.",
			Test.MATERIAL: "Each pill cures any disease within about two hours. Cannot be reproduced.",
			Test.EXPOSURE: "A sick D-Class took one pill and was cured completely.",
			Test.INTERVIEW: "Not sentient.",
		},
		"containment": "Locked safe; use requires O5 approval."},
	{"id": "529", "name": "Josie the Half-Cat", "class": "Safe", "lethal": false, "panic": 0.0,
		"facts": {
			Test.OBSERVE: "A grey tabby cat whose back half simply is not there. It walks about as if nothing were missing.",
			Test.MATERIAL: "The front half is an ordinary healthy cat. Where the rest should be there is nothing to see or touch, and no wound.",
			Test.EXPOSURE: "It purred and climbed into the D-Class's lap. No harm done.",
			Test.INTERVIEW: "Meows. Likes being petted and chasing string.",
		},
		"containment": "Ordinary pet enclosure with a litter box, bed and toys. Staff may visit."},
]

## Facility research tree. Pick a project and it is researched over time (sim seconds);
## no staff needed. after: projects that must be finished first (any branch). needs: an
## anomaly that must be fully documented. col/lane: where the node sits in the tree view
## (column = tier, lane = row inside its branch). unlocks: things it adds to the build menu.
const BRANCHES := ["Power", "Engineering", "Security", "Medical", "Containment", "Facilities"]
const BRANCH_COLORS := {
	"Power": Color(0.95, 0.75, 0.25), "Engineering": Color(0.95, 0.55, 0.2), "Security": Color(0.45, 0.6, 0.95),
	"Medical": Color(0.4, 0.85, 0.75), "Containment": Color(0.9, 0.35, 0.3), "Facilities": Color(0.65, 0.8, 0.45),
}
const PROJECTS := [
	# ---- Power
	{"id": "generators", "name": "High-Output Generators", "branch": "Power", "col": 0, "lane": 0, "time": 60.0,
		"after": [], "desc": "Retuned diesel generators: +50% power output."},
	{"id": "megagen", "name": "Mega Generator", "branch": "Power", "col": 1, "lane": 0, "time": 120.0,
		"after": ["generators"], "unlocks": "Mega Generator (Power tool)",
		"desc": "Unlocks the 3x3 Mega Generator: three times the output of a diesel generator."},
	{"id": "surge", "name": "Surge Protection", "branch": "Power", "col": 2, "lane": 0, "time": 90.0,
		"after": ["megagen"], "desc": "Generators break down half as often."},
	{"id": "turbo", "name": "Turbocharged Generators", "branch": "Power", "col": 3, "lane": 0, "time": 160.0,
		"after": ["surge", "toolkits"], "desc": "Upgrades High-Output Generators: +100% power output instead of +50%."},
	{"id": "led", "name": "LED Lighting", "branch": "Power", "col": 1, "lane": 1, "time": 60.0,
		"after": ["generators"], "desc": "Ceiling and wall lamps draw no power (they still need a cable)."},
	{"id": "emergency", "name": "Emergency Lighting", "branch": "Power", "col": 2, "lane": 1, "time": 80.0,
		"after": ["led"], "desc": "Lamps keep a dim battery glow when their power is cut, so blackouts are never pitch dark."},
	# ---- Engineering
	{"id": "maintenance", "name": "Maintenance Schedules", "branch": "Engineering", "col": 0, "lane": 0, "time": 80.0,
		"after": [], "desc": "Regular servicing: everything breaks down 40% less often."},
	{"id": "toolkits", "name": "Power Tool Kits", "branch": "Engineering", "col": 1, "lane": 0, "time": 70.0,
		"after": ["maintenance"], "desc": "Engineers repair things 40% faster."},
	{"id": "servos", "name": "Sealed Door Servos", "branch": "Engineering", "col": 2, "lane": 0, "time": 100.0,
		"after": ["toolkits"], "desc": "Doors jam half as often."},
	{"id": "autodoors", "name": "Hydraulic Door Actuators", "branch": "Engineering", "col": 1, "lane": 1, "time": 70.0,
		"after": ["maintenance"], "desc": "Doors open and close 70% faster, so people wait less at every door."},
	# ---- Security
	{"id": "cameras", "name": "Motion-Tracked Cameras", "branch": "Security", "col": 0, "lane": 0, "time": 80.0,
		"after": [], "desc": "Guards spot escapees and anomalies from 50% farther away."},
	{"id": "marksman", "name": "Marksman Training", "branch": "Security", "col": 1, "lane": 0, "time": 90.0,
		"after": ["cameras"], "desc": "Guards hit 25% more often."},
	{"id": "rifles", "name": "Carbine Rifles", "branch": "Security", "col": 2, "lane": 0, "time": 120.0,
		"after": ["marksman"], "desc": "Upgrades guard sidearms: they fire faster and each hit on an anomaly does 50% more damage."},
	{"id": "tesla", "name": "Tesla Gate", "branch": "Security", "col": 3, "lane": 0, "time": 180.0,
		"after": ["rifles", "megagen"], "unlocks": "Tesla Gate (Furniture)",
		"desc": "Unlocks the Tesla Gate: a powered gate across a corridor. Staff pass through; anything loose that steps into it gets a lightning discharge."},
	{"id": "armor", "name": "Body Armour", "branch": "Security", "col": 1, "lane": 1, "time": 90.0,
		"after": ["cameras"], "desc": "Guards wear plate carriers and helmets: wounds they take are 40% less severe."},
	{"id": "autolockdown", "name": "Automatic Lockdown", "branch": "Security", "col": 2, "lane": 1, "time": 100.0,
		"after": ["armor", "autodoors"], "desc": "The site seals itself the moment an anomaly breaches, and opens again once every breach is over."},
	{"id": "rapidmtf", "name": "MTF Rapid Response", "branch": "Security", "col": 3, "lane": 1, "time": 140.0,
		"after": ["autolockdown"], "desc": "Standby contracts with every Mobile Task Force: they arrive 40% sooner and charge 35% less."},
	# ---- Medical
	{"id": "fieldmed", "name": "Field Medicine", "branch": "Medical", "col": 0, "lane": 0, "time": 70.0,
		"after": [], "desc": "Doctors treat wounds 50% faster."},
	{"id": "imaging", "name": "Diagnostic Imaging", "branch": "Medical", "col": 1, "lane": 0, "time": 100.0,
		"after": ["fieldmed"], "unlocks": "X-Ray Scanner (Furniture)",
		"desc": "Unlocks the X-Ray Scanner: doctors in a bay with one treat twice as fast."},
	{"id": "surgery", "name": "Trauma Surgery", "branch": "Medical", "col": 2, "lane": 0, "time": 140.0,
		"after": ["imaging"], "unlocks": "Operating Table (Furniture)",
		"desc": "Unlocks the Operating Table: with one powered on the level, doctors repair damaged organs properly."},
	{"id": "recovery", "name": "Recovery Ward Protocols", "branch": "Medical", "col": 3, "lane": 0, "time": 120.0,
		"after": ["surgery", "bloodbank"], "desc": "Treated wounds and broken bones heal 50% faster."},
	{"id": "painkillers", "name": "Analgesics", "branch": "Medical", "col": 1, "lane": 1, "time": 60.0,
		"after": ["fieldmed"], "desc": "Pain is halved, so the wounded stay on their feet and keep working."},
	{"id": "bloodbank", "name": "Blood Bank", "branch": "Medical", "col": 2, "lane": 1, "time": 90.0,
		"after": ["painkillers"], "desc": "Doctors give transfusions: every treated patient is topped up to at least 80% blood."},
	# ---- Containment
	{"id": "protocols", "name": "Special Containment Procedures", "branch": "Containment", "col": 0, "lane": 0, "time": 90.0,
		"after": [], "desc": "Written procedures for every cell: anomalies breach 30% less often."},
	{"id": "box106", "name": "SCP-106 Containment Box", "branch": "Containment", "col": 1, "lane": 0, "time": 150.0,
		"after": ["protocols"], "needs": "106", "unlocks": "SCP-106 Containment Box (Furniture)",
		"desc": "Layered, suspended containment unit for SCP-106. Unlocks it in the Furniture tool."},
	{"id": "cognitive", "name": "Cognitive Test Batteries", "branch": "Containment", "col": 1, "lane": 1, "time": 80.0,
		"after": ["protocols"], "desc": "Standardised test plans: anomaly tests finish 30% faster."},
	{"id": "amnestics", "name": "Class-A Amnestics", "branch": "Containment", "col": 2, "lane": 1, "time": 110.0,
		"after": ["cognitive", "painkillers"], "desc": "D-Class are dosed after every test: they riot half as often and panic less after exposures."},
	# ---- Facilities
	{"id": "mop", "name": "Industrial Floor Cleaner", "branch": "Facilities", "col": 0, "lane": 0, "time": 50.0,
		"after": [], "desc": "Janitors clean a wider area at once."},
	{"id": "drones", "name": "Air Scrubbers", "branch": "Facilities", "col": 1, "lane": 0, "time": 80.0,
		"after": ["mop"], "desc": "Floors get dirty half as fast."},
	{"id": "grants", "name": "Overseer Liaison Office", "branch": "Facilities", "col": 0, "lane": 1, "time": 90.0,
		"after": [], "desc": "Better reporting to the O5 Council: the daily Foundation grant is 20% larger."},
	{"id": "recruiting", "name": "Recruitment Pipeline", "branch": "Facilities", "col": 1, "lane": 1, "time": 80.0,
		"after": ["grants"], "desc": "Hiring any staff costs 25% less."},
]

var game: Node
## Anomalies delivered to the site: [{"idx": int, "known": [Test...]}]
var held: Array = []
## Running test: {"slot": int, "test": int, "progress": float} or empty.
var current := {}
## Facility research: id -> seconds researched so far; completed ids in done.
var project_points := {}
var done: Array = []
var active_project := ""
var _delivered := 0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.randomize()


# ---------------------------------------------------------------- state

func is_done(project: String) -> bool:
	return done.has(project)


func documented(id: String) -> bool:
	for h: Dictionary in held:
		if ANOMALIES[int(h["idx"])]["id"] == id and (h["known"] as Array).size() >= TESTS.size():
			return true
	return false


## Part of a file the player knows. Designation and class show after two tests.
func display_name(slot: int) -> String:
	var h: Dictionary = held[slot]
	var a: Dictionary = ANOMALIES[int(h["idx"])]
	var n := (h["known"] as Array).size()
	if n >= TESTS.size():
		return "SCP-%s  \"%s\"" % [a["id"], a["name"]]
	if n >= 2:
		return "SCP-%s" % a["id"]
	return "Unknown Anomaly #%d" % (slot + 1)


func object_class(slot: int) -> String:
	var h: Dictionary = held[slot]
	return String(ANOMALIES[int(h["idx"])]["class"]) if (h["known"] as Array).size() >= 2 else "UNCLASSIFIED"


func to_dict() -> Dictionary:
	return {"held": held.duplicate(true), "current": current.duplicate(), "points": project_points.duplicate(),
		"done": done.duplicate(), "active": active_project, "delivered": _delivered}


func load_dict(d: Dictionary) -> void:
	held = []
	for h: Dictionary in d.get("held", []):
		var known: Array = []
		for k in h.get("known", []):
			known.append(int(k))
		held.append({"idx": int(h.get("idx", 0)), "known": known})
	current = d.get("current", {})
	if not current.has("test") or not current.has("slot"):
		current = {}
	project_points = d.get("points", {})
	done = d.get("done", [])
	active_project = String(d.get("active", ""))
	_delivered = int(d.get("delivered", held.size()))
	changed.emit()


# ---------------------------------------------------------------- deliveries

## Called when the map changes: one new anomaly per operational containment cell.
func check_deliveries(ready_cells: int) -> void:
	while _delivered < ready_cells and _delivered < ANOMALIES.size():
		deliver()


func deliver() -> bool:
	var free: Array[int] = []
	for i in ANOMALIES.size():
		var taken := false
		for h: Dictionary in held:
			if int(h["idx"]) == i:
				taken = true
		if not taken:
			free.append(i)
	if free.is_empty():
		return false
	held.append({"idx": free[_rng.randi() % free.size()], "known": []})
	_delivered += 1
	notify.emit("An unknown anomaly has arrived at the site. Open Research (T) to test it.", Color(0.95, 0.75, 0.3))
	changed.emit()
	return true


# ---------------------------------------------------------------- tests

func researchers() -> int:
	return game.staff.count(Defs.Role.RESEARCHER) if game and game.staff else 0


func dclass_count() -> int:
	return game.staff.count(Defs.Role.DCLASS) if game and game.staff else 0


## Why a test can't start (empty = it can).
func test_blocker(slot: int, test: int) -> String:
	if not current.is_empty():
		return "Another test is running"
	if researchers() == 0:
		return "Needs at least one Researcher"
	if (held[slot]["known"] as Array).has(test):
		return "Already done"
	if TESTS[test]["dclass"] and dclass_count() == 0:
		return "Needs a D-Class"
	return ""


func start_test(slot: int, test: int) -> bool:
	if test_blocker(slot, test) != "":
		return false
	current = {"slot": slot, "test": test, "progress": 0.0}
	notify.emit("Test started: %s on %s" % [TESTS[test]["name"], display_name(slot)], Color(0.8, 0.85, 0.9))
	changed.emit()
	return true


## Seconds left for the running test (more researchers work faster).
func test_time_left() -> float:
	if current.is_empty():
		return 0.0
	var t: float = TESTS[int(current["test"])]["time"]
	return (1.0 - float(current["progress"])) * t / _test_speed()


## More researchers work faster; injured ones count for less, those in bed not at all.
func _test_speed() -> float:
	var n := 0.0
	if game and game.staff:
		for p: Person in game.staff.people:
			if p.role == Defs.Role.RESEARCHER and not p.is_resting() and not p.is_downed():
				n += p.efficiency()
	var s := 1.0 + 0.5 * maxf(n - 1.0, 0.0) if n >= 1.0 else maxf(n, 0.2)
	return s * (1.3 if is_done("cognitive") else 1.0)


func _finish_test() -> void:
	var slot := int(current["slot"])
	var test := int(current["test"])
	current = {}
	var h: Dictionary = held[slot]
	var a: Dictionary = ANOMALIES[int(h["idx"])]
	(h["known"] as Array).append(test)
	notify.emit("Test complete: %s. File updated for %s." % [TESTS[test]["name"], display_name(slot)],
		Color(0.55, 0.85, 0.5))
	if test == Test.EXPOSURE and game and game.staff:
		var victim: Person = game.staff.random_of(Defs.Role.DCLASS)
		if game.get("containment"):
			game.containment.on_exposure(slot, victim if String(a["id"]) == "096" else null)
			if String(a["id"]) == "096":
				victim = null     # 096 comes for them itself
		if victim:
			if a["lethal"]:
				game.staff.kill(victim, "%s died during the exposure test" % victim.name)
			elif _rng.randf() < (float(a["panic"]) + 0.1) * (0.5 if is_done("amnestics") else 1.0):
				game.staff.go_rogue(victim)
	if (h["known"] as Array).size() >= TESTS.size():
		notify.emit("SCP-%s fully documented: \"%s\" (%s)" % [a["id"], a["name"], a["class"]], Color(0.95, 0.75, 0.3))
	changed.emit()


# ---------------------------------------------------------------- projects

func project(id: String) -> Dictionary:
	for p: Dictionary in PROJECTS:
		if p["id"] == id:
			return p
	return {}


func project_blocker(id: String) -> String:
	var p := project(id)
	if done.has(id):
		return "Completed"
	for a: String in p.get("after", []):
		if not done.has(a):
			return "Requires %s" % project(a)["name"]
	if String(p.get("needs", "")) != "" and not documented(p["needs"]):
		return "Requires SCP-%s to be fully documented" % p["needs"]
	return ""


func start_project(id: String) -> bool:
	if project_blocker(id) != "":
		return false
	active_project = id
	changed.emit()
	return true


## Seconds left on the active project.
func project_time_left() -> float:
	if active_project == "":
		return 0.0
	return maxf(0.0, float(project(active_project)["time"]) - float(project_points.get(active_project, 0.0)))


func _process(delta: float) -> void:
	if game and game.get("sim_speed") != null:
		delta *= float(game.get("sim_speed"))
	if not current.is_empty():
		if researchers() > 0:
			var t: float = TESTS[int(current["test"])]["time"]
			current["progress"] = float(current["progress"]) + delta * _test_speed() / t
			if float(current["progress"]) >= 1.0:
				_finish_test()
	if active_project != "" and delta > 0.0:
		var p := project(active_project)
		var pts := float(project_points.get(active_project, 0.0)) + delta
		project_points[active_project] = pts
		if pts >= float(p["time"]):
			done.append(active_project)
			notify.emit("Research complete: %s" % p["name"], Color(0.55, 0.85, 0.5))
			_apply(active_project)
			active_project = ""
			changed.emit()


## Effects that need refreshing when a project completes or a save loads.
func _apply(_id: String) -> void:
	Defs.generator_bonus = 1.0 if done.has("turbo") else (0.5 if done.has("generators") else 0.0)
	Defs.lamp_power = 0 if done.has("led") else 1
	PowerGrid.emergency_light = 0.3 if done.has("emergency") else 0.0
	Medical.armor_factor = 0.6 if done.has("armor") else 1.0
	Medical.pain_factor = 0.5 if done.has("painkillers") else 1.0
	Medical.heal_factor = 1.5 if done.has("recovery") else 1.0
	if game:
		game._after_change()
		game.hud.set_subtypes(game._subtype_options(game.tool), game.subtype)


## Back to no research (static effects outlive a game otherwise).
static func reset_effects() -> void:
	Defs.generator_bonus = 0.0
	Defs.lamp_power = 1
	PowerGrid.emergency_light = 0.0
	Medical.armor_factor = 1.0
	Medical.pain_factor = 1.0
	Medical.heal_factor = 1.0


## Everything a project needs that isn't finished yet (ids).
func missing_prereqs(id: String) -> Array:
	var out: Array = []
	for a: String in project(id).get("after", []):
		if not done.has(a):
			out.append(a)
	return out


## Projects that list this one as a prerequisite.
func dependents(id: String) -> Array:
	var out: Array = []
	for p: Dictionary in PROJECTS:
		if (p.get("after", []) as Array).has(id):
			out.append(p["id"])
	return out


func cancel_project() -> void:
	active_project = ""
	changed.emit()


func reapply() -> void:
	_apply("")
