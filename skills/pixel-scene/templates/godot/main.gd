extends Node2D
## pixel-scene runtime: builds the lit, animated scene from art/built.json; `--shot PATH --at N` saves frame N.

const ART := "res://art/"
var SCALE := 3.0
var PERIOD := 9.0

var sc: Dictionary
var amb: Color
var flick: Array = []
var flies: Array = []
var frame := 0
var shot := ""
var shot_at := 90
var show_collision := false
var dot_tex: Texture2D
var px_tex: Texture2D


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	for i in args.size():
		if args[i] == "--shot":
			shot = args[i + 1]
		elif args[i] == "--at":
			shot_at = int(args[i + 1])
		elif args[i] == "--collision":
			show_collision = true
	sc = JSON.parse_string(FileAccess.get_file_as_string(ART + "built.json"))
	PERIOD = float(sc["period"])
	SCALE = 1920.0 / float(sc["size"][0])
	var a: Array = sc["ambient"]
	amb = Color8(a[0], a[1], a[2])
	dot_tex = _dot(15, 1.6)
	px_tex = _square()
	var world := _layer(0)
	var glow := _layer(1)
	var cm := CanvasModulate.new()
	cm.color = amb
	world.add_child(cm)
	var g := {}
	for nm in ["ground", "shade", "plateau", "water", "fall", "bridge", "ysort", "canopy", "fg"]:
		var n := Node2D.new()
		n.name = nm
		world.add_child(n)
		g[nm] = n
	g["ysort"].y_sort_enabled = true
	g["plateau"].y_sort_enabled = true
	var nodes: Array = sc["nodes"]
	nodes.sort_custom(func(p, q): return p["sort"] < q["sort"])
	for n in nodes:
		if n["layer"] == "fall":
			_waterfall(n, g["fall"])
		elif n["layer"] == "shade":
			_shade(n, g["shade"])
		else:
			_sprite(n, g[n["layer"]])
	_water(g["water"])
	_lights(world, glow)
	_atmosphere(glow)
	_emitters(world, glow)
	_post()
	_collisions(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_CANVAS
	env.glow_enabled = true
	env.glow_hdr_threshold = 0.75
	env.glow_intensity = 0.7
	env.glow_bloom = 0.04
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.set_glow_level(1, 0.6)
	env.set_glow_level(2, 1.0)
	env.set_glow_level(3, 0.7)
	env.set_glow_level(4, 0.3)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	print("SLICE nodes ", nodes.size(), " lights ", sc["lights"].size(), " ", RenderingServer.get_video_adapter_name())


func _layer(z: int) -> CanvasLayer:
	var l := CanvasLayer.new()
	l.layer = z
	l.transform = Transform2D().scaled(Vector2(SCALE, SCALE))
	add_child(l)
	return l


func _img(name: String) -> Texture2D:
	return ImageTexture.create_from_image(Image.load_from_file(ART + name))


func _sprite(n: Dictionary, parent: Node2D) -> void:
	var f: Dictionary = n["files"]
	var ct := CanvasTexture.new()
	ct.diffuse_texture = _img(f["albedo"])
	ct.normal_texture = _img(f["normal"])
	var s := Sprite2D.new()
	s.texture = ct
	s.centered = false
	s.position = Vector2(n["x"], n["sort"])
	s.offset = Vector2(0, n["y"] - n["sort"])
	if f.has("sway") and n["sway"] > 0.0:
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/sway.gdshader")
		m.set_shader_parameter("sway_tex", _img(f["sway"]))
		m.set_shader_parameter("tex_size", Vector2(n["w"], n["h"]))
		m.set_shader_parameter("amp", n["sway"])
		m.set_shader_parameter("phase", float(n["x"]) * 0.07 + float(n["y"]) * 0.03)
		m.set_shader_parameter("period", PERIOD)
		s.material = m
	parent.add_child(s)
	if f.has("emissive"):
		var e := Sprite2D.new()
		e.texture = _img(f["emissive"])
		e.centered = false
		e.offset = s.offset
		var em := CanvasItemMaterial.new()
		em.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		em.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		e.material = em
		e.modulate = Color(0.5 / amb.r, 0.5 / amb.g, 0.5 / amb.b)
		s.add_child(e)
		flick.append([e, 1.0, 0.12, float(n["x"]) * 0.1, "mod"])


func _shade(n: Dictionary, parent: Node2D) -> void:
	var s := Sprite2D.new()
	s.texture = _img(n["files"]["albedo"])
	s.centered = false
	s.position = Vector2(n["x"], n["y"])
	var m := CanvasItemMaterial.new()
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	s.material = m
	parent.add_child(s)


func _water(parent: Node2D) -> void:
	var bb := BackBufferCopy.new()
	bb.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	parent.add_child(bb)
	var s := Sprite2D.new()
	s.texture = _img("water.png")
	s.centered = false
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/water.gdshader")
	m.set_shader_parameter("waterline", float(sc["waterline"]))
	m.set_shader_parameter("art", Vector2(sc["size"][0], sc["size"][1]))
	m.set_shader_parameter("cliff", float(sc["cliff"]))
	m.set_shader_parameter("moon", Vector2(sc["moon_reflect"][0], sc["moon_reflect"][1]))
	m.set_shader_parameter("ambient", Vector3(amb.r, amb.g, amb.b))
	m.set_shader_parameter("period", PERIOD)
	s.material = m
	parent.add_child(s)


func _waterfall(n: Dictionary, parent: Node2D) -> void:
	var r := ColorRect.new()
	r.position = Vector2(n["x"], n["y"])
	r.size = Vector2(n["w"], n["h"])
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/fall.gdshader")
	m.set_shader_parameter("size", Vector2(n["w"], n["h"]))
	m.set_shader_parameter("period", PERIOD)
	r.material = m
	parent.add_child(r)


func _radial(r: int, falloff: float = 2.0) -> Texture2D:
	var img := Image.create(r * 2, r * 2, false, Image.FORMAT_RGBA8)
	for y in r * 2:
		for x in r * 2:
			var d := clampf(1.0 - Vector2(x - r + 0.5, y - r + 0.5).length() / r, 0.0, 1.0)
			img.set_pixel(x, y, Color(1, 1, 1, pow(d, falloff)))
	return ImageTexture.create_from_image(img)


func _dot(size: int, falloff: float) -> Texture2D:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var c := size / 2
	for y in size:
		for x in size:
			var d := Vector2(x - c, y - c).length()
			var v := 1.0 if (absi(x - c) <= 1 and absi(y - c) <= 1) else pow(clampf(1.0 - d / c, 0.0, 1.0), falloff) * 0.6
			img.set_pixel(x, y, Color(1, 1, 1, v))
	return ImageTexture.create_from_image(img)


func _square() -> Texture2D:
	var img := Image.create(3, 3, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 1, 1, 1))
	return ImageTexture.create_from_image(img)


