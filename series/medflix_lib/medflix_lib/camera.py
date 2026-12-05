"""Câmera contínua: keyframes (t, cx, cy, largura) interpolados por spline cúbica C2 em (x, y, log w),
com micro-deriva "handheld" proporcional ao zoom (nada parado > 2,5 s) e helper de visibilidade por zoom."""
import numpy as np
from scipy.interpolate import CubicSpline
from .core import FW
from .geom import sstep


class CameraPath:
    def __init__(self, keys, drift=0.0025, bc="clamped"):
        """keys: [(t, cx, cy, w), ...] (w = largura do quadro em unidades de mundo). bc='clamped' -> velocidade 0 nos extremos."""
        k = np.array(sorted(keys), float); self.t = k[:, 0]
        self.sp = CubicSpline(self.t, np.c_[k[:, 1], k[:, 2], np.log(k[:, 3])], bc_type=bc); self.drift = drift

    def __call__(self, t):
        tt = float(np.clip(t, self.t[0], self.t[-1])); x, y, lw = self.sp(tt); w = float(np.exp(lw))
        c = np.array([x, y]) + w * self.drift * np.array([np.sin(0.71 * t + 0.3) + 0.5 * np.sin(1.33 * t),
                                                           np.cos(0.57 * t) + 0.4 * np.sin(1.1 * t + 1)])
        return c, w

    def speed_report(self, fps=30):
        """Diagnóstico: maior trecho (s) com movimento de câmera < 0.2 px/frame (1080p), ignorando a deriva."""
        ts = np.arange(self.t[0], self.t[-1], 1 / fps); v = self.sp(ts)
        d = np.hypot(*np.diff(v[:, :2], axis=0).T) / np.exp(v[1:, 2]) * 1920 + np.abs(np.diff(v[:, 2])) * 1920
        slow = d < 0.2; best = run = 0
        for s in slow:
            run = run + 1 if s else 0; best = max(best, run)
        return best / fps


def wvis(w, a, b, c, d):
    """Visibilidade por largura de câmera (espaço log): entra em [a,b] crescendo w, sai em [c,d]."""
    lw = np.log(w)
    i = 1.0 if a is None else sstep((lw - np.log(a)) / (np.log(b) - np.log(a)))
    o = 1.0 if c is None else 1 - sstep((lw - np.log(c)) / (np.log(d) - np.log(c)))
    return float(i * o)
