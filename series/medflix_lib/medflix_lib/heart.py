"""Coração anterior (geometria do showcase_zs aprovado, portada sem alteração de forma) + desenho v0.7.
Novo arquivo (extraído no E01). Uso: H = Heart(center, scale); H.draw(cv, t, op, key, z, tremor=, beat=,
cor_off=). tremor>0 = fibrilação (ruído de alta frequência, fibras piscando fora de fase); beat>0 = batimento sinusal.
cor_off ∈ [0,1]: coronárias apagam do tronco para a periferia. Grandes vasos com Vessel (afunilam, pontas em fade)."""
import numpy as np
from manim import RIGHT
from .core import COL, BG, mixc
from .geom import spline, sub_frac, normals, arclen, sstep, TAU
from .glow import glow
from .vessels import Vessel

HEART_OUT = [(0.02, 1.50), (-0.45, 1.46), (-0.90, 1.38), (-1.26, 1.12), (-1.48, 0.74), (-1.56, 0.26), (-1.46, -0.28),
             (-1.18, -0.78), (-0.72, -1.18), (-0.12, -1.58), (0.50, -1.98), (1.04, -2.32), (1.36, -2.50),
             (1.56, -2.40), (1.70, -2.02), (1.84, -1.30), (1.88, -0.52), (1.78, 0.18), (1.60, 0.62),
             (1.50, 0.92), (1.30, 1.16), (0.98, 1.30), (0.58, 1.42)]
LAD = [(0.50, 1.30), (0.55, 0.70), (0.66, 0.0), (0.82, -0.72), (1.02, -1.45), (1.22, -2.05), (1.36, -2.38)]
DIAG1 = [(0.62, 0.30), (0.95, 0.02), (1.30, -0.32), (1.62, -0.62)]
DIAG2 = [(0.86, -0.86), (1.14, -1.10), (1.46, -1.42)]
CX = [(0.50, 1.30), (0.85, 1.20), (1.18, 1.06), (1.42, 0.84)]
RCA = [(-0.12, 1.16), (-0.55, 1.00), (-0.95, 0.70), (-1.16, 0.20), (-1.18, -0.35), (-1.00, -0.85), (-0.66, -1.20)]
RMARG = [(-1.17, -0.25), (-0.86, -0.64), (-0.48, -0.96)]
AORTA = [(-0.10, 1.10), (-0.22, 1.80), (-0.22, 2.42), (0.05, 2.92), (0.55, 3.10), (1.05, 2.98), (1.32, 2.58), (1.40, 2.05), (1.36, 1.30), (1.18, 0.60)]
PULM = [(0.40, 1.30), (0.48, 1.75), (0.66, 2.15), (0.90, 2.36), (1.30, 2.42), (1.75, 2.30), (2.15, 2.18)]
SVC = [(-0.78, 1.20), (-0.80, 2.10), (-0.78, 2.80), (-0.76, 3.70)]


def _bez3(p0, p1, p2, p3, n=40):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3


def _inside(poly, pts):
    x, y = pts[:, 0], pts[:, 1]; px, py = poly[:, 0], poly[:, 1]; n = len(poly); c = np.zeros(len(pts), bool); j = n - 1
    for i in range(n):
        cond = ((py[i] > y) != (py[j] > y)) & (x < (px[j] - px[i]) * (y - py[i]) / (py[j] - py[i] + 1e-12) + px[i])
        c ^= cond; j = i
    return c


def fibers(outline):
    lines, apex = [], np.array([1.30, -2.30])
    for u in np.linspace(0.0, 1.0, 17):
        s = np.array([-1.35 + 3.0 * u, 1.35 - 0.25 * u])
        c = _bez3(s, s + [0.55 - 0.3 * u, -1.0], apex + [-1.3 + 0.9 * u, 0.9 + 0.2 * u], apex + [0.02 * (u - 0.5), 0.05], 90)
        m = _inside(outline * 0.97 + [0.01, -0.01], c); cur = []
        for p, ok in zip(c, m):
            if ok: cur.append(p)
            elif cur: lines.append(np.array(cur)); cur = []
        if cur: lines.append(np.array(cur))
    return [l for l in lines if len(l) > 6]