func _lights(world: CanvasLayer, glow: CanvasLayer) -> void:
	var k: float = 1.35 / (amb.r + amb.g + amb.b)
	var moon: Dictionary = sc["moon"]
	var dl := DirectionalLight2D.new()
	var mc: Array = moon["color"]
	dl.color = Color8(mc[0], mc[1], mc[2])
	dl.energy = moon["energy"]
	dl.height = moon["height"]
	dl.rotation_degrees = 50.0
	world.add_child(dl)
	var tex_cache := {}
	for l in sc["lights"]:
		var p := PointLight2D.new()
		var col: Array = l["color"]
		p.color = Color8(col[0], col[1], col[2])
		p.position = Vector2(l["x"], l["y"])
		p.height = l["z"]
		p.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		p.energy = l["energy"] * k
		if l["kind"] == "moon_pool":
			p.texture = _img("dapple.png")
			p.texture_scale = float(l["radius"]) * 2.0 / 256.0
			p.energy = l["energy"] * k * 0.6
			flick.append([p, p.energy, 0.06, 0.0, "energy"])
		else:
			var r := int(l["radius"])
			if not tex_cache.has(r):
				tex_cache[r] = _radial(r)
			p.texture = tex_cache[r]
			if l.has("flicker"):
				flick.append([p, p.energy, float(l["flicker"]), float(l["x"]) * 0.37, "energy"])
		world.add_child(p)
		if l["kind"] == "firefly":
			flies.append([p, Vector2(l["x"], l["y"]), float(l["phase"])])
			var h := _halo(glow, Vector2(l["x"], l["y"]), Color8(255, 220, 130), 10.0, 0.5)
			flies.append([h, Vector2(l["x"], l["y"]), float(l["phase"])])
	for l in sc["lights"]:
		if l["kind"] == "point" and float(l["radius"]) >= 100.0:
			var c: Array = l["color"]
			var h := _halo(glow, Vector2(l["x"], l["y"]), Color8(c[0], c[1], c[2]), float(l["radius"]) * 0.4, 0.16)
			flick.append([h, 0.16, float(l.get("flicker", 0.1)), float(l["x"]) * 0.37, "alpha"])


