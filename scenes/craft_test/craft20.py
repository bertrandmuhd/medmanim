"""20 s drawing-craft test (pure Manim CE). Learns from the MedManim reference (see
research/style_refs/medmanim_analysis.md) and tries to beat it: bilayer double contour, geometric Ω fusion that
flattens back, screen-constant strokes under a continuous zoom, anchored channel gating, smoothed Brownian drift,
Na+ glow clipped to the spine shape, graph in freed negative space.
Render: manim -qh --fps 30 scenes/craft_test/craft20.py Craft20
"""
import numpy as np
from manim import *
from scipy.ndimage import gaussian_filter1d

BG = "#0B1320"; LINE = "#7994B5"; DEPOL = "#FCA311"; AP = "#2DC653"; CA = "#FFB703"; GLU = "#00B4D8"
VES = "#5AA9E6"; NA = "#FF8FA3"; NAGLOW = "#B5172A"; PPSE = "#FFB5A7"; POST = "#8A78C8"; TXT = "#E9ECEF"; DIM = "#9AA6B8"
FILL_PRE = "#111C30"; FILL_POST = "#17142B"; FILL_VES = "#0F2440"
FONT = "Inter"
YB, YP = 0.85, -0.85            # presynaptic active-zone line / postsynaptic membrane
R = 0.42                        # vesicle radius
PX0 = 0.0                       # fusion site x
VG_X = [-1.75, 1.75]            # VGCCs
AM_X = [-1.25, 0.0, 1.25]       # AMPA receptors
FW0 = config.frame_width

def ease(t): return smooth(float(np.clip(t, 0, 1)))
def win(t, a, b): return ease((t - a) / (b - a))

def setop(m, k):
    """Scale opacity relative to each part's creation opacity (keeps halos/glow layers soft)."""
    for sm in m.family_members_with_points():
        if not hasattr(sm, '_b'): sm._b = (sm.get_fill_opacity(), sm.get_stroke_opacity())
        sm.set_fill(opacity=sm._b[0] * k); sm.set_stroke(opacity=sm._b[1] * k)
    return m

