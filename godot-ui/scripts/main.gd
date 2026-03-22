extends Control

@onready var title_label: Label = $Root/Title
@onready var subtitle_label: Label = $Root/SubTitle
@onready var input_path_edit: LineEdit = $Root/FormPanel/Form/InputPath
@onready var output_path_edit: LineEdit = $Root/FormPanel/Form/OutputPath
@onready var preset_option: OptionButton = $Root/FormPanel/Form/PresetOption
@onready var scale_edit: LineEdit = $Root/FormPanel/Form/ScaleEdit
@onready var keep_resolution_check: CheckBox = $Root/FormPanel/Form/KeepResolution
@onready var use_ai_check: CheckBox = $Root/FormPanel/Form/UseAI
@onready var ai_backend_option: OptionButton = $Root/FormPanel/Form/AiBackendOption
@onready var detail_strength_option: OptionButton = $Root/FormPanel/Form/DetailStrengthOption
@onready var coreml_model_edit: LineEdit = $Root/FormPanel/Form/CoreMLModel
@onready var status_label: Label = $Root/StatusLabel
@onready var log_text: TextEdit = $Root/LogText
@onready var enhance_btn: Button = $Root/Actions/EnhanceBtn
@onready var refresh_preview_btn: Button = $Root/Actions/RefreshPreviewBtn
@onready var sync_play_btn: Button = $Root/Actions/SyncPlayBtn
@onready var choose_input_btn: Button = $Root/FormPanel/Form/ChooseInput
@onready var choose_output_btn: Button = $Root/FormPanel/Form/ChooseOutput
@onready var progress_bar: ProgressBar = $Root/ProgressBar
@onready var input_dialog: FileDialog = $InputDialog
@onready var output_dialog: FileDialog = $OutputDialog
@onready var input_player: TextureRect = $Root/PreviewGrid/InputPanel/InputBox/InputPlayer
@onready var output_player: TextureRect = $Root/PreviewGrid/OutputPanel/OutputBox/OutputPlayer
@onready var input_player_btn: Button = $Root/PreviewGrid/InputPanel/InputBox/InputPlayerBtn
@onready var output_player_btn: Button = $Root/PreviewGrid/OutputPanel/OutputBox/OutputPlayerBtn
@onready var input_timer: Timer = $InputTimer
@onready var output_timer: Timer = $OutputTimer
@onready var busy_timer: Timer = $BusyTimer

var worker: Thread
var job: Dictionary = {}
var busy_mode: String = ""
var progress_file_abs: String = ""
var enhance_duration_ms: float = 0.0
var last_output_file_abs: String = ""

var input_frames: PackedStringArray = PackedStringArray()
var output_frames: PackedStringArray = PackedStringArray()
var input_frame_idx: int = 0
var output_frame_idx: int = 0


func _ready() -> void:
	DisplayServer.window_set_min_size(Vector2i(960, 620))
	var screen_rect := DisplayServer.screen_get_usable_rect()
	var target_w := int(float(screen_rect.size.x) * 0.9)
	var target_h := int(float(screen_rect.size.y) * 0.9)
	if target_w < 960:
		target_w = 960
	if target_h < 620:
		target_h = 620
	var target_size := Vector2i(target_w, target_h)
	DisplayServer.window_set_size(target_size)
	var center_pos := screen_rect.position + (screen_rect.size - target_size) / 2
	DisplayServer.window_set_position(center_pos)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)

	_apply_modern_style()
	for name in ["fast", "balanced", "quality"]:
		preset_option.add_item(name)
	preset_option.select(2)
	for name in ["realesrgan", "coreml"]:
		ai_backend_option.add_item(name)
	ai_backend_option.add_item("mlx")
	ai_backend_option.select(2)
	for name in ["light", "medium", "strong"]:
		detail_strength_option.add_item(name)
	detail_strength_option.select(1)

	var project_root := _project_root()
	input_path_edit.text = project_root.path_join("samples/input.mp4")
	output_path_edit.text = project_root.path_join("outputs")
	coreml_model_edit.text = project_root.path_join("tools/coreml/RealESRGAN.mlpackage")

	choose_input_btn.pressed.connect(_on_choose_input_pressed)
	choose_output_btn.pressed.connect(_on_choose_output_pressed)
	input_dialog.file_selected.connect(_on_input_selected)
	output_dialog.file_selected.connect(_on_output_selected)
	enhance_btn.pressed.connect(_on_enhance_pressed)
	refresh_preview_btn.pressed.connect(_on_refresh_preview_pressed)
	sync_play_btn.pressed.connect(_on_sync_play_toggle)
	input_player_btn.pressed.connect(_on_input_player_toggle)
	output_player_btn.pressed.connect(_on_output_player_toggle)
	input_timer.timeout.connect(_on_input_timer_tick)
	output_timer.timeout.connect(_on_output_timer_tick)
	busy_timer.timeout.connect(_on_busy_tick)

	status_label.text = "就绪"
	log_text.text = "提示：内嵌预览会自动生成 JPG 帧序列"
	log_text.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	progress_bar.value = 0
	_build_and_load_previews()


