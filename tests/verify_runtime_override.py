"""Verifies gotcha #1: play(run_time=X) rescales a Succession passed to it (Manim 0.22.1)."""
from manim import *
class V(Scene):
    def construct(self):
        d = Dot(); log = []
        probe = Mobject(); probe.add_updater(lambda m, dt: log.append((round(self.renderer.time, 3), round(d.get_x(), 3)))); self.add(probe)
        self.play(Succession(Wait(1.0), d.animate(run_time=0.5).shift(RIGHT)), run_time=3.0)
        first = next((t for t, x in log if x > 0.001), None); full = next((t for t, x in log if x >= 0.999), None)
        print(f"RESULT natural: move 1.0-1.5s | observed: starts {first}s, completes {full}s")
