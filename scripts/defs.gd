class_name Defs
extends RefCounted
## Static game data: tile types, costs, colors and room requirements.

const TILE := 32
const MAP_W := 100
const MAP_H := 70
const START_MONEY := 25000
const REFUND_RATE := 0.5
const SAVE_DIR := "user://saves"
const SAVE_VERSION := 3

## Levels: index 0 is the surface, 1.. are sublevels underground.
const LEVEL_NAMES := ["Surface", "Sublevel 1"]
const LEVEL_SHORT := ["SURFACE", "B1"]
const EXCAVATE_COST := 30      ## per bedrock tile dug out underground

## Lift types. The value is what the top-left tile stores in Facility.lifts (other tiles store 2).
const LIFT_PERSONNEL := 1
const LIFT_FREIGHT := 3
const LIFTS := {
	LIFT_PERSONNEL: {"name": "Personnel Lift", "size": 2, "cost": 2500, "power": 8,
		"desc": "Staff and D-class travel between levels. Underground rooms need one."},
	LIFT_FREIGHT: {"name": "Freight Lift", "size": 3, "cost": 6000, "power": 15,
		"desc": "Moves anomalies, equipment and supplies. Underground containment cells need one."},
}

## Electricity
enum Obj { NONE, LAMP, GENERATOR, GEN_PART, WALL_LAMP }
enum PowerTool { CABLE = 1, LAMP = 2, GENERATOR = 3, WALL_LAMP = 4 }
const CABLE_COST := 3
const LAMP_COST := 40
const GENERATOR_COST := 4000
const GENERATOR_OUTPUT := 40   ## power units
## Research bonuses (set by Research).
static var generator_bonus := 0.0
## Share of generator output lost to a site event (brownout), 0-1.
static var power_penalty := 0.0


static func generator_output() -> int:
	return int(round(GENERATOR_OUTPUT * (1.0 + generator_bonus) * (1.0 - power_penalty)))
const GENERATOR_SIZE := 2
const LAMP_POWER := 1
const LAMP_RADIUS := 5.5
## Caged bulkhead light on a wall face; lights the floor in front of the wall.
const WALL_LAMP_COST := 60
const WALL_LAMP_RADIUS := 4.5

enum Floor { GROUND, CONCRETE, TILE, REINFORCED, GRATING, CARPET, TERRAZZO, VINYL, HAZARD }
enum Wall { NONE, CONCRETE, REINFORCED, BRICK, TILED, STEEL, GLASS, PANEL, HEAVY, OFFICE, LAB, BLAST, ENTRANCE }
enum Door { NONE, STANDARD, SECURITY, CONTAINMENT, KEYCARD }
enum Terrain { OPEN, OBSTACLE, WATER }
enum Zone { NONE, CORRIDOR, CONTAINMENT, DCLASS, OFFICE, LAB, SECURITY, MEDICAL, STORAGE, QUARTERS }


const FLOORS := {
	Floor.GROUND: {"name": "Bare Ground", "cost": 0, "color": Color(0.16, 0.18, 0.16)},
	Floor.CONCRETE: {"name": "Concrete Floor", "cost": 5, "color": Color(0.42, 0.43, 0.44)},
	Floor.TILE: {"name": "Clean Tile", "cost": 12, "color": Color(0.78, 0.81, 0.83)},
	Floor.REINFORCED: {"name": "Reinforced Floor", "cost": 30, "color": Color(0.27, 0.31, 0.36)},
	Floor.GRATING: {"name": "Steel Grating", "cost": 20, "color": Color(0.22, 0.22, 0.23)},
	Floor.CARPET: {"name": "Office Carpet", "cost": 15, "color": Color(0.27, 0.31, 0.37)},
	Floor.TERRAZZO: {"name": "EZ Terrazzo", "cost": 25, "color": Color(0.62, 0.6, 0.56)},
	Floor.VINYL: {"name": "LCZ Vinyl", "cost": 10, "color": Color(0.7, 0.71, 0.7)},
	Floor.HAZARD: {"name": "HCZ Concrete", "cost": 18, "color": Color(0.3, 0.3, 0.29)},
}
## Floors in tool order, grouped by zone style.
const FLOOR_ORDER := [Floor.CONCRETE, Floor.TILE, Floor.VINYL, Floor.CARPET, Floor.TERRAZZO,
	Floor.GRATING, Floor.HAZARD, Floor.REINFORCED]

