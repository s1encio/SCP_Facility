class_name Person
extends RefCounted
## One member of staff. Pure data plus a little movement state; the Staff node
## runs the behaviour and draws everyone.

const FIRST := ["Alex", "Sam", "Jordan", "Maria", "Ivan", "Chen", "Aisha", "Tom", "Elena", "Kofi", "Lukas",
	"Nina", "Omar", "Priya", "Jonas", "Sofia", "Mateo", "Hana", "Viktor", "Grace", "Leon", "Yara", "Erik", "Mila"]
const LAST := ["Gears", "Clef", "Bright", "Kondraki", "Rights", "Mann", "Glass", "Crow", "Iceberg", "King",
	"Hale", "Moreau", "Varga", "Okafor", "Lindqvist", "Tanaka", "Novak", "Reyes", "Brandt", "Kowalski",
	"Ferreira", "Haddad", "Petrov", "Schmid"]

var id := 0
var role := 0
var variant := 0
var name := ""
var level := 0
var pos := Vector2.ZERO           ## in tiles (cell centre = x + 0.5)
var facing := Vector2.DOWN
var path: Array[Vector2i] = []
var activity := "Idle"
var wait := 0.0                   ## seconds left in the current activity
var walk_phase := 0.0
var moving := false
var stuck := 0.0                  ## time spent unable to move
var rogue := false                ## D-Class trying to escape; guards shoot on sight
var hp := 2
var shoot_cd := 0.0
var scan_t := 0.0
var hunger := 1.0                 ## 1 = fed, 0 = starving
var energy := 1.0                 ## 1 = rested, 0 = exhausted


## How well they work: hungry or exhausted staff are slower at everything.
func efficiency() -> float:
	var e := 1.0
	if hunger < 0.12:
		e *= 0.5
	elif hunger < Defs.HUNGRY:
		e *= 0.85
	if energy < 0.1:
		e *= 0.45
	elif energy < Defs.TIRED:
		e *= 0.8
	return e


func is_resting() -> bool:
	return activity in ["Sleeping", "Napping on the sofa", "Sleeping on the cot"]


func cell() -> Vector2i:
	return Vector2i(floori(pos.x), floori(pos.y))


static func make(p_id: int, p_role: int, p_level: int, at: Vector2i, rng: RandomNumberGenerator) -> Person:
	var p := Person.new()
	p.id = p_id
	p.role = p_role
	p.level = p_level
	p.variant = rng.randi_range(0, Defs.PERSON_VARIANTS - 1)
	p.pos = Vector2(at) + Vector2(0.5, 0.5)
	p.facing = Vector2.DOWN.rotated(rng.randf() * TAU)
	p.wait = rng.randf_range(0.2, 1.5)
	p.hunger = rng.randf_range(0.6, 1.0)
	p.energy = rng.randf_range(0.65, 1.0)
	var last: String = LAST[rng.randi() % LAST.size()]
	match p_role:
		Defs.Role.DCLASS:
			p.name = "D-%d" % rng.randi_range(1000, 99999)
		Defs.Role.RESEARCHER:
			p.name = "Dr. %s" % last
		Defs.Role.GUARD:
			p.name = "Officer %s" % last
		Defs.Role.EMPLOYEE:
			p.name = "%s. %s" % [String(FIRST[rng.randi() % FIRST.size()]).left(1), last]
		_:
			p.name = "%s %s" % [FIRST[rng.randi() % FIRST.size()], last]
	return p


func to_dict() -> Dictionary:
	return {"id": id, "role": role, "variant": variant, "name": name, "level": level,
		"x": pos.x, "y": pos.y, "fx": facing.x, "fy": facing.y, "rogue": rogue,
		"hunger": hunger, "energy": energy}


static func from_dict(d: Dictionary) -> Person:
	var p := Person.new()
	p.id = int(d.get("id", 0))
	p.role = int(d.get("role", 0))
	p.variant = int(d.get("variant", 0))
	p.name = String(d.get("name", "Unknown"))
	p.level = int(d.get("level", 0))
	p.pos = Vector2(float(d.get("x", 0.5)), float(d.get("y", 0.5)))
	p.facing = Vector2(float(d.get("fx", 0.0)), float(d.get("fy", 1.0))).normalized()
	p.rogue = bool(d.get("rogue", false))
	p.hunger = float(d.get("hunger", 1.0))
	p.energy = float(d.get("energy", 1.0))
	if p.facing == Vector2.ZERO:
		p.facing = Vector2.DOWN
	return p