def offset_pts(P, d):
    """Offset a polyline along its normals by d (positive = left of travel direction)."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([-T[:, 1], T[:, 0], np.zeros(len(P))], 1)
    return P + d * N

def smooth_vm(P, closed=False):
    m = VMobject(); m.set_points_smoothly([np.array(p) for p in P] + ([np.array(P[0])] if closed else [])); return m

def sample(m, n=160):
    return np.array([m.point_from_proportion(a) for a in np.linspace(0, 1, n)])

def omega_centerline(s, x0=-3.6, x1=3.6, y=YB, px=PX0):
    """Active-zone membrane with a fusion pocket. s in [0,1]: 0 flat (vesicle touching), 0-0.4 pore opens
    (circle of the vesicle's radius, opening W grows), 0.4-1 cap flattens back into the membrane."""
    if s <= 0.002 or s >= 0.998:
        xs = np.linspace(x0, x1, 120); return np.stack([xs, np.full_like(xs, y), 0 * xs], 1)
    if s < 0.4:
        u = s / 0.4; W = R * (0.06 + 0.84 * ease(u)); D = R + np.sqrt(max(R * R - W * W, 0))   # full vesicle circle
        Rc = R
    else:
        u = ease((s - 0.4) / 0.6); W = R * (0.9 + 1.5 * u); D = (R + np.sqrt(R * R - (0.9 * R) ** 2)) * (1 - u) ** 1.3
        D = max(D, 1e-3); Rc = (W * W + D * D) / (2 * D)
    cy = y + D - Rc
    a0 = np.arctan2(y - cy, -W)       # left crossing angle (measured on the circle)
    a1 = np.arctan2(y - cy, W)
    if a0 < a1: a0 += 2 * np.pi        # go from left crossing over the top to the right crossing (clockwise)
    angs = np.linspace(a0, a1, 70)
    arc = np.stack([px + Rc * np.cos(angs), cy + Rc * np.sin(angs), 0 * angs], 1)
    f = 0.10 + 0.05 * (s > 0.4)
    left = np.stack([np.linspace(x0, px - W - f, 40), np.full(40, y), np.zeros(40)], 1)
    right = np.stack([np.linspace(px + W + f, x1, 40), np.full(40, y), np.zeros(40)], 1)
    # fillets: short blend points between flat line and arc ends
    return np.vstack([left, arc[1:-1], right])

def drift_path(p0, p1, rng, n=90, amp=0.35, sm=6.0):
    """Gaussian-smoothed Brownian bridge from p0 to p1 (curved, organic, ends exact)."""
    w = np.cumsum(rng.normal(0, 1, (n, 2)), 0); w = gaussian_filter1d(w, sm, axis=0, mode="nearest")
    t = np.linspace(0, 1, n)[:, None]; w = w - (w[:1] * (1 - t) + w[-1:] * t)
    w *= amp / (np.abs(w).max() + 1e-9)
    base = np.array(p0)[None, :2] * (1 - t) + np.array(p1)[None, :2] * t
    P = base + w * np.sin(np.pi * t)
    return np.hstack([P, np.zeros((n, 1))])

def along(P, a):
    a = float(np.clip(a, 0, 1)) * (len(P) - 1); i = int(min(a, len(P) - 2)); f = a - i
    return P[i] * (1 - f) + P[i + 1] * f


class Craft20(MovingCameraScene):
    def construct(self):
        self.camera.background_color = BG
        fr = self.camera.frame
        rng = np.random.default_rng(7)
        clock = ValueTracker(0.0)
        T = lambda: clock.get_value()
        def px(w): return w * fr.width / FW0 * (FW0 / 14.222)  # screen-constant stroke (≈ w px at 1080p)

        # ---------------- state functions of time (single clock => everything stays in sync) -----------
        depol = lambda t: win(t, 4.0, 5.2) * (1 - win(t, 16.0, 17.6))
        vg_open = lambda t: win(t, 4.6, 5.6) * (1 - win(t, 15.5, 16.8))
        fuse = lambda t: (np.clip((t - 6.6) / 3.6, 0, 1))
        am_open = lambda t: win(t, 10.6, 11.4) * (1 - win(t, 13.4, 14.6))
        na_on = lambda t: am_open(t)          # Na+ influx (glow) tracks AMPA conductance
        # Vm: first-order membrane filter of the AMPA conductance (rise ~ fast, decay ~ tau_m after closing)
        _tg = np.linspace(0, 20, 2001); _v = np.zeros_like(_tg); tau_m = 1.1
        for i in range(1, len(_tg)):
            dt = _tg[i] - _tg[i - 1]; _v[i] = _v[i - 1] + dt * (am_open(_tg[i]) * 1.0 - _v[i - 1]) / tau_m

        # ---------------- terminal outline (bilayer walls) -------------------------------------------
        wall_L = [(-0.55, 14.0), (-0.55, 9.0), (-0.6, 6.0), (-1.2, 4.6), (-2.9, 3.6), (-3.75, 2.2), (-3.6, YB + 0.05)]
        wall = sample(smooth_vm([(x, y, 0) for x, y in wall_L]), 80)
        wall_R = wall * np.array([-1, 1, 1])
        mem_col = lambda t: interpolate_color(ManimColor(LINE), ManimColor(DEPOL), depol(t))

        def bilayer(P, col, w=2.6, d=0.032, inner_op=0.45):
            g = VGroup()
            for k, (dd, ww, op) in enumerate([(+d, w, 1.0), (-d, w * 0.55, inner_op)]):
                m = VMobject().set_points_smoothly(list(offset_pts(P, dd * fr.width / FW0)))
                m.set_stroke(col, px(ww), op).set_fill(opacity=0); g.add(m)
            return g

        def _pre_fill():   # bottom edge follows the fusing membrane, so the open pocket shows cleft, not cytoplasm
            P = list(wall) + list(omega_centerline(fuse(T()))) + list(wall_R[::-1]) + [wall[0]]
            return VMobject().set_points_as_corners(P).set_fill(FILL_PRE, 0.9).set_stroke(width=0)
        pre_fill = always_redraw(_pre_fill)
        pre_walls = always_redraw(lambda: VGroup(bilayer(wall[::-1], mem_col(T())), bilayer(wall_R, mem_col(T()))))
        az = always_redraw(lambda: bilayer(omega_centerline(fuse(T()))[::-1], mem_col(T())))

        # ---------------- postsynaptic spine -------------------------------------------------------------
        post_pts = [(-3.7, YP - 0.05), (-3.95, -2.0), (-3.0, -3.1), (-1.0, -3.6), (-0.7, -5.0), (-0.75, -9.0)]
        pw = sample(smooth_vm([(x, y, 0) for x, y in post_pts]), 80)
        pwR = pw * np.array([-1, 1, 1])
        post_top = np.stack([np.linspace(3.7, -3.7, 80), np.full(80, YP), np.zeros(80)], 1)
        post_shape = VMobject().set_points_as_corners(list(post_top) + list(pw) + list(pwR[::-1]) + [post_top[0]])
        post_shape.set_fill(FILL_POST, 0.9).set_stroke(width=0)
        post_lines = always_redraw(lambda: VGroup(bilayer(post_top[::-1], POST), bilayer(pw[::-1], POST), bilayer(pwR, POST)))
        # Na+ glow clipped to the spine shape: radial layers intersected with the outline (computed once)
        glow = VGroup()
        for i in range(22):
            r = 0.35 + 0.16 * i
            c = Circle(radius=r).move_to([0, YP - 0.15, 0])
            try: piece = Intersection(c, post_shape)
            except Exception: piece = c
            piece.set_fill(NAGLOW, 0.032).set_stroke(width=0); glow.add(piece)
        glow.add_updater(lambda g: [p.set_fill(opacity=0.032 * na_on(T())) for p in g])

        # ---------------- VGCC: two hourglass halves pivoting about a membrane anchor -------------------
        def half(side, col, op):
            s = side
            pts = [(0.03 * s, -0.36), (0.20 * s, -0.36), (0.15 * s, -0.12), (0.12 * s, 0.0), (0.15 * s, 0.12), (0.20 * s, 0.36), (0.03 * s, 0.36)]
            m = smooth_vm([(x, y, 0) for x, y in pts], closed=True)
            return m.set_fill(col, 0.55).set_stroke(col, px(1.6), op)
        def vgcc(x, t):
            o = vg_open(t); g = VGroup()
            col = interpolate_color(ManimColor("#6B7C93"), ManimColor(DEPOL), o)
            for s in (-1, 1):
                h = half(s, col, 0.9).shift([0.07 * o * s, 0, 0])
                h.rotate(-s * 0.18 * o, about_point=np.array([0.05 * s, -0.36, 0]))   # anchored at the cytoplasmic foot
                g.add(h)
            return g.shift([x, YB, 0])
        vgccs = always_redraw(lambda: VGroup(*[vgcc(x, T()) for x in VG_X]))

        # ---------------- AMPA: clamshell halves (TM stalk + ligand lobe) pivoting about the base ---------
        def am_half(s, col):
            stalk = RoundedRectangle(corner_radius=0.07, width=0.16, height=0.62).move_to([0.11 * s, 0, 0])
            lobe = Circle(radius=0.13).move_to([0.17 * s, 0.42, 0])
            g = VGroup(stalk, lobe)
            for m in g: m.set_fill(col, 0.5).set_stroke(col, px(1.6), 0.95)
            return g
        def ampa(x, t):
            o = am_open(t); col = interpolate_color(ManimColor("#2E5F86"), ManimColor("#48B5F0"), o)
            g = VGroup()
            for s in (-1, 1):
                h = am_half(s, col); h.rotate(-s * 0.20 * o, about_point=np.array([0.06 * s, -0.31, 0])); g.add(h)
            return g.shift([x, YP + 0.05, 0])
        ampas = always_redraw(lambda: VGroup(*[ampa(x, T()) for x in AM_X]))
        sites = [np.array([x + 0.17 * s, YP + 0.05 + 0.42 + 0.20, 0]) for x in AM_X for s in (-1, 1)]

        # ---------------- particles ----------------------------------------------------------------------
        def halo_dot(col, r=0.055):
            return VGroup(Dot(radius=r * 2.0, color=col, fill_opacity=0.22), Dot(radius=r, color=col))
        # vesicle (+ a reserve one)
        vc = np.array([PX0, YB + R, 0])
        def vesicle_at(c, op=1.0):
            return VGroup(Circle(radius=R).move_to(c).set_fill(FILL_VES, 0.85 * op).set_stroke(VES, px(2.2), op),
                          Circle(radius=R * 0.86).move_to(c).set_stroke(VES, px(1.0), 0.45 * op))
        ves = always_redraw(lambda: vesicle_at(vc, 1 - win(fuse(T()), 0.02, 0.12)))
        ves2 = vesicle_at(np.array([1.2, YB + 1.55, 0]))
        glu_in2 = VGroup(*[halo_dot(GLU, 0.045).move_to(ves2[0].get_center() + 0.2 * np.array([np.cos(a), np.sin(a), 0])) for a in np.linspace(0, 6.28, 5, endpoint=False)])
        # glutamate: inside the vesicle, then released through the pore and drifting to AMPA sites (staggered)
        glu = VGroup(); gpaths = []; gstart = []
        for j in range(6):
            a = j / 6 * TAU + 0.3; p0 = vc + 0.22 * np.array([np.cos(a), np.sin(a), 0])
            exitp = np.array([PX0 + rng.uniform(-0.15, 0.15), YB - 0.15, 0])
            P = np.vstack([drift_path(p0, exitp, rng, n=30, amp=0.05, sm=3), drift_path(exitp, sites[j], rng, amp=0.45)])
            gpaths.append(P); gstart.append(7.6 + 0.15 * j); glu.add(halo_dot(GLU, 0.05).move_to(p0))
        def upd_glu(g):
            t = T()
            for j, d in enumerate(g):
                a = (t - gstart[j]) / (2.4 + 0.2 * (j % 3))
                if a < 1: d.move_to(along(gpaths[j], a))
                else:   # bound; leave at the end (unbinding -> cleared)
                    lv = win(t, 13.2 + 0.1 * j, 14.8 + 0.1 * j)
                    d.move_to(sites[j] + lv * np.array([-4.5 - 0.2 * j, 0.25 + 0.05 * j, 0]))
                    setop(d, 1 - lv)
        glu.add_updater(upd_glu)
        # Ca2+: drift in through the open VGCC pores, then diffuse locally toward the release site (curved)
        ca = VGroup(); cpaths = []; cst = []
        for j in range(10):
            x = VG_X[j % 2]; p0 = np.array([x + rng.uniform(-0.6, 0.6), YB - 0.9 - rng.uniform(0, 0.6), 0])
            p1 = np.array([x, YB - 0.05, 0]); p2 = np.array([x * 0.55 + rng.uniform(-0.6, 0.6), YB + 0.35 + rng.uniform(0, 0.9), 0])
            cpaths.append(np.vstack([drift_path(p0, p1, rng, n=40, amp=0.25), drift_path(p1, p2, rng, n=80, amp=0.4)]))
            cst.append(5.0 + 0.18 * j); ca.add(halo_dot(CA, 0.05).move_to(p0))
        def upd_ca(g):
            t = T()
            for j, d in enumerate(g):
                d.move_to(along(cpaths[j], (t - cst[j]) / 2.6))
                jig = 0.03 * np.array([np.sin(2.1 * t + j), np.cos(1.7 * t + 2 * j), 0]) * win(t, cst[j] + 2.6, cst[j] + 3.2)
                d.shift(jig); setop(d, win(t, 3.8, 4.4) * (1 - win(t, 16.5, 18.0)))
        ca.add_updater(upd_ca)
        # Na+: pass through open AMPA pores into the spine
        na = VGroup(); npaths = []; nst = []
        for j in range(12):
            x = AM_X[j % 3]; p0 = np.array([x + rng.uniform(-0.7, 0.7), YP + 0.9 + rng.uniform(0, 0.5), 0])
            p1 = np.array([x, YP + 0.05, 0]); p2 = np.array([x + rng.uniform(-0.8, 0.8), YP - 0.9 - rng.uniform(0, 1.0), 0])
            npaths.append(np.vstack([drift_path(p0, p1, rng, n=40, amp=0.25), drift_path(p1, p2, rng, n=60, amp=0.35)]))
            nst.append(11.2 + 0.25 * j); na.add(halo_dot(NA, 0.042).move_to(p0))
        def upd_na(g):
            t = T()
            for j, d in enumerate(g):
                d.move_to(along(npaths[j], (t - nst[j]) / 2.2)); setop(d, win(t, 10.8, 11.4) * (1 - win(t, 16.5, 18.0)))
        na.add_updater(upd_na)

        # ---------------- AP arriving down the axon (green, the only glow besides Na+) -------------------
        ap_path = np.vstack([np.stack([np.linspace(-0.0, 0.0, 10), np.linspace(9.0, 4.0, 10), np.zeros(10)], 1)])
        ap = VGroup(*[Dot(radius=0.12 + 0.07 * i, color=AP, fill_opacity=0.5 / (i + 1)) for i in range(5)], Dot(radius=0.09, color="#C9F7D4"))
        def upd_ap(m):
            t = T(); a = win(t, 0.3, 3.4)
            m.move_to(along(ap_path, a)); setop(m, win(t, 0.2, 0.6) * (1 - win(t, 3.3, 4.2)))
        ap.add_updater(upd_ap)

        # ---------------- graph in freed negative space (synced to the same clock) ---------------------
        def vm(tt):   # mV, PPSE driven by na_on with membrane time constant
            return -70 + 8.0 * float(np.interp(tt, _tg, _v))
        gx0, gy0, gw, gh = 5.3, -1.6, 3.2, 2.4
        axes = VGroup(Line([gx0, gy0, 0], [gx0 + gw, gy0, 0]), Line([gx0, gy0, 0], [gx0, gy0 + gh, 0])).set_stroke(DIM, 1.6, 0.8)
        def yv(v): return gy0 + (v + 72) / 12 * gh
        lab = lambda s, c, fs=20: Text(s, font=FONT, font_size=fs, color=c)
        g_title = lab("Vm pós-sináptico", PPSE, 20).next_to(axes, UP, buff=0.25).align_to(axes, LEFT)
        g_m70 = lab("−70 mV", DIM, 16).next_to([gx0, yv(-70), 0], LEFT, buff=0.12)
        t_g0, t_g1 = 10.9, 18.6
        def trace():
            t = T()
            if t <= t_g0 + 0.05: return VMobject()
            ts = np.linspace(t_g0, min(t, t_g1), 80)
            P = [[gx0 + (s - t_g0) / (t_g1 - t_g0) * gw, yv(vm(s)), 0] for s in ts]
            return VMobject().set_points_smoothly(P).set_stroke(PPSE, 3.2, win(t, 11.2, 12.4))
        graph = VGroup(axes, g_title, g_m70)
        tr = always_redraw(trace)

        # labels (small, colour-coded, appear next to their thing and leave)
        L_ca = lab("Ca²⁺", CA, 22).move_to([-2.6, YB + 0.95, 0])
        L_glu = lab("glutamato", GLU, 22).move_to([1.35, 0.05, 0])
        L_am = lab("AMPA", "#48B5F0", 22).move_to([2.35, YP + 0.45, 0])
        L_na = lab("Na⁺", NA, 22).move_to([-2.4, YP - 0.8, 0])

        # ---------------- assemble ---------------------------------------------------------------------
        fr.set(width=FW0 * 2.4).move_to([0, 2.6, 0])
        self.add(pre_fill, post_shape, glow, post_lines, ampas, ves2, glu_in2, ves, glu, az, pre_walls, vgccs, ca, na, ap)
        def label_on(m, a, b):
            m.add_updater(lambda mm: setop(mm, win(T(), a, a + 0.5) * (1 - win(T(), b, b + 0.5))))
            self.add(m)
        label_on(L_ca, 5.6, 9.0); label_on(L_glu, 8.4, 11.2); label_on(L_am, 10.6, 13.6); label_on(L_na, 11.6, 14.6)

        def run(t_end, *anims, **kw):
            dt = t_end - T()
            self.play(clock.animate.set_value(t_end), *anims, run_time=dt, rate_func=linear, **kw)
        # 0–1.6 hold wide (AP descends); 1.6–4.6 continuous zoom into the active zone (no cut)
        run(1.6)
        self.play(clock.animate(rate_func=linear).set_value(4.6),
                  fr.animate(rate_func=rate_functions.ease_in_out_cubic).set(width=FW0 * 0.78).move_to([0, 0.1, 0]), run_time=3.0)
        run(11.0)
        # pan left to free the right third for the graph, while Na+ flows
        graph.set_opacity(0); self.add(graph, tr)
        self.play(clock.animate(rate_func=linear).set_value(13.0),
                  fr.animate(rate_func=rate_functions.ease_in_out_cubic).move_to([2.6, -0.3, 0]).set(width=FW0 * 0.95),
                  graph.animate(rate_func=smooth).set_opacity(1), run_time=2.0)
        run(19.0)
        veil = Rectangle(width=60, height=40).set_fill(BG, 0).set_stroke(width=0).move_to(fr); self.add(veil)
        self.play(clock.animate.set_value(20.0), veil.animate.set_fill(BG, 1), run_time=1.0, rate_func=linear)
