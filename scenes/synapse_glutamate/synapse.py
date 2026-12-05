"""Transmissão sináptica química excitatória glutamatérgica — one continuous world, 9 sections.

Render (from repo root):
  SCENES=1,2,3 STOP_AFTER=3 manim -ql scenes/synapse_glutamate/synapse.py SynapticTransmission   # pilot preview
  manim -qh --fps 30 scenes/synapse_glutamate/synapse.py SynapticTransmission                       # final 1080p30
Every visual event is keyed to a narration segment of config/timeline.json (measured TTS durations).
"""
import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
from manim import *
from scenes.lib.timing import TimedSceneMixin, timed
from scenes.lib.geometry import glow, glow_to, log_zoom, sample
from scenes.lib.particles import Track, bind_dot
from scenes.synapse_glutamate import style as S
from scenes.synapse_glutamate.world import *
from scenes.lib import particles as _particles
_particles.SMOOTH = S.PARTICLE_SMOOTH

def kglow(kind, color, radius, **kw):
    """glow gated by role: v2 (style ref01) keeps glow only for the AP ('ap') and Na+ influx ('na')."""
    if kind not in S.GLOW_KINDS:
        kw["max_opacity"] = 0.0
    return glow(color, radius, **kw)

FW = S.FRAME_W

def label(text, size=24, color=S.TEXT, weight=NORMAL, scale=1.0):
    return MarkupText(text, font=S.FONT, font_size=size, color=color, weight=weight).scale(scale)

def leader(p0, p1, color=S.TEXT_DIM, w=1.6):
    return Line(p0, p1, stroke_width=w, color=color)

def cut_track(tr, t):
    """truncate a Track at time t (keeps continuity) so a new behaviour can be appended"""
    p = tr.pos(t)
    keep = [i for i, tt in enumerate(tr.ts) if tt < t]
    tr.ts = [tr.ts[i] for i in keep] + [t]; tr.ps = [tr.ps[i] for i in keep] + [np.array(p)]
    return tr

def recolor(m, c1, rate_func=smooth):
    """animate a membrane edge colour (v2: depolarized membrane turns orange)"""
    c0 = ManimColor(m.get_stroke_color()); c1 = ManimColor(c1)
    return UpdateFromAlphaFunc(m, lambda mm, a: mm.set_stroke(color=interpolate_color(c0, c1, a)), rate_func=rate_func)

