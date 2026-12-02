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
## Medical state (see Medical): injuries [{part, kind, sev, treated, bleed}], blood 0-1.
var injuries: Array = []
var blood := 1.0
var melee_cd := 0.0
## Visitors (Ethics Committee): not staff, not paid, leave on their own.
var visitor := false
## Sprite name override (MTF units each have their own look); empty = the role's sprite.
var sprite := ""


## How well they work at their job (repairs, treatment, tests): arms and consciousness.
func efficiency() -> float:
	return lerpf(0.25, 1.0, Medical.manipulation(self))


func is_downed() -> bool:
	return not injuries.is_empty() and Medical.is_downed(self)


## Lying in a medical bed, recovering.
func is_resting() -> bool:
	return activity == "Recovering in bed" or activity == "Waiting for a doctor in bed"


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
	var last: String = LAST[rng.randi() % LAST.size()]
	match p_role:
		Defs.Role.DCLASS:
			p.name = "D-%d" % rng.randi_range(1000, 99999)
		Defs.Role.RESEARCHER:
			p.name = "Dr. %s" % last
		Defs.Role.GUARD:
			p.name = "Officer %s" % last
		Defs.Role.DOCTOR:
			p.name = "Dr. %s" % last
		Defs.Role.ENGINEER:
			p.name = "Eng. %s" % last
		_:
			p.name = "%s %s" % [FIRST[rng.randi() % FIRST.size()], last]
	return p


func to_dict() -> Dictionary:
	return {"id": id, "role": role, "variant": variant, "name": name, "level": level,
		"x": pos.x, "y": pos.y, "fx": facing.x, "fy": facing.y, "rogue": rogue,
		"injuries": injuries.duplicate(true), "blood": blood, "visitor": visitor}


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
	p.blood = float(d.get("blood", 1.0))
	p.visitor = bool(d.get("visitor", false))
	for inj: Dictionary in d.get("injuries", []):
		if Medical.PARTS.has(String(inj.get("part", ""))) and Medical.KINDS.has(String(inj.get("kind", ""))):
			p.injuries.append({"part": String(inj["part"]), "kind": String(inj["kind"]), "sev": float(inj.get("sev", 0.5)),
				"treated": bool(inj.get("treated", false)), "bleed": float(inj.get("bleed", 0.0)),
				"surgery": bool(inj.get("surgery", false))})
	if p.facing == Vector2.ZERO:
		p.facing = Vector2.DOWN
	return p
