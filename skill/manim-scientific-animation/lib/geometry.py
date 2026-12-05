"""Small geometry helpers on top of Manim primitives (no parallel engine).
- smooth_closed / smooth_open: VMobjects through control points (set_points_smoothly)
- tube_polygon: closed outline of a tube of (possibly tapering) width around a centre-line
- membrane: "bilayer" look by stacking two strokes of the SAME path (wide light edge + narrower dark band);
  because it is the same path, it stays a bilayer under any deformation (fusion, bending, zoom).
- glow: concentric low-opacity discs (cheap soft glow without blur)
- log_zoom_updater: perceptually uniform camera zoom (interpolates log(width))
NOTE (verified on Manim 0.22.1 Cairo): stroke widths are in WORLD scale when using a MovingCamera:
zooming in 4x makes a stroke 4x thicker. Design detail objects with strokes appropriate to the zoom they are seen at.
"""
import numpy as np
from manim import (VMobject, VGroup, Circle, Dot, Union, ORIGIN, UP, RIGHT, interpolate, smooth)

def smooth_closed(points, **kw):
    pts = [np.array([*p, 0.0])[:3] if len(p) == 2 else np.array(p) for p in points]
    m = VMobject(**kw)
    m.set_points_smoothly(pts + [pts[0]])
    return m

def smooth_open(points, **kw):
    pts = [np.array([*p, 0.0])[:3] if len(p) == 2 else np.array(p) for p in points]
    m = VMobject(**kw); m.set_points_smoothly(pts); return m

def sample(vm, n=200):
    return np.array([vm.point_from_proportion(a) for a in np.linspace(0, 1, n)])

def tube_polygon(center_path, w0, w1=None, n=120, cap=True):
    """Closed polygon around a centre-line VMobject, half-width tapering w0->w1."""
    w1 = w0 if w1 is None else w1
    P = sample(center_path, n)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([-T[:, 1], T[:, 0], np.zeros(len(T))], axis=1)
    w = np.linspace(w0, w1, n)[:, None]
    left, right = P + N * w, P - N * w
    pts = list(left) + list(right[::-1])
    m = VMobject(); m.set_points_as_corners(pts + [pts[0]])
    return m

def membrane(path, edge_color, band_color, edge_w=15, band_w=9, fill_color=None, fill_opacity=1.0):
    """Stacked-stroke bilayer. Returns VGroup(fill, edge, band). Total thickness ~ edge_w * 0.0094 units."""
    base = path.copy()
    fill = base.copy().set_stroke(width=0)
    if fill_color is not None:
        fill.set_fill(fill_color, fill_opacity)
    else:
        fill.set_fill(opacity=0)
    edge = base.copy().set_fill(opacity=0).set_stroke(edge_color, edge_w)
    band = base.copy().set_fill(opacity=0).set_stroke(band_color, band_w)
    return VGroup(fill, edge, band)

class Glow(VGroup):
    """Soft glow = concentric low-opacity discs. Use set_level(k)/glow_to(...) — NOT set_opacity(),
    which would make every layer opaque (a solid disc)."""
    def __init__(self, color, radius, layers=7, max_opacity=0.35, falloff=1.6, level=1.0):
        super().__init__()
        self.base = []
        for i in range(layers):
            r = radius * (1 - i / layers)
            a = min(1.0, max_opacity * ((i + 1) / layers) ** falloff / layers * 2.2)
            self.add(Circle(radius=r, stroke_width=0).set_fill(color, a)); self.base.append(a)
        self.level = 1.0
        self.set_level(level)
    def set_level(self, k):
        self.level = k
        for c, a in zip(self.submobjects, self.base):
            c.set_fill(opacity=a * k)
        return self

def glow(color, radius, layers=7, max_opacity=0.35, falloff=1.6, level=1.0):
    return Glow(color, radius, layers, max_opacity, falloff, level)

def glow_to(g, k1, **kw):
    from manim import UpdateFromAlphaFunc
    k0 = g.level
    return UpdateFromAlphaFunc(g, lambda m, a: m.set_level(k0 + (k1 - k0) * a), **kw)

def log_zoom(frame, c0, w0, c1, w1, **kw):
    """Perceptually uniform zoom of a MovingCamera frame: width interpolates geometrically and the
    centre moves in proportion to the *width change*, so the target point stays visually anchored.
    Returns an UpdateFromAlphaFunc (the camera frame is not a scene mobject, so plain updaters on it
    would never run — verified on Manim 0.22.1)."""
    from manim import UpdateFromAlphaFunc
    c0, c1 = np.array(c0, float), np.array(c1, float)
    def f(m, a):
        w = w0 * (w1 / w0) ** a
        k = (w0 - w) / (w0 - w1) if w0 != w1 else a
        m.set(width=w); m.move_to(c0 + (c1 - c0) * k)
    return UpdateFromAlphaFunc(frame, f, **kw)
