"""Example 2 — quantitative phenomenon with a semantic link between picture and graph.
One-compartment pharmacokinetics after an IV bolus: C(t) = C0 * exp(-k t).
The SAME ValueTracker drives (a) the fill level of a compartment, (b) the drug particles count,
(c) the point on the curve. Then the equation is derived by TransformMatchingTex (structure persists),
and a half-life is read directly off the curve (dashed construction lines).
Teaching-model note: illustrative parameters (k = 0.35 /h); not a dosing reference.

Render:  manim -ql examples/quantitative_coupling.py QuantitativeCoupling
Verified on Manim Community 0.22.1 (Cairo, LaTeX via texlive).
"""
import numpy as np
from manim import *
config.background_color = "#0A0F1E"
DRUG, AXC = "#FFC145", GREY_B

class QuantitativeCoupling(Scene):
    def construct(self):
        k, C0 = 0.35, 10.0
        C = lambda t: C0 * np.exp(-k * t)
        T = ValueTracker(0)
        # compartment (left)
        box = RoundedRectangle(width=2.4, height=3.2, corner_radius=0.3).set_stroke("#8FA3C7", 3).move_to([-4.6, -0.3, 0])
        fill = always_redraw(lambda: Rectangle(width=2.3, height=max(0.01, 3.1 * C(T.get_value()) / C0), stroke_width=0)
                             .set_fill(DRUG, 0.35).align_to(box, DOWN).set_x(box.get_x()).shift(UP * 0.05))
        rng = np.random.default_rng(1); pts = [np.array([rng.uniform(-1, 1), rng.uniform(-1.4, 1.4), 0]) for _ in range(40)]
        parts = always_redraw(lambda: VGroup(*[Dot(box.get_center() + p, radius=0.05, color=DRUG)
                                               for p in pts[:int(round(40 * C(T.get_value()) / C0))]]))
        out = Arrow(box.get_right() + DOWN * 1.1, box.get_right() + DOWN * 1.1 + RIGHT * 1.0, buff=0, color=AXC, stroke_width=3)
        k_lab = MathTex("k", color=AXC).next_to(out, UP, buff=0.05)
        # graph (right)
        ax = Axes(x_range=[0, 10, 2], y_range=[0, 10, 5], x_length=6, y_length=3.6, tips=False,
                  axis_config={"color": AXC, "include_numbers": True, "font_size": 22}).move_to([2.3, -0.4, 0])
        xl = Text("tempo (h)", font_size=20, color=AXC).next_to(ax.x_axis, DOWN, buff=0.45)
        yl = MathTex("C", color=AXC).next_to(ax.y_axis, UP, buff=0.1)
        curve = always_redraw(lambda: ax.plot(C, x_range=[0, max(0.01, T.get_value()), 0.05], color=DRUG, stroke_width=4))
        dot = always_redraw(lambda: Dot(ax.c2p(T.get_value(), C(T.get_value())), color=WHITE, radius=0.06))
        link = always_redraw(lambda: DashedLine(box.get_top() + DOWN * (3.2 - 3.1 * C(T.get_value()) / C0) + RIGHT * 1.2,
                                                ax.c2p(T.get_value(), C(T.get_value())), dash_length=0.08,
                                                stroke_width=1.5, color=DRUG).set_opacity(0.5))
        self.play(Create(box), FadeIn(fill), FadeIn(parts), run_time=1.4)
        self.play(GrowArrow(out), Write(k_lab), Create(ax), FadeIn(xl, yl), run_time=1.4)
        self.add(curve, dot, link)
        self.play(T.animate.set_value(10), run_time=6, rate_func=linear)
        # derive the model: structure-preserving transforms
        eq1 = MathTex(r"\frac{dC}{dt}", "=", "-k", "C").to_edge(UP).shift(RIGHT * 2)
        eq2 = MathTex("C", "(t)", "=", "C_0", r"e^{-k t}").move_to(eq1)
        self.play(Write(eq1)); self.wait(0.8)
        self.play(TransformMatchingTex(eq1, eq2), run_time=1.6); self.wait(0.5)
        # half-life read from the curve, not just stated
        th = np.log(2) / k
        h1 = DashedLine(ax.c2p(0, C0 / 2), ax.c2p(th, C0 / 2), color=WHITE, stroke_width=2)
        v1 = DashedLine(ax.c2p(th, C0 / 2), ax.c2p(th, 0), color=WHITE, stroke_width=2)
        lab = MathTex(r"t_{1/2}=\frac{\ln 2}{k}", font_size=34).next_to(ax.c2p(th, 0), UP + RIGHT, buff=0.3).shift(UP * 1.6)
        # read-out marker travels along the EXISTING curve (do not rewind T: that would un-eliminate the drug)
        R = ValueTracker(0)
        probe = always_redraw(lambda: Dot(ax.c2p(R.get_value(), C(R.get_value())), radius=0.08, color=WHITE).set_stroke(DRUG, 3))
        self.add(probe)
        self.play(R.animate.set_value(th), run_time=1.4)
        self.play(Create(h1), Create(v1), run_time=1.2)
        self.play(Write(lab)); self.wait(1.5)
