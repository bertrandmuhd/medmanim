"""Narração pt-BR TTS + SRT + loudness (bíblia §9; defeito 12).
Fluxo: narration.json (formato medflix_s01) -> synth() chama medflix_s01/tools/mf_tts_run.sh por segmento (a chave é lida
do cofre DENTRO do script, nunca passa por aqui) -> assemble() posiciona segmentos na timeline (48 kHz) ->
srt() gera legendas por frase/oração com tempos alinhados às pausas reais (mf_align) -> loudnorm() 2 passadas
-16 LUFS / TP -1.5 -> measure() (ebur128) -> mux()."""
import json, re, subprocess, sys, pathlib, wave
import numpy as np

import os
# Helper scripts (mf_tts_run.sh, mf_align.py) are NOT part of this repo; point MEDFLIX_TOOLS to your own copy.
S01_TOOLS = pathlib.Path(os.environ.get("MEDFLIX_TOOLS", "tools_external"))
TTS_RUN = S01_TOOLS / "mf_tts_run.sh"


def synth(narr_json, ids=None, key_index=0, timeout=150):
    """Sintetiza segmentos (cache por hash em <proj>/audio/cache). Retorna {id: wav_path} ou levanta erro honesto."""
    narr_json = pathlib.Path(narr_json).resolve(); cfg = json.loads(narr_json.read_text()); out = {}
    for s in cfg["segments"]:
        if ids and s["id"] not in ids: continue
        r = subprocess.run(["bash", str(TTS_RUN), str(narr_json), s["id"], str(key_index)], capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0: raise RuntimeError(f"TTS falhou em {s['id']} (rc={r.returncode}): {r.stderr.strip()[-300:]}")
        out[s["id"]] = narr_json.parent.parent / "audio/seg" / f"{s['id']}.wav"
    return out


def wav_dur(p):
    with wave.open(str(p)) as w: return w.getnframes() / w.getframerate()


def assemble(placements, total, out, sr=48000):
    """placements: [(t_start, wav)]. Mixa num WAV mono 48 kHz de `total` s (silêncio no resto)."""
    inputs, filt = [], []
    for i, (t, w) in enumerate(placements):
        inputs += ["-i", str(w)]; filt.append(f"[{i}:a]aresample={sr},adelay={int(t * 1000)}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(placements)))
    filt.append(f"{mix}amix=inputs={len(placements)}:normalize=0,apad,atrim=0:{total},pan=mono|c0=c0[o]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[o]",
                    "-ar", str(sr), "-c:a", "pcm_s16le", str(out)], check=True)
    return out


def _cues(text, max_chars=42):
    """Quebra em cues por frase; frases longas quebram em vírgula. Cada cue ≤ 2 linhas de max_chars."""
    parts = re.findall(r"[^.!?]+[.!?]?", text); cues = []
    for p in (q.strip() for q in parts):
        if not p: continue
        if len(p) <= 2 * max_chars: cues.append(p); continue
        cur = ""
        for c in re.split(r"(?<=,)\s+", p):
            if cur and len(cur) + len(c) + 1 > 2 * max_chars: cues.append(cur); cur = c
            else: cur = (cur + " " + c).strip()
        if cur: cues.append(cur)
    return cues


def _wrap(s, n=42):
    if len(s) <= n: return s
    w = s.split(); best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return " ".join(w[:best]) + "\n" + " ".join(w[best:])


def srt(segments, out, min_dur=1.0):
    """segments: [(t_start, texto_legenda, wav)]. Tempos por palavra via mf_align (pausas reais + sílabas)."""
    sys.path.insert(0, str(S01_TOOLS)); from mf_align import align
    fmt = lambda x: "%02d:%02d:%02d,%03d" % (int(x // 3600), int(x % 3600 // 60), int(x % 60), int(round(x % 1 * 1000)) % 1000)
    lines, k = [], 1
    for t0, text, wav in segments:
        A = align(text, wav)["words"]; wi = 0
        for c in _cues(text):
            n = len(c.split()); ws = A[wi:wi + n]; wi += n
            if not ws: continue
            a, b = t0 + ws[0]["t0"], t0 + max(ws[-1]["t1"], ws[0]["t0"] + min_dur)
            lines.append(f"{k}\n{fmt(a)} --> {fmt(b)}\n{_wrap(c)}\n"); k += 1
    pathlib.Path(out).write_text("\n".join(lines), encoding="utf-8"); return out


def measure(p):
    """Integrado (LUFS), true peak (dBTP), LRA via ebur128."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    g = lambda pat: float(re.search(pat, tail, re.S).group(1))
    return dict(I=g(r"I:\s+(-?[\d.]+) LUFS"), LRA=g(r"LRA:\s+(-?[\d.]+) LU"), TP=g(r"Peak:\s+(-?[\d.]+) dBFS"))


def loudnorm(src, dst, I=-16.0, TP=-1.5, LRA=11, sr=48000, refine=True):
    """Loudnorm 2 passadas (linear quando possível) + limitador de segurança."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
    ln = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
          f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"{ln},aresample={sr}", "-ar", str(sr),
                    "-c:a", "pcm_s16le", str(dst)], check=True)
    if refine:                                       # o loudnorm dinâmico pode errar ~0,3 LU: corrige com ganho + limitador de pico
        m = measure(dst)
        if abs(m["I"] - I) > 0.08:
            tmp = str(dst) + ".tmp.wav"; g = I - m["I"]
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(dst), "-af", f"volume={g:.3f}dB,alimiter=limit={10 ** (TP / 20):.4f}:level=0",
                            "-ar", str(sr), "-c:a", "pcm_s16le", tmp], check=True); pathlib.Path(tmp).replace(dst)
    return dst


