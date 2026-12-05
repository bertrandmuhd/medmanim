"""Smoke test v2 da medanim_lib (~14 s, -ql 854x480@15): prova cada módulo numa tomada contínua.
0–4 s   coração de 4 câmaras (chambers) com vasos em funil + ondas ECG/PA + labels presos + título e halo automático
3–6 s   câmera contínua segue a aorta -> árvore arterial (Murray, sem cruzamentos) -> capilar
5–13.6  capilar com ENDOTÉLIO como parede (wall) + hemácias bicôncavas + células + mitocôndrias + fórmula DO₂; +0,5 s preto."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from medanim_lib import COL, BG, Shot, render, mixc
from medanim_lib.geom import blob, band, win, sstep, spline, rot, at_frac, TAU, tangent_at
from medanim_lib.camera import CameraPath, wvis
from medanim_lib.glow import glow, feather_fill, glowdots
from medanim_lib.labels import Labels
from medanim_lib.particles import Dust, PathFlow, orbit
from medanim_lib.waves import Trace, ecg, abp
from medanim_lib.typo import formula, title
from medanim_lib.cells import Cell, draw_rbc, mito_shape, draw_mito, scatter
from medanim_lib.vessels import branch_tree, draw_tree, tree_crossings, tree_leaves, tube_poly
from medanim_lib.chambers import four_chamber
from medanim_lib.wall import CapillaryWall

T_END = 13.6


class Smoke(Shot):
    duration = T_END

    def __init__(self):
        self.H = four_chamber((0.0, 0.0), 1.0)
        ao = dict(self.H.ve)["ao"]; f = 0.86; R0 = at_frac(ao.c, f); d = tangent_at(ao.c, f)
        self.tree = branch_tree(R0 + d * 0.05, float(np.arctan2(d[1], d[0])), 0.15, depth=5, seed=21, L0=1.35, gap=0.06)
        lv = tree_leaves(self.tree); self.leaf = max(lv, key=lambda i: self.tree[i]["pts"][-1][0] - 0.6 * self.tree[i]["pts"][-1][1])
        self.hero = self.tree[self.leaf]; chain, i = [], self.leaf
        while i is not None: chain.append(i); i = self.tree[i]["parent"]
        hp = np.vstack([self.tree[j]["pts"] for j in chain[::-1]]); hw = np.hstack([self.tree[j]["hw"] for j in chain[::-1]])
        self.flow = PathFlow(hp, np.maximum(hw, 0.01) * 0.7, n=22, speed=1.1)
        self.obs_h = np.vstack([self.H.outline_pts()] + [s["pts"] for s in self.tree])
        self.k = 0.16; self.O = self.hero["pts"][-1] + np.array([1.25, -0.15])
        x = np.linspace(-9, 9, 260); y = 0.25 * np.sin(0.35 * x) + 0.1 * np.sin(0.9 * x + 1)
        self.capc = np.c_[x, y]; hwc = np.interp(x, [-9, 9], [0.95, 0.80])
        self.wall = CapillaryWall(self.W(self.capc), hwc * self.k, thickness=0.30, seed=5, n_nuclei=6)
        pts, sc, ang, sd = scatter((-7.5, 7.5, -6.6, -3.0), 7, 2.6, seed=8)
        self.tissue = [Cell(p, 1.05 * s, seed=int(q), color=COL["teal"]) for p, s, q in zip(pts, sc, sd)]
        r = np.random.default_rng(9); self.mitos = []
        mp, _, _, _ = scatter((-7.5, 7.5, -9.4, -6.6), 9, 2.4, seed=12); mp = mp[np.hypot(*(mp - [0.6, -7.6]).T) > 3.0]
        for i, pp in enumerate(mp):
            self.mitos.append((pp, r.uniform(-0.6, 0.6), mito_shape(r.uniform(1.4, 2.4), r.uniform(0.55, 0.8), r.uniform(-0.25, 0.25), seed=100 + i), r.uniform(0.9, 1.25)))
        self.hm = (np.array([0.6, -7.6]), 0.25, mito_shape(2.8, 0.95, 0.12, nf=8, seed=7), 1.0)
        n = 13; self.rx0 = np.linspace(-9, 9, n, endpoint=False) + r.uniform(-0.3, 0.3, n); self.rph = r.uniform(0, TAU, n)
        self.rR = r.uniform(0.52, 0.62, n); self.ro2 = r.uniform(0, 1, 40); self.ro2x = r.uniform(-7, 7, 40)
        hc = self.H.pt("ra")
        self.ecg = Trace(lambda t: ecg(t), -5.4, -0.6, 2.8, 0.75, norm=(-0.3, 1.0), span=2.6)
        self.abp = Trace(lambda t: abp(t), -5.4, -2.0, 2.8, 0.6, norm=(75, 125), span=2.6, color=COL["rose"], hi=COL["rose_hi"])
        self.dust = Dust(70)
        L = self.L = Labels()
        L.add("lab_ecg", "ECG · DII", lambda t: self.ecg.head(t), 0.6, 4.3, COL["ecg_hi"], prio=3, prefer=0.0)
        L.add("lab_pa", "PA 120/80 mmHg", lambda t: self.abp.head(t), 1.0, 4.3, COL["rose_hi"], prio=3, prefer=0.0)
        L.add("lab_vc", "veia cava superior", lambda t: at_frac(dict(self.H.ve)["svc"].c, 0.55), 1.2, 4.3, prio=2, prefer=np.pi)
        L.add("lab_ra", "átrio direito", lambda t: self.H.pt("ra"), 1.6, 4.3, prio=2, prefer=np.pi * 0.75)
        L.add("lab_ao", "aorta", lambda t: at_frac(dict(self.H.ve)["ao"].c, 0.62), 1.8, 4.3, prio=2, prefer=0.6)
        L.add("lab_art", "arteríola", lambda t: at_frac(self.tree[chain[1]]["pts"], 0.5), 3.6, 5.4, prio=1)
        L2 = self.L2 = Labels()
        L2.add("lab_rbc", "hemácia", lambda t: self.W(self.rbc_c(t, self.hero_rbc(t))), 5.6, 8.6, COL["rose_hi"], prio=2)
        L2.add("lab_endo", "endotélio", lambda t: self.endo_anchor(), 5.9, 8.8, COL["teal"], prio=1, prefer=np.pi / 2)
        L2.add("lab_mito", "mitocôndria", lambda t: self.W(self.hm[0] + [1.3, 0.35]), 8.5, 13.0, COL["gold_hi"], prio=2)
        R0w = at_frac(dict(self.H.ve)["ao"].c, 0.86)
        cap_c = self.W(np.array([0.0, -1.2])); mc = self.W(self.hm[0] + [0, 0.7])
        self.cam = CameraPath([(0.0, 0.9, 0.15, 11.6), (2.6, 1.2, 0.1, 11.2), (4.2, *(R0w + [2.0, -1.2]), 9.0), (6.0, *cap_c, 4.8),
                               (8.6, *(cap_c + [0.05, -0.3]), 4.0), (10.6, *mc, 3.3), (T_END, *(mc + [0.12, 0.04]), 3.0)])
        self.stat_overlap = 0

    def W(self, p):
        return self.O + np.asarray(p) * self.k

    def endo_anchor(self):
        i = 150; c = self.wall.path[i]; _, N = __import__("medanim_lib.geom", fromlist=["normals"]).normals(self.wall.path)
        return c + N[i] * (self.wall.hw[i] + self.wall.th * self.wall.hw[i] * 0.5)

    def camera(self, t):
        return self.cam(t)

    def rbc_x(self, t):
        return (self.rx0 + 1.5 * t + 9) % 18 - 9

    def rbc_c(self, t, i):
        x = self.rbc_x(t)[i]; return np.array([x, float(np.interp(x, self.capc[:, 0], self.capc[:, 1])) + 0.05 * np.sin(2 * t + self.rph[i])])

    def hero_rbc(self, t):
        return int(np.argmin(np.abs(self.rbc_x(t) + 1.0)))

    def draw(self, cv, t, ):
        w = cv.w; macro = wvis(w, 5.6, 9.5, None, None); micro = wvis(w, None, None, 5.0, 8.8)
        self.dust.draw(cv, t, 0.9)
        if macro > 0.01:
            o = macro * win(t, 0.0, 0.8)
            self.ecg.draw(cv, t, o * win(t, 0.2, 1.0), "ecg", 10); self.abp.draw(cv, t, o * win(t, 0.6, 1.4), "abp", 10)
            hv = {"ao": 1.0}; self.H.draw(cv, t, o * (1 - win(t, 3.8, 5.2) * 0.85), "heart", 12, beat=1.0)
            draw_tree(cv, self.tree, o * win(t, 2.9, 3.6), "tree", COL["blood"], COL["rose_hi"], z=10.0, grow=0.2 + 2.2 * max(t - 2.9, 0) + 1.0 * (t > 4.5))
            self.flow.draw(cv, t, o * win(t, 4.3, 5.0), "flow", COL["rose_hi"], 22, rpx=2.2)
            R = self.L.draw(cv, t, obstacles=np.vstack([self.obs_h, self.ecg.points(t, 60), self.abp.points(t, 60)]), op=macro)
        if micro > 0.01:
            m = micro; Wf = self.W
            feather_fill(cv, "pool", Wf(blob((0, -1.0), 10.5, 6.5, 0, 0.06, 2, 90)), "#0B1A2A", m * 0.9, 1, layers=7, spread_px=120)
            self.wall.path = Wf(self.capc); self.wall.draw(cv, t, m, "wall", 24)             # endotélio = parede; lúmen por cima
            for i, c in enumerate(self.tissue):
                cc = Cell.__new__(Cell); cc.__dict__.update(c.__dict__); cc.c = Wf(c.c); cc.rx, cc.ry = c.rx * self.k, c.ry * self.k
                cc.nuc = c.nuc * self.k; cc.org = c.org * self.k; cc.er = [e * self.k for e in c.er]
                cc.draw(cv, t, m * 0.55, f"tis{i}", 15)
            xs = self.rbc_x(t)
            for i in range(len(xs)):
                c = self.rbc_c(t, i); f = (xs[i] + 9) / 18; edge = min(f, 1 - f)
                if edge < 0.16: continue                                   # hemácias só dentro do trecho com lúmen opaco (fora das pontas em fade)
                tilt = self.rph[i] + 0.9 * t; para = (0.25 + 0.15 * np.sin(self.rph[i])) * sstep((0.5 - abs(f - 0.5)) / 0.3)
                draw_rbc(cv, f"rbc{i}", Wf(c), 0.12 * np.sin(t + i), self.rR[i] * self.k, t, tilt, para, 1 - 0.55 * f, m * sstep((edge - 0.16) / 0.08), self.wall.z_lumen + 1.0)
            u = (self.ro2 + 0.35 * t) % 1.0; P = np.c_[self.ro2x + 0.4 * np.sin(3 * u + self.ro2x), -0.5 - 6.5 * u]
            glowdots(cv, "o2", Wf(P), 2.0, COL["o2"], m * 0.8 * float(win(t, 5.0, 6.0)), 28)
            for i, (p, a, sh, s) in enumerate(self.mitos):
                draw_mito(cv, f"mi{i}", sh, Wf(p), a, m * 0.45, t + i, z=14, s=s * self.k)
            p, a, sh, s = self.hm; draw_mito(cv, "mhero", sh, Wf(p), a + 0.1 * np.sin(0.4 * t), m * win(t, 7.6, 8.8), t, z=27, s=self.k)
            orbit(cv, "o2orb", Wf(p), t, n=9, r=(1.8 * self.k, 2.6 * self.k), color=COL["o2"], op=m * win(t, 8.0, 9.0), z=28)
            self.L2.draw(cv, t, obstacles=np.vstack([tube_poly(self.wall.path, self.wall.hw * 1.35)[::3], Wf(p) + self.hm[2][0] * self.k]), op=m)
            fo = band(t, 8.2, 8.7, 13.1, 13.55); ft = band(t, 10.2, 10.7, 13.1, 13.55)
            if fo > 0:
                title(cv, "ttl", "oferta de O₂ aos tecidos", (0, 3.05), t, 10.2, op=ft * 0.95, color=COL["txt"])
                formula(cv, "f", [("DO₂", COL["txt"]), ("=", COL["dim"]), ("DC", COL["gold"]), ("×", COL["dim"]), ("CaO₂", COL["o2"])], (0, -2.85), t, 8.4, op=fo)


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out/smoke_raw.mp4"); ap.add_argument("--stills", default="")
    ap.add_argument("--res", type=int, default=480); ap.add_argument("--fps", type=int, default=15)
    a = ap.parse_args(); s = Smoke()
    print("tree segs", len(s.tree), "crossings", tree_crossings(s.tree), "cam max slow run (s)", round(s.cam.speed_report(), 2))
    if a.stills:
        render(s, a.out, stills=[float(x) for x in a.stills.split(",")], res=a.res)
    else:
        st = render(s, a.out, fps=a.fps, res=a.res)
        qa = {"labels_group1": s.L.qa, "labels_group2": s.L2.qa, **st}
        pathlib.Path("out/qa_labels_text.json").write_text(json.dumps(qa, indent=1, default=str)); print("QA", json.dumps(qa, default=str))
