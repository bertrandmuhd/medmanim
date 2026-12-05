"""Geometry of the single continuous world (detail coordinates: synapse at origin, default frame).
Overview (scene 1) is the same world seen with a 5x wider camera frame; the presynaptic neuron's
soma/axon live far to the upper-left. Everything is built with Manim primitives + boolean Union.
"""
import numpy as np
from manim import *
from scenes.lib.geometry import smooth_closed, smooth_open, tube_polygon, membrane, glow, sample
from . import style as S

PRE_Y = 0.62      # presynaptic membrane centre-line at active zone
POST_Y = -0.62    # postsynaptic membrane centre-line
MEM_T = 0.14      # membrane thickness (world units) ~ stroke 15
CLEFT = (-6.5, 6.5, -0.47, 0.47)   # free cleft space for particles (x0,x1,y0,y1)
VES_R = 0.40
DOCK_X = (-1.1, 1.1)
VGCC_X = (-2.15, 0.0, 2.15)
AMPA_X = (-1.65, -0.55, 0.55, 1.65)
OVERVIEW_CENTER = np.array([-21.0, 5.0, 0])
OVERVIEW_W = S.FRAME_W * 5.0

def bouton_outline():
    pts = [(-4.6, 1.30), (-3.2, 0.74), (-1.6, 0.625), (0, 0.62), (1.6, 0.625), (3.2, 0.74), (4.6, 1.30),
           (5.6, 2.6), (5.95, 4.2), (5.4, 5.8), (3.9, 6.9), (1.8, 7.35), (-0.6, 7.3), (-2.6, 7.0),
           (-4.4, 6.3), (-5.6, 4.9), (-5.6, 3.0)]
    return smooth_closed(pts)

def axon_centerline():
    return smooth_open([(-41.0, 13.0), (-36.5, 13.4), (-30, 14.6), (-22, 14.0), (-14, 11.5), (-8.5, 9.0), (-5.4, 6.9), (-3.4, 5.2), (-2.4, 4.4)])

SOMA_C = np.array([-43.5, 13.0, 0])

def _branches(rng, start, angle, length, width, depth, out):
    """deterministic dendritic tree: gently curving tapered segments with bifurcations"""
    pts = [np.array(start, float)]; a = angle
    for k in range(4):
        a += rng.normal(0, 0.12)
        pts.append(pts[-1] + length / 4 * np.array([np.cos(a), np.sin(a), 0]))
    w_end = width * 0.55
    out.append(tube_polygon(smooth_open(pts), width, w_end if depth > 0 else 0.12))
    if depth > 0:
        for da in (-0.45, 0.4):
            _branches(rng, pts[-1], a + da + rng.normal(0, 0.1), length * 0.62, w_end, depth - 1, out)

def ccw(vm):
    P = np.asarray(vm.points); x, y = P[:, 0], P[:, 1]
    if 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
        vm.reverse_points()
    return vm

def union(*parts):
    return Union(*[ccw(p) for p in parts])

def presyn_neuron():
    soma = smooth_closed([(-43.6, 18.0), (-39.6, 16.6), (-37.6, 13.2), (-39.2, 9.4), (-43.2, 8.0),
                          (-47.4, 9.3), (-49.2, 12.8), (-47.6, 16.4)])
    parts = [soma, tube_polygon(axon_centerline(), 0.95, 0.80), bouton_outline()]
    rng = np.random.default_rng(7)
    for ang, L, w, d in [(110, 11, 1.25, 2), (150, 12, 1.3, 2), (195, 11, 1.2, 2), (240, 10, 1.15, 2), (75, 9, 1.0, 1), (285, 8, 0.9, 1)]:
        a = np.deg2rad(ang)
        start = SOMA_C + 3.0 * np.array([np.cos(a), np.sin(a), 0])
        _branches(rng, start, a, L, w, d, parts)
    return union(*parts)

def presyn_nucleus():
    return Ellipse(width=4.2, height=3.6).move_to(SOMA_C + np.array([-0.6, 0.3, 0]))

def myelin_segments(n=6, s0=0.10, s1=0.72, gap=0.03):   # myelin stops before the terminal (bare pre-terminal axon)
    """Myelin sheaths along the axon (overview only); returns list of (VMobject, node_proportion)."""
    ax = axon_centerline(); segs = []; L = (s1 - s0) / n
    nodes = []
    for i in range(n):
        a, b = s0 + i * L + gap / 2, s0 + (i + 1) * L - gap / 2
        seg = VMobject(); seg.pointwise_become_partial(ax, a, b)
        segs.append(seg); nodes.append(s0 + (i + 1) * L)
    return segs, [s0] + nodes