func _apply_modern_style() -> void:
	title_label.add_theme_font_size_override("font_size", 38)
	subtitle_label.add_theme_font_size_override("font_size", 22)
	status_label.add_theme_font_size_override("font_size", 22)
	log_text.add_theme_font_size_override("font_size", 18)
	progress_bar.add_theme_font_size_override("font_size", 16)

	for node in [
		$Root/FormPanel/Form/InputLabel,
		$Root/FormPanel/Form/OutputLabel,
		$Root/FormPanel/Form/PresetLabel,
		$Root/FormPanel/Form/ScaleLabel,
		$Root/FormPanel/Form/KeepLabel,
		$Root/FormPanel/Form/AiLabel,
		$Root/FormPanel/Form/AiBackendLabel,
		$Root/FormPanel/Form/DetailLabel,
		$Root/FormPanel/Form/CoreMLModelLabel,
		$Root/PreviewGrid/InputPanel/InputBox/InputPreviewTitle,
		$Root/PreviewGrid/OutputPanel/OutputBox/OutputPreviewTitle,
	]:
		node.add_theme_font_size_override("font_size", 20)

	for node in [
		input_path_edit,
		output_path_edit,
		scale_edit,
		preset_option,
		keep_resolution_check,
		use_ai_check,
		ai_backend_option,
		detail_strength_option,
		coreml_model_edit,
		enhance_btn,
		refresh_preview_btn,
		choose_input_btn,
		choose_output_btn,
		input_player_btn,
		output_player_btn,
		sync_play_btn,
	]:
		node.add_theme_font_size_override("font_size", 20)
		node.custom_minimum_size = Vector2(0, 46)


func _project_root() -> String:
	var ui_root := ProjectSettings.globalize_path("res://")
	return ui_root.path_join("..").simplify_path()


func _on_choose_input_pressed() -> void:
	input_dialog.popup_centered_ratio(0.9)


func _on_choose_output_pressed() -> void:
	output_dialog.current_dir = output_path_edit.text
	output_dialog.popup_centered_ratio(0.9)


func _on_input_selected(path: String) -> void:
	input_path_edit.text = path
	if output_path_edit.text.strip_edges() == "":
		output_path_edit.text = _project_root().path_join("outputs")
	_build_and_load_previews()


func _on_output_selected(path: String) -> void:
	output_path_edit.text = path
	_build_and_load_previews()


func _on_refresh_preview_pressed() -> void:
	status_label.text = "正在刷新内嵌预览..."
	_start_progress("preview")
	_build_and_load_previews()
	_stop_progress()


