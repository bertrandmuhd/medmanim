"""Example 3 — narration-first timing. Visual events are anchored to MEASURED narration segments
(timeline.example.json here is a hand-written stand-in for what scripts/build_timeline.py produces).
"o canal se abre" is spoken at ~70% of s02 -> the opening starts exactly there.

Render:  manim -ql examples/narration_first/timed_scene.py TimedExample
"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from manim import *
from lib.timing import TimedSceneMixin, timed

class TimedExample(TimedSceneMixin, Scene):   # mixin FIRST (its wait_to must not be shadowed)
    def construct(self):
        self.setup_timeline(HERE / "timeline.example.json")
        gate = ValueTracker(0)
        ch = always_redraw(lambda: VGroup(*[RoundedRectangle(width=0.5, height=1.4, corner_radius=0.15)
                                             .set_fill(BLUE_D, 1).set_stroke(WHITE, 1.5)
                                             .shift(s * RIGHT * (0.3 + 0.4 * gate.get_value())) for s in (-1, 1)]))
        self.play_at("s01", FadeIn(ch), run_time=1.0)
        self.at("s02", frac=0.70)                              # "...o canal se abre"
        rt = self.T_end("s02") - self.clock
        cap = Text("abre", font_size=30).to_edge(DOWN)
        self.play_q(gate.animate.set_value(1), timed(rt, 0.2, FadeIn(cap), 0.6), run_time=rt)
        self.wait_to(self.TL["total"])
