from manim import *
class Sup(Scene):
    def construct(self):
        a = MarkupText("canais de Ca<sup>2+</sup> dependentes", font="IBM Plex Sans", font_size=40)
        b = MarkupText("canais de Ca²⁺ dependentes · Na⁺ · K⁺", font="IBM Plex Sans", font_size=40)
        c = MarkupText("canais de Ca<span font_features='sups'>2+</span> dependentes", font="IBM Plex Sans", font_size=40)
        d = MarkupText("Ca<sup><span size='70%'>2+</span></sup>\u2009dependentes", font="IBM Plex Sans", font_size=40)
        self.add(VGroup(a, b, c, d).arrange(DOWN, buff=0.5))