## grade: strength, used for room requirements. color: the wall top (cap).
const WALLS := {
	Wall.NONE: {"name": "None", "cost": 0, "grade": 0, "color": Color(0, 0, 0, 0)},
	Wall.BRICK: {"name": "Brick Wall", "cost": 15, "grade": 1, "color": Color(0.36, 0.26, 0.22),
		"desc": "Cheap. Fine for offices, storage and medical."},
	Wall.CONCRETE: {"name": "Concrete Wall", "cost": 25, "grade": 2, "color": Color(0.4, 0.4, 0.39),
		"desc": "Standard painted concrete."},
	Wall.TILED: {"name": "Clean Tile Wall", "cost": 40, "grade": 2, "color": Color(0.52, 0.53, 0.52),
		"desc": "White ceramic tiles. Good for labs and medical."},
	Wall.GLASS: {"name": "Observation Glass", "cost": 70, "grade": 2, "color": Color(0.24, 0.27, 0.3),
		"desc": "Reinforced observation window. As strong as concrete, not containment-grade."},
	Wall.STEEL: {"name": "Steel Bulkhead", "cost": 55, "grade": 3, "color": Color(0.3, 0.32, 0.35),
		"desc": "Riveted steel panels."},
	Wall.REINFORCED: {"name": "Reinforced Wall", "cost": 80, "grade": 4, "color": Color(0.22, 0.235, 0.25),
		"desc": "Heavy containment-grade wall."},
	Wall.PANEL: {"name": "LCZ Panel Wall", "cost": 35, "grade": 2, "color": Color(0.62, 0.62, 0.6),
		"desc": "White enamel panels with a black band. Clean light-zone corridors."},
	Wall.HEAVY: {"name": "HCZ Pipe Wall", "cost": 65, "grade": 3, "color": Color(0.2, 0.2, 0.21),
		"desc": "Dark poured concrete lined with pipes. Grim but sturdy."},
	Wall.OFFICE: {"name": "EZ Office Wall", "cost": 20, "grade": 1, "color": Color(0.5, 0.45, 0.38),
		"desc": "Wallpaper over wood panelling. For offices and lounges."},
	Wall.LAB: {"name": "LCZ Lab Wall", "cost": 45, "grade": 2, "color": Color(0.68, 0.69, 0.7),
		"desc": "Washable white upper wall, grey lower half and a blue guide stripe."},
	Wall.BLAST: {"name": "HCZ Blast Wall", "cost": 95, "grade": 4, "color": Color(0.17, 0.17, 0.18),
		"desc": "Bolted armour plate over a hazard-striped kickplate. Containment-grade."},
	Wall.ENTRANCE: {"name": "EZ Wall", "cost": 40, "grade": 2, "color": Color(0.6, 0.57, 0.52),
		"desc": "Warm plaster with a wooden rail and recessed light strip. Lobbies and offices."},
}
## Tool order: generic, then Entrance Zone, Light Containment Zone, Heavy Containment Zone.
const WALL_ORDER := [Wall.BRICK, Wall.CONCRETE, Wall.GLASS, Wall.OFFICE, Wall.ENTRANCE,
	Wall.PANEL, Wall.LAB, Wall.TILED, Wall.STEEL, Wall.HEAVY, Wall.BLAST, Wall.REINFORCED]

