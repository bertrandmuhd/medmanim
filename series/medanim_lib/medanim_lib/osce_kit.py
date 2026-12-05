"""Kit OSCE (novo arquivo, E01): Monitor-luz, pás custom, Órbita de 2 min com portal, maré de perfusão, termômetro.
Tudo traço de luz sem moldura (bíblia v0.7) e função pura de t.
Monitor(x0,y0,w,h,span).draw(cv,t,op,key,mode_fn,z): mode_fn(t)->dict de pesos {'fv','cpr','sinus','flat'} (morph contínuo).
paddle(center, ang, s) -> contorno; Orbit().draw(cv,t,op,c,rx,ry,phase,key,z,trail); mare(u) curva 0..1; thermometer(c,s)."""
import numpy as np
from .core import COL, BG, mixc
from .geom import spline, sstep, TAU, rot, blob, normals
from .glow import glow, glowdots
from .waves import ecg as _ecg

_rng = np.random.default_rng(7); _NZ = _rng.normal(0, 0.12, 6000)


def fv_sig(s):
    """FV didática: soma de senoides 4–9 Hz + ruído + amplitude oscilante (mesma do cold open)."""
    v = (0.55 * np.sin(TAU * 4.3 * s * 0.42 + 0.4) + 0.42 * np.sin(TAU * 6.1 * s * 0.42 + 1.9) + 0.30 * np.sin(TAU * 8.7 * s * 0.42 + 0.7)
         + 0.16 * np.sin(TAU * 5.2 * s * 0.42 + 2.8 * np.sin(1.3 * s)))
    amp = 0.55 + 0.45 * np.sin(TAU * 0.19 * s + 0.6) ** 2
    return (v + np.interp(s % 60, np.linspace(0, 60, 6000), _NZ)) * amp * 0.75


def cpr_sig(s, bpm=110):
    """Artefato de compressão: oscilação regular a 110/min (onda assimétrica)."""
    ph = (s * bpm / 60) % 1; return 0.75 * (np.exp(-((ph - 0.18) / 0.09) ** 2) - 0.35 * np.exp(-((ph - 0.55) / 0.18) ** 2))


def sinus_sig(s, hr=78):
    return 1.15 * (_ecg(s, hr=hr) - 0.1)


def flat_sig(s):
    return 0.04 * np.sin(0.7 * s) + 0.02 * np.sin(2.3 * s + 1)


SIG = dict(fv=fv_sig, cpr=cpr_sig, sinus=sinus_sig, flat=flat_sig)


class Monitor:
    def __init__(self, x0, y0, w, h, span=3.0, color=None):
        self.x0, self.y0, self.w, self.h, self.span = x0, y0, w, h, span; self.col = color or COL["ecg"]

    def points(self, t, mode_fn, n=300):
        s = np.linspace(t - self.span, t, n); y = np.zeros(n)
        for k, wgt in mode_fn(t).items():
            if wgt > 1e-3: y = y + wgt * SIG[k](s)
        return np.c_[self.x0 + np.linspace(0, self.w, n), self.y0 + self.h * 0.5 * y]

    def head(self, t, mode_fn):
        return self.points(t, mode_fn, 8)[-1]

    def draw(self, cv, t, op, key, mode_fn, z=40, color=None):
        if op <= 0.004: return
        P = self.points(t, mode_fn); col = color or self.col; n = len(P)
        for i, (a, b, o) in enumerate([(0, 0.4, 0.25), (0.38, 0.75, 0.55), (0.73, 1.0, 1.0)]):   # cauda de fósforo
            glow(cv, f"{key}{i}", P[int(a * (n - 1)):int(b * (n - 1)) + 1], col, 2.2, op * o, z, halo=1.0)
        glowdots(cv, key + "h", P[-1:], 3.6, mixc(col, "#FFFFFF", 0.5), op, z + 0.01)


def paddle(center, ang=0.0, s=1.0):
    """Pá do desfibrilador em silhueta orgânica (placa em lente + pescoço + empunhadura afunilada) — contorno único."""
    P = [(-0.42, 0.0), (-0.40, 0.10), (-0.20, 0.16), (-0.08, 0.17), (-0.06, 0.30), (-0.07, 0.55), (-0.05, 0.78), (0.0, 0.84),
         (0.05, 0.78), (0.07, 0.55), (0.06, 0.30), (0.08, 0.17), (0.20, 0.16), (0.40, 0.10), (0.42, 0.0), (0.30, -0.03), (-0.30, -0.03)]
    return np.asarray(center) + s * rot(spline(P, 160, closed=True), ang)


class Orbit:
    """Órbita de 2 min: trilha irregular em volta do tórax, portal (costura vertical de luz no topo) e cometa com cauda."""
    def path(self, c, rx, ry, t, n=240):
        th = np.linspace(0, TAU, n); r = 1 + 0.03 * np.sin(3 * th + 0.4 * t) + 0.015 * np.sin(7 * th - 0.6 * t)
        return np.c_[c[0] + rx * r * np.sin(th), c[1] + ry * r * np.cos(th)]

    def draw(self, cv, t, op, c, rx, ry, phase, key="orb", z=44, trail=0.18, col=None):
        if op <= 0.004: return
        col = col or COL["violet"]; P = self.path(c, rx, ry, t)
        glow(cv, key + "t", P[4:-4], mixc(col, BG, 0.45), 1.0, op * 0.45, z, halo=0.4)
        top = P[0]; seam = np.c_[np.full(12, top[0]) + 0.01 * np.sin(np.linspace(0, 6, 12) + 3 * t), top[1] + np.linspace(-0.22, 0.22, 12)]
        glow(cv, key + "p", seam, COL["gold_hi"], 1.8, op * 0.9, z + 0.01, halo=1.2)              # portal
        n = len(P); i1 = int(phase % 1 * (n - 1)); i0 = max(0, i1 - int(trail * n))
        if i1 - i0 > 2:
            glow(cv, key + "c", P[i0:i1 + 1], col, 2.4, op, z + 0.02, halo=1.2)
        glowdots(cv, key + "h", P[i1:i1 + 1], 4.0, mixc(col, "#FFFFFF", 0.5), op, z + 0.03)


def mare(u, pause=(0.55, 0.62)):
    """Maré de perfusão (0..1 em fração do tempo): sobe em degraus, despenca na pausa, reconstrói devagar."""
    u = np.asarray(u, float); step = np.floor(u * 22) / 22; base = 1 - np.exp(-3.2 * step / 0.5)
    drop = (u > pause[0]); rec = np.clip((u - pause[1]) / 0.38, 0, 1)
    v = np.where(drop, np.where(u < pause[1], base * (1 - sstep((u - pause[0]) / (pause[1] - pause[0])) * 0.85),
                                0.15 + (1 - np.exp(-3.2 * np.floor(rec * 10) / 10 / 0.6)) * 0.75), base)
    return v + 0.02 * np.sin(u * 22 * TAU)


def thermometer(c, s=1.0):
    """Termômetro em silhueta custom: bulbo orgânico + haste afunilada (contorno único) e coluna interna."""
    out = [(-0.09, 0.15), (-0.07, 1.0), (-0.05, 1.12), (0.0, 1.16), (0.05, 1.12), (0.07, 1.0), (0.09, 0.15), (0.17, 0.05),
           (0.21, -0.1), (0.17, -0.25), (0.0, -0.32), (-0.17, -0.25), (-0.21, -0.1), (-0.17, 0.05)]
    col = [(0.0, -0.12), (0.0, 0.75)]
    return np.asarray(c) + s * spline(out, 140, closed=True), np.asarray(c) + s * np.array(col)