def deform(p, sv, sa=0.0):
    """Batimento (showcase): ventrículos espremem e torcem para a base; sv pode ser negativo (enchimento)."""
    p = np.asarray(p, float); x, y = p[:, 0], p[:, 1]
    wv = sstep((0.9 - y) / 1.4); wa = sstep((y - 0.25) / 0.9) * sstep((-x + 0.2) / 0.8); c = np.array([0.35, -0.35])
    q = p + (c - p) * (0.075 * sv * wv)[:, None]; a = -0.035 * sv * wv; d = q - c
    q = c + np.c_[np.cos(a) * d[:, 0] - np.sin(a) * d[:, 1], np.sin(a) * d[:, 0] + np.cos(a) * d[:, 1]]
    return q + (np.array([-1.0, 0.75]) - q) * (0.06 * sa * wa)[:, None]


def fib_noise(p, t, amp, seed=0):
    """Tremor de fibrilação: deslocamento normal-local de alta frequência (4–9 Hz), fase variando ao longo do contorno."""
    p = np.asarray(p, float); k = np.arange(len(p)) / max(len(p), 1)
    v = (np.sin(TAU * (6.3 * t + 3.1 * k) + seed) + 0.7 * np.sin(TAU * (8.7 * t - 5.3 * k) + 1.3 * seed)
         + 0.5 * np.sin(TAU * (4.4 * t + 9.7 * k) + 2.1))
    w = np.c_[np.sin(TAU * (7.1 * t + 2 * k)), np.cos(TAU * (5.6 * t + 3 * k))]
    return p + amp * (0.6 * v[:, None] * w)