func _on_enhance_pressed() -> void:
	if worker != null and worker.is_started():
		status_label.text = "已有任务在运行"
		return

	if input_path_edit.text.strip_edges() == "":
		status_label.text = "请输入输入视频路径"
		return
	if output_path_edit.text.strip_edges() == "":
		status_label.text = "请输入输出目录"
		return
	if scale_edit.text.strip_edges() == "":
		status_label.text = "请输入放大倍数"
		return

	var parsed_scale := float(scale_edit.text)
	if parsed_scale <= 0.0:
		status_label.text = "放大倍数必须大于 0"
		return

	_set_busy(true)
	status_label.text = "处理中..."
	log_text.text = ""
	_start_progress("enhance")
	_prepare_enhance_progress(input_path_edit.text.strip_edges())
	var output_file_abs := _compose_output_file(input_path_edit.text.strip_edges())
	last_output_file_abs = output_file_abs
	job = {
		"project_root": _project_root(),
		"input_path": input_path_edit.text.strip_edges(),
		"output_path": output_file_abs,
		"preset": preset_option.get_item_text(preset_option.selected),
		"scale": scale_edit.text.strip_edges(),
		"keep_resolution": keep_resolution_check.button_pressed,
		"use_ai": use_ai_check.button_pressed,
		"ai_backend": ai_backend_option.get_item_text(ai_backend_option.selected),
		"detail_strength": detail_strength_option.get_item_text(detail_strength_option.selected),
		"coreml_model": coreml_model_edit.text.strip_edges(),
		"progress_file": progress_file_abs,
	}

	worker = Thread.new()
	var err := worker.start(_enhance_worker)
	if err != OK:
		_set_busy(false)
		status_label.text = "线程启动失败: %s" % str(err)
		_stop_progress()
		worker = null


func _enhance_worker() -> void:
	var project_root := str(job.get("project_root", ""))
	var input_path := str(job.get("input_path", ""))
	var output_path := str(job.get("output_path", ""))
	var preset := str(job.get("preset", "quality"))
	var scale := str(job.get("scale", "2.0"))
	var keep_resolution := bool(job.get("keep_resolution", true))
	var use_ai := bool(job.get("use_ai", false))
	var ai_backend := str(job.get("ai_backend", "realesrgan"))
	var detail_strength := str(job.get("detail_strength", "medium"))
	var coreml_model := str(job.get("coreml_model", ""))
	var progress_file := str(job.get("progress_file", ""))

	var cmd := "cd %s && ./scripts/run_cli.sh %s -o %s --preset %s --scale %s" % [
		_sh_quote(project_root),
		_sh_quote(input_path),
		_sh_quote(output_path),
		preset,
		scale,
	]
	if use_ai:
		if ai_backend == "coreml":
			cmd += " --engine ai --ai-backend coreml --coreml-compute-units all"
			if coreml_model != "":
				var resolved_model := _resolve_coreml_model(coreml_model)
				if resolved_model != "":
					cmd += " --coreml-model %s" % _sh_quote(resolved_model)
		elif ai_backend == "mlx":
			cmd += " --engine ai --ai-backend mlx --coreml-compute-units all"
			if coreml_model != "":
				var resolved_mlx_model := _resolve_coreml_model(coreml_model)
				if resolved_mlx_model != "":
					cmd += " --coreml-model %s" % _sh_quote(resolved_mlx_model)
		else:
			cmd += " --engine ai --ai-backend realesrgan --ai-model realesrgan-x4plus --ai-scale 2 --ai-device npu"
	if keep_resolution:
		cmd += " --keep-resolution"
	if detail_strength != "":
		cmd += " --detail-strength %s" % _sh_quote(detail_strength)
	if progress_file != "":
		cmd += " --progress-file %s" % _sh_quote(progress_file)

	var output_lines: Array = []
	var code := OS.execute("/bin/zsh", ["-lc", cmd], output_lines, true, true)
	var text := "\n".join(PackedStringArray(output_lines))
	call_deferred("_on_enhance_done", code, text, output_path)


