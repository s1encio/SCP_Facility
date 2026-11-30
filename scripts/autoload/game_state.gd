extends Node
## Autoload "GameState": carries choices between scenes and manages save slots.

const MENU_SCENE := "res://scenes/main_menu.tscn"
const NEW_GAME_SCENE := "res://scenes/new_game.tscn"
const GAME_SCENE := "res://scenes/game.tscn"

## Set before switching to the game scene. Exactly one of these is used.
var pending_new: Dictionary = {}  ## {"location": String, "name": String, "seed": int}
var pending_load: String = ""     ## path of a save file


func start_new(location_id: String, site_name: String, seed_value: int) -> void:
	pending_new = {"location": location_id, "name": site_name, "seed": seed_value}
	pending_load = ""
	_load_game()


## Starts the ready-made example facility (see scripts/example_site.gd).
func start_example() -> void:
	pending_new = {"location": ExampleSite.LOCATION, "name": ExampleSite.NAME, "seed": ExampleSite.SEED, "example": true}
	pending_load = ""
	_load_game()


func load_save(path: String) -> void:
	pending_load = path
	pending_new = {}
	_load_game()


func go_to_menu() -> void:
	_change(MENU_SCENE)


func go_to_new_game() -> void:
	_change(NEW_GAME_SCENE)


func quit_game() -> void:
	get_tree().quit()


## Shows the loading screen, which loads the game scene in the background and switches to it.
func _load_game() -> void:
	get_tree().paused = false
	var go := func() -> void:
		var ls := LoadingScreen.new()
		var old := get_tree().current_scene
		get_tree().root.add_child(ls)
		get_tree().current_scene = ls
		if old:
			old.queue_free()
	var fx := get_node_or_null("/root/ScreenFX")
	if fx and is_inside_tree():
		fx.transition(go)
	else:
		go.call()


func _change(scene: String) -> void:
	get_tree().paused = false
	var fx := get_node_or_null("/root/ScreenFX")
	if fx and is_inside_tree():
		fx.transition(func() -> void: get_tree().change_scene_to_file(scene))
	else:
		get_tree().change_scene_to_file(scene)


# ---------------------------------------------------------------- save slots

func slot_path(site_name: String) -> String:
	var slug := ""
	for ch in site_name.to_lower():
		slug += ch if (ch >= "a" and ch <= "z") or (ch >= "0" and ch <= "9") else "_"
	if slug.strip_edges() == "" or slug.replace("_", "") == "":
		slug = "site"
	return "%s/%s.json" % [Defs.SAVE_DIR, slug]


func write_save(path: String, data: Dictionary) -> Error:
	DirAccess.make_dir_recursive_absolute(Defs.SAVE_DIR)
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(JSON.stringify(data))
	f.close()
	return OK


## Returns the parsed save, or an empty Dictionary if missing/corrupt.
func read_save(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary:
		return {}
	var d: Dictionary = parsed
	if not (d.has("facility") or d.has("levels")):
		return {}
	return parsed


## Save summaries, newest first: {"path", "name", "location", "money", "saved_at"}
func list_saves() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var dir := DirAccess.open(Defs.SAVE_DIR)
	if dir == null:
		return out
	for file in dir.get_files():
		if not file.ends_with(".json"):
			continue
		var path := "%s/%s" % [Defs.SAVE_DIR, file]
		var data := read_save(path)
		if data.is_empty():
			continue
		var fac: Dictionary = data["levels"][0] if data.has("levels") else data["facility"]
		out.append({
			"path": path,
			"name": String(data.get("site_name", file.get_basename())),
			"location": String(fac.get("location", Locations.DEFAULT_ID)),
			"money": int(data.get("money", 0)),
			"saved_at": float(data.get("saved_at", 0.0)),
		})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["saved_at"] > b["saved_at"])
	return out


func delete_save(path: String) -> void:
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)
