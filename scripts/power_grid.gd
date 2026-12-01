class_name PowerGrid
extends RefCounted
## Electricity simulation across all levels.
##
## Cables form networks (4-connected per level). Lift shafts carry cables between levels:
## a cable on the same lift tile on two adjacent levels joins their networks.
## Generators feed the network a cable touches; devices (doors, lifts, lamps, electronics) draw from the
## network a cable on or next to them belongs to. A network is powered when it has at least
## one generator and its demand does not exceed its supply; otherwise everything on it is off.
## Powered lamps then light the tiles around them (light does not pass walls or doors).

const DIRS: Array[Vector2i] = [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]

## Summary of the last computation: {"supply", "demand", "networks", "unpowered", "overloaded"}
static var last_summary := {}
## Broken generators and lamps (Maintenance): level * width * height + index -> true.
static var broken := {}
## Emergency Lighting research: glow of a lamp that has no power (0 = none).
static var emergency_light := 0.0


static func compute(levels: Array) -> Dictionary:
	if levels.is_empty():
		return {}
	var w: int = levels[0].width
	var h: int = levels[0].height
	var n := w * h
	var count := levels.size()
	var parent := PackedInt32Array()
	parent.resize(n * count)
	parent.fill(-1)

	# --- Union-find over cable tiles
	for li in count:
		var f: Facility = levels[li]
		for i in n:
			if f.cables[i] != 0:
				parent[li * n + i] = li * n + i
	for li in count:
		var f: Facility = levels[li]
		for y in h:
			for x in w:
				var i := y * w + x
				if f.cables[i] == 0:
					continue
				if x + 1 < w and f.cables[i + 1] != 0:
					_union(parent, li * n + i, li * n + i + 1)
				if y + 1 < h and f.cables[i + w] != 0:
					_union(parent, li * n + i, li * n + i + w)
				# Lift shafts carry cables between levels
				if li + 1 < count and f.lifts[i] != 0:
					var below: Facility = levels[li + 1]
					if below.lifts[i] != 0 and below.cables[i] != 0:
						_union(parent, li * n + i, (li + 1) * n + i)

	var nets := {}  # root -> {"supply", "demand"}

	# --- Generators
	for li in count:
		var f: Facility = levels[li]
		for i in n:
			var obj := int(f.objects[i])
			if not Defs.is_gen_anchor(obj) or broken.has(li * n + i):
				continue
			var gs := Defs.gen_size(obj)
			var tiles: Array[int] = []
			for dy in gs:
				for dx in gs:
					tiles.append(i + dy * w + dx)
			var root := _touching_root(parent, levels, li, tiles, w, h, n, true)
			if root >= 0:
				_net(nets, root)["supply"] += Defs.gen_output(obj)

	# --- Devices: [{"tiles": [[level, index], ...], "demand": int, "root": int}]
	var devices: Array[Dictionary] = []
	for li in count:
		var f: Facility = levels[li]
		var seen_gate := {}
		for i in n:
			var c := Vector2i(i % w, i / w)
			var door := int(f.doors[i])
			if door != 0:
				if door == Defs.Door.CONTAINMENT:
					if seen_gate.has(i):
						continue
					var run := f.gate_run(c)
					var width: int = Defs.DOORS[door]["width"]
					var k := run.find(c)
					var group: Array = []
					for j in range(k - k % width, mini(k - k % width + width, run.size())):
						group.append([li, f.idx(run[j])])
						seen_gate[f.idx(run[j])] = true
					devices.append({"tiles": group, "demand": int(Defs.DOORS[door]["power"])})
				else:
					devices.append({"tiles": [[li, i]], "demand": int(Defs.DOORS[door]["power"])})
			if (f.objects[i] == Defs.Obj.LAMP or f.objects[i] == Defs.Obj.WALL_LAMP) and not broken.has(li * n + i):
				devices.append({"tiles": [[li, i]], "demand": Defs.lamp_power})
			var fv := int(f.furniture[i])
			if fv != 0 and fv != Defs.FURN_PART:
				var fid := Defs.furn_id(fv)
				var fp := int(Defs.FURNITURE[fid]["power"]) if Defs.FURNITURE.has(fid) else 0
				if fp > 0:
					var ftiles: Array = []
					for fc: Vector2i in f.furniture_tiles(c):
						ftiles.append([li, f.idx(fc)])
					devices.append({"tiles": ftiles, "demand": fp})
	# Lifts: one device spanning every level
	var f0: Facility = levels[0]
	for i in n:
		var v := int(f0.lifts[i])
		if not f0.is_lift_anchor_value(v):
			continue
		var size := Defs.lift_size(v)
		var tiles: Array = []
		for li in count:
			for dy in size:
				for dx in size:
					tiles.append([li, i + dy * w + dx])
		devices.append({"tiles": tiles, "demand": int(Defs.LIFTS[v]["power"]), "lift": v})

	for d in devices:
		var root := -1
		for t: Array in d["tiles"]:
			root = _touching_root(parent, levels, t[0], [t[1]], w, h, n, true)
			if root >= 0:
				break
		d["root"] = root
		if root >= 0:
			_net(nets, root)["demand"] += int(d["demand"])

	# --- Results
	var supply := 0
	var demand := 0
	var overloaded := 0
	for root: int in nets:
		var net: Dictionary = nets[root]
		supply += int(net["supply"])
		demand += int(net["demand"])
		net["powered"] = net["supply"] > 0 and net["demand"] <= net["supply"]
		if net["supply"] > 0 and net["demand"] > net["supply"]:
			overloaded += 1

	for li in count:
		var f: Facility = levels[li]
		f.power_state.fill(0)
		f.cable_status.fill(0)
		f.personnel_lift_ok = false
		f.freight_lift_ok = false
		for i in n:
			if f.cables[i] == 0:
				continue
			var root := _find(parent, li * n + i)
			var net: Dictionary = nets.get(root, {"supply": 0, "demand": 0, "powered": false})
			if net["supply"] == 0:
				f.cable_status[i] = 3
			elif net["powered"]:
				f.cable_status[i] = 1
			else:
				f.cable_status[i] = 2

	var unpowered := 0
	var personnel_ok := false
	var freight_ok := false
	for d in devices:
		var on := false
		if int(d["root"]) >= 0:
			on = bool(nets[d["root"]].get("powered", false))
		if not on:
			unpowered += 1
		for t: Array in d["tiles"]:
			levels[t[0]].power_state[t[1]] = 1 if on else 2
		if on and d.has("lift"):
			if d["lift"] == Defs.LIFT_PERSONNEL:
				personnel_ok = true
			else:
				freight_ok = true
	for f: Facility in levels:
		f.personnel_lift_ok = personnel_ok
		f.freight_lift_ok = freight_ok
		_compute_light(f)

	last_summary = {"supply": supply, "demand": demand, "networks": nets.size(),
		"unpowered": unpowered, "overloaded": overloaded}
	return last_summary


