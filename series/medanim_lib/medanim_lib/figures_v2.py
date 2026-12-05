"""Figuras v2 (pedido do diretor após bloco 1): silhuetas de LUZ em line art contínuo, nível da silhueta humana do showcase.
PatientSide(origin, scale): paciente deitado em decúbito dorsal visto de lado (face de perfil para cima), contorno contínuo,
  braço, clavícula, esterno e costelas sugeridos; .pt(nome) -> mundo; .draw(cv,t,op,key,z,breath,press).
ArmLine: braço+mão do socorrista em contorno contínuo (toque no ombro). Hands: mãos ENTRELAÇADAS sobre o esterno (compressão).
BustLine(center,s,seed,color): busto (ombros, pescoço, cabeça com perfil 3/4 variado) em UM traço contínuo."""
import numpy as np
from .core import COL, BG, mixc
from .geom import spline, sstep, TAU, normals, rot, arclen, sub_frac, blob
from .glow import glow, glowdots

# contorno lateral (x: cabeça -4.6 -> pés 4.5; y: 0 = maca). Anterior (topo) e depois posterior (dorso), fechado.
BODY = [(-4.52, 0.30), (-4.55, 0.62), (-4.38, 0.92), (-4.12, 1.04), (-3.96, 1.03), (-3.92, 1.06), (-3.85, 1.12), (-3.80, 1.04),
        (-3.73, 1.00), (-3.69, 0.96), (-3.66, 0.98), (-3.60, 0.91), (-3.50, 0.88), (-3.34, 0.66), (-3.05, 0.60), (-2.78, 0.70),
        (-2.45, 0.90), (-2.0, 1.00), (-1.55, 1.02), (-1.05, 0.90), (-0.55, 0.80), (0.0, 0.79), (0.5, 0.78), (0.95, 0.74),
        (1.6, 0.63), (2.2, 0.56), (2.55, 0.58), (2.9, 0.50), (3.5, 0.40), (3.98, 0.31), (4.12, 0.48), (4.25, 0.70), (4.38, 0.84),
        (4.50, 0.80), (4.50, 0.52), (4.44, 0.18), (4.30, 0.04), (3.9, 0.02), (3.1, 0.07), (2.5, 0.03), (1.6, 0.04), (0.7, 0.0),
        (-0.4, 0.04), (-1.4, 0.03), (-2.4, 0.06), (-3.0, 0.10), (-3.35, 0.20), (-3.9, 0.17), (-4.3, 0.17)]
ARM = [(-2.55, 0.62), (-2.0, 0.55), (-1.25, 0.47), (-0.6, 0.47), (0.1, 0.52), (0.55, 0.53), (0.82, 0.49)]
ARM_LO = [(0.82, 0.40), (0.5, 0.40), (0.0, 0.38), (-0.6, 0.33), (-1.25, 0.32), (-2.0, 0.36), (-2.5, 0.42)]
EAR = [(-4.18, 0.62), (-4.08, 0.70), (-4.02, 0.62), (-4.08, 0.52), (-4.16, 0.54)]
EYE = [(-3.98, 0.98), (-3.92, 0.965), (-3.86, 0.98)]
CLAV = [(-2.82, 0.62), (-2.55, 0.70), (-2.3, 0.74)]
STERNUM = [(-2.72, 0.70), (-2.3, 0.88), (-1.85, 0.96), (-1.42, 0.95)]
RIBS = [[(-2.35 + 0.33 * k, 0.86 - 0.02 * k), (-2.25 + 0.33 * k, 0.55), (-2.05 + 0.33 * k, 0.2)] for k in range(4)]
TABLE = [(-5.2, -0.06), (5.2, -0.06)]


