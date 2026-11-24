class_name MenuBackground
extends ColorRect
## Animated bunker-wall backdrop for menus (see shaders/menu_bg.gdshader).

const SHADER := preload("res://shaders/menu_bg.gdshader")


func _init(red_alert: float = 0.35, lamp: Vector2 = Vector2(0.3, -0.05)) -> void:
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("red_alert", red_alert)
	m.set_shader_parameter("lamp_pos", lamp)
	material = m
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	resized.connect(_on_resized)
	_on_resized()


func _on_resized() -> void:
	(material as ShaderMaterial).set_shader_parameter("resolution", size)
