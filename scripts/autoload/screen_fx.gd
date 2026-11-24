extends CanvasLayer
## Autoload "ScreenFX": film grain / scanline / vignette overlay above everything,
## plus a fade-to-black used for scene transitions.

const SHADER := preload("res://shaders/screen_fx.gdshader")

var _overlay: ColorRect
var _material: ShaderMaterial
var _fade: ColorRect
var _base_intensity := 1.0


func _ready() -> void:
	layer = 128
	process_mode = Node.PROCESS_MODE_ALWAYS
	_material = ShaderMaterial.new()
	_material.shader = SHADER
	_overlay = ColorRect.new()
	_overlay.material = _material
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_overlay)

	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_fade)

	Settings.changed.connect(_apply)
	_apply()


## Menus use full strength, the game a lighter touch so building stays readable.
func set_intensity(v: float) -> void:
	_base_intensity = v
	_apply()


func _apply() -> void:
	_overlay.visible = Settings.screen_effects
	_material.set_shader_parameter("intensity", _base_intensity)


## Fades to black, calls `between`, then fades back in.
func transition(between: Callable, duration: float = 0.35) -> void:
	_fade.mouse_filter = Control.MOUSE_FILTER_STOP
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", 1.0, duration)
	await tw.finished
	between.call()
	await get_tree().process_frame
	var tw2 := create_tween()
	tw2.tween_property(_fade, "color:a", 0.0, duration)
	await tw2.finished
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
