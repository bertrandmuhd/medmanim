from manim import *
class StrokeTest(MovingCameraScene):
    def construct(self):
        c = Circle(radius=0.5, stroke_width=8); self.add(c)
        self.wait(0.1)
        self.camera.frame.scale(0.25)
        self.wait(0.1)