class PatientSide:
    def __init__(self, origin=(0, 0), scale=1.0):
        self.O = np.asarray(origin, float); self.s = scale
        self.body = spline(BODY, 520, closed=True); self.arm = spline(ARM + ARM_LO, 200)
        self.ear = spline(EAR, 40); self.eye = spline(EYE, 12); self.clav = spline(CLAV, 30); self.st = spline(STERNUM, 50)
        self.ribs = [spline(r, 30) for r in RIBS]; self.table = np.array(TABLE)
        self.car = np.array([(-3.30, 0.42), (-3.12, 0.40), (-2.95, 0.44), (-2.82, 0.50)])

    def W(self, P):
        return self.O + self.s * np.asarray(P, float)

    def pt(self, k):
        d = dict(shoulder_r=(-2.55, 0.80), neck=(-3.12, 0.50), carotid=(-3.1, 0.42), chest=(-1.9, 1.0), sternum_lo=(-1.55, 1.0),
                 head=(-4.0, 0.7), feet=(4.4, 0.6), groin=(0.95, 0.62), face=(-3.8, 1.15), belly=(-0.3, 0.8))
        return self.W(d[k])

    def _bend(self, P, breath, press):
        """Tórax sobe com a respiração e afunda (até ~0,12 un.) na compressão sobre o terço inferior do esterno."""
        P = np.asarray(P, float).copy(); x = P[:, 0]; w = np.exp(-((x + 1.75) / 0.75) ** 2) * (P[:, 1] > 0.3)
        P[:, 1] += (0.035 * breath - 0.13 * press) * w; return P

    def draw(self, cv, t, op, key="pt", z=20, breath=0.0, press=0.0, col=None, detail=1.0):
        if op <= 0.004: return
        col = col or COL["teal"]; rim = mixc(col, "#FFFFFF", 0.2); B = lambda P: self.W(self._bend(P, breath, press))
        glow(cv, key + "tb", self.W(self.table), mixc(col, BG, 0.6), 1.0, op * 0.35, z - 1, halo=0.3)
        body = B(self.body)
        cv.fill(key + "f", body, mixc(col, BG, 0.86), op * 0.95, z, grad=[mixc(col, BG, 0.93), mixc(col, BG, 0.80)])
        glow(cv, key + "r", body, rim, 2.2, op, z + 0.02, closed=True, halo=1.0)
        glow(cv, key + "a", B(self.arm), rim, 1.5, op * 0.75, z + 0.03, halo=0.5)
        cv.multistroke(key + "fc", [B(self.ear), B(self.eye)], rim, 1.2, op * 0.6, z + 0.03)
        if detail > 0.01:
            cv.multistroke(key + "rb", [B(r) for r in self.ribs] + [B(self.clav)], rim, 1.0, op * 0.22 * detail, z + 0.025)
            glow(cv, key + "st", B(self.st), COL["gold"], 1.4, op * 0.45 * detail, z + 0.026, halo=0.6)


def _outline_arm(path, w0, w1):
    """Contorno contínuo (ida por um lado, volta pelo outro) de um membro afunilado: traço único, aberto na base."""
    c = spline(path, 80); s = arclen(c); u = s / s[-1]; hw = w0 + (w1 - w0) * u; _, N = normals(c)
    return np.vstack([c + N * hw[:, None], (c - N * hw[:, None])[::-1]])


class ArmLine:
    """Braço + mão do socorrista em line art contínuo, entrando de fora do quadro até tocar `tip`."""
    def draw(self, cv, t, op, tip, ang=-np.pi / 2, s=1.0, key="arm", z=30, col=None):
        if op <= 0.004: return
        col = col or COL["gold"]; R = lambda P: np.asarray(tip) + s * rot(np.asarray(P, float), ang)
        arm = _outline_arm([(-6.0, 0.0), (-2.6, 0.08), (-1.4, 0.06), (-0.55, 0.0)], 0.25, 0.17)
        hand = spline([(-0.55, 0.17), (-0.2, 0.22), (0.12, 0.20), (0.30, 0.12), (0.34, 0.0), (0.28, -0.10), (0.05, -0.17),
                       (-0.25, -0.20), (-0.55, -0.17)], 80)
        fing = [spline([(-0.05, y), (0.18, y * 0.9 + 0.01)], 8) for y in (-0.09, 0.0, 0.09)]
        cv.fill(key + "f", R(np.vstack([arm, hand])), mixc(col, BG, 0.85), op * 0.9, z)
        glow(cv, key + "a", R(arm), col, 1.8, op, z + 0.01, halo=0.8); glow(cv, key + "h", R(hand), col, 1.8, op, z + 0.01, halo=0.8)
        cv.multistroke(key + "fg", [R(f) for f in fing], col, 1.0, op * 0.6, z + 0.02)