func _on_enhance_done(code: int, text: String, output_path: String) -> void:
	if worker != null:
		worker.wait_to_finish()
		worker = null

	_set_busy(false)
	_stop_progress()
	log_text.text = _format_log_text(text)
	if code == 0:
		status_label.text = "完成: %s" % output_path
		_build_and_load_previews()
	else:
		status_label.text = "失败，退出码: %d" % code


func _set_busy(busy: bool) -> void:
	enhance_btn.disabled = busy
	refresh_preview_btn.disabled = busy
	sync_play_btn.disabled = busy
	choose_input_btn.disabled = busy
	choose_output_btn.disabled = busy


func _on_input_player_toggle() -> void:
	if input_frames.is_empty():
		status_label.text = "原视频预览未就绪"
		return
	if input_timer.is_stopped():
		input_timer.start()
	else:
		input_timer.stop()


func _on_output_player_toggle() -> void:
	if output_frames.is_empty():
		status_label.text = "高清视频预览未就绪"
		return
	if output_timer.is_stopped():
		output_timer.start()
	else:
		output_timer.stop()


func _on_sync_play_toggle() -> void:
	if input_frames.is_empty() and output_frames.is_empty():
		status_label.text = "预览未就绪"
		return

	var should_start := input_timer.is_stopped() and output_timer.is_stopped()
	if should_start:
		input_frame_idx = 0
		output_frame_idx = 0
		if not input_frames.is_empty():
			_set_texture_from_file(input_player, input_frames[0])
			input_timer.start()
		if not output_frames.is_empty():
			_set_texture_from_file(output_player, output_frames[0])
			output_timer.start()
		status_label.text = "已同步播放"
	else:
		input_timer.stop()
		output_timer.stop()
		status_label.text = "已同步暂停"


func _on_input_timer_tick() -> void:
	if input_frames.is_empty():
		input_timer.stop()
		return
	input_frame_idx = (input_frame_idx + 1) % input_frames.size()
	_set_texture_from_file(input_player, input_frames[input_frame_idx])


func _on_output_timer_tick() -> void:
	if output_frames.is_empty():
		output_timer.stop()
		return
	output_frame_idx = (output_frame_idx + 1) % output_frames.size()
	_set_texture_from_file(output_player, output_frames[output_frame_idx])


func _build_and_load_previews() -> void:
	input_timer.stop()
	output_timer.stop()
	log_text.text = "提示：内嵌预览会自动生成 JPG 帧序列"
	progress_bar.value = 8

	var preview_user_dir := "user://previews"
	var preview_abs_dir := ProjectSettings.globalize_path(preview_user_dir)
	DirAccess.make_dir_recursive_absolute(preview_abs_dir)

	input_frames = _refresh_one_preview(
		input_path_edit.text.strip_edges(),
		preview_abs_dir.path_join("input_frames"),
		"原视频"
	)
	progress_bar.value = 52

	var effect_preview_source := _prepare_effect_preview_video(preview_abs_dir)
	output_frames = _refresh_one_preview(
		effect_preview_source,
		preview_abs_dir.path_join("output_frames"),
		"高清视频"
	)
	progress_bar.value = 88

	input_frame_idx = 0
	output_frame_idx = 0
	if not input_frames.is_empty():
		_set_texture_from_file(input_player, input_frames[0])
	if not output_frames.is_empty():
		_set_texture_from_file(output_player, output_frames[0])

	if not input_frames.is_empty() or not output_frames.is_empty():
		status_label.text = "内嵌预览已刷新"
		progress_bar.value = 100
	else:
		status_label.text = "预览刷新失败，请看日志"
		progress_bar.value = 100