def mux(video, audio, out, srt_path=None, channels=2):
    """Vídeo + áudio AAC 48 kHz (+ legenda mov_text opcional), +faststart. Não corta o vídeo (preto final preservado)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(audio)]
    if srt_path: cmd += ["-i", str(srt_path)]
    cmd += ["-map", "0:v", "-map", "1:a"] + (["-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=por"] if srt_path else [])
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", str(channels), "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True); return out


# ----------------------------------------------------------------------------- estéreo: ambiência + efeitos abertos
SR = 48000


def _wavread(p):
    with wave.open(str(p)) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate(); raw = w.readframes(n)
    x = np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0
    x = x.reshape(-1, ch).mean(1) if ch > 1 else x
    return x, sr


def _wavwrite(p, st, sr=SR):
    pk = np.max(np.abs(st)) or 1.0; st = st / max(pk, 1.0)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())


def _pan(x, pan):
    """Pan de potência constante; pan: escalar ou array por amostra, -1 (E) .. +1 (D)."""
    a = (np.asarray(pan, float) + 1) * np.pi / 4; return np.c_[x * np.cos(a), x * np.sin(a)]


def _widen(x, ms=0.7, mix=0.5):
    """Largura: decorrelaciona D por um atraso curto + inversão parcial (efeito Haas leve), preservando a soma mono."""
    d = int(SR * ms / 1000); y = np.r_[np.zeros(d), x[:-d]] if d else x
    return np.c_[x * (1 - 0.25 * mix) + 0.25 * mix * y, x * (1 - 0.25 * mix) - 0.25 * mix * y]


def ambience(total, level_db=-34.0, seed=1, sr=SR):
    """Camada de ambiência estéreo: drone grave com batimento lento L/R (fases diferentes) + 'ar' de ruído filtrado,
    decorrelacionado entre canais, com swell lento (nada estático). RMS ≈ level_db (antes do loudnorm)."""
    from scipy.signal import butter, sosfilt
    n = int(total * sr); t = np.arange(n) / sr; r = np.random.default_rng(seed); out = np.zeros((n, 2), np.float32)
    for f, g in ((55.0, 1.0), (82.41, 0.7), (110.0, 0.45), (164.8, 0.2)):
        for ch, dt in ((0, -0.35), (1, +0.35)):
            lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.05 + 0.013 * f / 55) * t + ch * 1.7 + f)
            out[:, ch] += g * lfo * np.sin(2 * np.pi * (f + dt) * t + r.uniform(0, 6.28))
    for ch in (0, 1):
        nz = r.standard_normal(n); sos = butter(2, [300, 2400], "bandpass", fs=sr, output="sos")
        out[:, ch] += 0.55 * sosfilt(sos, nz) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * t + ch * 2.1)) * 6
    out *= 10 ** (level_db / 20) / (np.sqrt(np.mean(out ** 2)) + 1e-9)
    fa = np.minimum(1, t / 1.5) * np.minimum(1, (total - t) / 1.5); return out * fa[:, None]


def _env(n, sr, a, b, c=0.3): return np.minimum(1, np.arange(n) / (a * sr)) * np.exp(-np.arange(n) / (b * sr)) * (1 + 0 * c)


def sfx(kind, dur=1.2, pan=(0.0, 0.0), gain_db=-18.0, width=0.5, f=(300, 2400), seed=0):
    """Efeitos curtos. kind: 'whoosh' (ruído com varredura de banda; pan de pan[0]→pan[1] ao longo da duração),
    'thump' (pulso cardíaco grave, par lub-dub), 'chime' (sino suave, harmônicos). Retorna (n,2) estéreo."""
    from scipy.signal import butter, sosfilt
    n = int(dur * SR); r = np.random.default_rng(seed); tt = np.arange(n) / SR
    if kind == "whoosh":
        x = r.standard_normal(n); y = np.zeros(n); k = 24
        for i in range(k):
            a, b = i * n // k, (i + 1) * n // k; fc = f[0] * (f[1] / f[0]) ** (i / (k - 1)); sos = butter(2, [fc * 0.7, min(fc * 1.4, 20000)], "bandpass", fs=SR, output="sos")
            y[a:b] = sosfilt(sos, x)[a:b]
        env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2; x = y * env
    elif kind == "thump":
        x = np.zeros(n)
        for t0, g in ((0.0, 1.0), (0.28, 0.6)):
            m = tt >= t0; x[m] += g * np.sin(2 * np.pi * (58 - 18 * (tt[m] - t0)) * (tt[m] - t0)) * np.exp(-(tt[m] - t0) * 14)
    else:
        x = sum(g * np.sin(2 * np.pi * f[0] * h * tt) * np.exp(-tt * (2.2 + h)) for h, g in ((1, 1), (2, .45), (3.01, .25), (4.2, .12)))
        x = x * np.minimum(1, tt / 0.01)
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (gain_db / 20)
    pa = np.linspace(pan[0], pan[1], n); st = _pan(x, pa) if pan[0] != pan[1] else _pan(x, pan[0])
    if width > 0: w = _widen(x, 0.6 + 0.8 * width, width); st = st * (1 - 0.5 * width) + w * 0.5 * width
    return st.astype(np.float32)


def mix_stereo(narr_wav, events, total, out, amb_db=-34.0, duck_db=-8.0, seed=1, narr_pan=0.0):
    """Mix estéreo: narração (centro) + ambiência + efeitos com pan/largura. Ambiência e efeitos recebem DUCKING sob a fala.
    events: [(t_seg, kind, dict(dur=, pan=(a,b), gain_db=, width=, f=))]. Escreve WAV 48 kHz estéreo (antes do loudnorm)."""
    from scipy.signal import butter, sosfiltfilt
    x, sr = _wavread(narr_wav); assert sr == SR, "narração deve estar a 48 kHz (use assemble())"
    n = int(total * SR); x = np.r_[x, np.zeros(max(0, n - len(x)))][:n]
    sos = butter(2, 6.0, "low", fs=SR, output="sos"); env = np.clip(sosfiltfilt(sos, np.abs(x)), 0, None)
    env = np.clip(env / (np.percentile(env, 95) + 1e-9), 0, 1); duck = 1 - (1 - 10 ** (duck_db / 20)) * env
    bed = ambience(total, amb_db, seed)[:n]
    ev = np.zeros((n, 2), np.float32)
    for t0, kind, kw in events:
        e = sfx(kind, **kw); a = int(t0 * SR); b = min(n, a + len(e))
        if b > a: ev[a:b] += e[:b - a]
    st = _pan(x, narr_pan) * 1.0 + (bed + ev) * duck[:, None]
    _wavwrite(out, st); return out


def audio_info(p):
    """ffprobe: canais, taxa, codec."""
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,channels,channel_layout,sample_rate",
                                   "-of", "json", str(p)], capture_output=True, text=True).stdout); return r["streams"][0]


def stereo_stats(p):
    """Largura estéreo medida: correlação L/R e razão lado/meio (dB) — prova que há conteúdo aberto, não dual-mono."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True).stdout
    a = np.frombuffer(r, "<f4").reshape(-1, 2); L, R = a[:, 0], a[:, 1]; M, S = (L + R) / 2, (L - R) / 2
    return dict(corr=float(np.corrcoef(L, R)[0, 1]), side_over_mid_db=float(10 * np.log10((S ** 2).mean() / ((M ** 2).mean() + 1e-12) + 1e-12)))