## grade:   security level, used for room requirements (higher = more secure)
## width:   tiles the door spans along the wall (gates are 3 wide)
## power:   power units the door draws (per door)
## control: "button" (push button) or "keycard" (card reader)
## cost:    per tile
const DOORS := {
	Door.NONE: {"name": "None", "cost": 0, "grade": 0, "width": 1, "control": "", "power": 0, "color": Color(0, 0, 0, 0)},
	Door.STANDARD: {"name": "Standard Door", "cost": 60, "grade": 1, "width": 1, "control": "button", "power": 1,
		"color": Color(0.45, 0.45, 0.46)},
	Door.KEYCARD: {"name": "Keycard Door", "cost": 120, "grade": 2, "width": 1, "control": "keycard", "power": 2,
		"color": Color(0.3, 0.6, 0.4)},
	Door.SECURITY: {"name": "Heavy Security Door", "cost": 200, "grade": 3, "width": 1, "control": "keycard", "power": 3,
		"color": Color(0.25, 0.42, 0.65)},
	Door.CONTAINMENT: {"name": "Containment Gate", "cost": 450, "grade": 4, "width": 3, "control": "keycard", "power": 6,
		"color": Color(0.6, 0.12, 0.1)},
}
const DOOR_ORDER := [Door.STANDARD, Door.KEYCARD, Door.SECURITY, Door.CONTAINMENT]

## Room requirements:
##   enclosed  - must be fully surrounded by walls/doors
##   min_area  - minimum number of tiles
##   min_wall  - weakest wall type allowed around the room
##   min_door  - weakest door type allowed into the room
##   floor     - exact floor type required (-1 = any built floor)
const ZONES := {
	Zone.NONE: {"name": "None", "color": Color(0, 0, 0, 0), "enclosed": false, "min_area": 0,
		"min_wall": Wall.NONE, "min_door": Door.NONE, "floor": -1, "desc": ""},
	Zone.CORRIDOR: {"name": "Corridor", "color": Color(0.85, 0.85, 0.85, 0.10), "enclosed": false,
		"min_area": 1, "min_wall": Wall.NONE, "min_door": Door.NONE, "floor": -1,
		"desc": "Connects the facility. Needs flooring."},
	Zone.CONTAINMENT: {"name": "Containment Cell", "color": Color(0.95, 0.2, 0.2, 0.22), "enclosed": true,
		"min_area": 9, "min_wall": Wall.REINFORCED, "min_door": Door.CONTAINMENT, "floor": Floor.REINFORCED,
		"desc": "Holds an anomaly. Reinforced walls and floor, containment gate, 3x3 or larger."},
	Zone.DCLASS: {"name": "D-Class Cell", "color": Color(0.95, 0.55, 0.15, 0.22), "enclosed": true,
		"min_area": 4, "min_wall": Wall.CONCRETE, "min_door": Door.SECURITY, "floor": -1,
		"desc": "Houses D-class personnel. Heavy security door, 2x2 or larger."},
	Zone.OFFICE: {"name": "Office", "color": Color(0.3, 0.6, 0.95, 0.20), "enclosed": true,
		"min_area": 9, "min_wall": Wall.BRICK, "min_door": Door.STANDARD, "floor": -1,
		"desc": "Administrative staff work here. 3x3 or larger."},
	Zone.LAB: {"name": "Research Lab", "color": Color(0.6, 0.35, 0.95, 0.22), "enclosed": true,
		"min_area": 16, "min_wall": Wall.CONCRETE, "min_door": Door.KEYCARD, "floor": Floor.TILE,
		"desc": "Researchers study anomalies. Clean tile, keycard door, 4x4 or larger."},
	Zone.SECURITY: {"name": "Security Post", "color": Color(0.2, 0.5, 0.95, 0.28), "enclosed": true,
		"min_area": 6, "min_wall": Wall.CONCRETE, "min_door": Door.KEYCARD, "floor": -1,
		"desc": "Guards are stationed here. Keycard door, 6 tiles or larger."},
	Zone.MEDICAL: {"name": "Medical Bay", "color": Color(0.2, 0.85, 0.5, 0.22), "enclosed": true,
		"min_area": 12, "min_wall": Wall.BRICK, "min_door": Door.STANDARD, "floor": Floor.TILE,
		"desc": "Treats injured staff. Clean tile, 12 tiles or larger."},
	Zone.QUARTERS: {"name": "Staff Quarters", "color": Color(0.55, 0.4, 0.85, 0.22), "enclosed": true,
		"min_area": 6, "min_wall": Wall.BRICK, "min_door": Door.STANDARD, "floor": -1,
		"desc": "Where off-duty staff sleep. Needs cots. Without it, tired staff nap on sofas."},
	Zone.STORAGE: {"name": "Storage", "color": Color(0.7, 0.6, 0.4, 0.20), "enclosed": true,
		"min_area": 4, "min_wall": Wall.BRICK, "min_door": Door.STANDARD, "floor": -1,
		"desc": "Keeps supplies. 2x2 or larger."},
}

