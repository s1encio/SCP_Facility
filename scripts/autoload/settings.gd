extends Node
## Autoload "Settings": player preferences, stored in user://settings.cfg.

signal changed

const PATH := "user://settings.cfg"

var fullscreen := false
var vsync := true
var master_volume := 0.8
var pan_speed := 1.0
var edge_scroll := false
var show_grid := true


func _ready() -> void:
	load_settings()
	apply()


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	fullscreen = cfg.get_value("display", "fullscreen", fullscreen)
	vsync = cfg.get_value("display", "vsync", vsync)
	master_volume = cfg.get_value("audio", "master_volume", master_volume)
	pan_speed = cfg.get_value("controls", "pan_speed", pan_speed)
	edge_scroll = cfg.get_value("controls", "edge_scroll", edge_scroll)
	show_grid = cfg.get_value("game", "show_grid", show_grid)


func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("display", "fullscreen", fullscreen)
	cfg.set_value("display", "vsync", vsync)
	cfg.set_value("audio", "master_volume", master_volume)
	cfg.set_value("controls", "pan_speed", pan_speed)
	cfg.set_value("controls", "edge_scroll", edge_scroll)
	cfg.set_value("game", "show_grid", show_grid)
	cfg.save(PATH)


func apply() -> void:
	if DisplayServer.get_name() != "headless":
		var mode := DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != mode:
			DisplayServer.window_set_mode(mode)
		DisplayServer.window_set_vsync_mode(
			DisplayServer.VSYNC_ENABLED if vsync else DisplayServer.VSYNC_DISABLED)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(master_volume, 0.0001)))
	changed.emit()


## Set one value by name, apply and persist.
func set_value(key: String, value: Variant) -> void:
	set(key, value)
	apply()
	save_settings()
