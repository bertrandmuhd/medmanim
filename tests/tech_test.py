"""Etapa 2 — technical validation scene.
1 progressive curve (Create), 2 object along it (MoveAlongPath + TracedPath),
3 geometric transform (Transform circle->square + ApplyMatrix), 4 camera move (MovingCameraScene),
5 dynamic graph (Axes + ValueTracker + always_redraw)."""
from manim import *
import numpy as np

class TechTest(MovingCameraScene):
    def construct(self):
        self.camera.background_color = "#0E1116"
        curve = ParametricFunction(lambda t: np.array([t, 1.2*np.sin(t*1.3), 0]), t_range=[-5, 5],
                                   color="#7FB2FF", stroke_width=5)
        self.play(Create(curve), run_time=2, rate_func=smooth)
        dot = Dot(curve.get_start(), color="#FFC857", radius=0.12)
        trail = TracedPath(dot.get_center, stroke_color="#FFC857", stroke_width=3, dissipating_time=0.8)
        self.add(trail, dot)
        self.play(MoveAlongPath(dot, curve), run_time=3, rate_func=linear)
        circ = Circle(radius=0.8, color="#5BD1A5", fill_opacity=0.3).move_to(UP*2.5+LEFT*4)
        sq = Square(1.6, color="#E8698D", fill_opacity=0.3).move_to(circ)
        self.play(GrowFromCenter(circ))
        self.play(Transform(circ, sq), run_time=1.5)
        self.play(ApplyMatrix([[1, 0.6], [0, 1]], circ), run_time=1)
        self.play(self.camera.frame.animate.scale(0.5).move_to(dot), run_time=2, rate_func=smooth)
        self.play(self.camera.frame.animate.scale(2).move_to(ORIGIN), run_time=1.5)
        self.play(FadeOut(VGroup(curve, dot, trail, circ)))
        ax = Axes(x_range=[0, 10, 2], y_range=[-1.5, 1.5, 0.5], x_length=9, y_length=4.5, tips=False,
                  axis_config={"color": "#8A93A6"})
        k = ValueTracker(0.5)
        graph = always_redraw(lambda: ax.plot(lambda x: np.exp(-0.2*x)*np.sin(k.get_value()*x),
                                              color="#FFC857", x_range=[0, 10]))
        label = always_redraw(lambda: Text(f"k = {k.get_value():.2f}", font="IBM Plex Sans", font_size=30)
                              .to_corner(UR))
        eq = MathTex(r"V(t)=e^{-0.2t}\sin(kt)", font_size=36).to_corner(UL)
        self.play(Create(ax), FadeIn(eq))
        self.add(graph, label)
        self.play(k.animate.set_value(3), run_time=3, rate_func=there_and_back_with_pause)
        self.wait(0.5)
