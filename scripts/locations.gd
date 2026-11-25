class_name Locations
extends RefCounted
## Selectable facility locations. Each one changes the map size, budget and terrain.
##
## shape:     "noise"  - scattered obstacles and water from noise
##            "island" - land in the middle, ocean around it
##            "river"  - a winding river crosses the map
## obstacle:  name/colour of the blocking terrain (rock, jungle, ice ridges...)
## style:     how obstacles are drawn: "rock", "trees" or "ice"
## trees:     kind of tree for "trees": "broadleaf", "conifer" or "palm"
## ground_style: "grass", "sand" or "snow"
## rock/water: fraction of the map covered (roughly)

const LIST: Array[Dictionary] = [
	{
		"id": "alps", "ground_style": "grass", "style": "rock", "rock_snow": 0.6, "name": "Swiss Alps", "region": "Switzerland",
		"lat": 46.5, "lon": 8.2,
		"desc": "A site carved into the mountains. Discreet, well funded, but the rock has to be blasted away before you can build.",
		"difficulty": "Normal", "money": 32000, "size": Vector2i(90, 64),
		"shape": "noise", "rock": 0.22, "water": 0.03,
		"ground": Color(0.25, 0.3, 0.19), "obstacle": "Granite", "obstacle_color": Color(0.42, 0.42, 0.45),
		"water_color": Color(0.17, 0.36, 0.5),
	},
	{
		"id": "nevada", "ground_style": "sand", "style": "rock", "name": "Nevada Desert", "region": "United States",
		"lat": 37.2, "lon": -116.0,
		"desc": "Flat, empty desert with plenty of space. An easy place to start, and nobody asks questions.",
		"difficulty": "Easy", "money": 28000, "size": Vector2i(120, 80),
		"shape": "noise", "rock": 0.04, "water": 0.0,
		"ground": Color(0.45, 0.37, 0.25), "obstacle": "Rock Outcrop", "obstacle_color": Color(0.55, 0.42, 0.3),
		"water_color": Color(0.2, 0.4, 0.5),
	},
	{
		"id": "highlands", "ground_style": "grass", "style": "rock", "name": "Scottish Highlands", "region": "United Kingdom",
		"lat": 57.2, "lon": -4.6,
		"desc": "Rolling moorland with cold lochs. Lots of fog and few visitors.",
		"difficulty": "Normal", "money": 26000, "size": Vector2i(100, 70),
		"shape": "noise", "rock": 0.08, "water": 0.12,
		"ground": Color(0.25, 0.27, 0.16), "obstacle": "Boulders", "obstacle_color": Color(0.38, 0.38, 0.35),
		"water_color": Color(0.12, 0.22, 0.3),
	},
	{
		"id": "siberia", "ground_style": "snow", "style": "ice", "name": "Siberian Tundra", "region": "Russia",
		"lat": 66.5, "lon": 105.0,
		"desc": "A huge, frozen and isolated site. Low funding, but nothing for a thousand kilometres to get hurt.",
		"difficulty": "Hard", "money": 18000, "size": Vector2i(120, 84),
		"shape": "noise", "rock": 0.06, "water": 0.08,
		"ground": Color(0.66, 0.7, 0.72), "obstacle": "Ice Ridge", "obstacle_color": Color(0.82, 0.88, 0.93),
		"water_color": Color(0.35, 0.5, 0.62),
	},
	{
		"id": "yukon", "ground_style": "grass", "style": "trees", "trees": "conifer", "name": "Yukon Boreal Forest",
		"region": "Canada", "lat": 63.0, "lon": -136.0,
		"desc": "Endless spruce forest and cold lakes. Plenty of land, but every tree has to be cleared first.",
		"difficulty": "Normal", "money": 25000, "size": Vector2i(100, 70),
		"shape": "noise", "rock": 0.3, "water": 0.07,
		"ground": Color(0.24, 0.26, 0.17), "obstacle": "Spruce Forest", "obstacle_color": Color(0.12, 0.25, 0.16),
		"water_color": Color(0.12, 0.25, 0.32),
	},
	{
		"id": "amazon", "ground_style": "grass", "style": "trees", "trees": "broadleaf", "name": "Amazon Basin", "region": "Brazil",
		"lat": -3.5, "lon": -62.0,
		"desc": "Dense jungle split by a river. Clearing land is expensive, and the forest hides more than you think.",
		"difficulty": "Hard", "money": 22000, "size": Vector2i(100, 70),
		"shape": "river", "rock": 0.28, "water": 0.0,
		"ground": Color(0.16, 0.26, 0.13), "obstacle": "Dense Jungle", "obstacle_color": Color(0.1, 0.34, 0.12),
		"water_color": Color(0.36, 0.32, 0.2),
	},
	{
		"id": "atoll", "ground_style": "sand", "style": "trees", "trees": "palm", "name": "Pacific Atoll", "region": "South Pacific",
		"lat": -9.0, "lon": -140.0,
		"desc": "A remote island surrounded by open ocean. Space is tight, but any breach has nowhere to go.",
		"difficulty": "Normal", "money": 30000, "size": Vector2i(84, 64),
		"shape": "island", "rock": 0.04, "water": 0.0,
		"ground": Color(0.66, 0.6, 0.42), "obstacle": "Palm Grove", "obstacle_color": Color(0.2, 0.45, 0.2),
		"water_color": Color(0.08, 0.38, 0.52),
	},
	{
		"id": "antarctica", "ground_style": "snow", "style": "ice", "name": "Antarctic Ice Shelf", "region": "Antarctica",
		"lat": -77.8, "lon": 166.0,
		"desc": "The most remote site on Earth. Very low funding and brutal conditions. Nobody will hear a breach.",
		"difficulty": "Extreme", "money": 15000, "size": Vector2i(100, 70),
		"shape": "noise", "rock": 0.05, "water": 0.04,
		"ground": Color(0.78, 0.83, 0.87), "obstacle": "Pressure Ridge", "obstacle_color": Color(0.9, 0.95, 1.0),
		"water_color": Color(0.2, 0.35, 0.5),
	},
]

const DEFAULT_ID := "nevada"
const CLEAR_COST := 40  ## cost per obstacle tile cleared


static func get_location(id: String) -> Dictionary:
	for loc in LIST:
		if loc["id"] == id:
			return loc
	return LIST[1]


static func difficulty_color(d: String) -> Color:
	match d:
		"Easy":
			return Color(0.5, 0.9, 0.5)
		"Normal":
			return Color(0.95, 0.8, 0.3)
		"Hard":
			return Color(1.0, 0.55, 0.3)
	return Color(1.0, 0.35, 0.35)