def postsyn_neuron():
    head = smooth_closed([(-4.4, -1.25), (-3.2, -0.74), (-1.6, -0.625), (0, -0.62), (1.6, -0.625), (3.2, -0.74),
                          (4.4, -1.25), (4.75, -2.4), (3.9, -3.5), (2.2, -4.15), (-2.2, -4.15), (-3.9, -3.5), (-4.75, -2.4)])
    neck = tube_polygon(smooth_open([(0, -3.4), (0, -5.0), (0, -7.6)]), 0.95, 1.5)
    shaft = RoundedRectangle(width=70, height=3.6, corner_radius=1.6).move_to([2, -8.2, 0])
    br = tube_polygon(smooth_open([(14, -7), (19, -2), (22, 4)]), 1.2, 0.5)
    return union(head, neck, shaft, br)

def astro_outline():
    return smooth_closed([(5.25, 1.35), (5.05, 0.6), (5.0, 0.0), (5.05, -0.6), (5.3, -1.35), (6.2, -2.1),
                          (8.2, -2.4), (11, -2.0), (11, 2.0), (8.2, 2.5), (6.2, 2.1)])

FRAME = None   # camera frame, set by the scene (v2 screen-constant membrane strokes)

def set_frame(fr):
    global FRAME; FRAME = fr

def px(w):
    """world stroke width that renders as `w` px-equivalent regardless of zoom (strokes are world-scale)"""
    return w * (FRAME.width / S.FRAME_W) if FRAME is not None else w

def mem(vm, fill, edge=None, band=None):
    edge = S.MEM_EDGE if edge is None else edge; band = S.MEM_BAND if band is None else band
    if S.MEM_PX is None:   # v1: stacked-stroke bilayer, world-scale
        return membrane(vm, edge, band, edge_w=15, band_w=9, fill_color=fill, fill_opacity=1.0)
    g = membrane(vm, edge, band, edge_w=px(S.MEM_PX), band_w=0, fill_color=fill, fill_opacity=1.0)
    g[1].add_updater(lambda m: m.set_stroke(width=px(S.MEM_PX)))   # v2: one thin line, constant on screen
    return g

def mem_line(vm, color=None):
    """membrane stroke(s) for redraw-built paths (omega): v1 bilayer, v2 single thin line"""
    color = S.MEM_EDGE if color is None else color
    if S.MEM_PX is None:
        return VGroup(vm.copy().set_stroke(color, 15), vm.copy().set_stroke(S.MEM_BAND, 9))
    return VGroup(vm.copy().set_stroke(color, px(S.MEM_PX)))

def membrane_y_at(outline, x, y_near):
    P = sample(outline, 1600)
    d = np.abs(P[:, 0] - x) + 3 * np.abs(P[:, 1] - y_near)
    return P[np.argmin(d), 1]

# ----------------------------------------------------------------- channels / receptors
def make_vgcc(x, y, act, scale=1.0):
    """Voltage-gated Ca channel. act in [0,1]: first sensors move (0..0.6), then pore opens (0.3..1)."""
    sens = smooth(np.clip(act / 0.6, 0, 1)); pore = smooth(np.clip((act - 0.3) / 0.7, 0, 1))
    gap = 0.03 + 0.17 * pore; tilt = (1 - pore) * 9 * DEGREES
    g = VGroup()
    for s in (-1, 1):
        half = RoundedRectangle(width=0.22, height=0.52, corner_radius=0.09)
        half.set_fill(S.VGCC_BODY, S.CHAN_FILL_A).set_stroke(S.VGCC_EDGE, 2.2)
        half.move_to([x + s * (gap / 2 + 0.11), y, 0])
        half.rotate(s * tilt, about_point=[x + s * gap / 2, y + 0.26, 0])  # closed: bottoms meet (gate)
        sensor = RoundedRectangle(width=0.09, height=0.2, corner_radius=0.04)
        sensor.set_fill(interpolate_color(ManimColor(S.VGCC_EDGE), ManimColor(S.ELEC), sens), 1).set_stroke(width=0)
        sensor.move_to(half.get_center() + np.array([s * 0.165, 0.06 - 0.16 * sens, 0]))
        plus = VGroup(Line(LEFT * 0.03, RIGHT * 0.03), Line(DOWN * 0.03, UP * 0.03)).set_stroke(S.BG, 1.6).move_to(sensor)
        g.add(half, sensor, plus)
    return g.scale(scale, about_point=[x, y, 0])

