"""Figuras humanas em line art de luz (bíblia v0.7: silhuetas custom, rim light, sem primitivas). Novo arquivo (E01).
Patient(origin, scale, squash): paciente em decúbito dorsal visto de cima em 3/4 (cabeça à esquerda). .draw(cv,t,op,key,z,breath)
  .pt(nome) -> pontos de referência no mundo: 'shoulder_r','shoulder_l','neck','carotid','chest','sternum_lo','feet','head'.
Hand(): mão do socorrista (antebraço que entra do quadro). Bust(center, s, seed, color): busto frontal (cabeça+ombros) variado."""
import numpy as np
from .core import COL, BG, mixc
from .geom import spline, blob, sstep, TAU, normals, ribbon, rot, arclen
from .glow import glow, rim_fill


def limb(ctrl, h0, h1, n=80):
    c = spline(ctrl, n); s = arclen(c); u = s / s[-1]; hw = h0 + (h1 - h0) * u
    d0 = np.clip((h0 - s) / h0, 0, 1); d1 = np.clip((s - (s[-1] - h1)) / h1, 0, 1)
    hw = hw * np.sqrt(1 - d0 ** 2) * np.sqrt(1 - d1 ** 2)                 # calotas redondas, nunca ponta chata
    return ribbon(c, np.maximum(hw, 1e-4)), c


TORSO = [(-2.86, 0.22), (-2.72, 0.74), (-2.45, 0.93), (-1.9, 0.90), (-1.2, 0.76), (-0.6, 0.64), (0.0, 0.70), (0.32, 0.70),
         (0.50, 0.38), (0.54, 0.0), (0.50, -0.38), (0.32, -0.70), (0.0, -0.70), (-0.6, -0.64), (-1.2, -0.76), (-1.9, -0.90),
         (-2.45, -0.93), (-2.72, -0.74), (-2.86, -0.22)]


class Patient:
    def __init__(self, origin=(0, 0), scale=1.0, squash=0.78, shear=0.10):
        self.O = np.asarray(origin, float); self.s = scale; self.q, self.sh = squash, shear
        self.torso = spline(TORSO, 220, closed=True)
        self.head = blob((-3.62, 0.0), 0.48, 0.40, 0.0, 0.05, 7, 120)
        self.hair = blob((-3.78, 0.0), 0.36, 0.38, 0.0, 0.09, 9, 90)
        self.neck, _ = limb([(-3.25, 0.0), (-3.02, 0.0), (-2.80, 0.0)], 0.21, 0.24)
        self.arms = [limb([(-2.45, sg * 0.86), (-1.6, sg * 1.02), (-0.7, sg * 1.06), (0.35, sg * 1.0)], 0.19, 0.12)[0] for sg in (1, -1)]
        self.hands = [blob((0.48, sg * 1.0), 0.17, 0.11, 0.1 * sg, 0.12, 3 + (sg > 0), 60) for sg in (1, -1)]
        self.legs = [limb([(0.25, sg * 0.36), (1.4, sg * 0.40), (2.6, sg * 0.40), (4.05, sg * 0.34)], 0.33, 0.13)[0] for sg in (1, -1)]
        self.feet = [blob((4.18, sg * 0.36), 0.14, 0.18, 0.2 * sg, 0.12, 5 + (sg > 0), 60) for sg in (1, -1)]
        self.clav = [spline([(-2.62, sg * 0.18), (-2.55, sg * 0.45), (-2.52, sg * 0.70)], 30) for sg in (1, -1)]
        self.sternum = spline([(-2.55, 0.0), (-2.0, 0.0), (-1.45, 0.0)], 40)
        self.ribs = [spline([(-2.2 + 0.28 * k, sg * 0.08), (-2.1 + 0.28 * k, sg * 0.45), (-1.85 + 0.28 * k, sg * 0.72)], 30)
                     for k in range(3) for sg in (1, -1)]
        self.carotid_c = np.array([(-2.84, 0.15), (-3.0, 0.16), (-3.18, 0.19), (-3.3, 0.23)])

    def W(self, P):
        P = np.asarray(P, float); x = P[..., 0]; y = P[..., 1] * self.q
        return self.O + self.s * np.stack([x + self.sh * y, y], -1)

    def pt(self, k):
        d = dict(shoulder_r=(-2.5, 0.80), shoulder_l=(-2.5, -0.80), neck=(-3.02, 0.12), carotid=(-3.02, 0.16), chest=(-2.0, 0.0),
                 sternum_lo=(-1.6, 0.0), feet=(4.6, 0.0), head=(-3.62, 0.0), belly=(-0.6, 0.0))
        return self.W(d[k])

    def draw(self, cv, t, op, key="pt", z=20, breath=0.0, col=None, detail=1.0):
        if op <= 0.004: return
        col = col or COL["teal"]; base = mixc(col, BG, 0.78); rim = mixc(col, "#FFFFFF", 0.15)
        b = 1 + 0.02 * breath
        for i, L in enumerate(self.legs): rim_fill(cv, f"{key}lg{i}", self.W(L), base, rim, op, z - 0.3, rim_px=1.8, halo=0.5)
        for i, F in enumerate(self.feet): rim_fill(cv, f"{key}ft{i}", self.W(F), base, rim, op, z - 0.25, rim_px=1.6, halo=0.5)
        for i, A in enumerate(self.arms): rim_fill(cv, f"{key}ar{i}", self.W(A), base, rim, op, z - 0.2, rim_px=1.8, halo=0.5)
        for i, Hh in enumerate(self.hands): rim_fill(cv, f"{key}hd{i}", self.W(Hh), base, rim, op, z - 0.15, rim_px=1.6, halo=0.5)
        T = self.torso.copy(); cx = -1.4; T[:, 1] = T[:, 1] * (1 + (b - 1) * sstep((T[:, 0] + 3) / 2))
        rim_fill(cv, key + "to", self.W(T), base, rim, op, z, rim_px=2.0, halo=0.6)
        rim_fill(cv, key + "nk", self.W(self.neck), base, rim, op, z - 0.05, rim_px=1.8, halo=0.5)
        rim_fill(cv, key + "he", self.W(self.head), base, rim, op, z + 0.1, rim_px=2.0, halo=0.6)
        cv.fill(key + "hr", self.W(self.hair), mixc(col, BG, 0.88), op * 0.95, z + 0.105)
        if detail > 0.01:                                                   # anatomia de superfície tênue (clavículas, esterno, costelas)
            cv.multistroke(key + "an", [self.W(c) for c in self.clav + self.ribs], rim, 1.0, op * 0.18 * detail, z + 0.2)
            glow(cv, key + "st", self.W(self.sternum), COL["gold"], 1.3, op * 0.35 * detail, z + 0.21, halo=0.5)


