class_name Overlay
extends Node2D
## Lightweight layer drawn above the world (build previews, hover cursor).
## Redrawn every time the mouse moves, so the big world layer doesn't have to be.

var draw_callback: Callable


func _draw() -> void:
	if draw_callback.is_valid():
		draw_callback.call(self)