func _refresh_one_preview(source_abs: String, frames_dir_abs: String, label: String) -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	if source_abs == "" or not FileAccess.file_exists(source_abs):
		if label == "高清视频" and FileAccess.file_exists(input_path_edit.text.strip_edges()):
			log_text.text += "\n[%s] 尚未生成，已使用原视频作为预览基线" % [label]
			source_abs = input_path_edit.text.strip_edges()
		else:
			log_text.text += "\n[%s] 输入文件不存在: %s" % [label, source_abs]
			return out

	DirAccess.make_dir_recursive_absolute(frames_dir_abs)
	_clear_dir(frames_dir_abs)

	var pattern := frames_dir_abs.path_join("frame_%04d.jpg")
	var lines: Array = []
	var cmd := "ffmpeg -y -ss 0 -t 12 -i %s -vf fps=10,scale=640:-2 %s" % [
		_sh_quote(source_abs),
		_sh_quote(pattern),
	]
	var code := OS.execute("/bin/zsh", ["-lc", cmd], lines, true, true)
	if code != 0:
		log_text.text += "\n[%s] 抽帧失败(exit=%d)\n%s" % [label, code, "\n".join(PackedStringArray(lines))]
		return out

	var files := DirAccess.get_files_at(frames_dir_abs)
	files.sort()
	for f in files:
		if f.ends_with(".jpg"):
			out.append(frames_dir_abs.path_join(f))

	log_text.text += "\n[%s] 预览帧数: %d" % [label, out.size()]
	return out


func _clear_dir(dir_abs: String) -> void:
	var files := DirAccess.get_files_at(dir_abs)
	for f in files:
		DirAccess.remove_absolute(dir_abs.path_join(f))


func _set_texture_from_file(rect: TextureRect, path: String) -> void:
	var img := Image.new()
	if img.load(path) != OK:
		return
	var tex := ImageTexture.create_from_image(img)
	rect.texture = tex


func _sh_quote(raw: String) -> String:
	return "'%s'" % raw.replace("'", "'\\''")


func _start_progress(mode: String) -> void:
	busy_mode = mode
	if mode == "enhance":
		progress_bar.value = 6
		busy_timer.start()
	else:
		progress_bar.value = 1


func _stop_progress() -> void:
	busy_timer.stop()
	busy_mode = ""
	progress_bar.value = 100


func _on_busy_tick() -> void:
	if busy_mode != "enhance":
		return
	var real := _read_ffmpeg_progress_percent()
	if real >= 0.0:
		if real > progress_bar.value:
			progress_bar.value = real
		return
	var next := progress_bar.value + 0.4
	if next > 20.0:
		next = 20.0
	progress_bar.value = next


func _prepare_enhance_progress(input_path: String) -> void:
	var progress_dir := _project_root().path_join("outputs/.progress")
	DirAccess.make_dir_recursive_absolute(progress_dir)
	progress_file_abs = progress_dir.path_join("enhance.progress")
	if FileAccess.file_exists(progress_file_abs):
		DirAccess.remove_absolute(progress_file_abs)
	enhance_duration_ms = _probe_duration_ms(input_path)


func _probe_duration_ms(input_path: String) -> float:
	if input_path == "" or not FileAccess.file_exists(input_path):
		return 0.0
	var lines: Array = []
	var cmd := "ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 %s" % [
		_sh_quote(input_path)
	]
	var code := OS.execute("/bin/zsh", ["-lc", cmd], lines, true, true)
	if code != 0:
		return 0.0
	var text := "\n".join(PackedStringArray(lines)).strip_edges()
	if text == "":
		return 0.0
	var duration_sec := float(text)
	if duration_sec <= 0.0:
		return 0.0
	return duration_sec * 1000.0


func _resolve_coreml_model(raw: String) -> String:
	if raw == "":
		return ""
	var trimmed := raw.strip_edges()
	if FileAccess.file_exists(trimmed):
		return trimmed
	if DirAccess.dir_exists_absolute(trimmed):
		if trimmed.ends_with(".mlpackage"):
			return trimmed
		var dirs := DirAccess.get_directories_at(trimmed)
		dirs.sort()
		for d in dirs:
			if d.ends_with(".mlpackage"):
				return trimmed.path_join(d)
		var files := DirAccess.get_files_at(trimmed)
		files.sort()
		for f in files:
			if f.ends_with(".mlpackage") or f.ends_with(".mlmodel"):
				return trimmed.path_join(f)
	return trimmed


