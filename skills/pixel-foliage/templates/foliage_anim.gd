extends Sprite2D
## Shows the baked wind frame of a pixel-foliage plant: the gust reaches this plant x / speed seconds later.

@export var seq: PackedInt32Array
@export var fps := 12.0
@export var period := 9.0
@export var speed := 120.0
@export var time_offset := 0.0
var _t := 0.0


func _process(delta: float) -> void:
	_t += delta
	var n := seq.size()
	if n == 0:
		return
	var k := int(floor((_t + time_offset - global_position.x / speed) * fps)) % n
	if k < 0:
		k += n
	frame = seq[k]
	for c in get_children():
		if c is Sprite2D:
			c.frame = frame
