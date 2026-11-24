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
enum Obj { NONE, LAMP, GENERATOR, GEN_PART }
enum PowerTool { CABLE = 1, LAMP = 2, GENERATOR = 3 }
const CABLE_COST := 3
const LAMP_COST := 40
const GENERATOR_COST := 4000
const GENERATOR_OUTPUT := 40   ## power units
const GENERATOR_SIZE := 2
const LAMP_POWER := 1
const LAMP_RADIUS := 5.5

enum Floor { GROUND, CONCRETE, TILE, REINFORCED, GRATING, CARPET }
enum Wall { NONE, CONCRETE, REINFORCED, BRICK, TILED, STEEL, GLASS, PANEL, HEAVY, OFFICE }
enum Door { NONE, STANDARD, SECURITY, CONTAINMENT, KEYCARD }
enum Terrain { OPEN, OBSTACLE, WATER }
enum Zone { NONE, CORRIDOR, CONTAINMENT, DCLASS, OFFICE, LAB, SECURITY, MEDICAL, STORAGE }


const FLOORS := {
	Floor.GROUND: {"name": "Bare Ground", "cost": 0, "color": Color(0.16, 0.18, 0.16)},
	Floor.CONCRETE: {"name": "Concrete Floor", "cost": 5, "color": Color(0.42, 0.43, 0.44)},
	Floor.TILE: {"name": "Clean Tile", "cost": 12, "color": Color(0.78, 0.81, 0.83)},
	Floor.REINFORCED: {"name": "Reinforced Floor", "cost": 30, "color": Color(0.27, 0.31, 0.36)},
	Floor.GRATING: {"name": "Steel Grating", "cost": 20, "color": Color(0.22, 0.22, 0.23)},
	Floor.CARPET: {"name": "Office Carpet", "cost": 15, "color": Color(0.27, 0.31, 0.37)},
}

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
	Wall.PANEL: {"name": "Light Zone Panels", "cost": 35, "grade": 2, "color": Color(0.62, 0.62, 0.6),
		"desc": "White enamel panels with a black band. Clean light-zone corridors."},
	Wall.HEAVY: {"name": "Heavy Zone Wall", "cost": 65, "grade": 3, "color": Color(0.2, 0.2, 0.21),
		"desc": "Dark poured concrete lined with pipes. Grim but sturdy."},
	Wall.OFFICE: {"name": "Office Wall", "cost": 20, "grade": 1, "color": Color(0.5, 0.45, 0.38),
		"desc": "Wallpaper over wood panelling. For offices and lounges."},
}
const WALL_ORDER := [Wall.BRICK, Wall.OFFICE, Wall.CONCRETE, Wall.PANEL, Wall.TILED, Wall.GLASS,
	Wall.STEEL, Wall.HEAVY, Wall.REINFORCED]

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
	match int(cell.get("object", 0)):
		Obj.LAMP:
			v += LAMP_COST
		Obj.GENERATOR:
			v += GENERATOR_COST
	return v
