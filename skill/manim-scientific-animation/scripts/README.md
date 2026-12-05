# scripts/ — copied into a project's `tools/` by `new_project.sh` (they resolve the project root as `tools/..`)

| script | purpose |
|---|---|
| audit_env.sh | environment audit (OS, CPU, RAM, GPU, Python, ffmpeg, Cairo/Pango, disk, env var *names*) |
| tts_gemini.py | `synth narration.json [--only ids] [--new-take]`, `sample "texto" --voice --model --style --out`; per-segment cache, silence trim, durations.json |
| audio_review.py | stats (dur, peak, RMS, LUFS, pauses, wpm); `--listen` = Gemini transcription + pronunciation/naturalness scores (aid only) |
| review_narration.py | runs audio_review on all/selected segments → reports/narration_review.json |
| build_timeline.py | narration.json + measured durations → config/timeline.json (frame-quantized) |
| sfx.py | synthesized cue library (swell, pulse, tick, click, whoosh, shimmer, zip, bloop, spark, chime) |
| mix.py | stems → ducking mix → 2-pass loudnorm (−16 LUFS default) + limiter → mux → measured loudness report |
| render_scenes.sh | one manim process per scene (SCENE_FILE, SCENE_CLASS, N_SCENES), then ffmpeg concat |
| visual_metrics.py | QA alarms: high-contrast ink, dominant mass, moving blobs, palette; camera speed/travel from a cam.json; `--jumps` seam/pop scan |
| contact_sheet.py | frame grids every N s / at given times, timestamped |
| sync_sheet.py | frames at narration cue points labeled with the words being spoken |
| new_project.sh | scaffold a new project (`--silent` for graphics-only productions: no audio folders) and copy the production-log templates |
