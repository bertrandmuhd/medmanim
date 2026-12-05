# Temporal composition (narration-first)

1. Measured audio → `config/timeline.json` (`scripts/build_timeline.py`): per segment `start`, `dur`, `end`, `hold_end`
   (end + hold_after), and per scene `start/end`; all values frame-quantized at the project fps.
2. Scene code uses `TimedSceneMixin` (`lib/timing.py`):
   - `self.setup_timeline("config/timeline.json")` at the top of `construct`.
   - `self.at("s07", frac)` waits until that point; `self.play_q(*anims, run_time=…)` plays an exact frame count;
     `self.until_end("s08", *anims, hold=True)` fills to the end of the segment (+hold); `self.finish_scene(k)`.
   - `timed(total, start, anim, dur)` for staggered sub-events inside one `play_q`.
   - `self.tclock` (ValueTracker = global seconds) drives deterministic particles.
3. Sections: loop `for k in 1..N: self.next_section(f"scene{k}", skip_animations=k not in selected)`; env `SCENES`,
   `STOP_AFTER`. A scene rendered alone has exactly its timeline duration → concat is sample-accurate.
4. Pacing: dense sentence → 1.2–2 s hold; graph construction → 2–3 s; scene transitions 0.5–1 s of motion before the
   next sentence; final line → 3+ s. Total length follows the explanation (don't force 30 s).
5. Verify: rendered duration == timeline total (±1 frame) and sync sheets show the right event at each cue.