func _suggest_output_path(input_path: String) -> String:
	var _unused := input_path
	return _project_root().path_join("outputs")


func _timestamp_compact() -> String:
	var d := Time.get_datetime_dict_from_system()
	return "%04d%02d%02d-%02d%02d%02d" % [
		int(d.get("year", 1970)),
		int(d.get("month", 1)),
		int(d.get("day", 1)),
		int(d.get("hour", 0)),
		int(d.get("minute", 0)),
		int(d.get("second", 0)),
	]


func _slug_text(raw: String) -> String:
	var out := ""
	for c in raw:
		var ok := (c >= "a" and c <= "z") or (c >= "A" and c <= "Z") or (c >= "0" and c <= "9") or c == "-" or c == "_" or c == "."
		if ok:
			out += c
		else:
			out += "_"
	if out == "":
		return "video"
	return out


func _method_tag() -> String:
	var method := "classic-%s" % preset_option.get_item_text(preset_option.selected)
	if keep_resolution_check.button_pressed:
		method += "-keepres"
	if use_ai_check.button_pressed:
		var backend := ai_backend_option.get_item_text(ai_backend_option.selected)
		method = "ai-%s" % backend
		if keep_resolution_check.button_pressed:
			method += "-keepres"
		method += "-%s" % detail_strength_option.get_item_text(detail_strength_option.selected)
	return _slug_text(method)


func _output_dir_abs() -> String:
	var text := output_path_edit.text.strip_edges()
	if text == "":
		return _project_root().path_join("outputs")
	return text


func _compose_output_file(input_path: String) -> String:
	var out_dir := _output_dir_abs()
	DirAccess.make_dir_recursive_absolute(out_dir)
	var stem := _slug_text(input_path.get_file().get_basename())
	var ts := _timestamp_compact()
	var name := "%s__%s__%s.mp4" % [stem, _method_tag(), ts]
	return out_dir.path_join(name)


func _resolve_preview_output_file() -> String:
	if last_output_file_abs != "" and FileAccess.file_exists(last_output_file_abs):
		return last_output_file_abs
	var out_dir := _output_dir_abs()
	if not DirAccess.dir_exists_absolute(out_dir):
		return ""
	var stem := _slug_text(input_path_edit.text.strip_edges().get_file().get_basename())
	var files := DirAccess.get_files_at(out_dir)
	files.sort()
	files.reverse()
	for f in files:
		if not f.ends_with(".mp4"):
			continue
		if stem == "" or f.begins_with(stem + "__"):
			return out_dir.path_join(f)
	return ""


