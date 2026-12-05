"""Smoke test da medflix_lib (~14 s, -ql 854x480@15): prova cada módulo numa tomada contínua.
0–4 s  ondas ECG/PA + átrio + veia cava afunilando + árvore arterial sem cruzamentos crescendo + labels presos
4–8 s  câmera contínua mergulha no capilar: endotélio variado, hemácias bicôncavas (tumbling/paraquedas, oxy->desoxy), O₂
8–13.6 s mitocôndrias variadas + fórmula DO₂ = DC × CaO₂ grande e colorida (≥3 s), poeira de luz o tempo todo; +0,5 s preto."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from medflix_lib import COL, BG, Shot, render, mixc
from medflix_lib.geom import blob, band, win, sstep, spline, rot, at_frac, TAU
from medflix_lib.camera import CameraPath, wvis
from medflix_lib.glow import glow, rim_fill, feather_fill, glowdots
from medflix_lib.labels import Labels, overlaps
from medflix_lib.particles import Dust, PathFlow, orbit
from medflix_lib.waves import Trace, ecg, abp
from medflix_lib.typo import formula, title
from medflix_lib.cells import Cell, draw_rbc, mito_shape, draw_mito, scatter
from medflix_lib.vessels import Vessel, branch_tree, draw_tree, tree_crossings, tree_leaves, tube_poly

T_END = 13.6


class Smoke(Shot):
    duration = T_END

    def __init__(self):
        # --- coração (átrio direito customizado) + veia cava superior que afunila e ENTRA na câmara
        self.atrium = blob((0.2, 0.2), 1.25, 1.0, 0.35, 0.10, 4, 160)
        self.cava = Vessel([(-6.0, 5.4), (-4.9, 3.6), (-3.2, 2.5), (-1.7, 1.75), (-0.7, 1.0), (0.0, 0.45)], 0.26, 0.44,
                           COL["venous"], mixc(COL["venous"], "#FFFFFF", 0.25), tip_start="fade", tip_end="none",
                           grad=[COL["venous"], COL["violet"]])
        # --- árvore arterial (Murray, sem cruzamento)
        self.tree = branch_tree((1.1, -0.5), np.deg2rad(-28), 0.16, depth=5, seed=21, L0=1.45, gap=0.06)
        lv = tree_leaves(self.tree); self.leaf = max(lv, key=lambda i: self.tree[i]["pts"][-1][0] - 0.6 * self.tree[i]["pts"][-1][1])
        self.hero = self.tree[self.leaf]
        chain, i = [], self.leaf
        while i is not None: chain.append(i); i = self.tree[i]["parent"]
        hp = np.vstack([self.tree[j]["pts"] for j in chain[::-1]]); hw = np.hstack([self.tree[j]["hw"] for j in chain[::-1]])
        self.flow = PathFlow(hp, np.maximum(hw, 0.01) * 0.7, n=26, speed=1.1)
        self.obs_tree = np.vstack([s["pts"] for s in self.tree] + [tube_poly(self.cava.c, self.cava.hw)[::2], self.atrium])
        self.obs_tr = lambda t: np.vstack([self.obs_tree, self.ecg.points(t, 60), self.abp.points(t, 60)])
        # --- capilar em escala local k, ancorado na ponta do ramo-herói
        self.k = 0.16; self.O = self.hero["pts"][-1] + np.array([1.25, -0.15])
        x = np.linspace(-9, 9, 260); y = 0.25 * np.sin(0.35 * x) + 0.1 * np.sin(0.9 * x + 1)
        self.capc = np.c_[x, y]; self.cap = Vessel(np.c_[x, y][::20], 0.95, 0.78, COL["rose"], COL["rose_hi"], "fade", "fade", fade=0.14)
        self.endo = [Cell((xx, yy + 1.15 * sg), 1.2, seed=31 + i, color=COL["teal"], elong=0.32, ang=0.05 * sg)
                     for i, (xx, sg) in enumerate([(-6.2, 1), (-2.9, -1), (0.4, 1), (3.6, -1), (6.9, 1)])
                     for yy in [float(np.interp(xx, x, y))]]
        pts, sc, ang, sd = scatter((-7.5, 7.5, -6.6, -3.0), 7, 2.6, seed=8)
        self.tissue = [Cell(p, 1.05 * s, seed=int(q), color=COL["teal"]) for p, s, q in zip(pts, sc, sd)]
        r = np.random.default_rng(9); self.mitos = []
        mp, msc, mang, msd = scatter((-7.5, 7.5, -9.4, -6.6), 9, 2.4, seed=12)
        mp = mp[np.hypot(*(mp - [0.6, -7.6]).T) > 3.0]                       # espaço livre para a mitocôndria-herói
        for i, pp in enumerate(mp):
            self.mitos.append((pp, r.uniform(-0.6, 0.6),
                               mito_shape(r.uniform(1.4, 2.4), r.uniform(0.55, 0.8), r.uniform(-0.25, 0.25), seed=100 + i), r.uniform(0.9, 1.25)))
        self.hm = (np.array([0.6, -7.6]), 0.25, mito_shape(2.8, 0.95, 0.12, nf=8, seed=7), 1.0)       # mitocôndria-herói
        n = 13; self.rx0 = np.linspace(-9, 9, n, endpoint=False) + r.uniform(-0.3, 0.3, n); self.rph = r.uniform(0, TAU, n)
        self.rR = r.uniform(0.52, 0.62, n); self.ro2 = r.uniform(0, 1, 40); self.ro2x = r.uniform(-7, 7, 40)
        self.ecg = Trace(lambda t: ecg(t), -6.4, -1.75, 3.4, 0.75, norm=(-0.3, 1.0), span=2.6)
        self.abp = Trace(lambda t: abp(t), -6.4, -3.15, 3.4, 0.6, norm=(75, 125), span=2.6, color=COL["rose"], hi=COL["rose_hi"])
        self.dust = Dust(70)
        L = self.L = Labels()
        L.add("lab_ecg", "ECG · DII", lambda t: self.ecg.head(t), 0.6, 4.6, COL["ecg_hi"], prio=3, prefer=0.0)
        L.add("lab_pa", "PA 120/80", lambda t: self.abp.head(t), 1.0, 4.6, COL["rose_hi"], prio=3, prefer=0.0)
        L.add("lab_vc", "veia cava superior", lambda t: at_frac(self.cava.c, 0.42), 1.2, 4.8, prio=2)
        L.add("lab_ad", "átrio direito", lambda t: self.atrium[40], 1.6, 4.8, prio=2)
        L.add("lab_art", "arteríola", lambda t: at_frac(self.tree[chain[1]]["pts"], 0.5), 2.4, 5.2, prio=1)
        L2 = self.L2 = Labels()
        L2.add("lab_rbc", "hemácia", lambda t: self.W(self.rbc_c(t, self.hero_rbc(t))), 5.4, 8.6, COL["rose_hi"], prio=2)
        L2.add("lab_endo", "endotélio", lambda t: self.W(self.endo[2].c + [0, 0.25]), 5.8, 8.8, COL["teal"], prio=1)
        L2.add("lab_mito", "mitocôndria", lambda t: self.W(self.hm[0] + [1.3, 0.35]), 8.4, 13.0, COL["gold_hi"], prio=2)
        cap_c = self.W(np.array([0.0, -1.2])); mc = self.W(self.hm[0] + [0, 0.7])
        self.cam = CameraPath([(0.0, 0.0, 0.5, 15.2), (3.6, 0.6, 0.0, 13.8), (6.4, *cap_c, 4.6), (8.6, *(cap_c + [0.05, -0.3]), 4.0),
                               (10.6, *mc, 3.3), (T_END, *(mc + [0.12, 0.04]), 3.0)])
        self.qa_overlap = 0

    def W(self, p):              # local capilar -> mundo
        return self.O + np.asarray(p) * self.k

    def camera(self, t):
        return self.cam(t)

    def rbc_x(self, t):
        return (self.rx0 + 1.5 * t + 9) % 18 - 9

    def rbc_c(self, t, i):
        x = self.rbc_x(t)[i]; return np.array([x, float(np.interp(x, self.capc[:, 0], self.capc[:, 1])) + 0.08 * np.sin(2 * t + self.rph[i])])

    def hero_rbc(self, t):
        return int(np.argmin(np.abs(self.rbc_x(t) + 1.0)))

    def draw(self, cv, t):
        w = cv.w; macro = wvis(w, 5.6, 9.5, None, None); micro = wvis(w, None, None, 5.0, 8.8)
        self.dust.draw(cv, t, 0.9)
        if macro > 0.01:
            o = macro * win(t, 0.0, 0.8)
            self.ecg.draw(cv, t, o * win(t, 0.2, 1.0), "ecg", 10); self.abp.draw(cv, t, o * win(t, 0.6, 1.4), "abp", 10)
            beat = 1 + 0.025 * np.exp(-((t - 0.3) % (60 / 72)) * 6)
            A = (self.atrium - [0.2, 0.2]) * beat + [0.2, 0.2]
            gv = sstep((t - 0.6) / 1.6)
            self.cava.draw(cv, o, "cava", 20, grow=1.0, rim_px=2.6)
            # câmara no MESMO esquema rim-por-baixo -> a veia entra sem tampa/borda
            cv.stroke("atr:rim", A, COL["rose_hi"], 5.2, o * 0.9, 19.98, closed=True)
            cv.stroke("atr:hal", A, COL["rose"], 18, o * 0.07, 19.97, closed=True)
            cv.fill("atr:b", A, mixc(COL["rose"], BG, 0.5), o, 20.06, grad=[mixc(COL["rose"], BG, 0.75), mixc(COL["rose"], BG, 0.4)])
            fib = [blob((0.2, 0.2), 1.25 * f, 1.0 * f, 0.35, 0.10, 4, 160)[10:70] for f in (0.55, 0.72, 0.88)]
            cv.multistroke("atr:fib", [(q - [0.2, 0.2]) * beat + [0.2, 0.2] for q in fib], COL["rose_hi"], 1.0, o * 0.35, 20.08)
            draw_tree(cv, self.tree, o, "tree", COL["blood"], COL["rose_hi"], z=21, grow=1.2 + 1.35 * max(t - 0.8, 0))
            self.flow.draw(cv, t, o * win(t, 2.0, 3.0), "flow", COL["rose_hi"], 22, rpx=2.2)
            R = self.L.draw(cv, t, obstacles=self.obs_tr(t), op=macro); self.qa_overlap = max(self.qa_overlap, overlaps(R))
        if micro > 0.01:
            m = micro; W = self.W
            feather_fill(cv, "pool", W(blob((0, -1.0), 10.5, 6.5, 0, 0.06, 2, 90)), "#0B1A2A", m * 0.9, 1, layers=7, spread_px=120)
            capW = W(self.capc)
            self.cap.c = capW; self.cap.s = np.r_[0, np.cumsum(np.hypot(*np.diff(capW, axis=0).T))]
            self.cap.hw = np.interp(np.linspace(0, 1, len(capW)), [0, 1], [0.95 * self.k, 0.8 * self.k])
            self.cap.draw(cv, m, "cap", 24, rim_px=2.4)
            for i, c in enumerate(self.endo): c.c_w = W(c.c)
            for i, c in enumerate(self.endo):
                cc = Cell.__new__(Cell); cc.__dict__.update(c.__dict__); cc.c = W(c.c); cc.rx, cc.ry = c.rx * self.k, c.ry * self.k
                cc.nuc = c.nuc * self.k; cc.org = c.org * self.k; cc.er = [e * self.k for e in c.er]
                cc.draw(cv, t, m * 0.85, f"endo{i}", 25)
            for i, c in enumerate(self.tissue):
                cc = Cell.__new__(Cell); cc.__dict__.update(c.__dict__); cc.c = W(c.c); cc.rx, cc.ry = c.rx * self.k, c.ry * self.k
                cc.nuc = c.nuc * self.k; cc.org = c.org * self.k; cc.er = [e * self.k for e in c.er]
                cc.draw(cv, t, m * 0.55, f"tis{i}", 15)
            xs = self.rbc_x(t)
            for i in range(len(xs)):
                c = self.rbc_c(t, i); f = (xs[i] + 9) / 18; edge = min(f, 1 - f)
                if edge < 0.02: continue
                tilt = self.rph[i] + 0.9 * t; para = (0.25 + 0.15 * np.sin(self.rph[i])) * sstep((0.5 - abs(f - 0.5)) / 0.3)
                draw_rbc(cv, f"rbc{i}", W(c), 0.12 * np.sin(t + i), self.rR[i] * self.k, t, tilt, para,
                         1 - 0.55 * f, m * sstep(edge / 0.08), 30)
            # O₂ deixando o capilar rumo às células (função pura de t)
            u = (self.ro2 + 0.35 * t) % 1.0; P = np.c_[self.ro2x + 0.4 * np.sin(3 * u + self.ro2x), -0.5 - 6.5 * u]
            glowdots(cv, "o2", W(P), 2.0, COL["o2"], m * 0.8 * float(win(t, 5.0, 6.0)), 28)
            for i, (p, a, sh, s) in enumerate(self.mitos):
                draw_mito(cv, f"mi{i}", sh, W(p), a, m * 0.45, t + i, z=14, s=s * self.k)
            p, a, sh, s = self.hm; draw_mito(cv, "mhero", sh, W(p), a + 0.1 * np.sin(0.4 * t), m * win(t, 7.6, 8.8), t, z=27, s=self.k)
            orbit(cv, "o2orb", W(p), t, n=9, r=(1.8 * self.k, 2.6 * self.k), color=COL["o2"], op=m * win(t, 8.0, 9.0), z=28)
            R = self.L2.draw(cv, t, obstacles=np.vstack([tube_poly(capW, self.cap.hw)[::3], W(p) + self.hm[2][0] * self.k]), op=m)
            self.qa_overlap = max(self.qa_overlap, overlaps(R))
            fo = band(t, 8.2, 8.7, 13.1, 13.55); ft = band(t, 10.2, 10.7, 13.1, 13.55)
            if fo > 0:
                title(cv, "ttl", "oferta de O₂ aos tecidos", (0, 3.05), t, 10.2, op=ft * 0.95, color=COL["txt"])
                formula(cv, "f", [("DO₂", COL["txt"]), ("=", COL["dim"]), ("DC", COL["gold"]), ("×", COL["dim"]), ("CaO₂", COL["o2"])],
                        (0, -2.85), t, 8.4, op=fo)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out/smoke_raw.mp4"); ap.add_argument("--stills", default="")
    ap.add_argument("--res", type=int, default=480); ap.add_argument("--fps", type=int, default=15)
    a = ap.parse_args(); s = Smoke()
    print("tree segs", len(s.tree), "crossings", tree_crossings(s.tree), "cam max slow run (s)", round(s.cam.speed_report(), 2))
    if a.stills:
        render(s, a.out, stills=[float(x) for x in a.stills.split(",")], res=a.res)
    else:
        render(s, a.out, fps=a.fps, res=a.res); print("label overlaps max", s.qa_overlap)