class Hands:
    """Mãos entrelaçadas sobre o esterno, braços estendidos verticais (vista lateral): contorno contínuo em line art."""
    def draw(self, cv, t, op, base, s=1.0, key="hands", z=31, col=None, press=0.0):
        if op <= 0.004: return
        col = col or COL["gold"]; b = np.asarray(base) + [0, -0.13 * press * s]; W = lambda P: b + s * np.asarray(P, float)
        arms = [_outline_arm([(dx, 6.0), (dx + 0.03, 2.6), (dx, 0.42)], 0.20, 0.16) for dx in (-0.06, 0.10)]
        hand = spline([(-0.38, 0.05), (-0.42, 0.22), (-0.25, 0.42), (0.05, 0.48), (0.32, 0.40), (0.42, 0.22), (0.36, 0.04),
                       (0.10, -0.02), (-0.15, -0.02)], 90, closed=True)
        lace = [spline([(-0.30 + 0.13 * k, 0.12), (-0.24 + 0.13 * k, 0.30), (-0.16 + 0.13 * k, 0.38)], 10) for k in range(5)]
        cv.fill(key + "f", W(hand), mixc(col, BG, 0.82), op * 0.95, z + 0.02)
        for i, a in enumerate(arms):
            cv.fill(f"{key}af{i}", W(a), mixc(col, BG, 0.88), op * 0.9, z - 0.01 * i)
            glow(cv, f"{key}a{i}", W(a), col, 1.6, op * (0.9 - 0.25 * i), z + 0.01 - 0.01 * i, halo=0.6)
        glow(cv, key + "h", W(hand), col, 1.8, op, z + 0.03, closed=True, halo=0.9)
        cv.multistroke(key + "l", [W(l) for l in lace], col, 1.0, op * 0.6, z + 0.04)
        if press > 0.05: glowdots(cv, key + "p", [b + [0, 0.0]], 4.5, COL["gold_hi"], op * press * 0.8, z + 0.05)


class BustLine:
    """Busto em UM traço contínuo: ombro E -> pescoço -> cabeça (perfil 3/4 com nariz/queixo, cabelo variado) -> pescoço -> ombro D."""
    def __init__(self, center, s=1.0, seed=0, color=None, facing=1):
        r = np.random.default_rng(seed); self.c = np.asarray(center, float); self.s = s; self.col = color or COL["teal"]; f = facing
        sw = r.uniform(0.85, 1.05); hh = r.uniform(0.40, 0.46); hw = r.uniform(0.30, 0.35); hair = r.uniform(0.03, 0.10)
        th = np.linspace(-np.pi / 2 - 0.55, 3 * np.pi / 2 - 0.55 + 0.0, 70)       # cabeça aberta embaixo (pescoço)
        rr = 1 + hair * np.sin(3 * th + seed) * (np.sin(th) > 0.2)
        hx, hy = hw * rr * np.cos(th), hh * rr * np.sin(th) + 0.66
        nose = np.exp(-((th - (0.0 if f > 0 else np.pi)) / 0.18) ** 2) * 0.07         # nariz em 3/4
        hx = hx + f * nose
        head = np.c_[hx, hy][::-1] if f > 0 else np.c_[hx, hy]
        L = [(-sw, -0.55), (-sw * 0.97, -0.18), (-sw * 0.7, 0.04), (-0.32, 0.12), (-0.15, 0.22)]
        Rr = [(0.15, 0.22), (0.32, 0.12), (sw * 0.7, 0.04), (sw * 0.97, -0.18), (sw, -0.55)]
        self.path = np.vstack([spline(L, 40), head[np.argsort(-np.arctan2(head[:, 1] - 0.66, head[:, 0]))] if False else head, spline(Rr, 40)])
        self.path = spline(self.path[::2], 220, s=0.0005)

    def draw(self, cv, t, op, light=1.0, key="bust", z=30, col=None):
        if op <= 0.004: return
        col = col or self.col; P = self.c + self.s * (self.path + [0, 0.02 * np.sin(0.9 * t + self.c[0])])
        cv.fill(key + "f", P, mixc(col, BG, 0.88), op * 0.9, z)
        glow(cv, key + "r", P, mixc(mixc(col, BG, 0.55), mixc(col, "#FFFFFF", 0.25), light), 1.3 + 1.3 * light, op, z + 0.01,
             halo=0.3 + 0.9 * light)

    def anchor(self, which="head"):
        return self.c + self.s * np.array([0, 0.66 if which == "head" else 0.0])