## Root of a cable network on or next to any of `tiles` (indices on level li), or -1.
static func _touching_root(parent: PackedInt32Array, levels: Array, li: int, tiles: Array, w: int, h: int,
		n: int, include_neighbours: bool) -> int:
	var f: Facility = levels[li]
	for i: int in tiles:
		if f.cables[i] != 0:
			return _find(parent, li * n + i)
	for i: int in tiles:
		var x := i % w
		var y := i / w
		for d in DIRS:
			var nx := x + d.x
			var ny := y + d.y
			if nx < 0 or ny < 0 or nx >= w or ny >= h:
				continue
			var j := ny * w + nx
			if f.cables[j] != 0:
				return _find(parent, li * n + j)
	return -1


static func _net(nets: Dictionary, root: int) -> Dictionary:
	if not nets.has(root):
		nets[root] = {"supply": 0, "demand": 0, "powered": false}
	return nets[root]


static func _find(parent: PackedInt32Array, a: int) -> int:
	var r := a
	while parent[r] != r:
		r = parent[r]
	while parent[a] != r:
		var next := parent[a]
		parent[a] = r
		a = next
	return r


static func _union(parent: PackedInt32Array, a: int, b: int) -> void:
	var ra := _find(parent, a)
	var rb := _find(parent, b)
	if ra != rb:
		parent[ra] = rb


## Light from powered lamps, spreading through open tiles (not walls or doors).
static func _compute_light(f: Facility) -> void:
	var w := f.width
	var h := f.height
	var acc := PackedFloat32Array()
	acc.resize(w * h)
	acc.fill(0.0)
	for i in w * h:
		var obj := int(f.objects[i])
		if obj != Defs.Obj.LAMP and obj != Defs.Obj.WALL_LAMP:
			continue
		var glow := 1.0
		if f.power_state[i] != 1:
			# Unpowered (but not broken: broken lamps aren't devices, so they stay at 0)
			if emergency_light <= 0.0 or f.power_state[i] != 2:
				continue
			glow = emergency_light
		var lc := Vector2i(i % w, i / w)
		var r := Defs.LAMP_RADIUS
		if obj == Defs.Obj.WALL_LAMP:
			# Shines from the wall onto the floor in front of it
			lc += Vector2i.DOWN
			r = Defs.WALL_LAMP_RADIUS
			if not f.in_bounds(lc) or f.is_solid(lc):
				continue
		var ri := int(ceil(r))
		# Flood fill within the radius so light stays inside rooms
		var visited := {lc: true}
		var queue: Array[Vector2i] = [lc]
		while not queue.is_empty():
			var c: Vector2i = queue.pop_back()
			var dist := Vector2(c - lc).length()
			var k := c.y * w + c.x
			acc[k] = acc[k] + glow * pow(clampf(1.0 - dist / r, 0.0, 1.0), 0.7)
			for d in DIRS:
				var nc := c + d
				if visited.has(nc) or not f.in_bounds(nc):
					continue
				if absi(nc.x - lc.x) > ri or absi(nc.y - lc.y) > ri:
					continue
				visited[nc] = true
				if f.is_solid(nc):
					continue  # light stops at walls and doors
				queue.append(nc)
	for i in w * h:
		f.light[i] = int(clampf(acc[i], 0.0, 1.0) * 255.0)
	# Walls take the brightest neighbour so their faces are lit too
	var lit := f.light.duplicate()
	for y in h:
		for x in w:
			var i := y * w + x
			if not f.is_solid(Vector2i(x, y)):
				continue
			var best := 0
			for d in DIRS:
				var nx := x + d.x
				var ny := y + d.y
				if nx >= 0 and ny >= 0 and nx < w and ny < h:
					best = maxi(best, int(lit[ny * w + nx]))
			f.light[i] = best
