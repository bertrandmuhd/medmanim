#!/usr/bin/env python3
"""Programmatic, subtle sound design (numpy/scipy). All sounds are synthesized here — no samples,
no licensing issues. Each generator returns mono float32 @ 48 kHz, peak-normalised to -6 dBFS
before per-event gain. `render_library()` writes audio/sfx/<name>.wav for auditing.

Design rules (see skill references/sound-design.md): low level, soft attacks, no sound on every
movement, energy below/around the voice formants is kept low (high-passed / low-passed beds).
"""
import numpy as np, soundfile as sf, pathlib
from scipy import signal
SR = 48000
ROOT = pathlib.Path(__file__).resolve().parents[1]
rng = np.random.default_rng(11)

def _env(n, a, r, sr=SR):
    e = np.ones(n); na, nr = int(a * sr), int(r * sr)
    if na: e[:na] = np.linspace(0, 1, na) ** 2
    if nr: e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def _norm(x, peak_db=-6.0):
    return (x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)).astype(np.float32)

def _bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"); return signal.sosfilt(sos, x)

def swell(dur=4.0, f0=60.0, **_):
    """low warm swell (state change / depolarization); slow attack, long release"""
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * 2 * f0 * t + 0.4) + 0.12 * np.sin(2 * np.pi * 3.01 * f0 * t)
    x *= 1 + 0.08 * np.sin(2 * np.pi * 0.7 * t)
    noise = _bp(rng.normal(0, 1, n), 120, 600) * 0.05
    return _norm((x + noise) * _env(n, dur * 0.4, dur * 0.5))

def pulse(**_):
    """action-potential 'zap': short low thump + filtered sizzle"""
    n = int(0.9 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t * 3) + 50
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
    sizzle = _bp(rng.normal(0, 1, n), 2000, 6000) * np.exp(-t * 9) * 0.15
    return _norm(thump + sizzle)

def tick(**_):
    n = int(0.12 * SR); t = np.arange(n) / SR
    x = _bp(rng.normal(0, 1, n), 1500, 4500) * np.exp(-t * 60) + 0.4 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 45)
    return _norm(x)

def click(pitch=1.0, **_):
    """soft mechanical click (channel/receptor gate opening): woody, short"""
    n = int(0.18 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 520 * pitch * t) * np.exp(-t * 38) + 0.5 * np.sin(2 * np.pi * 1180 * pitch * t) * np.exp(-t * 55)
    tr = _bp(rng.normal(0, 1, n), 2500, 7000) * np.exp(-t * 160) * 0.5
    return _norm(body + tr)

def whoosh(dur=2.0, **_):
    """camera move: band-passed noise with a sweeping centre and bell envelope"""
    n = int(dur * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    out = np.zeros(n); hop = 1024
    for i in range(0, n, hop):
        a = i / n; fc = 300 + 1500 * np.sin(np.pi * a) ** 1.5
        seg = x[max(0, i - 2048): i + hop]
        y = _bp(seg, fc * 0.6, fc * 1.6)[-min(hop, n - i):]
        out[i:i + len(y)] = y
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    sos = signal.butter(2, 4000, "low", fs=SR, output="sos")
    return _norm(signal.sosfilt(sos, out * env))

def shimmer(dur=2.4, **_):
    """granular, very quiet shimmer: Ca2+ microdomains forming"""
    n = int(dur * SR); x = np.zeros(n)
    for _ in range(60):
        p = rng.integers(0, n - 4000); f = rng.uniform(2500, 5200); m = int(0.05 * SR)
        tt = np.arange(m) / SR
        x[p:p + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 70) * rng.uniform(0.3, 1)
    return _norm(x * _env(n, dur * 0.3, dur * 0.5))

def zip(dur=1.4, **_):
    """SNARE zippering: a soft accelerating ratchet"""
    n = int(dur * SR); x = np.zeros(n); t = 0.0; k = 0
    while t < dur - 0.05:
        p = int(t * SR); m = int(0.012 * SR)
        x[p:p + m] += _bp(rng.normal(0, 1, m), 1200, 3500) * np.hanning(m)
        t += 0.09 * (1 - 0.75 * t / dur); k += 1
    return _norm(x * _env(n, 0.05, 0.2))

def bloop(**_):
    """vesicle fusion: liquid pitch-drop 'bloop'"""
    n = int(0.55 * SR); t = np.arange(n) / SR
    f = 120 + 260 * np.exp(-t * 9)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * (1 - np.exp(-t * 300))
    return _norm(x)

def spark(**_):
    n = int(0.7 * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-t * 7) * (1 - np.exp(-t * 400))
    return _norm(x + _bp(rng.normal(0, 1, n), 3000, 8000) * np.exp(-t * 30) * 0.2)

def chime(**_):
    """conceptual reveal: soft two-partial bell, long decay"""
    n = int(3.0 * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(523.25, 1, 1.4), (784.0, 0.5, 1.9), (1046.5, 0.25, 2.6)])
    return _norm(x * (1 - np.exp(-t * 80)))

LIB = {k: v for k, v in dict(swell=swell, pulse=pulse, tick=tick, click=click, whoosh=whoosh, shimmer=shimmer,
                              zip=zip, bloop=bloop, spark=spark, chime=chime).items()}

def render_library():
    d = ROOT / "audio/sfx"; d.mkdir(parents=True, exist_ok=True)
    for k, f in LIB.items():
        sf.write(d / f"{k}.wav", f(), SR, subtype="PCM_24")
    return d

def make(name, **params):
    p = {k: v for k, v in params.items() if k not in ("t", "name", "gain_db")}
    return LIB[name](**p)

if __name__ == "__main__":
    print(render_library())