func _halo(parent: Node, pos: Vector2, col: Color, radius: float, alpha: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _radial(64, 2.2)
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	s.position = pos
	s.scale = Vector2.ONE * radius / 64.0
	s.modulate = Color(col.r, col.g, col.b, alpha)
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	s.material = m
	parent.add_child(s)
	return s


func _atmosphere(glow: CanvasLayer) -> void:
	var size: Array = sc["size"]
	var fog := ColorRect.new()
	fog.size = Vector2(size[0], size[1])
	var fm := ShaderMaterial.new()
	fm.shader = load("res://shaders/fog.gdshader")
	fm.set_shader_parameter("mask", _img("fog.png"))
	fm.set_shader_parameter("period", PERIOD)
	fm.set_shader_parameter("art", Vector2(size[0], size[1]))
	fog.material = fm
	glow.add_child(fog)
	var haze := TextureRect.new()
	var gt := GradientTexture2D.new()
	gt.gradient = _grad([[0.0, Color(sc["haze"][0], sc["haze"][1], sc["haze"][2], 1.0)], [0.2, Color(sc["haze"][0] * 0.4, sc["haze"][1] * 0.4, sc["haze"][2] * 0.4, 1.0)], [0.4, Color(0, 0, 0, 1)], [1.0, Color(0, 0, 0, 1)]])
	gt.fill_from = Vector2(0, 0)
	gt.fill_to = Vector2(0, 1)
	gt.width = 4
	gt.height = 256
	haze.texture = gt
	haze.size = Vector2(size[0], size[1])
	haze.stretch_mode = TextureRect.STRETCH_SCALE
	haze.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var hm := CanvasItemMaterial.new()
	hm.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	haze.material = hm
	glow.add_child(haze)
	if sc["moon_gap"] == null:
		return
	var rays := ColorRect.new()
	rays.size = fog.size
	var rm := ShaderMaterial.new()
	rm.shader = load("res://shaders/rays.gdshader")
	var gap: Array = sc["moon_gap"]
	rm.set_shader_parameter("origin", Vector2(gap[0], gap[1] - 30))
	rm.set_shader_parameter("period", PERIOD)
	rm.set_shader_parameter("art", Vector2(size[0], size[1]))
	rm.set_shader_parameter("strength", float(sc["rays"]))
	rays.material = rm
	glow.add_child(rays)


func _particles(parent: Node, pos: Vector2, amount: int, life: float, box: Vector2, vel: Vector2, grav: Vector2,
		ramp: Gradient, tex: Texture2D, scale: float, add: bool, turb: float = 0.0, spread: float = 30.0) -> GPUParticles2D:
	var p := GPUParticles2D.new()
	p.position = pos
	p.amount = amount
	p.lifetime = life
	p.preprocess = life
	p.texture = tex
	p.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if tex == dot_tex else CanvasItem.TEXTURE_FILTER_NEAREST
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(box.x, box.y, 0)
	m.direction = Vector3(vel.normalized().x, vel.normalized().y, 0) if vel.length() > 0.0 else Vector3(0, -1, 0)
	m.spread = spread
	m.initial_velocity_min = vel.length() * 0.5
	m.initial_velocity_max = vel.length()
	m.gravity = Vector3(grav.x, grav.y, 0)
	m.scale_min = scale
	m.scale_max = scale * 1.4
	var gt := GradientTexture1D.new()
	gt.gradient = ramp
	m.color_ramp = gt
	if turb > 0.0:
		m.turbulence_enabled = true
		m.turbulence_noise_strength = turb
		m.turbulence_noise_scale = 3.0
		m.turbulence_influence_min = 0.05
		m.turbulence_influence_max = 0.15
	p.process_material = m
	if add:
		var cm := CanvasItemMaterial.new()
		cm.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		p.material = cm
	parent.add_child(p)
	return p


func _grad(stops: Array) -> Gradient:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array(stops.map(func(s): return s[0]))
	g.colors = PackedColorArray(stops.map(func(s): return s[1]))
	return g


func _emitters(world: CanvasLayer, glow: CanvasLayer) -> void:
	var size: Array = sc["size"]
	var cx: float = size[0] * 0.5
	var cy: float = size[1] * 0.58
	var gold := Color(1.0, 0.86, 0.45)
	var mint := Color(0.5, 1.0, 0.8)
	if sc["motes"]:
		_motes(glow, cx, cy, gold, mint)
	_moon_dust(glow)
	for e in sc["emit"]:
		_emit(e, world, glow)
	var fc: Array = sc["falling"]
	var fall := Color(fc[0], fc[1], fc[2])
	_particles(world, Vector2(size[0] * 0.5, -6), 7, 9.0, Vector2(size[0] * 0.47, 4), Vector2(3, 10), Vector2(0, 3),
		_grad([[0.0, Color(fall, 0)], [0.1, fall], [0.9, fall * 0.7], [1.0, Color(fall * 0.7, 0)]]),
		_leaf(), 1.0, false, 1.0, 30.0)


func _motes(glow: CanvasLayer, cx: float, cy: float, gold: Color, mint: Color) -> void:
	_particles(glow, Vector2(cx, cy), 46, 7.0, Vector2(cx - 20, cy * 0.67), Vector2(4, -3), Vector2.ZERO,
		_grad([[0.0, Color(gold, 0)], [0.2, gold], [0.35, Color(gold, 0.2)], [0.5, gold], [0.8, Color(gold, 0.6)], [1.0, Color(gold, 0)]]),
		dot_tex, 0.33, true, 0.6, 180.0)
	_particles(glow, Vector2(cx - 20, cy - 10), 18, 6.0, Vector2(cx - 60, cy * 0.57), Vector2(3, -2), Vector2.ZERO,
		_grad([[0.0, Color(mint, 0)], [0.3, mint], [0.6, Color(mint, 0.3)], [1.0, Color(mint, 0)]]),
		dot_tex, 0.28, true, 0.6, 180.0)


func _moon_dust(glow: CanvasLayer) -> void:
	if sc["moon_gap"] == null:
		return
	_particles(glow, Vector2(sc["moon_gap"][0] + 24, sc["moon_gap"][1] + 100), 40, 8.0, Vector2(40, 70), Vector2(2, 3), Vector2.ZERO,
		_grad([[0.0, Color(0.7, 0.8, 1.0, 0)], [0.5, Color(0.7, 0.8, 1.0, 0.55)], [1.0, Color(0.7, 0.8, 1.0, 0)]]),
		px_tex, 0.11, true, 0.3, 180.0)


func _emit(e: Dictionary, world: CanvasLayer, glow: CanvasLayer) -> void:
	var pos := Vector2(e["x"], e["y"])
	match e["kind"]:
		"fire":
			_particles(glow, pos, 110, 0.9, Vector2(4, 1.5), Vector2(0, -20), Vector2(0, -26),
				_grad([[0.0, Color(1, 0.97, 0.7)], [0.25, Color(1, 0.78, 0.3)], [0.55, Color(1, 0.45, 0.12)], [0.8, Color(0.75, 0.15, 0.08, 0.7)], [1.0, Color(0.5, 0.1, 0.1, 0)]]),
				px_tex, 0.34, true, 0.4, 14.0)
			_particles(glow, pos, 10, 2.2, Vector2(3, 1), Vector2(0, -30), Vector2(0, -6),
				_grad([[0.0, Color(1, 0.9, 0.5)], [0.7, Color(1, 0.5, 0.15, 0.8)], [1.0, Color(1, 0.3, 0.1, 0)]]),
				px_tex, 0.34, true, 1.2, 25.0)
			_particles(world, pos + Vector2(0, -8), 16, 3.5, Vector2(2, 1), Vector2(2, -12), Vector2(3, -4),
				_grad([[0.0, Color(0.6, 0.62, 0.75, 0)], [0.3, Color(0.6, 0.62, 0.75, 0.35)], [1.0, Color(0.6, 0.62, 0.75, 0)]]),
				dot_tex, 0.5, false, 0.5, 12.0)
			_halo(glow, pos + Vector2(0, -6), Color(1, 0.55, 0.2), 60.0, 0.32)
		"motes":
			var a := Color(1, 0.6, 0.95)
			var b := Color(0.6, 0.4, 1, 0)
			if e.has("color"):
				var ec: Array = e["color"]
				a = Color8(ec[0], ec[1], ec[2])
				b = Color(a.r, a.g * 0.7, a.b * 0.5, 0)
			_particles(glow, pos, 28, 3.0, Vector2(e["w"], e["h"]), Vector2(0, -12), Vector2(0, -3),
				_grad([[0.0, Color(a, 0)], [0.3, a], [1.0, b]]), px_tex, 0.34, true, 0.6, 20.0)
		"mist":
			_particles(glow, pos, 34, 2.4, Vector2(e["w"] * 0.5, 2), Vector2(0, 8), Vector2(0, -3),
				_grad([[0.0, Color(0.8, 0.88, 1, 0)], [0.25, Color(0.8, 0.88, 1, 0.22)], [1.0, Color(0.8, 0.88, 1, 0)]]),
				dot_tex, 1.2, false, 0.8, 70.0)
		"leaves", "petals":
			var lc := Color(0.45, 0.75, 0.6) if e["kind"] == "leaves" else Color(1.0, 0.55, 0.85)
			if e.has("color"):
				var ec: Array = e["color"]
				lc = Color8(ec[0], ec[1], ec[2])
			var n := 4 if e["kind"] == "leaves" else 3
			_particles(world if e["kind"] == "leaves" else glow, pos, n, 6.0, Vector2(e["w"], e["h"]), Vector2(3, 7), Vector2(0, 2),
				_grad([[0.0, Color(lc, 0)], [0.15, lc], [0.8, Color(lc, 0.8)], [1.0, Color(lc, 0)]]),
				_leaf(), 1.0, e["kind"] == "petals", 1.2, 40.0)
		"halo":
			var c: Array = e["color"]
			var h := _halo(glow, pos, Color8(c[0], c[1], c[2]), float(e["size"]), 0.35)
			flick.append([h, 0.35, 0.15, pos.x * 0.37, "alpha"])


func _leaf() -> Texture2D:
	var img := Image.create(2, 1, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 1, 1, 1))
	return ImageTexture.create_from_image(img)


