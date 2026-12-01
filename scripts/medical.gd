class_name Medical
extends RefCounted
## Anatomy, injuries and what they do to a person.
##
## Every person has a body made of bones and organs. Injuries sit on one part:
##   fracture    bones only. Untreated: the limb is nearly useless and it never heals.
##               Set and splinted by a doctor: it works partly and heals over a few days.
##   gunshot     bleeds heavily; a torso hit often damages an organ behind it
##   laceration  cuts and claw wounds; bleed
##   bruise      minor, heals by itself
##   burn        corrosion, electrical and chemical burns; painful, slow to heal
##   organ       internal damage to an organ (needs surgery to repair fully)
## Each injury has a severity 0-1. Treated injuries stop bleeding and heal over time,
## much faster in a Medical Bay bed. Blood runs out through bleeding wounds; too little
## blood, or a destroyed brain or heart, kills.
##
## Capacities (0-1) drive gameplay:
##   moving         legs, pelvis, spine, blood, consciousness: walking speed
##   manipulation   arms and hands: shooting accuracy, melee damage, repair and treatment speed
##   consciousness  brain, blood, pain: below DOWNED the person collapses

const DOWNED := 0.3

## type: bone/organ. side: -1 left, 1 right, 0 middle (the patient's own left/right).
## weight: share of hits that land there (gunshots, melee).
const PARTS := {
	"skull": {"name": "Skull", "type": "bone", "region": "head", "weight": 5},
	"brain": {"name": "Brain", "type": "organ", "region": "head", "weight": 0, "vital": true},
	"spine": {"name": "Spine", "type": "bone", "region": "torso", "weight": 3},
	"ribs": {"name": "Ribcage", "type": "bone", "region": "torso", "weight": 16},
	"heart": {"name": "Heart", "type": "organ", "region": "torso", "weight": 0, "vital": true},
	"lung_l": {"name": "Left Lung", "type": "organ", "region": "torso", "weight": 0},
	"lung_r": {"name": "Right Lung", "type": "organ", "region": "torso", "weight": 0},
	"liver": {"name": "Liver", "type": "organ", "region": "torso", "weight": 0},
	"stomach": {"name": "Stomach", "type": "organ", "region": "torso", "weight": 0},
	"kidneys": {"name": "Kidneys", "type": "organ", "region": "torso", "weight": 0},
	"pelvis": {"name": "Pelvis", "type": "bone", "region": "torso", "weight": 7},
	"l_humerus": {"name": "Left Upper Arm", "type": "bone", "region": "l_arm", "weight": 7},
	"l_forearm": {"name": "Left Forearm", "type": "bone", "region": "l_arm", "weight": 7},
	"r_humerus": {"name": "Right Upper Arm", "type": "bone", "region": "r_arm", "weight": 7},
	"r_forearm": {"name": "Right Forearm", "type": "bone", "region": "r_arm", "weight": 7},
	"l_femur": {"name": "Left Thigh", "type": "bone", "region": "l_leg", "weight": 9},
	"l_tibia": {"name": "Left Shin", "type": "bone", "region": "l_leg", "weight": 8},
	"r_femur": {"name": "Right Thigh", "type": "bone", "region": "r_leg", "weight": 9},
	"r_tibia": {"name": "Right Shin", "type": "bone", "region": "r_leg", "weight": 8},
}
## Organs behind each bone (a torso or head hit may go through to one).
const BEHIND := {
	"skull": ["brain"],
	"ribs": ["heart", "lung_l", "lung_r", "liver", "stomach"],
	"spine": ["kidneys"],
	"pelvis": ["kidneys"],
}
const KINDS := {
	"fracture": {"name": "Fracture", "bleed": 0.0, "pain": 0.5},
	"gunshot": {"name": "Gunshot wound", "bleed": 0.0065, "pain": 0.45},
	"laceration": {"name": "Laceration", "bleed": 0.004, "pain": 0.3},
	"bruise": {"name": "Bruise", "bleed": 0.0, "pain": 0.12},
	"burn": {"name": "Burn", "bleed": 0.0, "pain": 0.55},
	"organ": {"name": "Internal damage", "bleed": 0.002, "pain": 0.35},
}
## Healing per sim second for a treated injury (x3 in a medical bed).
const HEAL := {"fracture": 1.0 / 420.0, "gunshot": 1.0 / 260.0, "laceration": 1.0 / 160.0,
	"bruise": 1.0 / 90.0, "burn": 1.0 / 300.0, "organ": 1.0 / 360.0}
const BLOOD_REGEN := 1.0 / 240.0
## Research effects (set by Research): guards' wound severity, pain and healing multipliers.
static var armor_factor := 1.0
static var pain_factor := 1.0
static var heal_factor := 1.0


static func part_name(part: String) -> String:
	return String(PARTS[part]["name"]) if PARTS.has(part) else part


