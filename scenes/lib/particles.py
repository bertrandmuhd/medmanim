"""Deterministic, time-parameterised particle trajectories (for diffusion, ion flux, binding).
A Track maps global time t -> position (and opacity). Particles are ordinary Manim Dots whose
updater reads self.tclock, so scenes stay deterministic, seekable and section-skippable.
"""
import numpy as np
SMOOTH = 0.0   # default gaussian smoothing (in samples) for brownian(); set by the scene style

class Track:
    def __init__(self, p0, t0=0.0):
        self.ts = [t0]; self.ps = [np.array(p0, float)]
        self.op_keys = [(t0, 0.0)]
    @property
    def end(self):
        return self.ps[-1].copy()
    @property
    def t_end(self):
        return self.ts[-1]
    def hold(self, t1):
        self.ts.append(t1); self.ps.append(self.end); return self
    def line(self, p1, t1, rate=None, n=30):
        p0, t0 = self.end, self.t_end
        for i in range(1, n + 1):
            a = i / n; b = rate(a) if rate else a
            self.ts.append(t0 + (t1 - t0) * a); self.ps.append(p0 + (np.array(p1, float) - p0) * b)
        return self
    def via(self, pts, t1, n_per=12):
        """smooth-ish polyline through pts (Catmull-Rom-free: simple linear with many samples)."""
        pts = [self.end] + [np.array(p, float) for p in pts]
        L = np.cumsum([0] + [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)])
        t0 = self.t_end
        for i in range(1, len(pts)):
            for j in range(1, n_per + 1):
                a = (L[i - 1] + (L[i] - L[i - 1]) * j / n_per) / max(L[-1], 1e-9)
                a_s = a * a * (3 - 2 * a) if False else a
                self.ts.append(t0 + (t1 - t0) * a_s)
                self.ps.append(pts[i - 1] + (pts[i] - pts[i - 1]) * j / n_per)
        return self
    def brownian(self, t1, sigma, rng, bounds=None, p_end=None, dt=1 / 30, drift=None, smooth=None):
        """Random walk from current point to t1. If p_end is given: Brownian bridge ending exactly there.
        bounds = (xmin, xmax, ymin, ymax) reflective. sigma in units/sqrt(s)."""
        p0, t0 = self.end, self.t_end
        n = max(2, int(round((t1 - t0) / dt)))
        steps = rng.normal(0, sigma * np.sqrt(dt), size=(n, 2))
        if drift is not None:
            steps += np.array(drift)[None, :] * dt
        W = np.cumsum(steps, axis=0)
        P = p0[None, :2] + W
        sm = SMOOTH if smooth is None else smooth
        if sm and n > 4:   # low-pass the walk -> curved, drifting paths (same random draws, so still deterministic)
            from scipy.ndimage import gaussian_filter1d
            P = gaussian_filter1d(np.vstack([p0[None, :2], P]), sigma=sm, axis=0, mode="nearest")[1:]
            P += (p0[:2] - P[0]) * np.linspace(1, 0, n)[:, None]   # keep continuity at the start
        if p_end is not None:
            a = (np.arange(1, n + 1) / n)[:, None]
            P = P - a * (P[-1] - np.array(p_end)[None, :2])
        if bounds is not None:
            x0, x1, y0, y1 = bounds
            for k, (lo, hi) in enumerate(((x0, x1), (y0, y1))):
                v = P[:, k]
                v = np.where(v < lo, 2 * lo - v, v); v = np.where(v > hi, 2 * hi - v, v)
                P[:, k] = np.clip(v, lo, hi)
            if p_end is not None:
                P[-1] = np.array(p_end)[:2]
        for i in range(n):
            self.ts.append(t0 + (t1 - t0) * (i + 1) / n); self.ps.append(np.array([P[i, 0], P[i, 1], 0.0]))
        return self
    def fade(self, t, op):
        self.op_keys.append((t, op)); self.op_keys.sort(); return self
    # evaluation
    def pos(self, t):
        ts = self.ts
        if t <= ts[0]: return self.ps[0]
        if t >= ts[-1]: return self.ps[-1]
        i = int(np.searchsorted(ts, t)) - 1
        a = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-9)
        return self.ps[i] + (self.ps[i + 1] - self.ps[i]) * a
    def opacity(self, t):
        ks = self.op_keys
        if t <= ks[0][0]: return ks[0][1]
        for (ta, oa), (tb, ob) in zip(ks, ks[1:]):
            if ta <= t <= tb:
                return oa + (ob - oa) * (t - ta) / max(tb - ta, 1e-9)
        return ks[-1][1]

def bind_dot(dot, track, tclock, base_opacity=1.0):
    def upd(m):
        t = tclock.get_value()
        m.move_to(track.pos(t))
        o = track.opacity(t) * base_opacity
        m.set_opacity(o)
    dot.add_updater(upd)
    upd(dot)
    return dot