const DIRS: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]


static func wall_grade(wall: int) -> int:
	return int(WALLS[wall]["grade"]) if WALLS.has(wall) else 0


static func lift_size(lift_type: int) -> int:
	return int(LIFTS[lift_type]["size"]) if LIFTS.has(lift_type) else 2


static func door_grade(door: int) -> int:
	return int(DOORS[door]["grade"]) if DOORS.has(door) else 0


static func cell_value(cell: Dictionary) -> int:
	var v := int(FLOORS[cell["floor"]]["cost"]) + int(WALLS[cell["wall"]]["cost"]) \
		+ int(DOORS[cell["door"]]["cost"])
	if int(cell.get("cable", 0)) != 0:
		v += CABLE_COST
	var fv := int(cell.get("furniture", 0))
	if fv != 0 and fv != FURN_PART:
		v += int(FURNITURE.get(fv & 63, {"cost": 0})["cost"])
	match int(cell.get("object", 0)):
		Obj.LAMP:
			v += LAMP_COST
		Obj.WALL_LAMP:
			v += WALL_LAMP_COST
		Obj.GENERATOR:
			v += GENERATOR_COST
	return v



# ---------------------------------------------------------------- furniture
## Furniture layer value: 0 = none, FURN_PART = covered by a bigger item,
## otherwise (rotation << 6) | id on the item's top-left tile.
const FURN_PART := 255

enum Furn { NONE, DESK, CHAIR, TABLE, COMPUTER, CABINET, BED, LOCKER, SERVER, PLANT, VENDING,
	LAB_BENCH, CRATE, SOFA, TOILET, SHELF, MED_BED, CONSOLE, COOLER, BARREL, BOX106 }