func _prepare_effect_preview_video(preview_abs_dir: String) -> String:
	var input_abs := input_path_edit.text.strip_edges()
	if input_abs == "" or not FileAccess.file_exists(input_abs):
		return ""

	var clip_abs := preview_abs_dir.path_join("preview_input_clip.mp4")
	var out_abs := preview_abs_dir.path_join("preview_effect.mp4")
	if FileAccess.file_exists(clip_abs):
		DirAccess.remove_absolute(clip_abs)
	if FileAccess.file_exists(out_abs):
		DirAccess.remove_absolute(out_abs)

	# 1) Build a short clip for quick preview render.
	var lines_cut: Array = []
	var cmd_cut := "ffmpeg -y -ss 0 -t 4 -i %s -an -c:v libx264 -preset ultrafast -crf 28 %s" % [
		_sh_quote(input_abs),
		_sh_quote(clip_abs),
	]
	var cut_code := OS.execute("/bin/zsh", ["-lc", cmd_cut], lines_cut, true, true)
	if cut_code != 0:
		log_text.text += "\n[高清视频] 预览片段生成失败(exit=%d)\n%s" % [cut_code, "\n".join(PackedStringArray(lines_cut))]
		return _resolve_preview_output_file()

	# 2) Run enhancement with current options on the short clip.
	var project_root := _project_root()
	var preset := preset_option.get_item_text(preset_option.selected)
	var scale := scale_edit.text.strip_edges()
	var cmd := "cd %s && ./scripts/run_cli.sh %s -o %s --preset %s --scale %s --crf 24" % [
		_sh_quote(project_root),
		_sh_quote(clip_abs),
		_sh_quote(out_abs),
		preset,
		scale,
	]
	if use_ai_check.button_pressed:
		var ai_backend := ai_backend_option.get_item_text(ai_backend_option.selected)
		if ai_backend == "coreml":
			cmd += " --engine ai --ai-backend coreml --coreml-compute-units all"
			var coreml_model := coreml_model_edit.text.strip_edges()
			if coreml_model != "":
				var resolved_model := _resolve_coreml_model(coreml_model)
				if resolved_model != "":
					cmd += " --coreml-model %s" % _sh_quote(resolved_model)
		elif ai_backend == "mlx":
			cmd += " --engine ai --ai-backend mlx --coreml-compute-units all"
			var resolved_mlx_model := _resolve_coreml_model(coreml_model_edit.text.strip_edges())
			if resolved_mlx_model != "":
				cmd += " --coreml-model %s" % _sh_quote(resolved_mlx_model)
		else:
			cmd += " --engine ai --ai-backend realesrgan --ai-model realesrgan-x4plus --ai-scale 2 --ai-device npu"
	if keep_resolution_check.button_pressed:
		cmd += " --keep-resolution"
	cmd += " --detail-strength %s" % _sh_quote(detail_strength_option.get_item_text(detail_strength_option.selected))

	var lines_fx: Array = []
	var fx_code := OS.execute("/bin/zsh", ["-lc", cmd], lines_fx, true, true)
	if fx_code != 0 or not FileAccess.file_exists(out_abs):
		log_text.text += "\n[高清视频] 选项预览生成失败(exit=%d)\n%s" % [fx_code, "\n".join(PackedStringArray(lines_fx))]
		return _resolve_preview_output_file()

	log_text.text += "\n[高清视频] 已按当前选项生成效果预览"
	return out_abs


func _read_ffmpeg_progress_percent() -> float:
	if progress_file_abs == "" or not FileAccess.file_exists(progress_file_abs):
		return -1.0
	var content := FileAccess.get_file_as_string(progress_file_abs)
	if content == "":
		return -1.0

	for line in content.split("\n"):
		if line.begins_with("percent="):
			var p := float(line.trim_prefix("percent="))
			if p < 0.0:
				p = 0.0
			if p > 100.0:
				p = 100.0
			return p

	if enhance_duration_ms <= 0.0:
		return -1.0

	var out_ms: float = -1.0
	for line in content.split("\n"):
		if line.begins_with("out_time_ms="):
			# ffmpeg progress key "out_time_ms" is microseconds in practice.
			out_ms = float(line.trim_prefix("out_time_ms=")) / 1000.0
		elif line.begins_with("out_time_us="):
			out_ms = float(line.trim_prefix("out_time_us=")) / 1000.0

	if out_ms < 0.0:
		return -1.0

	var percent := (out_ms / enhance_duration_ms) * 100.0
	if percent < 0.0:
		percent = 0.0
	if percent > 99.0:
		percent = 99.0
	return percent


func _format_log_text(raw: String) -> String:
	var lines := raw.replace("\r", "").split("\n")
	var out_lines: PackedStringArray = PackedStringArray()
	for line in lines:
		out_lines.append_array(_hard_wrap_line(line, 120))
	return "\n".join(out_lines)


func _hard_wrap_line(line: String, max_len: int) -> PackedStringArray:
	var rows: PackedStringArray = PackedStringArray()
	if line.length() <= max_len:
		rows.append(line)
		return rows
	var idx := 0
	while idx < line.length():
		var n := mini(max_len, line.length() - idx)
		rows.append(line.substr(idx, n))
		idx += n
	return rows


func _exit_tree() -> void:
	if worker != null and worker.is_started():
		worker.wait_to_finish()
