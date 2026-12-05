"""Formas de onda fisiológicas (ECG DII, PA invasiva, pleth, genérica) e traçado de monitor luminoso:
cabeça brilhante + cauda de fósforo em degradê (sem grade, sem caixa). Todas função pura de t."""
import numpy as np
from .core import COL, mixc
from .geom import sstep
from .glow import glow, glowdots


def ecg(t, hr=72.0, r0=0.3):
    """ECG tipo DII (R=1.0) por soma de gaussianas."""
    per = 60.0 / hr; t = np.asarray(t, float); tau = np.mod(t - r0 + 0.30, per) - 0.30
    g = lambda c, s, a: a * np.exp(-0.5 * ((tau - c) / s) ** 2)
    return (g(-0.165, 0.026, 0.13) + g(-0.028, 0.0075, -0.10) + g(0.0, 0.0095, 1.0) + g(0.026, 0.0095, -0.24)
            + g(0.215, 0.045, 0.28) + g(0.315, 0.06, 0.02))


def abp(t, hr=72.0, r0=0.3, sys=120.0, dia=80.0):
    """PA arterial com incisura dicrótica, upstroke 0,10 s após R. Retorna mmHg."""
    per = 60.0 / hr; t = np.asarray(t, float); u = np.mod(t - r0 - 0.10, per); pp = sys - dia
    up = dia + pp * np.sin(0.5 * np.pi * np.clip(u / 0.14, 0, 1)) ** 1.6
    dn = sys - 0.55 * pp * sstep((u - 0.14) / 0.13)
    notch = sys - 0.55 * pp - 3 * sstep((u - 0.27) / 0.03) + 4 * sstep((u - 0.30) / 0.04)
    L = per - 0.34; k = 2.6; x = u - 0.34
    run = dia + 0.475 * pp * (np.exp(-k * x) - np.exp(-k * L)) / (1 - np.exp(-k * L))
    return np.where(u < 0.14, up, np.where(u < 0.27, dn, np.where(u < 0.34, notch, run)))


def pleth(t, hr=72.0, r0=0.3):
    per = 60.0 / hr; u = np.mod(np.asarray(t, float) - r0 - 0.2, per) / per
    return np.sin(np.pi * np.clip(u / 0.3, 0, 1)) ** 2 * (u < 0.3) + (u >= 0.3) * (0.55 * np.exp(-4 * (u - 0.3)) + 0.1 * np.exp(-60 * (u - 0.42) ** 2))


class Trace:
    """Traçado em movimento: janela de `span` s do sinal f, mapeada em [x0, x0+width] (mundo), altura `height`.
    norm=(vmin, vmax) normaliza o sinal. Cauda em 4 faixas de opacidade decrescente (fósforo)."""
    def __init__(self, f, x0, y0, width, height, norm=(0.0, 1.0), span=3.0, color=None, hi=None, px=2.6):
        self.f, self.x0, self.y0, self.w, self.h, self.norm, self.span = f, x0, y0, width, height, norm, span
        self.color, self.hi, self.px = color or COL["ecg"], hi or COL["ecg_hi"], px

    def points(self, t, n=360):
        ts = np.linspace(t - self.span, t, n); v = (self.f(ts) - self.norm[0]) / (self.norm[1] - self.norm[0])
        return np.c_[self.x0 + (ts - ts[0]) / self.span * self.w, self.y0 + v * self.h]

    def head(self, t):
        return self.points(t, 2)[-1]

    def draw(self, cv, t, op, key, z=10):
        P = self.points(t); k = len(P) // 4
        for i in range(4):                                      # cauda -> cabeça
            seg = P[max(0, i * k - 1):(i + 1) * k + 1 if i < 3 else len(P)]
            a = (0.25 + 0.75 * (i / 3) ** 1.5)
            glow(cv, f"{key}{i}", seg, mixc(COL["ecg"] if self.color is None else self.color, self.hi, i / 6), self.px,
                 op * a, z + i * 0.001)
        glowdots(cv, key + ":hd", P[-1:], 4.0, self.hi, op, z + 0.01)
