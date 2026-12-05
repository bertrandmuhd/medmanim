"""SFX sintetizados (protótipo, sem bibliotecas novas): estéreo 48 kHz, discretos. Novo arquivo (E01).
render_sfx(events, total, out_wav): events = [(t, kind, pan, gain)], kind in click|crack|beep|shock|comp|whine|thump|tick|tone:<hz>|bell|whistle|latch|step|rub|scratch|swish."""
import numpy as np, wave

SR = 48000


def _env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _snd(kind):
    r = np.random.default_rng(sum(map(ord, kind)) * 7919)   # determinístico entre processos
    if kind == "click":
        n = int(0.18 * SR); t = np.arange(n) / SR
        return 0.35 * _env(n, 0.001, 0.05) * (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.sin(2 * np.pi * 3600 * t))
    if kind == "crack":
        n = int(0.25 * SR); x = r.normal(0, 1, n); x = np.convolve(x, np.ones(6) / 6, "same"); return 0.4 * x * _env(n, 0.001, 0.04)
    if kind == "beep":
        n = int(0.12 * SR); t = np.arange(n) / SR; return 0.25 * np.sin(2 * np.pi * 1000 * t) * np.minimum(1, np.minimum(t, 0.12 - t) / 0.005)
    if kind == "shock":
        n = int(0.9 * SR); t = np.arange(n) / SR; nz = np.convolve(r.normal(0, 1, n), np.ones(40) / 40, "same")
        return 0.9 * (np.sin(2 * np.pi * (55 + 30 * np.exp(-t * 8)) * t) * _env(n, 0.002, 0.25) + 0.6 * nz * _env(n, 0.001, 0.05))
    if kind == "comp":
        n = int(0.16 * SR); t = np.arange(n) / SR; return 0.22 * np.sin(2 * np.pi * 90 * t) * _env(n, 0.003, 0.04)
    if kind == "thump":
        n = int(0.5 * SR); t = np.arange(n) / SR; return 0.5 * np.sin(2 * np.pi * 48 * t) * _env(n, 0.004, 0.18)
    if kind == "tick":
        n = int(0.05 * SR); t = np.arange(n) / SR; return 0.06 * np.sin(2 * np.pi * 1800 * t) * _env(n, 0.001, 0.01)
    if kind == "whine":
        n = int(2.2 * SR); t = np.arange(n) / SR; f = 1200 + 2200 * (t / t[-1]) ** 1.3
        return 0.10 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.2)
    if kind == "bell":                                   # sino da estação: parciais inarmônicas, decaimento ~2 s
        n = int(2.4 * SR); t = np.arange(n) / SR
        return 0.30 * sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
                          [(880, 1.0, 0.9), (1760 * 1.003, 0.45, 0.5), (2390, 0.30, 0.35), (3300, 0.18, 0.2), (440, 0.25, 1.2)]) * np.minimum(1, t / 0.002)
    if kind == "whistle":                                # apito: 2,9 kHz com trinado (bolinha) ~0,9 s
        n = int(0.95 * SR); t = np.arange(n) / SR; f = 2900 + 120 * np.sign(np.sin(2 * np.pi * 28 * t))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.convolve(r.normal(0, 1, n), np.ones(8) / 8, "same")
        return 0.22 * x * np.minimum(1, t / 0.03) * np.minimum(1, (t[-1] - t) / 0.08)
    if kind == "latch":                                  # maçaneta: dois cliques metálicos + baque grave
        n = int(0.45 * SR); t = np.arange(n) / SR; x = np.zeros(n)
        for t0, g in ((0.0, 1.0), (0.11, 0.7)):
            i = int(t0 * SR); m = n - i; tt = t[:m]; x[i:] += g * _env(m, 0.0005, 0.02) * np.sin(2 * np.pi * 3100 * tt)
        return 0.30 * x + 0.35 * np.sin(2 * np.pi * 70 * t) * _env(n, 0.003, 0.08)
    if kind == "step":                                   # passo: ruído grave filtrado
        n = int(0.22 * SR); x = np.convolve(r.normal(0, 1, n), np.ones(60) / 60, "same"); return 1.4 * x * _env(n, 0.004, 0.05)
    if kind == "rub":                                    # álcool nas mãos: fricção (ruído em banda) 0,9 s
        n = int(0.9 * SR); t = np.arange(n) / SR; x = r.normal(0, 1, n); x = x - np.convolve(x, np.ones(12) / 12, "same")
        return 0.05 * x * (0.6 + 0.4 * np.sin(2 * np.pi * 5 * t)) * np.minimum(1, np.minimum(t, t[-1] - t) / 0.08)
    if kind == "scratch":                                # caneta na súmula: rabisco curto
        n = int(0.5 * SR); t = np.arange(n) / SR; x = r.normal(0, 1, n); x = x - np.convolve(x, np.ones(4) / 4, "same")
        return 0.035 * x * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * t))) * np.minimum(1, np.minimum(t, t[-1] - t) / 0.03)
    if kind == "swish":                                  # porta abrindo / movimento: ruído com varredura
        n = int(0.7 * SR); t = np.arange(n) / SR; x = np.convolve(r.normal(0, 1, n), np.ones(20) / 20, "same")
        return 0.6 * x * np.sin(np.pi * t / t[-1]) ** 2
    if kind.startswith("tone:"):
        hz = float(kind[5:]); n = int(0.4 * SR); t = np.arange(n) / SR; return 0.18 * np.sin(2 * np.pi * hz * t) * _env(n, 0.01, 0.15)
    raise ValueError(kind)


def render_sfx(events, total, out):
    N = int(total * SR) + SR; L = np.zeros(N); R = np.zeros(N)
    for t, kind, pan, g in events:
        x = _snd(kind) * g; i = int(t * SR)
        if i >= N or i < 0: continue
        x = x[:N - i]; L[i:i + len(x)] += x * np.sqrt(0.5 * (1 - pan)); R[i:i + len(x)] += x * np.sqrt(0.5 * (1 + pan))
    S = np.clip(np.c_[L, R][:int(total * SR)], -1, 1); pcm = (S * 32767).astype("<i2")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return out
