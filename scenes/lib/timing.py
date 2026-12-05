"""Narration-first timing for Manim Community scenes.

TimedSceneMixin gives a scene a frame-quantized global clock driven by config/timeline.json
(produced by tools/build_timeline.py from MEASURED narration durations), so that
  self.at("s07", frac=0.4)               -> wait until 40 % into narration segment s07
  self.play_q(anim, run_time=1.2)        -> play, advancing the clock by an exact frame count
  self.play_at("s08", anim, run_time=2)  -> both
never drift from the audio track. Also provides `self.tclock`, a ValueTracker holding the global
time (seconds), for updater-driven particles/trajectories.

Why quantize: Manim renders ceil(run_time*fps) frames per animation; summing hundreds of
fractional run_times drifts by seconds. Here every call is an integer number of frames.
"""
import json, os, pathlib
from manim import ValueTracker, config

def timed(total, start, anim, dur):
    """Place `anim` at [start, start+dur] inside a block of length `total`.
    Needed because Scene.play(run_time=X) overrides/rescales every animation passed to it:
    a bare anim(run_time=d) inside play(..., run_time=X) would be stretched to X."""
    from manim import Succession, Wait
    start = max(0.0, min(start, total - 1e-3)); dur = max(1e-3, min(dur, total - start))
    parts = []
    if start > 1e-3: parts.append(Wait(start))
    anim.run_time = dur; parts.append(anim)
    rest = total - start - dur
    if rest > 1e-3: parts.append(Wait(rest))
    return Succession(*parts) if len(parts) > 1 else anim

class TimedSceneMixin:
    def setup_timeline(self, path):
        self.TL = json.loads(pathlib.Path(path).read_text())
        self.segs = {s["id"]: s for s in self.TL["segments"]}
        self.scenes_tl = {s["scene"]: s for s in self.TL["scenes"]}
        self.fps = config.frame_rate
        self.clock = 0.0
        self.tclock = ValueTracker(0.0)
        self.tclock.add_updater(lambda m, dt: m.increment_value(dt))
        self.add(self.tclock)

    # ---- time helpers -------------------------------------------------------
    def T(self, sid, frac=0.0, offset=0.0):
        s = self.segs[sid]
        return s["start"] + frac * s["dur"] + offset

    def T_end(self, sid, hold=False):
        s = self.segs[sid]
        return s["hold_end"] if hold else s["end"]

    def _frames(self, seconds):
        return max(0, int(round(seconds * self.fps)))

    def _sync(self):
        self.tclock.set_value(self.clock)

    def play_q(self, *anims, run_time=1.0, **kw):
        n = max(1, self._frames(run_time))
        if not anims:                       # nothing to animate: just hold (updaters keep running)
            self.wait(n / self.fps - 1e-4)
            self.clock += n / self.fps; self._sync(); return
        self.play(*anims, run_time=n / self.fps - 1e-4, **kw)
        self.clock += n / self.fps
        self._sync()

    def wait_to(self, t):
        n = self._frames(t - self.clock)
        if n >= 1:
            self.wait(n / self.fps - 1e-4)
            self.clock += n / self.fps
        self._sync()

    def at(self, sid, frac=0.0, offset=0.0):
        self.wait_to(self.T(sid, frac, offset))

    def play_at(self, sid, *anims, frac=0.0, offset=0.0, run_time=1.0, **kw):
        self.at(sid, frac, offset)
        self.play_q(*anims, run_time=run_time, **kw)

    def until_end(self, sid, *anims, frac=0.0, offset=0.0, end_offset=0.0, hold=False, **kw):
        """Play anims from T(sid,frac,offset) until the end of segment sid (+hold)."""
        self.at(sid, frac, offset)
        rt = self.T_end(sid, hold) + end_offset - self.clock
        self.play_q(*anims, run_time=max(1 / self.fps, rt), **kw)

    def finish_scene(self, k):
        self.wait_to(self.scenes_tl[k]["end"])

    # ---- section control ---------------------------------------------------
    @staticmethod
    def selected_scenes(default):
        v = os.environ.get("SCENES")
        return set(int(x) for x in v.split(",")) if v else set(default)