## size: tiles at rotation 0 (x across, y down). power: units drawn when connected.
const FURNITURE := {
	Furn.DESK: {"name": "Desk", "size": Vector2i(2, 1), "cost": 120, "power": 0, "sprite": "desk",
		"desc": "Office desk with paperwork."},
	Furn.CHAIR: {"name": "Office Chair", "size": Vector2i(1, 1), "cost": 40, "power": 0, "sprite": "chair",
		"desc": "Swivel chair. Faces down at rotation 0 (R to rotate)."},
	Furn.TABLE: {"name": "Table", "size": Vector2i(2, 2), "cost": 100, "power": 0, "sprite": "table",
		"desc": "Meeting or canteen table."},
	Furn.COMPUTER: {"name": "Computer", "size": Vector2i(1, 1), "cost": 350, "power": 2, "sprite": "computer",
		"desc": "Workstation with a CRT terminal. Screen lights up when powered."},
	Furn.CABINET: {"name": "Filing Cabinet", "size": Vector2i(1, 1), "cost": 60, "power": 0, "sprite": "cabinet",
		"desc": "Four drawers of classified paperwork."},
	Furn.BED: {"name": "Cot", "size": Vector2i(1, 2), "cost": 80, "power": 0, "sprite": "bed",
		"desc": "Metal-frame cot. D-class cells need one."},
	Furn.LOCKER: {"name": "Locker", "size": Vector2i(1, 1), "cost": 70, "power": 0, "sprite": "locker",
		"desc": "Steel personnel locker."},
	Furn.SERVER: {"name": "Server Rack", "size": Vector2i(1, 1), "cost": 600, "power": 4, "sprite": "server",
		"desc": "Database node. LEDs blink when powered."},
	Furn.PLANT: {"name": "Potted Plant", "size": Vector2i(1, 1), "cost": 30, "power": 0, "sprite": "plant",
		"desc": "Somebody has to water it."},
	Furn.VENDING: {"name": "Vending Machine", "size": Vector2i(1, 1), "cost": 250, "power": 2, "sprite": "vending",
		"desc": "Snacks and soda. Front lights up when powered."},
	Furn.LAB_BENCH: {"name": "Lab Bench", "size": Vector2i(2, 1), "cost": 220, "power": 0, "sprite": "lab_bench",
		"desc": "Epoxy bench with a microscope, glassware and a sink. Research labs need one."},
	Furn.CRATE: {"name": "Supply Crate", "size": Vector2i(1, 1), "cost": 50, "power": 0, "sprite": "crate",
		"desc": "Wooden supply crate."},
	Furn.SOFA: {"name": "Sofa", "size": Vector2i(2, 1), "cost": 150, "power": 0, "sprite": "sofa",
		"desc": "Worn leather sofa for the break room."},
	Furn.TOILET: {"name": "Toilet", "size": Vector2i(1, 1), "cost": 90, "power": 0, "sprite": "toilet",
		"desc": "Stainless steel toilet."},
	Furn.SHELF: {"name": "Shelving", "size": Vector2i(2, 1), "cost": 90, "power": 0, "sprite": "shelf",
		"desc": "Metal shelving with boxes. Storage rooms need shelving or crates."},
	Furn.MED_BED: {"name": "Medical Bed", "size": Vector2i(1, 2), "cost": 260, "power": 0, "sprite": "med_bed",
		"desc": "Hospital bed with an IV stand. Medical bays need one."},
	Furn.CONSOLE: {"name": "Control Console", "size": Vector2i(2, 1), "cost": 900, "power": 3, "sprite": "console",
		"desc": "CCTV monitors and door controls. Security posts need one."},
	Furn.COOLER: {"name": "Water Cooler", "size": Vector2i(1, 1), "cost": 40, "power": 0, "sprite": "cooler",
		"desc": "Office water cooler."},
	Furn.BOX106: {"name": "SCP-106 Containment Box", "size": Vector2i(2, 2), "cost": 15000, "power": 6,
		"sprite": "box106", "research": "box106",
		"desc": "Layered, suspended containment unit for SCP-106. Unlocked by facility research."},
	Furn.BARREL: {"name": "Hazard Barrel", "size": Vector2i(1, 1), "cost": 45, "power": 0, "sprite": "barrel",
		"desc": "Sealed drum of something you should not open."},
}
const FURN_ORDER := [Furn.DESK, Furn.CHAIR, Furn.COMPUTER, Furn.CABINET, Furn.TABLE, Furn.SOFA, Furn.PLANT,
	Furn.COOLER, Furn.VENDING, Furn.LOCKER, Furn.BED, Furn.TOILET, Furn.MED_BED, Furn.LAB_BENCH,
	Furn.SERVER, Furn.CONSOLE, Furn.SHELF, Furn.CRATE, Furn.BARREL, Furn.BOX106]

## Furniture each room type needs to be operational: list of alternatives per requirement.
## e.g. Office needs a desk AND a computer AND a chair.
const ROOM_FURNITURE := {
	Zone.OFFICE: [[Furn.DESK], [Furn.COMPUTER], [Furn.CHAIR]],
	Zone.DCLASS: [[Furn.BED]],
	Zone.LAB: [[Furn.LAB_BENCH], [Furn.COMPUTER]],
	Zone.SECURITY: [[Furn.CONSOLE]],
	Zone.MEDICAL: [[Furn.MED_BED]],
	Zone.STORAGE: [[Furn.SHELF, Furn.CRATE]],
	Zone.QUARTERS: [[Furn.BED]],
}


static func furn_id(v: int) -> int:
	return 0 if v == 0 or v == FURN_PART else v & 63