static func describe(inj: Dictionary) -> String:
	var k := String(inj["kind"])
	var part := part_name(String(inj["part"]))
	match k:
		"fracture":
			return "Fractured %s" % part.to_lower()
		"organ":
			return "%s damaged" % part
		_:
			return "%s, %s" % [KINDS[k]["name"], part.to_lower()]


static func severity_word(sev: float) -> String:
	if sev >= 0.85:
		return "critical"
	if sev >= 0.6:
		return "severe"
	if sev >= 0.3:
		return "moderate"
	return "minor"


# ---------------------------------------------------------------- injuring

## Adds an injury. Bones hit hard enough break; torso and head hits can go through
## to an organ. Returns the injury.
static func injure(p: Person, part: String, kind: String, sev: float, rng: RandomNumberGenerator) -> Dictionary:
	if p.role == Defs.Role.GUARD:
		sev *= armor_factor
	sev = clampf(sev, 0.05, 1.0)
	var inj := {"part": part, "kind": kind, "sev": sev, "treated": false,
		"bleed": float(KINDS[kind]["bleed"]) * sev}
	p.injuries.append(inj)
	if kind in ["gunshot", "laceration"] and PARTS[part]["type"] == "bone" and rng.randf() < sev * 0.5:
		p.injuries.append({"part": part, "kind": "fracture", "sev": clampf(sev + 0.1, 0.3, 1.0),
			"treated": false, "bleed": 0.0})
	if BEHIND.has(part) and kind in ["gunshot", "laceration"] and rng.randf() < 0.45:
		var organs: Array = BEHIND[part]
		var o: String = organs[rng.randi() % organs.size()]
		p.injuries.append({"part": o, "kind": "organ", "sev": clampf(sev * rng.randf_range(0.5, 1.1), 0.1, 1.0),
			"treated": false, "bleed": float(KINDS["organ"]["bleed"]) * sev})
	return inj


## Picks where a hit lands, by PARTS weight.
static func random_part(rng: RandomNumberGenerator, region: String = "") -> String:
	var total := 0
	for k: String in PARTS:
		if region == "" or PARTS[k]["region"] == region:
			total += int(PARTS[k]["weight"])
	var x := rng.randi_range(1, maxi(total, 1))
	for k: String in PARTS:
		if region != "" and PARTS[k]["region"] != region:
			continue
		x -= int(PARTS[k]["weight"])
		if x <= 0:
			return k
	return "ribs"


static func random_injury(p: Person, kind: String, sev: float, rng: RandomNumberGenerator, region: String = "") -> Dictionary:
	return injure(p, random_part(rng, region), kind, sev, rng)


# ---------------------------------------------------------------- state

## Worst damage (0-1) on a part from injuries of the given kinds ("" = any).
static func damage(p: Person, part: String, kind: String = "") -> float:
	var d := 0.0
	for inj: Dictionary in p.injuries:
		if inj["part"] == part and (kind == "" or inj["kind"] == kind):
			d = maxf(d, float(inj["sev"]))
	return d


static func has_fracture(p: Person, part: String) -> Dictionary:
	for inj: Dictionary in p.injuries:
		if inj["part"] == part and inj["kind"] == "fracture":
			return inj
	return {}


## How well one bone works: 1 = fine.
static func _bone_factor(p: Person, part: String) -> float:
	var f := 1.0
	for inj: Dictionary in p.injuries:
		if inj["part"] != part:
			continue
		var sev := float(inj["sev"])
		match String(inj["kind"]):
			"fracture":
				f = minf(f, (0.7 - 0.25 * sev) if inj["treated"] else (0.3 - 0.2 * sev))
			"gunshot", "laceration", "burn":
				f = minf(f, 1.0 - sev * (0.2 if inj["treated"] else 0.45))
			"bruise":
				f = minf(f, 1.0 - sev * 0.15)
	return clampf(f, 0.05, 1.0)


static func pain(p: Person) -> float:
	var s := 0.0
	for inj: Dictionary in p.injuries:
		s += float(KINDS[inj["kind"]]["pain"]) * float(inj["sev"]) * (0.4 if inj["treated"] else 1.0)
	return clampf(s * pain_factor, 0.0, 1.0)


static func consciousness(p: Person) -> float:
	var c := 1.0
	c -= damage(p, "brain") * 0.9
	c -= damage(p, "heart") * 0.5
	c -= maxf(damage(p, "lung_l"), damage(p, "lung_r")) * 0.25
	c -= pain(p) * 0.35
	if p.blood < 0.75:
		c -= (0.75 - p.blood) * 1.6
	return clampf(c, 0.0, 1.0)


