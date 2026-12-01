extends Node
## Autoload "Audio": procedurally generated sound, no audio files needed.
##  - a low facility drone (mains hum, ventilation rumble, distant metallic thuds)
##  - terminal blips for button hover/press, hooked up to every button automatically

const MIX_RATE := 22050.0

var _drone: AudioStreamPlayer
var _playback: AudioStreamGeneratorPlayback
var _phase := 0.0
var _phase2 := 0.0
var _lfo := 0.0
var _brown := 0.0
var _thud_t := -1.0
var _next_thud := 8.0
var _thud_pitch := 70.0
var _time := 0.0
## Containment breach siren (two-tone wail mixed into the ambience)
var _alarm := false
var _alarm_level := 0.0
var _siren_phase := 0.0

var _blip_hover: AudioStreamWAV
var _blip_press: AudioStreamWAV
var _ui_player: AudioStreamPlayer
var _chime: AudioStreamWAV
var _warn: AudioStreamWAV
var _fx_player: AudioStreamPlayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = MIX_RATE
	gen.buffer_length = 0.4
	_drone = AudioStreamPlayer.new()
	_drone.stream = gen
	_drone.volume_db = -10.0
	add_child(_drone)

	_blip_hover = _make_blip(1500.0, 0.025, 0.18)
	_blip_press = _make_blip(620.0, 0.07, 0.35)
	_ui_player = AudioStreamPlayer.new()
	_ui_player.volume_db = -8.0
	add_child(_ui_player)
	_chime = _make_tones([660.0, 990.0], 0.12, 0.3)
	_warn = _make_tones([330.0, 250.0, 330.0, 250.0], 0.14, 0.32)
	_fx_player = AudioStreamPlayer.new()
	_fx_player.volume_db = -6.0
	add_child(_fx_player)

	get_tree().node_added.connect(_on_node_added)
	Settings.changed.connect(_apply)
	_apply()


func _apply() -> void:
	if Settings.ambient_sound and not _drone.playing:
		_drone.play()
		_playback = _drone.get_stream_playback()
	elif not Settings.ambient_sound and _drone.playing:
		_drone.stop()
		_playback = null


func _process(_delta: float) -> void:
	if _playback == null:
		return
	var frames := _playback.get_frames_available()
	var dt := 1.0 / MIX_RATE
	for i in frames:
		_time += dt
		_phase = fmod(_phase + 50.0 * dt, 1.0)
		_phase2 = fmod(_phase2 + 100.3 * dt, 1.0)
		_lfo = fmod(_lfo + 0.07 * dt, 1.0)
		var hum := sin(TAU * _phase) * 0.06 + sin(TAU * _phase2) * 0.035
		hum *= 0.75 + 0.25 * sin(TAU * _lfo)
		# Ventilation: brown noise
		_brown = clampf(_brown + (randf() * 2.0 - 1.0) * 0.02, -1.0, 1.0) * 0.998
		var air := _brown * 0.22
		# Occasional distant metallic thud
		var thud := 0.0
		if _thud_t < 0.0 and _time > _next_thud:
			_thud_t = 0.0
			_thud_pitch = randf_range(45.0, 90.0)
			_next_thud = _time + randf_range(10.0, 28.0)
		if _thud_t >= 0.0:
			var env := exp(-_thud_t * 5.0)
			thud = (sin(TAU * _thud_pitch * _thud_t) * 0.5 + sin(TAU * _thud_pitch * 2.7 * _thud_t) * 0.15
				+ (randf() * 2.0 - 1.0) * 0.08 * exp(-_thud_t * 30.0)) * env * 0.35
			_thud_t += dt
			if env < 0.001:
				_thud_t = -1.0
		var s := hum + air + thud
		_alarm_level = move_toward(_alarm_level, 1.0 if _alarm else 0.0, dt * 2.0)
		if _alarm_level > 0.0:
			# Slow up-and-down wail between ~520 and ~880 Hz, slightly squared off
			var sweep := 0.5 - 0.5 * cos(TAU * fmod(_time, 2.4) / 2.4)
			_siren_phase = fmod(_siren_phase + (520.0 + 360.0 * sweep) * dt, 1.0)
			var tone := clampf(sin(TAU * _siren_phase) * 1.6, -1.0, 1.0)
			s += tone * 0.07 * _alarm_level
		_playback.push_frame(Vector2(s, s))


func set_alarm(on: bool) -> void:
	_alarm = on


func _on_node_added(node: Node) -> void:
	if node is BaseButton:
		var b := node as BaseButton
		b.mouse_entered.connect(func() -> void:
			if not b.disabled:
				play_ui(_blip_hover))
		b.pressed.connect(func() -> void: play_ui(_blip_press))


func play_ui(stream: AudioStreamWAV) -> void:
	if not Settings.ui_sounds:
		return
	_ui_player.stream = stream
	_ui_player.play()


## Short square-ish blip with a fast decay.
func _make_blip(freq: float, length: float, volume: float) -> AudioStreamWAV:
	var rate := 22050
	var n := int(rate * length)
	var data := PackedByteArray()
	data.resize(n * 2)
	for i in n:
		var t := float(i) / rate
		var env := exp(-t / length * 4.0)
		var v := signf(sin(TAU * freq * t)) * 0.5 + sin(TAU * freq * 2.0 * t) * 0.2
		var sample := int(clampf(v * env * volume, -1.0, 1.0) * 32767.0)
		data.encode_s16(i * 2, sample)
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.stereo = false
	wav.data = data
	return wav


## Directive completed / good news.
func chime() -> void:
	_play_fx(_chime)


## Site event warning.
func warn() -> void:
	_play_fx(_warn)


func _play_fx(stream: AudioStreamWAV) -> void:
	if _fx_player == null or not Settings.ui_sounds:
		return
	_fx_player.stream = stream
	_fx_player.play()


## A few blips one after another.
func _make_tones(freqs: Array, length: float, volume: float) -> AudioStreamWAV:
	var rate := 22050
	var per := int(rate * length)
	var data := PackedByteArray()
	data.resize(per * freqs.size() * 2)
	var k := 0
	for f in freqs:
		for i in per:
			var t := float(i) / rate
			var env := minf(1.0, t * 200.0) * exp(-t * 9.0)
			var v := (sin(TAU * float(f) * t) + 0.3 * sin(TAU * float(f) * 2.0 * t)) * env * volume
			data.encode_s16(k * 2, int(clampf(v, -1.0, 1.0) * 32767.0))
			k += 1
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = rate
	w.data = data
	return w