class SynapticTransmission(TimedSceneMixin, MovingCameraScene):
    def construct(self):
        self.camera.background_color = S.BG
        self.setup_timeline(ROOT / "config/timeline.json")
        set_frame(self.camera.frame)
        self.render_set = self.selected_scenes(range(1, 10))
        stop = int(os.environ.get("STOP_AFTER", "9"))
        self.rng = np.random.default_rng(20261119)
        self.build_world()
        self.sfx_events = []
        for k in range(1, 10):
            self.next_section(f"scene{k}", skip_animations=k not in self.render_set)
            getattr(self, f"scene{k}")()
            self.finish_scene(k)
            if k >= stop:
                break
        import json
        # only a run that walked through ALL scenes (rendered or skipped) has the complete cue list;
        # per-scene runs (STOP_AFTER<9) must not overwrite it
        out = "config/sfx_events.json" if k == 9 else "config/sfx_events.partial.json"
        (ROOT / out).write_text(json.dumps(sorted(self.sfx_events, key=lambda e: e["t"]), indent=1))

    def sfx(self, name, t=None, gain_db=0.0, **params):
        """Log a sound-design event at global time t (default: now). Mixed later by tools/mix.py."""
        self.sfx_events.append({"t": round(self.clock if t is None else t, 3), "name": name, "gain_db": gain_db, **params})

    # ------------------------------------------------------------------ world
    def build_world(self):
        self.pre = mem(presyn_neuron(), S.CYTO_PRE)
        self.nucleus = mem(presyn_nucleus(), "#18223D")
        self.post = mem(postsyn_neuron(), S.CYTO_POST, S.POST_EDGE)
        segs, self.node_props = myelin_segments()
        self.myelin = VGroup(*[sg.set_stroke(S.MYELIN, 230).set_cap_style(CapStyleType.ROUND) for sg in segs])
        self.bout = bouton_outline()
        self.y_dock = {x: membrane_y_at(self.bout, x, PRE_Y) for x in DOCK_X}
        self.psd = RoundedRectangle(width=4.4, height=0.2, corner_radius=0.1).set_fill("#1F5A5A", 0.75).set_stroke(width=0).move_to([0, POST_Y - 0.2, 0])
        self.az = RoundedRectangle(width=5.4, height=0.14, corner_radius=0.07).set_fill("#2E3B63", 0.8).set_stroke(width=0).move_to([0, PRE_Y + 0.16, 0])
        self.vg_act = [ValueTracker(0) for _ in VGCC_X]
        self.vgcc = VGroup(*[always_redraw(lambda x=x, a=a: make_vgcc(x, PRE_Y, a.get_value())) for x, a in zip(VGCC_X, self.vg_act)])
        self.am_act = [ValueTracker(0) for _ in AMPA_X]
        self.ampa = VGroup(*[always_redraw(lambda x=x, a=a: make_ampa(x, POST_Y, a.get_value())) for x, a in zip(AMPA_X, self.am_act)])
        self.ves = {}
        for i, x in enumerate(DOCK_X):
            c = np.array([x, self.y_dock[x] + 0.07 + VES_R + 0.12, 0])
            self.ves[i] = self.make_vesicle(c, x, n_glu=10)
        self.reserve = VGroup()
        for c in [(-3.0, 2.3), (-1.75, 2.95), (-0.2, 2.35), (1.05, 3.15), (-0.85, 3.85), (-3.25, 3.65), (-2.1, 4.6), (0.4, 4.4)]:
            v = mem(Circle(radius=VES_R).move_to([*c, 0]), S.VES_FILL, S.VES_EDGE)
            dots = VGroup(*[Dot(p, radius=0.045, color=S.GLU) for p in vesicle_glu_positions(c, 9, self.rng)])
            self.reserve.add(VGroup(v, dots))
        self.pre_charges = self.make_charges(self.bout, ymax=3.4, step=0.62)
        self.astro = mem(astro_outline(), S.CYTO_ASTRO, S.MEM_EDGE_A)

    def make_vesicle(self, c, x, n_glu):
        v = {"c": np.array(c), "x": x, "dock": ValueTracker(0), "zip": ValueTracker(0),
             "w": ValueTracker(0), "col": ValueTracker(0), "syt_op": ValueTracker(0)}
        v["glu_pts"] = vesicle_glu_positions(c, n_glu, self.rng)
        ym = self.y_dock[x]
        def center():
            d = smooth(np.clip(v["dock"].get_value(), 0, 1))
            return np.array([x, c[1] * (1 - d) + (ym + VES_R) * d, 0])
        v["center"] = center
        def draw():
            if v["w"].get_value() <= 0 and v["col"].get_value() <= 0:
                return mem(Circle(radius=VES_R).move_to(center()), S.VES_FILL, S.VES_EDGE)
            w = v["w"].get_value() * VES_R * 0.85; cc = v["col"].get_value()
            cover = Rectangle(width=2 * w + 0.02, height=MEM_T + 0.04).set_fill(S.BG, 1).set_stroke(width=0).move_to([x, ym, 0])
            om = omega_path(x, ym, VES_R, w, cc)
            body = om.copy().set_stroke(width=0).set_fill(S.BG, 1)
            return VGroup(cover, body, *mem_line(om))
        v["mob"] = always_redraw(draw)
        def snare():
            z = v["zip"].get_value(); g = VGroup()
            if z <= 0: return g
            cen = center(); yb = cen[1] - VES_R * 0.93; yt = ym + 0.08
            for s in (-1, 1):
                xa = x + s * 0.3
                for kk, col in enumerate((S.SNARE_V, S.SNARE_T)):
                    sep = 0.07 * (1 - 0.8 * z)
                    pts = [np.array([xa + (kk - 0.5) * sep * 2 * np.sin(np.pi * u * 3 + kk * np.pi), yb + (yt - yb) * u, 0]) for u in np.linspace(0, 1, 14)]
                    g.add(VMobject().set_points_smoothly(pts).set_stroke(col, 3.2, opacity=min(1, z * 3)))
            return g
        v["snare"] = always_redraw(snare)
        def syt():
            cen = center(); g = VGroup()
            for s in (-1, 1):
                p = cen + VES_R * np.array([np.cos(-PI / 2 + s * 0.75), np.sin(-PI / 2 + s * 0.75), 0])
                g.add(Dot(p, radius=0.055, color=S.SYT).set_opacity(v["syt_op"].get_value()))
            return g
        v["syt"] = always_redraw(syt)
        v["glu"] = VGroup()
        for p in v["glu_pts"]:
            off = p - np.array(c)
            d = Dot(p, radius=0.045, color=S.GLU)
            d.add_updater(lambda m, off=off: m.move_to(center() + off))
            v["glu"].add(d)
        return v

    def make_charges(self, outline, ymax, step):
        P = sample(outline, 900)
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        N = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], 1)
        # make sure N points inward (towards bouton centre)
        if np.mean(np.sum((np.array([0, 3.5, 0]) - P) * N, axis=1)) < 0: N = -N
        pairs, last = [], None
        for i in range(len(P)):
            if P[i, 1] > ymax: continue
            if last is not None and np.linalg.norm(P[i] - last) < step: continue
            last = P[i]
            inside = P[i] + N[i] * 0.24; outside = P[i] - N[i] * 0.24
            minus = Line(LEFT * 0.065, RIGHT * 0.065).set_stroke(S.MINUS, 3.2).move_to(inside)
            plus = VGroup(Line(LEFT * 0.065, RIGHT * 0.065), Line(DOWN * 0.065, UP * 0.065)).set_stroke(S.PLUS, 3.2).move_to(outside)
            g = VGroup(minus, plus); g.anchor = P[i].copy(); g.prop = i / (len(P) - 1)
            pairs.append(g)
        return VGroup(*pairs)

    def frame_label(self, text, size=24, **kw):
        return label(text, size=size, scale=self.camera.frame.width / FW, **kw)

    # ------------------------------------------------------------------ scene 1
    def scene1(self):
        fr = self.camera.frame
        fr.set(width=OVERVIEW_W).move_to(OVERVIEW_CENTER)
        k = OVERVIEW_W / FW
        title = VGroup(label("Transmissão sináptica química", 40, weight=MEDIUM),
                       label("a sinapse glutamatérgica excitatória", 26, color=S.TEXT_DIM)).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
        title.scale(k).move_to(np.array([-21.0, -1.5, 0]))
        self.wait_to(0.3)
        self.play_q(FadeIn(title, shift=UP * 0.4 * k), run_time=1.4)
        # s01: the neuron is constructed progressively (outline, then cytoplasm and membrane core)
        self.at("s01")
        self.sfx("swell", gain_db=-4, dur=5.0, f0=55)
        self.play_q(Create(self.pre[1]), Create(self.post[1]), FadeIn(self.pre[0]), FadeIn(self.post[0]),
                    run_time=self.segs["s01"]["dur"] * 0.9, rate_func=smooth)
        self.play_q(FadeIn(self.pre[2]), FadeIn(self.post[2]), FadeIn(self.nucleus), FadeIn(self.myelin), FadeOut(title), run_time=1.2)
        # s02: action potential, saltatory conduction between nodes of Ranvier
        self.at("s02")
        ax = axon_centerline()
        props = list(self.node_props) + [0.985]
        tr = ValueTracker(0.0)
        def salt(t):
            x = t * (len(props) - 1); i = min(int(x), len(props) - 2); f = x - i
            return props[i] + (props[i + 1] - props[i]) * smooth(f)
        pulse = VGroup(kglow("ap", S.AP, 1.9, layers=8, max_opacity=0.9), Dot(radius=0.42, color=S.AP_CORE))
        pulse.add_updater(lambda m: m.move_to(ax.point_from_proportion(salt(tr.get_value()))))
        soma_flash = kglow("ap", S.AP, 7.0, layers=8, max_opacity=0.6).move_to(SOMA_C)
        nodes = [ax.point_from_proportion(a) for a in self.node_props]
        rings = VGroup(*[kglow("ap", S.AP, 1.4, layers=6, max_opacity=0.8, level=0).move_to(q) for q in nodes])
        lab_ax = label("axônio", 26, color=S.TEXT_DIM).scale(k).move_to(ax.point_from_proportion(0.30) + np.array([0, 3.6, 0]))
        node_pt = nodes[4]
        lab_node = label("nódulo de Ranvier", 24, color=S.TEXT_DIM).scale(k).move_to(node_pt + np.array([4.5, 6.5, 0]))
        ln = leader(lab_node.get_bottom() + DOWN * 0.4, node_pt + UP * 1.5, w=1.6 * k)
        self.sfx("pulse", gain_db=-2)
        self.play_q(FadeIn(soma_flash, scale=0.6), run_time=0.6)
        self.add(rings, pulse)
        travel = self.T_end("s02", hold=True) - self.clock - 0.2
        n = len(props) - 1
        for i in range(1, n + 1):
            self.sfx("tick", t=self.clock + travel * (i - 0.5) / n, gain_db=-10 - i * 0.5)
        ring_anims = [timed(travel, travel * i / n, glow_to(r, 1, rate_func=there_and_back), min(0.9, travel / n)) for i, r in enumerate(rings)]
        self.play_q(FadeOut(soma_flash), FadeIn(lab_ax), tr.animate.set_value(1.0), *ring_anims,
                    timed(travel, travel * 0.42, AnimationGroup(FadeIn(lab_node), Create(ln)), 0.8),
                    run_time=travel, rate_func=linear)
        # s03: follow the signal to the terminal (geometric zoom: perceptually uniform)
        self.at("s03")
        bout_glow = kglow("ap", S.AP, 4.5, layers=8, max_opacity=0.5, level=0).move_to([0, 3.0, 0])
        detail = VGroup(self.reserve, self.psd, self.az, self.ampa, *[self.ves[i]["mob"] for i in self.ves], *[self.ves[i]["glu"] for i in self.ves])
        zt = self.T_end("s03", hold=True) - self.clock - 1.1
        self.sfx("whoosh", gain_db=-3, dur=zt * 0.9)
        self.play_q(log_zoom(fr, OVERVIEW_CENTER, OVERVIEW_W, np.array([0, 0.55, 0]), FW), FadeOut(lab_ax), FadeOut(lab_node), FadeOut(ln),
                    timed(zt, 0.3, FadeOut(pulse), 1.2), timed(zt, 0.0, glow_to(bout_glow, 1, rate_func=there_and_back), 3.5),
                    timed(zt, zt * 0.55, FadeIn(detail), zt * 0.45),
                    run_time=zt, rate_func=smooth)
        self.remove(pulse, bout_glow, rings)
        self.lab_pre = self.frame_label("terminal pré-sináptico", 26, color=S.TEXT_DIM).move_to([-3.7, 3.35, 0])
        self.lab_post = self.frame_label("neurônio pós-sináptico", 26, color=S.TEXT_DIM).move_to([-3.3, -3.3, 0])
        self.play_q(FadeIn(self.lab_pre, shift=DOWN * 0.1), FadeIn(self.lab_post, shift=UP * 0.1), run_time=1.0)

    # ------------------------------------------------------------------ scene 2
    def scene2(self):
        self.at("s04")
        self.play_q(FadeOut(self.lab_pre), FadeOut(self.lab_post), run_time=0.6)
        ax = Axes(x_range=[0, 4, 1], y_range=[-80, 40, 40], x_length=2.5, y_length=1.3, tips=False,
                  axis_config={"stroke_width": 2, "color": S.TEXT_DIM, "include_ticks": False}).move_to([3.3, 2.75, 0])
        lab_vm = label("V<sub>m</sub> do terminal", 19, color=S.TEXT_DIM).next_to(ax, UP, buff=0.08).align_to(ax, LEFT)
        ref = DashedLine(ax.c2p(0, -70), ax.c2p(4, -70), dash_length=0.05, stroke_width=1.5, color=S.TEXT_DIM).set_opacity(0.6)
        lab70 = label("−70 mV", 17, color=S.TEXT_DIM).next_to(ref, LEFT, buff=0.08)
        self.vm_ax = VGroup(ax, lab_vm, ref, lab70)
        def ap(t):  # schematic presynaptic AP (time axis in ms, slowed down on screen)
            if t < 0.8: return -70
            u = t - 0.8
            spike = np.exp(-((u - 0.45) / 0.22) ** 2) if u < 0.45 else np.exp(-((u - 0.45) / 0.5) ** 2)
            return -70 + 100 * spike - 6 * np.clip(u - 0.9, 0, 1) * np.exp(-(u - 0.9))
        self.vm_t = ValueTracker(0.0)
        self.vm_curve = always_redraw(lambda: ax.plot(ap, x_range=[0, max(0.02, self.vm_t.get_value()), 0.02], color=S.AP, stroke_width=3.2))
        self.vm_dot = always_redraw(lambda: Dot(ax.c2p(self.vm_t.get_value(), ap(self.vm_t.get_value())), radius=0.045, color="#CFF4FF"))
        charges = self.pre_charges
        self.play_q(LaggedStart(*[FadeIn(g, scale=0.5) for g in charges], lag_ratio=0.04), FadeIn(self.vm_ax), run_time=2.4)
        self.add(self.vm_curve, self.vm_dot)
        self.play_q(self.vm_t.animate.set_value(0.8), run_time=self.T_end("s04", True) - self.clock, rate_func=linear)
        # s05: depolarization wave enters from the axon; each +/− pair inverts as the front passes
        self.at("s05")
        bpath = self.bout
        P = sample(bpath, 400)
        entry = np.argmin(np.linalg.norm(P - np.array([-4.8, 5.8, 0]), axis=1)) / 399
        wl, wr = ValueTracker(0), ValueTracker(0)
        def fronts():
            g = VGroup()
            for trk, dirn in ((wl, 1), (wr, -1)):
                a = trk.get_value()
                if a <= 0.002 or a >= 0.998: continue
                if dirn == 1: lo, hi = entry + a * 0.42 - 0.08, entry + a * 0.42
                else:         lo, hi = entry - a * 0.58, entry - a * 0.58 + 0.08
                lo, hi = lo % 1.0, hi % 1.0
                if lo < hi:
                    seg = VMobject(); seg.pointwise_become_partial(bpath, lo, hi)
                    g.add(seg.copy().set_stroke(S.DEPOL, 30, opacity=0.22 if not S.V2 else 0.0), seg.set_stroke(S.DEPOL, 10 if not S.V2 else px(5), opacity=0.9))
            return g
        self.sfx("swell", gain_db=-3, dur=3.5, f0=70)
        fr_mob = always_redraw(fronts)
        self.add(fr_mob)
        dur = self.T_end("s05") - self.clock + 0.6
        wave_t = dur * 0.55          # the front reaches the active zone around "inverte essa polaridade"
        flips = []
        for g in charges:
            pr = g.prop
            f_fwd = ((pr - entry) % 1.0) / 0.42
            f_bwd = ((entry - pr) % 1.0) / 0.58
            f = np.clip(min(f_fwd, f_bwd), 0, 1)
            flips.append(timed(dur, wave_t * f, Rotate(g, PI, about_point=g.anchor), 0.6))
        self.pre_tint = kglow("state", S.ELEC, 4.2, layers=10, max_opacity=0.28, level=0).move_to([0, 2.4, 0])
        self.add(self.pre_tint)
        self.play_q(timed(dur, 0, wl.animate(rate_func=linear).set_value(1), wave_t), timed(dur, 0, wr.animate(rate_func=linear).set_value(1), wave_t), *flips,
                    timed(dur, 0, glow_to(self.pre_tint, 1), wave_t + 0.6), self.vm_t.animate(rate_func=linear).set_value(1.25),
                    *([timed(dur, wave_t * 0.15, recolor(self.pre[1], S.DEPOL), wave_t)] if S.V2 else []),
                    run_time=dur)
        self.remove(fr_mob)
        self.until_end("s05", self.vm_t.animate.set_value(1.32), hold=True, rate_func=linear)
        # s06: the sensors of that change: VGCCs clustered at the active zone
        self.at("s06", frac=0.1)
        self.add(self.vgcc)
        self.play_q(LaggedStart(*[FadeIn(c, scale=0.6) for c in self.vgcc], lag_ratio=0.25), run_time=1.6)
        self.lab_vgcc = VGroup(VGroup(self.frame_label("canais de Ca²⁺", 22), self.frame_label("dependentes de voltagem", 22)).arrange(DOWN, buff=0.06, aligned_edge=RIGHT),
                               self.frame_label("Ca<sub>v</sub>2.1 (P/Q) · Ca<sub>v</sub>2.2 (N)", 18, color=S.TEXT_DIM)).arrange(DOWN, buff=0.08)
        self.lab_vgcc.arrange(DOWN, buff=0.08, aligned_edge=RIGHT).move_to([-4.6, -0.15, 0])
        self.ln_vgcc = leader(self.lab_vgcc[0].get_right() + RIGHT * 0.08, [-2.45, PRE_Y - 0.2, 0])
        self.play_q(FadeIn(self.lab_vgcc, shift=UP * 0.1), Create(self.ln_vgcc), run_time=1.0)
        self.at("s06", frac=0.82)
        self.lab_az = self.frame_label("zona ativa", 19, color=S.TEXT_DIM).move_to([3.55, PRE_Y + 0.62, 0])
        self.play_q(self.az.animate.set_fill("#46588E", 0.95), FadeIn(self.lab_az), run_time=1.0)

    # ------------------------------------------------------------------ scene 3
    def scene3(self):
        fr = self.camera.frame
        # s07: push in; sensors move first, then the pore opens (single tracker encodes the sequence)
        self.at("s07")
        self.play_q(fr.animate.set(width=FW * 0.78).move_to([0, 0.95, 0]), FadeOut(self.lab_az), FadeOut(self.lab_vgcc), FadeOut(self.ln_vgcc),
                    run_time=1.2, rate_func=smooth)
        sparks = VGroup(*[kglow("state", S.ELEC, 0.24, layers=5, max_opacity=0.9).move_to([x + s * 0.3, PRE_Y, 0]) for x in VGCC_X for s in (-1, 1)])
        dur = self.T_end("s07") - self.clock + 0.4
        for i in range(3):  # pore opening of each channel (act ~0.5 of its staggered sub-animation)
            self.sfx("click", t=self.clock + dur * (0.12 * i + 0.76 * 0.55), gain_db=-6, pitch=1.0 + 0.08 * i)
        self.play_q(LaggedStart(*[a.animate.set_value(1) for a in self.vg_act], lag_ratio=0.12),
                    timed(dur, 0, FadeIn(sparks), dur * 0.3), timed(dur, dur * 0.35, FadeOut(sparks), dur * 0.5),
                    self.vm_t.animate.set_value(1.75), run_time=dur, rate_func=smooth)
        # s08: Ca2+ — high outside — enters down its gradient through the open pores
        self.at("s08")
        self.ca, self.ca_tracks = VGroup(), []
        t0 = self.T("s08", 0.3)
        for i in range(46):
            if i < 30:
                x = VGCC_X[i % 3]
                start = np.array([x + self.rng.uniform(-1.0, 1.0), self.rng.uniform(-0.42, 0.25), 0])
                tr = Track(start, self.clock).hold(t0)
                tr.brownian(t0 + 0.33 * (i // 3) + 0.25, 0.25, self.rng, bounds=CLEFT, p_end=[x, PRE_Y - 0.28])
                tin = tr.t_end
                tr.line([x, PRE_Y + 0.32, 0], tin + 0.45)
                cc = np.array([x + (0.45 if x < 0 else -0.45 if x > 0 else 0.0), PRE_Y + 0.42])
                tr.brownian(tin + 1.6, 0.35, self.rng, p_end=cc + self.rng.normal(0, 0.12, 2))
                tr.hold(tin + 1.6 + 30)
                tr.fade(self.clock, 0).fade(self.clock + 0.8, 1)
            else:
                pos = [self.rng.uniform(-4.5, 4.5), self.rng.uniform(-0.42, 0.42), 0] if i < 39 else \
                      [self.rng.choice([-1, 1]) * self.rng.uniform(5.0, 6.2), self.rng.uniform(-1.3, 1.5), 0]
                tr = Track(pos, self.clock).brownian(self.T_end("s14"), 0.12, self.rng,
                                                     bounds=(pos[0] - 0.3, pos[0] + 0.3, max(-0.45, pos[1] - 0.2) if abs(pos[0]) < 4.6 else pos[1] - 0.2, min(0.45, pos[1] + 0.2) if abs(pos[0]) < 4.6 else pos[1] + 0.2))
                tr.fade(self.clock, 0).fade(self.clock + 0.8, 0.85).fade(self.T("s13"), 0.85).fade(self.T("s14"), 0)
            d = Dot(radius=0.05, color=S.CA); bind_dot(d, tr, self.tclock); self.ca.add(d); self.ca_tracks.append(tr)
        self.add(self.ca)
        self.lab_ca = self.frame_label("Ca²⁺", 22, color=S.CA).move_to([-3.75, -0.2, 0])
        self.play_q(FadeIn(self.lab_ca), run_time=0.8)
        # repolarization: charges flip back while the Vm trace falls (fix iteration 1: was delayed to s09)
        rt = self.T_end("s08", True) - self.clock
        self.play_q(self.vm_t.animate(rate_func=linear).set_value(2.6),
                    timed(rt, rt * 0.25, LaggedStart(*[Rotate(g, PI, about_point=g.anchor) for g in self.pre_charges], lag_ratio=0.02), rt * 0.7),
                    timed(rt, rt * 0.2, glow_to(self.pre_tint, 0), rt * 0.75),
                    *([timed(rt, rt * 0.25, recolor(self.pre[1], S.MEM_EDGE), rt * 0.7)] if S.V2 else []), run_time=rt)
        # s09: Ca2+ microdomains right next to the docked vesicles; terminal repolarizes
        self.at("s09")
        self.clouds = VGroup(*[kglow("state", S.CA, 0.75, layers=9, max_opacity=0.55).move_to([x + (0.45 if x < 0 else -0.45 if x > 0 else 0.0), PRE_Y + 0.45, 0]) for x in VGCC_X])
        self.sfx("shimmer", gain_db=-12, dur=2.4)
        self.play_q(LaggedStart(*[FadeIn(c, scale=0.3) for c in self.clouds], lag_ratio=0.2), FadeOut(self.lab_ca), run_time=2.2, rate_func=smooth)
        self.until_end("s09", self.vm_t.animate.set_value(4.0), hold=True, rate_func=smooth)

    # ------------------------------------------------------------------ scene 4
    def scene4(self):
        fr = self.camera.frame
        v = self.ves[0]
        self.at("s10")
        self.play_q(*[a.animate.set_value(0) for a in self.vg_act], FadeOut(self.vm_ax), FadeOut(self.vm_curve), FadeOut(self.vm_dot),
                    fr.animate.set(width=FW * 0.6).move_to([-0.6, 1.05, 0]), run_time=1.8, rate_func=smooth)
        ring = Circle(radius=VES_R + 0.12, stroke_width=2.5, color=S.GLU).move_to(v["center"]())
        lab_glu = self.frame_label("glutamato", 21, color=S.GLU).move_to(v["center"]() + np.array([-1.35, 0.6, 0]))
        self.play_q(Create(ring), FadeIn(lab_glu), LaggedStart(*[Indicate(d, scale_factor=1.6, color=S.GLU) for d in v["glu"]], lag_ratio=0.08), run_time=1.6)
        self.add(v["snare"], v["syt"], self.ves[1]["snare"])
        self.at("s10", frac=0.6)
        lab_sn = self.frame_label("SNARE", 20, color=S.SNARE_V).move_to([-2.45, 1.2, 0])
        ln_sn = leader(lab_sn.get_right() + RIGHT * 0.05, [-1.45, 0.86, 0])
        self.play_q(v["zip"].animate.set_value(0.25), self.ves[1]["zip"].animate.set_value(0.25), FadeOut(ring), FadeIn(lab_sn), Create(ln_sn), run_time=1.4)
        # s11: Ca binds synaptotagmin -> SNARE zippering pulls membranes together -> fusion pore
        self.at("s11")
        cen = v["center"]()
        syt_pts = [cen + VES_R * np.array([np.cos(-PI / 2 + s * 0.75), np.sin(-PI / 2 + s * 0.75), 0]) for s in (-1, 1)]
        lab_syt = self.frame_label("sinaptotagmina", 19, color=S.SYT).move_to([0.75, 2.05, 0])
        ln_syt = leader(lab_syt.get_bottom() + DOWN * 0.04, syt_pts[1] + np.array([0.06, 0.08, 0]))
        tnow = self.clock
        self.syt_ions = [tr for tr in self.ca_tracks[:30] if tr.end[0] < -0.3][:4]
        for j, tr in enumerate(self.syt_ions):
            cut_track(tr, tnow).line(syt_pts[j % 2] + np.array([0.0, -0.06 * (j // 2), 0]), tnow + 1.0, rate=smooth).hold(tnow + 60)
        self.play_q(v["syt_op"].animate.set_value(1), FadeIn(lab_syt), Create(ln_syt), FadeOut(lab_glu), run_time=1.2)
        self.at("s11", frac=0.42)
        for tr in self.syt_ions:
            cut_track(tr, self.clock).line(tr.end + np.array([0, -0.12, 0]), self.clock + 1.6, rate=smooth).hold(self.clock + 60)
        self.sfx("zip", gain_db=-8, dur=1.4)
        self.play_q(v["zip"].animate.set_value(1), v["dock"].animate.set_value(1), run_time=1.6, rate_func=smooth)
        self.at("s11", frac=0.8)
        for tr in self.syt_ions: tr.fade(self.clock, 1).fade(self.clock + 0.6, 0)
        self.sfx("bloop", gain_db=-4)
        self.play_q(v["w"].animate.set_value(0.55), v["syt_op"].animate.set_value(0), FadeOut(lab_syt), FadeOut(ln_syt),
                    FadeOut(lab_sn), FadeOut(ln_sn), v["zip"].animate.set_value(0), run_time=1.2, rate_func=smooth)
        self.remove(v["snare"])
        # s12: glutamate leaves through the pore; the vesicle membrane collapses into the plasma membrane
        self.at("s12")
        t0 = self.clock; ym = self.y_dock[v["x"]]
        self.glu_tracks = []
        for j, d in enumerate(v["glu"]):
            d.clear_updaters()
            tr = Track(d.get_center(), t0)
            tr.line([v["x"] + self.rng.uniform(-0.12, 0.12), ym - 0.1, 0], t0 + 0.5 + 0.1 * j, rate=smooth)
            tr.brownian(t0 + 1.2 + 0.1 * j, 0.5, self.rng, bounds=CLEFT).hold(t0 + 60)
            tr.fade(t0, 1)
            bind_dot(d, tr, self.tclock); self.glu_tracks.append(tr)
        for tr in self.ca_tracks[:30]:
            if tr not in self.syt_ions: tr.fade(t0, 1).fade(t0 + 2.0, 0)
        self.play_q(v["w"].animate.set_value(1.0), run_time=1.4, rate_func=smooth)
        self.play_q(v["col"].animate.set_value(1.0), FadeOut(self.clouds), run_time=self.T_end("s12") - self.clock, rate_func=smooth)
        self.until_end("s12", hold=True)

    # ------------------------------------------------------------------ scene 5
    def scene5(self):
        fr = self.camera.frame
        self.at("s13")
        self.sfx("whoosh", gain_db=-12, dur=1.6)
        self.play_q(fr.animate.set(width=FW * 0.6).move_to([-0.3, 0.0, 0]), run_time=1.6, rate_func=smooth)
        dim = VGroup(Line([-3.0, PRE_Y, 0], [-3.0, POST_Y, 0], stroke_width=2, color=S.TEXT),
                     Line([-3.12, PRE_Y, 0], [-2.88, PRE_Y, 0], stroke_width=2, color=S.TEXT),
                     Line([-3.12, POST_Y, 0], [-2.88, POST_Y, 0], stroke_width=2, color=S.TEXT))
        lab_d = VGroup(self.frame_label("fenda sináptica", 20), self.frame_label("≈ 20–30 nm", 17, color=S.TEXT_DIM)).arrange(DOWN, buff=0.06).next_to(dim, LEFT, buff=0.15)
        self.play_q(GrowFromCenter(dim), FadeIn(lab_d), run_time=1.2)
        # s14: diffusion — random walks (one path traced) toward the postsynaptic membrane
        self.at("s14")
        t0 = self.clock; t_arr = self.T("s14", 0.9)
        sites = [ampa_site(x, POST_Y, s) for x in AMPA_X for s in (-1, 1)]
        self.bind_map = {}
        for j, tr in enumerate(self.glu_tracks):
            cut_track(tr, t0)
            if j < len(sites):
                tr.brownian(t_arr + 0.25 * self.rng.uniform(-1, 1), 0.7, self.rng, bounds=CLEFT, p_end=(sites[j] + np.array([0, 0.2, 0]))[:2])
                self.bind_map[j] = sites[j]
            else:
                tr.brownian(t_arr, 0.7, self.rng, bounds=CLEFT)
            tr.hold(t0 + 60)
        tracer = self.ves[0]["glu"][3]
        trace = TracedPath(tracer.get_center, stroke_color=S.GLU, stroke_width=2.2, stroke_opacity=[0, 0.8], dissipating_time=2.5)
        self.add(trace)
        self.play_q(FadeOut(dim), FadeOut(lab_d), run_time=1.0)
        self.until_end("s14", hold=True)
        self.remove(trace)

    # ------------------------------------------------------------------ scene 6
    def scene6(self):
        fr = self.camera.frame
        self.at("s15")
        self.play_q(fr.animate.set(width=FW * 0.6).move_to([0.0, -0.45, 0]), run_time=1.4, rate_func=smooth)
        lab_am = self.frame_label("receptores AMPA", 21, color=S.AMPA_EDGE).move_to([-2.75, -1.6, 0])
        ln_am = leader(lab_am.get_right() + RIGHT * 0.05, [-1.9, POST_Y - 0.22, 0])
        self.play_q(FadeIn(lab_am), Create(ln_am), run_time=1.0)
        # s16: binding closes the clamshell; the linker pulls the gate open
        self.at("s16")
        t0 = self.clock
        for j, site in self.bind_map.items():
            cut_track(self.glu_tracks[j], t0).line(site, t0 + 0.4 + 0.08 * j, rate=smooth).hold(t0 + 60)
        for j, tr in enumerate(self.glu_tracks):
            if j not in self.bind_map:
                cut_track(tr, t0).brownian(self.T("s23"), 0.45, self.rng, bounds=CLEFT).hold(t0 + 90)
        dur = self.T_end("s16") - self.clock + 0.4
        for i in range(4):
            self.sfx("click", t=self.clock + dur * (0.18 * i / (1 + 0.18 * 3) + 0.6 / (1 + 0.18 * 3)), gain_db=-7, pitch=0.85 + 0.05 * i)
        self.play_q(LaggedStart(*[a.animate.set_value(1) for a in self.am_act], lag_ratio=0.18), FadeOut(lab_am), FadeOut(ln_am),
                    run_time=dur, rate_func=smooth)
        # s17: Na+ in (many), K+ out (few) -> net inward current -> depolarization
        self.at("s17")
        t0 = self.clock; ions = VGroup()
        for i in range(32):
            x = AMPA_X[i % 4]
            st = np.array([x + self.rng.uniform(-0.8, 0.8), self.rng.uniform(-0.1, 0.4), 0])
            tr = Track(st, t0).brownian(t0 + 0.3 + 0.16 * i, 0.3, self.rng, bounds=CLEFT, p_end=[x, POST_Y + 0.42])
            ti = tr.t_end
            tr.line([x, POST_Y - 0.35, 0], ti + 0.4).brownian(ti + 2.6, 0.5, self.rng, bounds=(-4, 4, -3.6, -1.0))
            tr.fade(t0, 0).fade(t0 + 0.5, 1).fade(ti + 2.0, 1).fade(ti + 2.6, 0)
            d = Dot(radius=0.042, color=S.NA); bind_dot(d, tr, self.tclock); ions.add(d)
        for i in range(7):
            x = AMPA_X[(i * 3) % 4]; ts = self.T("s17", 0.2) + 0.5 * i
            st = np.array([x + self.rng.uniform(-0.6, 0.6), self.rng.uniform(-2.2, -1.2), 0])
            tr = Track(st, t0).hold(ts).brownian(ts + 0.8, 0.3, self.rng, p_end=[x, POST_Y - 0.35])
            ti = tr.t_end
            tr.line([x, POST_Y + 0.42, 0], ti + 0.4).brownian(ti + 2.0, 0.4, self.rng, bounds=CLEFT)
            tr.fade(t0, 0).fade(ts, 0).fade(ts + 0.4, 1).fade(ti + 1.6, 1).fade(ti + 2.0, 0)
            d = Dot(radius=0.046, color=S.K); bind_dot(d, tr, self.tclock); ions.add(d)
        self.ions = ions; self.add(ions)
        lab_na = self.frame_label("Na⁺", 21, color=S.NA).move_to([-2.5, 0.15, 0])
        lab_k = self.frame_label("K⁺", 21, color=S.K).move_to([2.5, -1.6, 0])
        self.play_q(FadeIn(lab_na), run_time=0.8)
        self.at("s17", frac=0.2)
        self.play_q(FadeIn(lab_k), run_time=0.8)
        self.at("s17", frac=0.52)
        net = Arrow([0, 0.3, 0], [0, -2.3, 0], buff=0, stroke_width=10, max_tip_length_to_length_ratio=0.16, color=S.NA).set_opacity(0.0)
        net_lab = self.frame_label("corrente resultante para dentro", 18, color=S.TEXT).move_to([0, -2.65, 0])
        self.sfx("swell", gain_db=-5, dur=4.0, f0=82)
        self.play_q(net.animate.set_opacity(0.5), FadeIn(net_lab), run_time=1.2)
        self.at("s17", frac=0.82)
        self.post_glow = kglow("na", S.NA_GLOW, 2.6, layers=10, max_opacity=0.5 if not S.V2 else 0.75).move_to([0, -2.1, 0])
        self.post_amp = ValueTracker(0)
        self.post_glow.add_updater(lambda m: m.set_level(self.post_amp.get_value()))
        self.add(self.post_glow)
        self.play_q(self.post_amp.animate.set_value(1), FadeOut(net), FadeOut(net_lab), FadeOut(lab_na), FadeOut(lab_k),
                    run_time=self.T_end("s17", True) - self.clock, rate_func=smooth)

    # ------------------------------------------------------------------ scene 7
    def scene7(self):
        fr = self.camera.frame
        self.at("s18")
        ax = Axes(x_range=[0, 40, 10], y_range=[0, 40, 10], x_length=5.4, y_length=3.4, tips=False,
                  axis_config={"stroke_width": 2.2, "color": S.TEXT_DIM, "include_ticks": True, "tick_size": 0.05}).move_to([8.3, -3.4, 0])
        c2p = lambda x, v: ax.c2p(x, v + 80)   # Axes puts the x-axis at y=0 -> plot V+80 to keep it at -80 mV
        xl = label("tempo (ms)", 18, color=S.TEXT_DIM).next_to(ax.x_axis, DOWN, buff=0.18)
        yl = label("V<sub>m</sub> (mV)", 18, color=S.TEXT_DIM).next_to(ax.y_axis, UP, buff=0.12).shift(RIGHT * 0.3)
        rest = DashedLine(c2p(0, -70), c2p(40, -70), dash_length=0.06, stroke_width=1.6, color=S.TEXT_DIM).set_opacity(0.7)
        l70 = label("−70", 16, color=S.TEXT_DIM).next_to(c2p(0, -70), LEFT, buff=0.1)
        thr = DashedLine(c2p(0, -55), c2p(40, -55), dash_length=0.08, stroke_width=2, color=S.THRESH)
        lthr = label("limiar", 16, color=S.THRESH).next_to(c2p(40, -55), UP, buff=0.06).shift(LEFT * 0.35)
        l55 = label("−55", 16, color=S.THRESH).next_to(c2p(0, -55), LEFT, buff=0.1)
        # tapered glass micropipette (recording electrode) instead of a bare line
        e0, e1 = np.array([1.3, -2.1, 0]), np.array([4.6, -5.9, 0]); en = normalize(rotate_vector(e1 - e0, PI / 2))
        electrode = VGroup(Polygon(e0 + en * 0.012, e1 + en * 0.13, e1 - en * 0.13, e0 - en * 0.012).set_fill("#9FB3D1", 0.18).set_stroke("#C9D3E6", 1.6, 0.8),
                           Line(e0 + (e1 - e0) * 0.15, e1, stroke_width=1.2, color="#6D7A96"))
        lab_el = label("eletrodo de registro", 16, color=S.TEXT_DIM).next_to(e1, RIGHT, buff=0.15).shift(UP * 0.5)
        tip = Dot([1.3, -2.1, 0], radius=0.06, color=S.PPSE)
        wire = DashedLine([4.6, -5.9, 0], c2p(0, -78), dash_length=0.08, stroke_width=1.4, color=S.TEXT_DIM).set_opacity(0.6)
        self.graph = VGroup(ax, xl, yl, rest, l70)
        self.sfx("whoosh", gain_db=-10, dur=2.0)
        self.play_q(fr.animate.set(width=FW * 1.12).move_to([3.4, -2.4, 0]), run_time=2.0, rate_func=smooth)
        lab_ppse = label("PPSE", 26, color=S.PPSE, weight=MEDIUM).move_to([8.3, -1.05, 0])
        sub_ppse = label("potencial pós-sináptico excitatório", 17, color=S.TEXT_DIM).next_to(lab_ppse, DOWN, buff=0.06)
        self.play_q(FadeIn(electrode), FadeIn(lab_el), FadeIn(tip), Create(ax), FadeIn(VGroup(xl, yl, rest, l70)), Create(wire),
                    FadeIn(lab_ppse), FadeIn(sub_ppse), run_time=self.T_end("s18") - self.clock + 0.2)
        def epsp(t, A=6.0, t0=1.0, tr=1.2, td=8.0):
            u = np.maximum(0, t - t0)
            tp = tr * td / (td - tr) * np.log(td / tr); norm = np.exp(-tp / td) - np.exp(-tp / tr)
            return A * (np.exp(-u / td) - np.exp(-u / tr)) / norm
        T = ValueTracker(0.0)
        curve = always_redraw(lambda: ax.plot(lambda t: 10 + epsp(t), x_range=[0, max(0.05, T.get_value()), 0.1], color=S.PPSE, stroke_width=4))
        cdot = always_redraw(lambda: Dot(c2p(T.get_value(), -70 + epsp(T.get_value())), radius=0.06, color="#CFF4FF"))
        self.add(curve, cdot)
        # s19: fast rise, decay over a few ms; the glow in the spine follows the same function
        self.at("s19")
        self.post_glow.clear_updaters()
        self.post_glow.add_updater(lambda m: m.set_level(0.25 + 0.75 * epsp(T.get_value()) / 6.0))
        dur = self.T_end("s19", True) - self.clock - 0.2
        self.play_q(T.animate.set_value(40), run_time=dur, rate_func=lambda a: 1 - (1 - a) ** 1.6)
        # s20: graded: more glutamate -> more receptors open -> larger EPSP
        self.at("s20")
        self.remove(cdot)
        base = curve.copy().clear_updaters(); self.remove(curve); self.add(base)
        self.play_q(base.animate.set_stroke(opacity=0.0), FadeOut(lab_ppse), FadeOut(sub_ppse), run_time=0.6)
        ghosts, icons = VGroup(), VGroup()
        seg_d = (self.T_end("s20", True) - self.clock - 0.3) / 3
        for A, n in zip([2.5, 6.0, 11.0], [2, 4, 8]):
            c = ax.plot(lambda t, A=A: 10 + epsp(t, A=A), x_range=[0, 40, 0.1], color=S.PPSE, stroke_width=3.6)
            peak = c2p(4.6, -70 + A)
            dots = VGroup(*[Dot(radius=0.05, color=S.GLU) for _ in range(n)]).arrange_in_grid(rows=1 if n <= 4 else 2, buff=0.06)
            dots.next_to(peak, RIGHT, buff=0.35).shift(UP * 0.12)
            extra = [ghosts[-1].animate.set_stroke(opacity=0.3), icons[-1].animate.set_opacity(0.35)] if len(ghosts) else []
            self.play_q(Create(c), FadeIn(dots, shift=DOWN * 0.1), *extra, run_time=seg_d, rate_func=smooth)
            ghosts.add(c); icons.add(dots)
        # s21: a lone EPSP stays below threshold; summed EPSPs can fire the neuron
        self.at("s21")
        self.play_q(FadeOut(ghosts), FadeOut(icons), Create(thr), FadeIn(lthr), FadeIn(l55), run_time=1.0)
        single = ax.plot(lambda t: 10 + epsp(t, A=6.0), x_range=[0, 40, 0.1], color=S.PPSE, stroke_width=3.6)
        self.play_q(Create(single), run_time=self.T("s21", 0.45) - self.clock)
        times = [2.0, 5.0, 8.0, 11.0]
        summed = lambda t: sum(epsp(t, A=6.0, t0=tt) for tt in times)
        t_cross = next(t for t in np.arange(0, 40, 0.01) if -70 + summed(t) >= -55)
        def train(t):
            if t < t_cross: return -70 + summed(t)
            u = t - t_cross
            if u < 0.5: return -55 + 95 * u / 0.5
            if u < 1.5: return 40 - 118 * (u - 0.5)
            return -78 + 8 * (1 - np.exp(-(u - 1.5) / 4))   # brief afterhyperpolarization, kept inside the axes
        S2 = ValueTracker(0)
        tr_c = always_redraw(lambda: ax.plot(lambda t: np.clip(train(t), -80, -40) + 80, x_range=[0, max(0.05, S2.get_value()), 0.03], color=S.AP if S.V2 else "#9FE6FF", stroke_width=4))
        marks = VGroup(*[Line(c2p(tt + 1, -79), c2p(tt + 1, -77), stroke_width=3, color=S.GLU) for tt in times])
        self.at("s21", frac=0.5)
        self.add(tr_c)
        self.play_q(single.animate.set_stroke(opacity=0.25), S2.animate.set_value(t_cross + 0.3), LaggedStart(*[FadeIn(m) for m in marks], lag_ratio=0.5),
                    run_time=self.T_end("s21") - self.clock, rate_func=linear)
        self.sfx("spark", gain_db=-6)
        spike_lab = label("disparo (pico fora de escala)", 17, color=S.AP if S.V2 else "#9FE6FF").next_to(c2p(t_cross + 1.2, -43), RIGHT, buff=0.12)
        self.play_q(S2.animate.set_value(40), FadeIn(spike_lab), run_time=self.T_end("s21", True) - self.clock - 0.1, rate_func=smooth)
        self.graph_all = VGroup(self.graph, thr, lthr, l55, single, tr_c, spike_lab, marks, electrode, lab_el, tip, wire)

    # ------------------------------------------------------------------ scene 8
    def scene8(self):
        fr = self.camera.frame
        self.at("s22")
        self.sfx("whoosh", gain_db=-12, dur=2.0)
        self.play_q(FadeOut(self.graph_all), fr.animate.set(width=FW * 1.0).move_to([2.1, -0.2, 0]), run_time=2.0, rate_func=smooth)
        # s23: an astrocyte process with EAAT transporters (alternating access) captures glutamate
        self.at("s23")
        self.play_q(FadeIn(self.astro[0]), Create(self.astro[1]), Create(self.astro[2]), run_time=1.4)
        lab_as = self.frame_label("astrócito", 21, color=S.MEM_EDGE_A).move_to([7.1, 1.15, 0])
        eaat_pos = [np.array([5.03, y, 0]) for y in (0.32, -0.05, -0.42)]
        angs = [ValueTracker(0) for _ in eaat_pos]
        eaats = VGroup(*[always_redraw(lambda p=p, a=a: make_eaat(p, a.get_value())) for p, a in zip(eaat_pos, angs)])
        lab_ea = self.frame_label("transportadores (EAAT)", 18, color=S.EAAT); lab_ea.next_to([5.6, -1.35, 0], RIGHT, buff=0)
        self.play_q(FadeIn(eaats), FadeIn(lab_as), FadeIn(lab_ea), run_time=1.0)
        t0 = self.clock
        captured = [j for j in range(len(self.glu_tracks)) if j % 2 == 0][:5]
        cycles = []
        for k, tr in enumerate(self.glu_tracks):
            cut_track(tr, t0).hold(t0 + 0.12 * k)
            if k in captured:
                ci = captured.index(k); e = ci % 3; ta = t0 + 1.2 + 0.9 * ci
                tr.brownian(ta, 0.6, self.rng, bounds=CLEFT, p_end=(eaat_pos[e] + np.array([-0.16, 0, 0]))[:2])
                tr.hold(ta + 0.35).line(eaat_pos[e] + np.array([0.32, 0, 0]), ta + 0.9, rate=smooth)
                tr.brownian(ta + 2.2, 0.4, self.rng, p_end=(eaat_pos[e] + np.array([1.4, self.rng.uniform(-0.8, 0.8), 0]))[:2]).hold(ta + 60)
                tr.fade(ta + 1.2, 1).fade(ta + 2.2, 0)
                cycles.append((e, ta))
            else:
                ta = t0 + 2.8 + 0.2 * k
                tr.brownian(ta, 0.9, self.rng, bounds=(-7.5, 4.8, -0.47, 0.47), drift=[-1.8, 0]).hold(ta + 60)
                tr.fade(ta - 1.0, 1).fade(ta, 0)
        dur = self.T_end("s23", True) - self.clock
        for e, ta in cycles:
            self.sfx("click", t=ta + 0.6, gain_db=-13, pitch=0.7)
        anims = []
        for e, ta in cycles:   # alternating access: outward -> inward (carry) -> outward
            st = ta - self.clock + 0.3
            anims.append(timed(dur, st, Succession(angs[e].animate(run_time=0.6, rate_func=smooth).increment_value(PI), Wait(0.4),
                                                   angs[e].animate(run_time=0.6, rate_func=smooth).increment_value(PI)), 1.6))
        self.play_q(*anims, run_time=dur)
        # s24: receptors close, potentials return to rest
        self.at("s24")
        self.post_glow.clear_updaters()
        self.play_q(LaggedStart(*[a.animate.set_value(0) for a in self.am_act], lag_ratio=0.15), glow_to(self.post_glow, 0),
                    FadeOut(lab_as), FadeOut(lab_ea), run_time=self.T_end("s24") - self.clock + 0.5, rate_func=smooth)
        self.post_glow.clear_updaters()

    # ------------------------------------------------------------------ scene 9
    def scene9(self):
        fr = self.camera.frame
        self.at("s25")
        k = 1.55
        self.sfx("whoosh", gain_db=-6, dur=2.6)
        self.play_q(fr.animate.set(width=FW * k).move_to([1.2, -0.9, 0]), run_time=self.T_end("s25", True) - self.clock, rate_func=smooth)
        L = lambda t, c: label(t, 24, color=c, weight=MEDIUM).scale(k)
        labs = [L("potencial de ação", S.AP), L("Ca²⁺", S.CA), L("exocitose", S.SNARE_V),
                L("glutamato", S.GLU), L("receptores AMPA", S.AMPA_EDGE), L("PPSE", S.PPSE)]
        spots = [[-6.6, 4.4, 0], [-3.9, -0.15, 0], [3.4, 2.05, 0], [-6.0, 0.05, 0], [-4.9, -1.7, 0], [-3.4, -3.3, 0]]
        for l, p in zip(labs, spots): l.move_to(p)
        # s26: AP -> Ca entry -> fusion (the second docked vesicle)
        self.at("s26")
        wave = self.bout.copy().set_fill(opacity=0).set_stroke(S.ELEC, 14, opacity=0.0)
        self.add(wave)
        rt = self.T("s26", 0.42) - self.clock
        self.play_q(FadeIn(labs[0]), timed(rt, 0, glow_to(self.pre_tint, 1, rate_func=there_and_back), min(rt, 2.4)),
                    *([timed(rt, 0, recolor(self.pre[1], S.DEPOL, rate_func=there_and_back), min(rt, 2.4))] if S.V2 else []),
                    timed(rt, 0, Succession(wave.animate(run_time=0.6).set_stroke(opacity=0.8), wave.animate(run_time=1.0).set_stroke(opacity=0.0)), 1.6),
                    LaggedStart(*[Rotate(g, PI, about_point=g.anchor) for g in self.pre_charges], lag_ratio=0.02),
                    run_time=rt)
        self.remove(wave)
        t0 = self.clock; ca2 = VGroup()
        for i in range(15):
            x = VGCC_X[i % 3]
            tr = Track([x + self.rng.uniform(-0.8, 0.8), self.rng.uniform(-0.4, 0.2), 0], t0).brownian(t0 + 0.4 + 0.08 * i, 0.3, self.rng, bounds=CLEFT, p_end=[x, PRE_Y - 0.28])
            tr.line([x, PRE_Y + 0.4, 0], tr.t_end + 0.4).brownian(tr.t_end + 1.8, 0.3, self.rng)
            tr.fade(t0, 0).fade(t0 + 0.3, 1).fade(tr.t_end - 0.5, 1).fade(tr.t_end, 0)
            d = Dot(radius=0.05, color=S.CA); bind_dot(d, tr, self.tclock); ca2.add(d)
        self.add(ca2)
        v = self.ves[1]
        self.play_q(FadeIn(labs[1]), *[a.animate.set_value(1) for a in self.vg_act], run_time=self.T("s26", 0.7) - self.clock, rate_func=smooth)
        self.sfx("bloop", gain_db=-8, t=self.clock + 0.8)
        self.play_q(FadeIn(labs[2]), v["zip"].animate.set_value(1), v["dock"].animate.set_value(1), *[a.animate.set_value(0) for a in self.vg_act],
                    LaggedStart(*[Rotate(g, PI, about_point=g.anchor) for g in self.pre_charges], lag_ratio=0.02), run_time=0.9, rate_func=smooth)
        self.remove(v["snare"])
        self.play_q(v["w"].animate.set_value(1), run_time=self.T_end("s26", True) - self.clock, rate_func=smooth)
        # s27: glutamate crosses, AMPA receptors open, EPSP appears
        self.at("s27")
        t0 = self.clock; ym = self.y_dock[v["x"]]
        sites = [ampa_site(x, POST_Y, s) for x in AMPA_X for s in (-1, 1)]
        t_rel = self.T("s28", 0.5)
        for j, d in enumerate(v["glu"]):
            d.clear_updaters()
            tr = Track(d.get_center(), t0).line([v["x"], ym - 0.08, 0], t0 + 0.4 + 0.05 * j, rate=smooth)
            if j < 8:
                tr.brownian(t0 + 1.8 + 0.05 * j, 0.6, self.rng, bounds=CLEFT, p_end=(sites[j] + np.array([0, 0.15, 0]))[:2]).line(sites[j], tr.t_end + 0.3)
                tr.hold(t_rel).brownian(t_rel + 2.0, 0.5, self.rng, bounds=CLEFT).hold(t_rel + 60)
                tr.fade(t0, 1).fade(t_rel, 1).fade(t_rel + 2.0, 0)
            else:
                tr.brownian(t0 + 3.0, 0.7, self.rng, bounds=CLEFT).hold(t0 + 60)
                tr.fade(t0, 1).fade(t0 + 2.4, 1).fade(t0 + 3.0, 0)
            bind_dot(d, tr, self.tclock)
        self.play_q(FadeIn(labs[3]), v["col"].animate.set_value(1), run_time=self.T("s27", 0.38) - self.clock, rate_func=smooth)
        self.play_q(FadeIn(labs[4]), LaggedStart(*[a.animate.set_value(1) for a in self.am_act], lag_ratio=0.1), run_time=self.T("s27", 0.75) - self.clock)
        g2 = kglow("na", S.NA_GLOW, 2.6, layers=10, max_opacity=0.5 if not S.V2 else 0.75).move_to([0, -2.1, 0])
        self.play_q(FadeIn(labs[5]), FadeIn(g2), run_time=self.T_end("s27", True) - self.clock)
        # s28: integration — labels condense into one causal chain: electrical -> chemical -> electrical
        self.at("s28")
        chain = VGroup(*[l.copy() for l in labs]).arrange(RIGHT, buff=0.95 * k)
        if chain.width > fr.width * 0.9: chain.scale_to_fit_width(fr.width * 0.9)
        chain.move_to(fr.get_center() + np.array([0, 0.3, 0]))
        arrows = VGroup(*[Arrow(chain[i].get_right(), chain[i + 1].get_left(), buff=0.15 * k, stroke_width=3.0 * k, color=S.TEXT_DIM,
                                max_tip_length_to_length_ratio=0.3) for i in range(5)])
        if S.V2:   # flowchart in the lower third; the diagram stays visible above it
            chain.move_to(fr.get_center() + np.array([0, -fr.height * 0.30, 0]))
            arrows = VGroup(*[Arrow(chain[i].get_right(), chain[i + 1].get_left(), buff=0.3 * k, stroke_width=3.0 * k, color=S.TEXT_DIM,
                                    max_tip_length_to_length_ratio=0.3) for i in range(5)])
        dimmer = Rectangle(width=fr.width * 1.3, height=fr.height * 1.3).move_to(fr).set_fill(S.BG, 0).set_stroke(width=0)
        self.add(dimmer); self.bring_to_front(*labs)
        pills = VGroup()
        if S.V2:
            pills = VGroup(*[SurroundingRectangle(c, buff=0.16 * k, corner_radius=0.22 * k).set_stroke(c.get_color(), 2.4 * k, 0.55)
                             .set_fill(S.BG, 0.85) for c in chain])
            self.add(pills); self.bring_to_front(*labs); pills.set_opacity(0)
            # explicit z-order (test render showed several labels drawn under their pill fill)
            band = Rectangle(width=fr.width * 1.3, height=chain.height + 2.2 * k).move_to(chain.get_center() + DOWN * 0.55 * k)
            band.set_fill(S.BG, 0).set_stroke(width=0)
            self.add(band)
            dimmer.set_z_index(4); band.set_z_index(5); pills.set_z_index(6)
            for l in labs: l.set_z_index(8)
            arrows.set_z_index(7)
        self.sfx("chime", gain_db=-8)
        self.play_q(dimmer.animate.set_fill(S.BG, 0.85 if not S.V2 else 0.55), *([pills.animate.set_stroke(opacity=0.55).set_fill(opacity=0.85), band.animate.set_fill(S.BG, 0.8)] if S.V2 else []), *[Transform(l, c) for l, c in zip(labs, chain)],
                    LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.2), run_time=max(1.0, self.T("s28", 0.18) - self.clock), rate_func=smooth)
        def bracket(i0, i1, text, color):
            grp = VGroup(*chain[i0:i1 + 1])
            b = Brace(grp, DOWN, buff=0.25 * k, color=color)
            t = label(text, 22, color=color).scale(k).next_to(b, DOWN, buff=0.12 * k)
            return VGroup(b, t)
        b1, b2, b3 = bracket(0, 0, "elétrico", S.ELEC), bracket(1, 3, "químico", S.GLU), bracket(4, 5, "elétrico", S.ELEC)
        if S.V2:
            for b in (b1, b2, b3): b.set_z_index(7)
        if not S.V2:
            self.play_q(FadeIn(b1, shift=UP * 0.1), run_time=0.8)
            self.at("s28", frac=0.3)
            self.play_q(FadeIn(b2, shift=UP * 0.1), run_time=0.8)
            self.at("s28", frac=0.62)
            self.play_q(FadeIn(b3, shift=UP * 0.1), run_time=0.8)
        else:
            # each flowchart node lights up while the matching part of the diagram re-animates above the dimmer
            ym = self.y_dock[DOCK_X[1]]
            def frozen(ms): return VGroup(*[m.copy().clear_updaters() for m in ms])
            parts = [
                self.pre[1].copy().clear_updaters().set_stroke(S.DEPOL, px(4)).set_fill(opacity=0),
                frozen(self.vgcc),
                VGroup(*[mem_line(omega_path(x, self.y_dock[x], VES_R, VES_R * 0.85, 0.55), S.VES_EDGE) for x in DOCK_X]),
                VGroup(*[Dot(sites[j], radius=0.06, color=S.GLU) for j in range(8)]),
                frozen(self.ampa),
                kglow("na", S.NA_GLOW, 2.6, layers=10, max_opacity=0.75).move_to([0, -2.1, 0]),
            ]
            for pa in parts: pa.set_opacity(0); pa.set_z_index(5); self.add(pa)
            self.bring_to_front(pills, *labs)
            def flash(i, d):
                pa, pi = parts[i], pills[i]
                return AnimationGroup(Succession(pa.animate(run_time=d * 0.35).set_opacity(1), Wait(d * 0.25), pa.animate(run_time=d * 0.4).set_opacity(0)),
                                      Succession(pi.animate(run_time=d * 0.35).set_stroke(opacity=1.0), Wait(d * 0.25), pi.animate(run_time=d * 0.4).set_stroke(opacity=0.55)))
            for b, idx, fr0, fr1 in ((b1, [0], None, 0.3), (b2, [1, 2, 3], 0.3, 0.62), (b3, [4, 5], 0.62, 1.0)):
                if fr0 is not None: self.at("s28", frac=fr0)
                rt = min(self.T("s28", fr1) - self.clock - 0.1, 2.4)
                self.play_q(FadeIn(b, shift=UP * 0.1), LaggedStart(*[flash(i, 1.3) for i in idx], lag_ratio=0.45), run_time=rt)
        self.at("s28", frac=1.0, offset=1.7)
        # fade to black with an opaque veil on top (fix iteration 2: FadeOut(everything) also faded the
        # semi-transparent dimmer, so the world flashed back to full brightness during the last second)
        veil = Rectangle(width=fr.width * 1.4, height=fr.height * 1.4).move_to(fr).set_fill(S.BG, 0).set_stroke(width=0)
        if S.V2: veil.set_z_index(20)
        self.add(veil)
        self.play_q(veil.animate.set_fill(S.BG, 1.0), run_time=self.T_end("s28", True) - self.clock - 0.1, rate_func=smooth)