static func furn_rot(v: int) -> int:
	return (v >> 6) & 3


## Footprint of an item in tiles at a rotation (odd rotations swap width and height).
static func furn_size(id: int, rot: int) -> Vector2i:
	var s: Vector2i = FURNITURE[id]["size"] if FURNITURE.has(id) else Vector2i.ONE
	return Vector2i(s.y, s.x) if rot % 2 == 1 else s


# ---------------------------------------------------------------- personnel
enum Role { DCLASS, RESEARCHER, JANITOR, GUARD, EMPLOYEE }

## doors: door types this role can open (powered doors only; unpowered doors stay shut).
## sprite: assets/people/<sprite>_<variant>.png
const ROLES := {
	Role.DCLASS: {"hire": 150, "salary": 15, "name": "D-Class", "sprite": "dclass", "speed": 1.5, "color": Color(0.9, 0.5, 0.15),
		"doors": [], "desc": "Expendable test subjects. Stay in their cell and cannot open any door."},
	Role.RESEARCHER: {"hire": 900, "salary": 140, "name": "Researcher", "sprite": "researcher", "speed": 1.7, "color": Color(0.9, 0.9, 0.88),
		"doors": [Door.STANDARD, Door.KEYCARD, Door.CONTAINMENT],
		"desc": "Works at lab benches and computers in labs and offices. Takes coffee breaks."},
	Role.JANITOR: {"hire": 300, "salary": 45, "name": "Janitor", "sprite": "janitor", "speed": 1.4, "color": Color(0.35, 0.5, 0.65),
		"doors": [Door.STANDARD, Door.KEYCARD],
		"desc": "Wanders the facility mopping floors."},
	Role.EMPLOYEE: {"hire": 500, "salary": 80, "name": "Employee", "sprite": "employee", "speed": 1.6, "color": Color(0.55, 0.68, 0.85),
		"doors": [Door.STANDARD, Door.KEYCARD],
		"desc": "Administrative staff. Does paperwork at desks, computers and filing cabinets in offices, takes breaks on sofas and at the vending machine."},
	Role.GUARD: {"hire": 700, "salary": 110, "name": "Security Guard", "sprite": "guard", "speed": 2.0, "color": Color(0.3, 0.32, 0.34),
		"doors": [Door.STANDARD, Door.KEYCARD, Door.SECURITY, Door.CONTAINMENT],
		"desc": "Patrols corridors and doors, mans security consoles. Opens every door."},
}
## Economy. A game day lasts DAY_SECONDS of real time at normal speed; at the end of each
## day the Foundation pays its grant and the site pays its staff (role "salary").
const DAY_SECONDS := 180.0
const DAY_START_HOUR := 6.0
const DAILY_GRANT := 1500
const GRANT_PER_ROOM := 120          ## per operational room
const GRANT_PER_DOCUMENTED := 900    ## per fully documented anomaly
const GRANT_PER_HELD := 250          ## per anomaly held on site
const SIM_SPEEDS := [0.0, 1.0, 2.0, 4.0]

## Needs (0 = empty, 1 = full), per simulated second. A day is DAY_SECONDS long.
const HUNGER_RATE := 0.75 / DAY_SECONDS * 2.5      ## about three meals a day
const ENERGY_RATE := 0.8 / DAY_SECONDS             ## a night's sleep a day (faster at night)
const EAT_RATE := 0.12
const SLEEP_RATE := 0.035        ## in a cot in Staff Quarters
const NAP_RATE := 0.015          ## on a sofa
const HUNGRY := 0.3
const TIRED := 0.25
const NIGHT_TIRED := 0.55        ## at night staff turn in earlier

const ROLE_ORDER := [Role.DCLASS, Role.RESEARCHER, Role.JANITOR, Role.GUARD, Role.EMPLOYEE]
const PERSON_VARIANTS := 4

## Furniture people can walk over (seats, beds); everything else blocks.
const WALKABLE_FURNITURE := [Furn.CHAIR, Furn.BED, Furn.MED_BED, Furn.TOILET, Furn.SOFA]