static func moving(p: Person) -> float:
	var left := _bone_factor(p, "l_femur") * _bone_factor(p, "l_tibia")
	var right := _bone_factor(p, "r_femur") * _bone_factor(p, "r_tibia")
	# One bad leg: limp along on the other
	var legs := (minf(left, right) * 0.6 + maxf(left, right) * 0.4)
	var m := legs * _bone_factor(p, "pelvis") * (0.4 + 0.6 * _bone_factor(p, "spine"))
	m *= lerpf(0.4, 1.0, consciousness(p))
	return clampf(m, 0.0, 1.0)


static func manipulation(p: Person) -> float:
	var left := _bone_factor(p, "l_humerus") * _bone_factor(p, "l_forearm")
	var right := _bone_factor(p, "r_humerus") * _bone_factor(p, "r_forearm")
	var m := (left + right) * 0.5
	m *= lerpf(0.3, 1.0, consciousness(p))
	return clampf(m, 0.0, 1.0)


static func bleeding(p: Person) -> float:
	var b := 0.0
	for inj: Dictionary in p.injuries:
		if not inj["treated"]:
			b += float(inj["bleed"])
	return b


static func is_downed(p: Person) -> bool:
	return consciousness(p) < DOWNED


## Dead: out of blood, or brain or heart destroyed.
static func is_dead(p: Person) -> bool:
	return p.blood <= 0.2 or damage(p, "brain") >= 1.0 or damage(p, "heart") >= 1.0


## Injuries a doctor should look at.
static func needs_treatment(p: Person) -> bool:
	for inj: Dictionary in p.injuries:
		if not inj["treated"] and (inj["kind"] != "bruise" or float(inj["sev"]) > 0.4):
			return true
	return false


static func untreated(p: Person) -> Array:
	return p.injuries.filter(func(i: Dictionary) -> bool: return not i["treated"])


## A rough word for how they are doing.
static func condition(p: Person) -> String:
	if p.injuries.is_empty() and p.blood >= 0.99:
		return "Healthy"
	if is_downed(p):
		return "Unconscious"
	var worst := 0.0
	for inj: Dictionary in p.injuries:
		worst = maxf(worst, float(inj["sev"]))
	if bleeding(p) > 0.02 or p.blood < 0.5 or worst >= 0.8:
		return "Critical"
	if worst >= 0.5 or p.blood < 0.75:
		return "Serious"
	if needs_treatment(p):
		return "Injured"
	return "Recovering"


static func condition_color(p: Person) -> Color:
	match condition(p):
		"Healthy":
			return Color(0.55, 0.85, 0.55)
		"Recovering":
			return Color(0.7, 0.85, 0.55)
		"Injured":
			return Color(0.95, 0.75, 0.3)
		_:
			return Color(0.95, 0.3, 0.27)


# ---------------------------------------------------------------- time

## Bleeding, clotting, healing. in_bed: lying in a medical bed (heals x3).
## Returns true if they died.
static func tick(p: Person, delta: float, in_bed: bool, rng: RandomNumberGenerator) -> bool:
	if p.injuries.is_empty():
		p.blood = minf(1.0, p.blood + BLOOD_REGEN * delta)
		return false
	var bleed := bleeding(p)
	p.blood = maxf(0.0, p.blood - bleed * delta)
	if bleed <= 0.0:
		p.blood = minf(1.0, p.blood + BLOOD_REGEN * delta * (2.0 if in_bed else 1.0))
	var speed := (3.0 if in_bed else 1.0) * heal_factor
	var keep: Array = []
	for inj: Dictionary in p.injuries:
		var k := String(inj["kind"])
		if inj["treated"]:
			# Organs only really mend after surgery
			var rate: float = HEAL[k] * (0.25 if k == "organ" and not inj.get("surgery", false) else 1.0)
			inj["sev"] = float(inj["sev"]) - rate * speed * delta
		else:
			# Small cuts clot on their own; bruises fade; broken bones and organs don't mend untreated
			if k in ["laceration", "gunshot"] and float(inj["sev"]) < 0.35:
				inj["bleed"] = float(inj["bleed"]) * pow(0.5, delta / 40.0)
			if k == "bruise" or (k in ["laceration", "burn"] and float(inj["sev"]) < 0.3):
				inj["sev"] = float(inj["sev"]) - HEAL[k] * 0.4 * delta
		if float(inj["sev"]) > 0.02:
			keep.append(inj)
	p.injuries = keep
	return is_dead(p)


## A doctor's work on one injury: stops bleeding, sets and splints bones, dresses wounds.
## Organ damage heals only slowly unless it was operated on.
static func treat(inj: Dictionary, surgery: bool) -> void:
	inj["treated"] = true
	inj["bleed"] = 0.0
	if surgery:
		inj["surgery"] = true


## Seconds of a doctor's time an injury takes.
static func treat_time(inj: Dictionary) -> float:
	var base := {"fracture": 8.0, "gunshot": 7.0, "laceration": 4.0, "bruise": 1.5, "burn": 5.0, "organ": 10.0}
	return float(base[inj["kind"]]) * (0.6 + float(inj["sev"]))
