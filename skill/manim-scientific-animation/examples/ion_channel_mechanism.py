"""Example 1 — a voltage-gated channel that EXPLAINS itself (mechanism, not illustration).
Membrane patch at rest (charges) -> depolarizing wave flips charges -> voltage sensors move FIRST ->
pore halves separate -> ions cross ONLY through the open pore (deterministic tracks) -> the Vm graph
and an interior tint respond to the same state variable. One ValueTracker (`act`) drives the shape.

Render:  manim -ql examples/ion_channel_mechanism.py IonChannelMechanism   (from the skill folder)
Verified on Manim Community 0.22.1 (Cairo).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from manim import *
from lib.geometry import membrane, smooth_open, glow, glow_to
from lib.particles import Track, bind_dot
from lib.timing import timed

BG, EDGE, BAND, CYTO = "#0A0F1E", "#8FA3C7", "#2B3A5C", "#152238"
ELEC, ION = "#56C8F5", "#FFC145"
config.background_color = BG
Text.set_default(font="IBM Plex Sans")   # a clean sans; check `fc-list | grep -i plex` or pick another installed font

def channel(x, y, act):
    """act in [0,1]: 0 closed, 1 open. Sensors (S4-like paddles) lead the pore by construction."""
    s = np.clip(act * 2, 0, 1)            # sensors move during first half
    p = np.clip(act * 2 - 1, 0, 1)        # pore opens during second half -> causal order is visible
    gap = 0.04 + 0.22 * smooth(p)
    halves = VGroup(*[RoundedRectangle(width=0.26, height=0.62, corner_radius=0.1)
                      .set_fill("#7C8DB5", 1).set_stroke(WHITE, 1.2, 0.6)
                      .move_to([x + sgn * (0.13 + gap / 2), y, 0]) for sgn in (-1, 1)])
    sensors = VGroup(*[RoundedRectangle(width=0.12, height=0.28, corner_radius=0.05)
                       .set_fill(ELEC, 0.4 + 0.6 * s).set_stroke(width=0)
                       .move_to([x + sgn * (0.36 + gap / 2), y - 0.1 + 0.22 * smooth(s), 0]) for sgn in (-1, 1)])
    return VGroup(halves, sensors)

class IonChannelMechanism(Scene):
    def construct(self):
        rng = np.random.default_rng(3)
        y0 = 0.0
        top = membrane(smooth_open([(-7.5, y0 + 0.16), (7.5, y0 + 0.16)]), EDGE, BAND, edge_w=10, band_w=6)
        bot = membrane(smooth_open([(-7.5, y0 - 0.16), (7.5, y0 - 0.16)]), EDGE, BAND, edge_w=10, band_w=6)
        inside = Rectangle(width=16, height=4, stroke_width=0).set_fill(CYTO, 1).next_to([0, y0, 0], DOWN, buff=0)
        lab_out = Text("extracelular", font_size=22, color=GREY_B).move_to([-5.6, 2.9, 0])
        lab_in = Text("citoplasma", font_size=22, color=GREY_B).move_to([-5.6, -2.9, 0])
        act = ValueTracker(0)
        ch = always_redraw(lambda: channel(0, y0, act.get_value()))
        self.play(FadeIn(inside), Create(top[1]), Create(bot[1]), FadeIn(top[2]), FadeIn(bot[2]), run_time=1.6)
        self.play(FadeIn(ch), FadeIn(lab_out), FadeIn(lab_in))

        # resting charges: + outside, - inside; each pair rotates 180 deg when the wave passes
        xs = [x for x in np.arange(-6.6, 6.7, 0.75) if abs(x) > 0.7]
        pairs = VGroup()
        for x in xs:
            g = VGroup(Text("+", font_size=24, color="#FF8A8A").move_to([x, y0 + 0.42, 0]),
                       Text("−", font_size=24, color=ELEC).move_to([x, y0 - 0.42, 0]))
            g.anchor = np.array([x, y0, 0]); pairs.add(g)
        ax = Axes(x_range=[0, 6, 1], y_range=[-80, 40, 40], x_length=3.2, y_length=1.6, tips=False,
                  axis_config={"stroke_width": 2, "color": GREY_B, "include_ticks": False}).move_to([4.6, -2.5, 0])
        vm_lab = Text("Vm", font_size=20, color=GREY_B).next_to(ax, UP, buff=0.05).align_to(ax, LEFT)
        t = ValueTracker(0)
        vm = lambda u: -70 + 95 * (1 / (1 + np.exp(-(u - 2.0) * 3)))
        curve = always_redraw(lambda: ax.plot(vm, x_range=[0, max(0.02, t.get_value()), 0.02], color=ELEC, stroke_width=3))
        tint = glow(ELEC, 3.0, layers=8, max_opacity=0.25, level=0).move_to([0, -1.6, 0])
        self.add(tint)
        self.play(LaggedStart(*[FadeIn(g, scale=0.6) for g in pairs], lag_ratio=0.03), Create(ax), FadeIn(vm_lab), run_time=1.6)
        self.add(curve)
        self.play(t.animate.set_value(1.5), run_time=1.0, rate_func=linear)

        # depolarizing wave from the left: flips charges in order of distance, Vm rises, interior tint
        front = Line([-7.5, y0 - 0.25, 0], [-7.5, y0 + 0.25, 0], color=ELEC, stroke_width=8)
        dur = 3.0
        # timed(): play(run_time=dur) would otherwise rescale each Succession to dur (see references/manim-techniques.md)
        flips = [timed(dur, dur * (g.anchor[0] + 7.5) / 15 * 0.8, Rotate(g, PI, about_point=g.anchor), 0.5) for g in pairs]
        self.play(front.animate.move_to([7.5, y0, 0]), *flips, t.animate.set_value(3.2), glow_to(tint, 1),
                  act.animate.set_value(1.0), run_time=dur, rate_func=linear)
        self.remove(front)

        # ions: down their gradient, only through the open pore (Brownian bridge to the pore mouth)
        tclock = ValueTracker(0); tclock.add_updater(lambda m, dt: m.increment_value(dt)); self.add(tclock)
        dots = VGroup()
        for i in range(18):
            start = [rng.uniform(-5, 5), rng.uniform(0.8, 2.6), 0]
            tr = Track(start, 0).brownian(0.4 + 0.18 * i, 0.4, rng, p_end=[0, y0 + 0.5])
            tr.line([0, y0 - 0.5, 0], tr.t_end + 0.35).brownian(tr.t_end + 0.35 + 2.0, 0.6, rng, bounds=(-6, 6, -2.8, -0.6))
            tr.fade(0, 1)
            d = Dot(radius=0.06, color=ION); bind_dot(d, tr, tclock); dots.add(d)
        self.add(dots)
        lab_ion = Text("íons entram a favor do gradiente", font_size=24, color=ION).move_to([0, 2.9, 0])
        self.play(FadeIn(lab_ion), t.animate.set_value(6), run_time=6.0, rate_func=linear)
        self.wait(1.0)