func _post() -> void:
	var post := CanvasLayer.new()
	post.layer = 5
	add_child(post)
	var r := ColorRect.new()
	r.size = Vector2(1920, 1080)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/post.gdshader")
	m.set_shader_parameter("dof", float(sc["dof"]))
	r.material = m
	post.add_child(r)


func _collisions(world: CanvasLayer) -> void:
	var body := StaticBody2D.new()
	world.add_child(body)
	var polys: Array = []
	for c in sc["collide"]:
		var pts := PackedVector2Array()
		if c[0] == "rect":
			pts = PackedVector2Array([Vector2(c[1], c[2]), Vector2(c[1] + c[3], c[2]), Vector2(c[1] + c[3], c[2] + c[4]), Vector2(c[1], c[2] + c[4])])
		else:
			for i in 12:
				var a := TAU * i / 12.0
				pts.append(Vector2(c[1] + cos(a) * c[3], c[2] + sin(a) * c[4]))
		polys.append(pts)
	for nm in ["block_face.png", "block_water.png"]:
		var bm := BitMap.new()
		var img := Image.load_from_file(ART + nm)
		img.convert(Image.FORMAT_LA8)
		var conv := Image.create(img.get_width(), img.get_height(), false, Image.FORMAT_RGBA8)
		for y in img.get_height():
			for x in img.get_width():
				conv.set_pixel(x, y, Color(1, 1, 1, img.get_pixel(x, y).r))
		bm.create_from_image_alpha(conv)
		for p in bm.opaque_to_polygons(Rect2i(0, 0, img.get_width(), img.get_height()), 1.5):
			polys.append(p)
	for pts in polys:
		var cp := CollisionPolygon2D.new()
		cp.polygon = pts
		body.add_child(cp)
	print("SLICE collision polygons ", polys.size())
	if show_collision:
		var layer := _layer(6)
		var d := Node2D.new()
		d.set_meta("polys", polys)
		d.draw.connect(func():
			for pts in polys:
				d.draw_colored_polygon(pts, Color(1, 0.2, 0.3, 0.35))
				d.draw_polyline(pts + PackedVector2Array([pts[0]]), Color(1, 0.4, 0.4, 0.9), 0.5))
		layer.add_child(d)


func _process(_delta: float) -> void:
	frame += 1
	var t := frame / 30.0
	var w := TAU / PERIOD
	for f in flick:
		var node = f[0]
		var v: float = 1.0 + (sin(t * w * 5.0 + f[3]) * 0.6 + sin(t * w * 11.0 + f[3] * 2.3) * 0.4) * f[2]
		match f[4]:
			"energy":
				node.energy = f[1] * v
			"alpha":
				node.modulate.a = f[1] * v
			"mod":
				pass
	for fl in flies:
		var base: Vector2 = fl[1]
		var ph: float = fl[2]
		fl[0].position = base + Vector2(sin(t * w + ph) * 26.0, sin(t * w * 2.0 + ph * 1.3) * 10.0)
	if shot != "" and frame == shot_at:
		get_viewport().get_texture().get_image().save_png(shot)
		print("SLICE saved ", shot)
		get_tree().quit()
