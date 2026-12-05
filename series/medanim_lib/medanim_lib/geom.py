"""Geometria orgânica base (curvas customizadas; nada de primitivas Manim). Herdado de showcase_zs/geom.py."""
import numpy as np
from scipy.interpolate import splprep, splev

TAU = 2 * np.pi


def clamp(x, a=0.0, b=1.0):
    return np.minimum(np.maximum(x, a), b)


def sstep(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def sstep5(x):
    x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)


def win(t, a, b, f=sstep):
    return f((t - a) / (b - a))


def band(t, a, b, c, d):
    """0->1 em [a,b], 1->0 em [c,d]."""
    return win(t, a, b) * (1 - win(t, c, d))


def spline(pts, n=200, closed=False, s=0.0):
    pts = np.asarray(pts, float)
    if closed:
        if np.linalg.norm(pts[0] - pts[-1]) > 1e-9:
            pts = np.vstack([pts, pts[0]])
        tck, _ = splprep([pts[:, 0], pts[:, 1]], s=s, per=True, k=3); u = np.linspace(0, 1, n, endpoint=False)
    else:
        tck, _ = splprep([pts[:, 0], pts[:, 1]], s=s, k=min(3, len(pts) - 1)); u = np.linspace(0, 1, n)
    x, y = splev(u, tck)
    return np.c_[x, y]


def arclen(p):
    d = np.diff(p, axis=0); return np.r_[0, np.cumsum(np.hypot(d[:, 0], d[:, 1]))]


def resample(p, n, closed=False):
    p = np.asarray(p, float)
    if closed: p = np.vstack([p, p[:1]])
    s = arclen(p); u = np.linspace(0, s[-1], n + (1 if closed else 0))
    q = np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]
    return q[:-1] if closed else q


def normals(p, closed=False):
    g = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    g = g / (np.hypot(g[:, 0], g[:, 1])[:, None] + 1e-12)
    return g, np.c_[-g[:, 1], g[:, 0]]


def ribbon(c, hw):
    _, N = normals(c); hw = np.broadcast_to(np.asarray(hw, float), (len(c),))
    return np.vstack([c + N * hw[:, None], (c - N * hw[:, None])[::-1]])


def sub_frac(p, f0, f1):
    s = arclen(p); L = s[-1]; a, b = clamp(f0) * L, clamp(f1) * L
    if b - a < 1e-9: return None
    u = np.linspace(a, b, max(3, int(len(p) * (b - a) / L) + 2))
    return np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]


def at_frac(p, f):
    s = arclen(p); u = clamp(f) * s[-1]
    return np.array([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])])


def tangent_at(p, f, eps=0.004):
    a, b = at_frac(p, f - eps), at_frac(p, f + eps); d = b - a
    return d / (np.linalg.norm(d) + 1e-12)


def rot(v, a):
    c, s = np.cos(a), np.sin(a); v = np.asarray(v, float)
    return np.c_[c * v[..., 0] - s * v[..., 1], s * v[..., 0] + c * v[..., 1]]


def blob(center, rx, ry, ang=0.0, wob=0.08, seed=0, n=120, k=5):
    """Contorno fechado orgânico (nunca uma elipse pura): ruído radial de baixa frequência."""
    rng = np.random.default_rng(seed); th = np.linspace(0, TAU, n, endpoint=False); r = 1.0
    for h in range(2, 2 + k):
        r = r + wob / h * rng.uniform(0.4, 1.0) * np.cos(h * th + rng.uniform(0, TAU))
    p = np.c_[rx * r * np.cos(th), ry * r * np.sin(th)]
    return rot(p, ang) + np.asarray(center)


def shrink(poly, d):
    """Desloca um contorno fechado para dentro (d>0) ao longo das normais (feather de máscaras)."""
    c = poly.mean(0); _, N = normals(poly, closed=True)
    sgn = np.sign(np.sum((poly - c) * N, axis=1, keepdims=True)); sgn[sgn == 0] = 1
    return poly - N * sgn * d


def seg_dist(P, A, B):
    """Distância mínima de pontos P (n,2) ao segmento AB."""
    AB = B - A; t = np.clip(((P - A) @ AB) / (AB @ AB + 1e-12), 0, 1)
    return np.hypot(*(P - (A + t[:, None] * AB)).T)
