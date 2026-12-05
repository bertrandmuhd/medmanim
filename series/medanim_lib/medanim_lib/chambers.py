"""Câmaras cardíacas orgânicas + vasos que saem/entram com transição suave (parecer Crítico importante 1; showcase como régua).
Sem bola: cada câmara é um contorno spline autoral (átrio com aurícula, ventrículos em cone assimétrico, septo/sulcos).
União sem emendas ("rim por baixo"): todos os contornos luminosos ficam sob TODOS os corpos opacos; cada vaso nasce
com raiz em funil (Vessel flare) sob a câmara, na cor da câmara -> sem tampa, sem corte seco.
API:  H = four_chamber(center, scale=1.0)            # coração anterior: AD, VD, AE, VE + VCS, VCI, AP, Ao (arco), VPs
      H.draw(cv, t, op, key, z=12, beat=1.0, fade=None)   # beat>0: batimento (sístole) 72 bpm; fade: dict nome->0..1 p/ esmaecer vasos
      H.pt("aorta_end"|"svc_top"|"ra"|"lv"|...) -> ponto no mundo; H.outline_pts() -> pontos p/ obstáculos de Labels
      Chamber(ctrl, color, rim, name, ...) e ChamberSystem(chambers, vessels) para montar outros corações."""
import numpy as np
from .core import COL, BG, mixc
from .geom import spline, arclen, normals, ribbon, sstep, TAU, at_frac
from .vessels import Vessel, tube_poly