class Heart:
    def __init__(self, center=(0, 0), scale=1.0):
        self.C = np.asarray(center, float); self.S = scale
        self.out = spline(HEART_OUT, 420, closed=True); self.fib = fibers(self.out)
        self.cor = [spline(P, 120) for P in (LAD, RCA)] + [spline(P, 60) for P in (CX, DIAG1, DIAG2, RMARG)]
        W = lambda P: self.C + self.S * np.asarray(P, float)
        self.ves = [Vessel(W(AORTA)[::-1], 0.20 * scale, 0.25 * scale, COL["rose"], COL["rose_hi"], tip_start="none", tip_end="none",
                           grad=[COL["rose"], COL["rose_dk"]]),
                    Vessel(W(PULM), 0.21 * scale, 0.10 * scale, COL["violet"], mixc(COL["violet"], "#FFFFFF", 0.3), tip_start="none",
                           tip_end="fade", fade=0.35),
                    Vessel(W(SVC), 0.19 * scale, 0.16 * scale, COL["venous"], mixc(COL["venous"], "#FFFFFF", 0.25), tip_start="none",
                           tip_end="fade", fade=0.4, grad=[COL["violet"], COL["venous"]])]

    def W(self, P):
        return self.C + self.S * np.asarray(P, float)

    def shape(self, t, P, tremor=0.0, beat=0.0, squeeze=0.0):
        q = np.asarray(P, float)
        if beat > 0:
            tau = (t % 0.833) / 0.833; sv = beat * np.sin(np.pi * np.clip((tau - 0.06) / 0.5, 0, 1)) ** 1.5; q = deform(q, sv)
        if squeeze: q = deform(q, squeeze)
        if tremor > 0:
            q = deform(q, tremor * 0.25 * np.sin(TAU * 7.3 * t)); q = fib_noise(q, t, 0.022 * tremor)
        return self.W(q)

    def outline(self, t, **kw):
        return self.shape(t, self.out, **kw)

    def draw(self, cv, t, op, key="hrt", z=10, tremor=0.0, beat=0.0, squeeze=0.0, cor_off=0.0, cor_op=1.0, vessels=True,
             body_op=1.0, fill_col=None, ves_op=None):
        if op <= 0.004: return
        kw = dict(tremor=tremor, beat=beat, squeeze=squeeze)
        if vessels:
            for i, v in enumerate(self.ves): v.draw(cv, op * (body_op if ves_op is None else ves_op), f"{key}v{i}", z - (1.1, 0.9, 1.2)[i], rim_px=2.2)   # TP anterior à aorta
        O = self.outline(t, **kw); fc = fill_col or COL["rose"]
        cv.fill(key + ":b", O, "#2A0811", op * body_op, z, grad=[mixc(fc, BG, 0.55), "#2C0912", "#10040A"])
        cen = np.array([0.30, -0.38])
        cres = np.vstack([sub_frac(np.vstack([(self.out - cen) * 0.95 + cen] * 1), 0.03, 0.24),
                          sub_frac((self.out - cen) * 0.84 + cen + [0.05, -0.03], 0.05, 0.22)[::-1]])
        cv.fill(key + ":sp", self.shape(t, cres, **kw), "#FFD0D6", op * body_op * 0.10, z + 0.05, grad=["#FFE3E7", "#5E1426"])
        # fibras em 3 grupos com fase própria (piscam fora de fase na FV)
        for g in range(3):
            fl = [self.shape(t, f, **kw) for i, f in enumerate(self.fib) if i % 3 == g]
            fo = 0.16 if tremor <= 0 else 0.10 + 0.22 * tremor * (0.5 + 0.5 * np.sin(TAU * (5.1 + 1.7 * g) * t + 2.1 * g)) ** 2
            cv.multistroke(f"{key}:f{g}", fl, COL["rose_hi"], 1.0, op * fo, z + 0.1)
        # coronárias douradas: cor_off apaga do tronco (s=0) para a periferia (s=1)
        if cor_op > 0.01:
            for i, P in enumerate(self.cor):
                s = sub_frac(P, cor_off, 1.0)
                if s is None or len(s) < 3: continue
                tail = 1 - sstep((cor_off - 0.75) / 0.25)
                glow(cv, f"{key}:c{i}", self.shape(t, s, **kw), COL["gold"], 1.9, op * cor_op * 0.8 * tail, z + 0.3, halo=0.7)
        rimc = mixc(COL["rose"], COL["rose_hi"], 0.35)
        glow(cv, key + ":rim", O, rimc, 2.6, op, z + 0.4, closed=True, halo=1.0)


def _cor_draw(self, cv, t, op, key, z, tremor=0.0, beat=0.0, cor_off=0.0, cor_grow=1.0, fib_op=0.0, fib_gold=None, cor_op=1.0):
    """Só sobreposições (para usar sobre chambers.four_chamber): coronárias douradas e fibras miocárdicas.
    cor_off: apaga tronco->periferia; cor_grow: acende tronco->periferia (0..1). fib_gold(i)->0..1 acende fibra i em ouro."""
    kw = dict(tremor=tremor, beat=beat)
    if fib_op > 0.01:
        cv.multistroke(key + ":fb", [self.shape(t, f, **kw) for f in self.fib], COL["rose_hi"], 0.9, op * fib_op, z)
    for i, P in enumerate(self.cor if cor_op > 0.01 else []):
        s = sub_frac(P, cor_off, max(cor_off + 1e-3, cor_grow))
        if s is None or len(s) < 3: continue
        tail = 1 - sstep((cor_off - 0.75) / 0.25)
        glow(cv, f"{key}:c{i}", self.shape(t, s, **kw), COL["gold"], 2.0, op * cor_op * 0.85 * tail, z + 0.1, halo=0.8)


Heart.draw_overlay = _cor_draw
