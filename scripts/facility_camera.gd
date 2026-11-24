class_name FacilityCamera
extends Camera2D
## Top-down camera: WASD/arrow keys to pan, middle mouse drag to pan,
## mouse wheel to zoom toward the cursor.

const PAN_SPEED := 900.0
const ZOOM_STEP := 1.15
const MIN_ZOOM := 0.2
const MAX_ZOOM := 5.0

var world_size := Vector2.ZERO
var speed_multiplier := 1.0
var edge_scroll := false
const EDGE_MARGIN := 12.0
var _dragging := false


func _process(delta: float) -> void:
	if Input.is_key_pressed(KEY_CTRL) or Input.is_key_pressed(KEY_META):
		return
	var dir := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		dir.x -= 1
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		dir.x += 1
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		dir.y -= 1
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		dir.y += 1
	if edge_scroll and get_window().has_focus():
		var mp := get_viewport().get_mouse_position()
		var vs := get_viewport_rect().size
		var inside := Rect2(Vector2.ZERO, vs).has_point(mp)
		if inside:
			if mp.x < EDGE_MARGIN:
				dir.x -= 1
			elif mp.x > vs.x - EDGE_MARGIN:
				dir.x += 1
			if mp.y < EDGE_MARGIN:
				dir.y -= 1
			elif mp.y > vs.y - EDGE_MARGIN:
				dir.y += 1
	if dir != Vector2.ZERO:
		var speed := speed_multiplier * PAN_SPEED * (2.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
		position += dir.normalized() * speed * delta / zoom.x
		_clamp()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_MIDDLE:
			_dragging = mb.pressed
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom_at(ZOOM_STEP, mb.position)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom_at(1.0 / ZOOM_STEP, mb.position)
	elif event is InputEventMouseMotion and _dragging:
		position -= (event as InputEventMouseMotion).relative / zoom.x
		_clamp()


## Zooms by `factor`, keeping the world point under `screen_pos` fixed.
func zoom_at(factor: float, screen_pos: Vector2) -> void:
	var half := get_viewport_rect().size / 2.0
	var world_before := position + (screen_pos - half) / zoom.x
	var z := clampf(zoom.x * factor, MIN_ZOOM, MAX_ZOOM)
	zoom = Vector2(z, z)
	position = world_before - (screen_pos - half) / z
	_clamp()


func _clamp() -> void:
	if world_size != Vector2.ZERO:
		position = position.clamp(Vector2.ZERO, world_size)