class Chamber:
    def __init__(self, ctrl, color, rim, name="", n=180, front=False, fibers=3, seed=0, lobe=False):
        self.name, self.color, self.rim, self.front, self.lobe = name, color, rim, front, lobe   # lobe=True: câmara DENTRO da silhueta miocárdica
        self.base = spline(np.asarray(ctrl, float), n, closed=True); self.c0 = self.base.mean(0)
        r = np.random.default_rng(seed); self.ph = r.uniform(0, TAU); self.nf = fibers
        self.fib = [self.c0 + (self.base[(np.arange(40) * len(self.base) // 120 + k * 7) % len(self.base)] - self.c0) * f
                    for k, f in zip(range(fibers), np.linspace(0.45, 0.86, fibers))]

    def outline(self, t, beat, squeeze=0.045):
        sys = beat * np.exp(-((t - 0.3) % (60 / 72)) * 5.5)                         # contração rápida + relaxamento
        k = 1 - squeeze * sys; th = np.arctan2(*(self.base - self.c0).T[::-1])
        return self.c0 + (self.base - self.c0) * (k * (1 + 0.012 * np.sin(2 * th + 0.7 * t + self.ph)))[:, None]


class ChamberSystem:
    def __init__(self, chambers, vessels, pts, origin, scale):
        self.ch, self.ve, self.pts, self.o, self.sc = chambers, vessels, pts, np.asarray(origin, float), scale

    def pt(self, name):
        return self.pts[name]

    def outline_pts(self):
        return np.vstack([c.base for c in self.ch] + [v.c for _, v in self.ve])

    def draw(self, cv, t, op, key, z=12, beat=1.0, fade=None):
        if op <= 0.004: return
        fade = fade or {}; o = min(op, 1.0)
        # 1) vasos: corpo único com rim por baixo (z+-); raiz em funil termina SOB a câmara (z da câmara > z dos vasos)
        for nm, v in self.ve:
            v.draw(cv, o * fade.get(nm, 1.0), f"{key}:v:{nm}", z=z - 1.0 + (0.4 if nm == "pa" else 0.0), rim_px=2.4)
        # 2) contornos luminosos da SILHUETA miocárdica, sob os corpos de câmara e sob os corpos de vaso (união limpa)
        outs = [(c, c.outline(t, beat)) for c in self.ch]
        for c, P in outs:
            if c.lobe: continue
            cv.stroke(f"{key}:{c.name}:hal", P, c.rim, 16, o * 0.07, z - 1.15, closed=True)
            cv.stroke(f"{key}:{c.name}:rim", P, c.rim, 4.2, o * 0.9, z - 1.12, closed=True)
        # 3) corpos opacos: silhueta (miocárdio) e, por cima, lobos de câmara com gradiente próprio, fibras, especular
        for i, (c, P) in enumerate(outs):
            zc = z + (0.3 if c.front else 0.0) + 0.02 * i + (0.5 if c.lobe else 0.0)
            lo, hi = mixc(c.color, BG, 0.80 if not c.lobe else 0.70), mixc(c.color, BG, 0.45 if not c.lobe else 0.38)
            cv.fill(f"{key}:{c.name}:b", P, None, o if not c.lobe else o * 0.92, zc, grad=[lo, hi, mixc(c.color, BG, 0.6)], gdir=np.array([0.5, 0.9, 0.0]))
            fb = [q - c.c0 + P.mean(0) for q in c.fib]
            cv.multistroke(f"{key}:{c.name}:fib", fb, mixc(c.rim, c.color, 0.4), 1.0, o * (0.28 + 0.10 * np.sin(t * 1.3 + c.ph)), zc + 0.05)
            hl = P[int(len(P) * 0.04):int(len(P) * 0.30)]
            cv.stroke(f"{key}:{c.name}:sp", hl, mixc(c.rim, "#FFFFFF", 0.35), 2.0, o * 0.40, zc + 0.06)      # luz de borda superior
            if c.lobe:
                cv.stroke(f"{key}:{c.name}:rim2", P, c.rim, 1.6, o * 0.55, zc + 0.04, closed=True)
        # contorno da silhueta também por cima dos lobos (fecha a borda externa)
        for c, P in outs:
            if not c.lobe: cv.stroke(f"{key}:{c.name}:rimtop", P, c.rim, 2.2, o * 0.8, z + 1.2, closed=True)
        # 4) sulcos (AV e interventricular): linhas de sombra/luz sutis, nunca caixas
        for nm, g in getattr(self, "grooves", []):
            cv.stroke(f"{key}:g:{nm}", g, mixc(COL["gold"], BG, 0.35), 1.8, o * 0.55, z + 0.5)


def four_chamber(center=(0.0, 0.0), scale=1.0):
    """Coração anterior: silhueta miocárdica (mesma geometria do showcase_zs) + 4 lobos de câmara + 5 grandes vasos."""
    s, c0 = scale, np.asarray(center, float); T = lambda P: c0 + np.asarray(P, float) * s
    V, R = COL["venous"], COL["rose"]; Vr, Rr = mixc(V, "#FFFFFF", 0.3), mixc(R, "#FFFFFF", 0.35)
    OUT = [(0.02, 1.50), (-0.45, 1.46), (-0.90, 1.38), (-1.26, 1.12), (-1.48, 0.74), (-1.56, 0.26), (-1.46, -0.28), (-1.18, -0.78), (-0.72, -1.18),
           (-0.12, -1.58), (0.50, -1.98), (1.04, -2.32), (1.36, -2.50), (1.56, -2.40), (1.70, -2.02), (1.84, -1.30), (1.88, -0.52), (1.78, 0.18),
           (1.60, 0.62), (1.50, 0.92), (1.30, 1.16), (0.98, 1.30), (0.58, 1.42)]
    myo = Chamber(T(OUT), mixc(R, V, 0.35), mixc(R, "#FFFFFF", 0.35), "myo", n=320, seed=9)
    ra = Chamber(T([(-1.48, 0.50), (-1.30, 1.02), (-0.92, 1.28), (-0.46, 1.30), (-0.14, 0.95), (-0.18, 0.42), (-0.50, 0.02), (-1.00, -0.08), (-1.40, 0.10)]),
                 mixc(V, R, 0.45), Vr, "ra", lobe=True, seed=1)
    la = Chamber(T([(0.42, 1.34), (0.92, 1.28), (1.34, 1.08), (1.58, 0.78), (1.44, 0.48), (1.00, 0.44), (0.60, 0.70), (0.36, 1.00)]),
                 mixc(R, V, 0.15), Rr, "la", lobe=True, seed=4)
    rv = Chamber(T([(-1.38, -0.30), (-0.92, -0.10), (-0.30, -0.06), (0.14, -0.34), (0.28, -1.00), (0.34, -1.68), (0.02, -1.52), (-0.48, -1.18), (-0.95, -0.84)]),
                 mixc(V, R, 0.62), Vr, "rv", lobe=True, front=True, seed=2)
    lv = Chamber(T([(0.24, 0.34), (0.80, 0.36), (1.36, 0.36), (1.72, 0.02), (1.78, -0.80), (1.62, -1.68), (1.34, -2.30), (0.92, -2.02), (0.54, -1.58), (0.36, -1.00), (0.24, -0.20)]),
                 R, Rr, "lv", lobe=True, seed=3)
    mk = lambda ctrl, *a, **k: Vessel(T(ctrl), *a, **k)
    svc = mk([(-0.86, 4.1), (-0.92, 3.0), (-0.88, 2.0), (-0.82, 1.05)], 0.19 * s, 0.20 * s, V, Vr, "fade", "none", fade=0.35, grad=[mixc(V, BG, 0.1), mixc(V, R, 0.45)], flare_end=0.30)
    ivc = mk([(-2.05, -2.30), (-1.85, -1.30), (-1.55, -0.45), (-1.15, 0.05)], 0.20 * s, 0.21 * s, V, Vr, "fade", "none", fade=0.35, grad=[mixc(V, BG, 0.1), mixc(V, R, 0.45)], flare_end=0.30)
    pa = mk([(0.00, 0.80), (0.08, 1.35), (0.34, 1.95), (0.78, 2.30), (1.15, 2.45), (1.40, 2.48)], 0.20 * s, 0.15 * s, V, Vr, "none", "fade", fade=0.3, grad=[mixc(V, R, 0.55), V], flare_start=0.30)
    ao = mk([(0.48, 0.85), (0.20, 1.80), (0.10, 2.60), (0.42, 3.15), (1.00, 3.30), (1.55, 2.90), (1.85, 2.15), (2.00, 1.55)], 0.23 * s, 0.18 * s, R, Rr, "none", "fade", fade=0.40, grad=[R, R], flare_start=0.28)
    pv = mk([(3.50, 0.30), (2.90, 0.55), (2.25, 0.68), (1.55, 0.66)], 0.12 * s, 0.16 * s, R, Rr, "fade", "none", fade=0.35, grad=[mixc(R, BG, 0.1), R], flare_end=0.30)
    pts = dict(ra=T((-0.8, 0.5)), rv=T((-0.4, -0.8)), la=T((1.0, 0.9)), lv=T((1.0, -0.9)), svc_top=svc.c[0], ivc_bottom=ivc.c[0],
               aorta_end=ao.c[-1], pa_end=pa.c[-1], pv_start=pv.c[0], apex=T((1.3, -2.45)), aorta_arch=ao.c[len(ao.c) * 5 // 8])
    H = ChamberSystem([myo, la, ra, lv, rv], [("svc", svc), ("ivc", ivc), ("pv", pv), ("ao", ao), ("pa", pa)], pts, c0, s)
    H.grooves = [("iv", T(spline([(0.22, 0.30), (0.30, -0.60), (0.40, -1.40), (0.62, -1.90)], 40)))]
    return H