class Hand:
    """Mão do socorrista: antebraço afunilado que entra de fora do quadro + palma + 4 dedos (cápsulas afuniladas)."""
    def __init__(self, seed=0):
        self.seed = seed

    def draw(self, cv, t, op, tip, ang, s=1.0, key="hand", z=30, col=None, press=0.0):
        if op <= 0.004: return
        col = col or COL["gold"]; base = mixc(col, BG, 0.75); rim = mixc(col, "#FFFFFF", 0.2)
        R = lambda P: np.asarray(tip) + s * rot(np.asarray(P, float), ang)
        arm, _ = limb([(-2.6, 0.0), (-1.7, 0.04), (-0.75, 0.0)], 0.24, 0.20)
        palm = blob((-0.42, 0.0), 0.42, 0.30 * (1 - 0.15 * press), 0.0, 0.07, 3, 80)
        fingers = [limb([(-0.2, y), (0.12, y * 1.05), (0.42 - 0.08 * abs(k - 1.5), y * 1.1)], 0.075, 0.055)[0]
                   for k, y in enumerate((-0.2, -0.07, 0.07, 0.19))]
        rim_fill(cv, key + "a", R(arm), base, rim, op, z, rim_px=1.8, halo=0.5)
        for i, F in enumerate(fingers): rim_fill(cv, f"{key}f{i}", R(F), base, rim, op, z + 0.02, rim_px=1.4, halo=0.4)
        rim_fill(cv, key + "p", R(palm), base, rim, op, z + 0.03, rim_px=1.8, halo=0.5)


class Bust:
    """Busto frontal em line art (cabeça + pescoço + ombros), proporções variadas por seed. 'Acende' com light 0..1."""
    def __init__(self, center, s=1.0, seed=0, color=None):
        r = np.random.default_rng(seed); self.c = np.asarray(center, float); self.s = s; self.col = color or COL["teal"]
        hw, hh = r.uniform(0.30, 0.37), r.uniform(0.38, 0.45); sw = r.uniform(0.85, 1.05)
        self.head = blob((0, 0.62), hw, hh, r.uniform(-0.08, 0.08), 0.05, seed + 11, 100)
        hair_y = 0.62 + hh * r.uniform(0.15, 0.4)
        self.hair = blob((0, hair_y), hw * r.uniform(0.95, 1.12), hh * r.uniform(0.55, 0.8), 0, 0.12, seed + 23, 80)
        self.body = spline([(-sw, -0.55), (-sw * 0.95, -0.15), (-sw * 0.65, 0.05), (-0.16, 0.16), (-0.13, 0.28), (0.13, 0.28),
                            (0.16, 0.16), (sw * 0.65, 0.05), (sw * 0.95, -0.15), (sw, -0.55), (0, -0.62)], 160, closed=True)

    def draw(self, cv, t, op, light=1.0, key="bust", z=30, col=None):
        if op <= 0.004: return
        col = col or self.col; ph = 0.02 * np.sin(0.9 * t + self.c[0])
        W = lambda P: self.c + self.s * (np.asarray(P, float) + [0, ph])
        base = mixc(col, BG, 0.80 - 0.15 * light); rim = mixc(mixc(col, BG, 0.6), mixc(col, "#FFFFFF", 0.25), light)
        rim_fill(cv, key + "b", W(self.body), base, rim, op, z, rim_px=1.4 + 1.2 * light, halo=0.3 + 0.9 * light)
        rim_fill(cv, key + "h", W(self.head), base, rim, op, z + 0.05, rim_px=1.4 + 1.2 * light, halo=0.3 + 0.9 * light)
        cv.fill(key + "hr", W(self.hair), mixc(col, BG, 0.9), op * 0.9, z + 0.055)

    def anchor(self, which="head"):
        return self.c + self.s * np.array([0, 0.62 if which == "head" else 0.0])
