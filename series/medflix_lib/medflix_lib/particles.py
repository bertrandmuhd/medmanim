"""Partículas de luz determinísticas (função pura de t): poeira em paralaxe, fluxo ao longo de um path, órbitas.
Defeito 9: contagem moderada, núcleo nunca #FFFFFF, cintilação lenta (sem estouro/piscar)."""
import numpy as np
from .core import COL
from .geom import arclen, normals, TAU
from .glow import glowdots


class Dust:
    """Poeira ambiente em 3 camadas de profundidade (paralaxe relativa à câmera). Garante movimento ambiente."""
    def __init__(self, n=90, seed=3, span=(18.0, 11.0)):
        r = np.random.default_rng(seed); self.p = r.uniform(-0.5, 0.5, (n, 2)) * span; self.span = np.array(span)
        self.depth = r.choice([0.25, 0.5, 0.8], n); self.ph = r.uniform(0, TAU, n); self.v = r.normal(0, 0.05, (n, 2))

    def draw(self, cv, t, op=1.0, key="dust", color=None, z=-5):
        """Espaço de tela com paralaxe: camadas próximas (d alto) deslizam mais com a câmera."""
        P = self.p + self.v * t + 0.15 * np.c_[np.sin(0.3 * t + self.ph), np.cos(0.23 * t + self.ph)]
        for k, d in enumerate([0.25, 0.5, 0.8]):
            m = self.depth == d
            S = P[m] - cv.c * d * 0.6
            S = (S + self.span / 2) % self.span - self.span / 2          # embrulha: campo infinito
            tw = 0.75 + 0.25 * np.sin(0.8 * t + k)                         # cintilação lenta, sem piscar
            glowdots(cv, f"{key}{k}", cv.to_world(S), 1.0 + 1.4 * d, color or COL["mote"],
                     op * (0.22 + 0.35 * d) * tw, z + d)


class PathFlow:
    """N partículas que correm ao longo de um path (vaso), com espalhamento lateral dentro da luz do vaso."""
    def __init__(self, path, hw, n=60, speed=1.2, seed=5):
        r = np.random.default_rng(seed); self.P = np.asarray(path, float); self.s = arclen(self.P); self.L = self.s[-1]
        _, self.N = normals(self.P); self.hw = np.broadcast_to(np.asarray(hw, float), (len(self.P),))
        self.u0 = r.uniform(0, 1, n); self.off = r.uniform(-0.75, 0.75, n); self.v = speed * r.uniform(0.8, 1.2, n)

    def pos(self, t):
        u = (self.u0 * self.L + self.v * t) % self.L
        x = np.interp(u, self.s, self.P[:, 0]); y = np.interp(u, self.s, self.P[:, 1])
        nx = np.interp(u, self.s, self.N[:, 0]); ny = np.interp(u, self.s, self.N[:, 1]); h = np.interp(u, self.s, self.hw)
        return np.c_[x + nx * h * self.off, y + ny * h * self.off], u / self.L

    def draw(self, cv, t, op, key, color, z, rpx=2.0, trail=0.12):
        p, f = self.pos(t); q, _ = self.pos(t - trail)
        fade = np.clip(np.minimum(f, 1 - f) / 0.06, 0, 1)        # nascem/morrem suavemente nas pontas do path
        ok = fade > 0.05; good = np.hypot(*(p - q).T) < self.L * 0.3
        m = ok & good
        cv.streaks(key + ":t", q[m], p[m], color, rpx * 1.1, op * 0.35, z - 0.01)
        glowdots(cv, key, p[ok], rpx, color, op, z)


def orbit(cv, key, center, t, n=8, r=(0.5, 0.9), speed=0.6, rpx=2.2, color=None, op=1.0, z=40, seed=2):
    """Moléculas orbitando um alvo (ex.: O₂ ao redor de mitocôndria), raios/fases variadas."""
    g = np.random.default_rng(seed); R = g.uniform(*r, n); ph = g.uniform(0, TAU, n); ecc = g.uniform(0.55, 0.9, n)
    a = ph + speed * t * g.uniform(0.7, 1.3, n)
    P = np.asarray(center) + np.c_[R * np.cos(a), R * ecc * np.sin(a)]
    glowdots(cv, key, P, rpx, color or COL["o2"], op, z)