def make_ampa(x, y, act):
    """AMPA receptor (2 visible subunits). act: clamshell closes 0..0.6, pore opens 0.35..1."""
    shut = smooth(np.clip(act / 0.6, 0, 1)); pore = smooth(np.clip((act - 0.35) / 0.65, 0, 1))
    gap = 0.03 + 0.17 * pore
    g = VGroup()
    for s in (-1, 1):
        cx = x + s * (gap / 2 + 0.11)
        tm = RoundedRectangle(width=0.22, height=0.5, corner_radius=0.09).move_to([cx, y, 0])
        tm.set_fill(S.AMPA_BODY, S.CHAN_FILL_A).set_stroke(S.AMPA_EDGE, 2.2)
        tm.rotate(s * (1 - pore) * 8 * DEGREES, about_point=[x + s * gap / 2, y - 0.25, 0])  # gate at the top
        # clamshell ligand-binding domain in the cleft
        hinge = np.array([cx + s * 0.07, y + 0.36, 0])
        open_ang = (1 - shut) * 34 * DEGREES
        lower = Ellipse(width=0.2, height=0.11).set_fill(S.LBD, min(1, S.CHAN_FILL_A + 0.25)).set_stroke(S.AMPA_EDGE, 1.6)
        upper = lower.copy()
        lower.move_to(hinge + np.array([-s * 0.07, 0.0, 0]))
        upper.move_to(hinge + np.array([-s * 0.07, 0.13, 0]))
        upper.rotate(s * open_ang, about_point=hinge + np.array([s * 0.03, 0.06, 0]))
        linker = Line([cx, y + 0.24, 0], lower.get_center(), stroke_width=2.4, color=S.AMPA_EDGE)
        g.add(linker, tm, lower, upper)
    return g

def ampa_site(x, y, s):
    """binding pocket position of subunit s (-1/1) — between the clamshell lobes"""
    return np.array([x + s * 0.13 - s * 0.07 + 0.0, y + 0.425, 0])

def make_eaat(p, angle, cargo=False):
    """Glutamate transporter: U-shaped carrier; angle 0 = outward-facing (open to cleft at -x), PI = inward."""
    u = VGroup(
        Arc(radius=0.13, start_angle=PI / 2, angle=PI, stroke_width=0).set_fill(S.EAAT, 0),
        RoundedRectangle(width=0.36, height=0.42, corner_radius=0.12).set_fill(S.EAAT, 0.95).set_stroke(WHITE, 1.2, 0.6),
        RoundedRectangle(width=0.2, height=0.16, corner_radius=0.06).set_fill(S.CYTO_ASTRO, 1).set_stroke(width=0),
    )
    u[2].shift(LEFT * 0.1)
    return u.move_to(p).rotate(angle, about_point=p)

def vesicle_glu_positions(c, n, rng, r=0.26):
    pts = []
    while len(pts) < n:
        v = rng.uniform(-r, r, 2)
        if np.linalg.norm(v) < r and all(np.linalg.norm(v - q) > 0.11 for q in pts):
            pts.append(v)
    return [np.array([c[0] + v[0], c[1] + v[1], 0]) for v in pts]

def omega_path(x0, ym, r, w, c, n=64):
    """Fusing vesicle membrane: circle of radius r cut by the plasma membrane line at half-width w,
    joined to flat membrane; c in [0,1] collapses it into the flat membrane."""
    w = min(w, r * 0.999)
    h = np.sqrt(r * r - w * w)
    cy = ym + h
    th0 = -PI / 2 - np.arcsin(w / r)  # left intersection angle going clockwise over the top
    angs = np.linspace(-PI / 2 - np.arcsin(w / r) + 2 * PI, -PI / 2 + np.arcsin(w / r), n)  # left->top->right
    arc = np.array([[x0 + r * np.cos(a), cy + r * np.sin(a), 0] for a in angs])
    left = np.array([[x0 - w - 0.45 + 0.45 * k / 8, ym, 0] for k in range(8)])
    right = np.array([[x0 + w + 0.45 * k / 8, ym, 0] for k in range(1, 9)])
    pts = np.vstack([left, arc, right])
    flat = pts.copy(); flat[:, 1] = ym
    flat[:, 0] = np.linspace(pts[0, 0], pts[-1, 0], len(pts))
    P = pts * (1 - c) + flat * c
    m = VMobject(); m.set_points_smoothly(list(P)); return m
