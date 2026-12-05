#!/usr/bin/env python3
"""Gemini TTS pipeline with per-segment cache (narration-first workflow).

- Reads API key ONLY from env (GEMINI_API_KEY, fallbacks _2, _3). Never prints/logs it.
- Model/voice/base style come from a narration JSON (see script/narration.json).
- Cache key = sha256(model|voice|style|text|format). Cached WAVs live in audio/narration/cache/.
- Output per segment: audio/narration/<seg_id>.wav (24 kHz mono 16-bit) + timeline JSON with measured durations.

Usage:
  tts_gemini.py synth script/narration.json            # all segments (cached ones are reused)
  tts_gemini.py synth script/narration.json --only s03 # regenerate only s03 (forces new take)
  tts_gemini.py sample "texto" --voice X --model M --out f.wav [--style "..."]
"""
import argparse, base64, hashlib, io, json, os, pathlib, sys, time, wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "audio/narration/cache"
KEY_VARS = ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"]

def _client(idx):
    from google import genai
    key = os.environ.get(KEY_VARS[idx])
    if not key:
        return None
    return genai.Client(api_key=key, http_options={"api_version": "v1beta"})

def _pcm_to_wav_bytes(pcm, rate=24000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return buf.getvalue()

def synth_once(text, voice, model, style=None, rate=24000, retries=3):
    """Return WAV bytes. Requests raw PCM (audio/l16) and wraps it ourselves -> robust to header changes."""
    ann = [{"type": "speech_metadata", "style": style}] if style else []
    content = {"type": "text", "text": text}
    if ann:
        content["annotations"] = ann
    last = None
    for ki in range(len(KEY_VARS)):
        c = _client(ki)
        if c is None:
            continue
        for attempt in range(retries):
            try:
                it = c.interactions.create(
                    model=model,
                    input=[{"type": "user_input", "content": [content]}],
                    response_format={"type": "audio", "mime_type": "audio/l16", "sample_rate": rate},
                    generation_config={"speech_config": [{"voice": voice}]},
                )
                pcm = base64.b64decode(it.output_audio.data)
                if pcm[:4] == b"RIFF":  # defensive: server returned WAV anyway
                    return pcm
                return _pcm_to_wav_bytes(pcm, rate)
            except Exception as e:  # never include key in messages
                last = f"{type(e).__name__}: {str(e)[:300]}"
                print(f"  [tts] key#{ki+1} attempt {attempt+1} failed: {last}", file=sys.stderr)
                time.sleep(2 + 3 * attempt)
    raise RuntimeError(f"TTS failed on all keys: {last}")

def trim_silence(wav_bytes, thresh_db=-45.0, pad=0.08):
    """Trim leading/trailing silence (keeps `pad` s), 5 ms fades. Timing/pauses are then owned by the timeline."""
    import numpy as np
    with wave.open(io.BytesIO(wav_bytes)) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    fr = int(0.01 * sr); thr = 32768 * 10 ** (thresh_db / 20)
    env = np.array([np.abs(x[i:i + fr]).max() if len(x[i:i + fr]) else 0 for i in range(0, len(x), fr)])
    on = np.where(env > thr)[0]
    if len(on) == 0:
        return wav_bytes
    a = max(0, on[0] * fr - int(pad * sr)); b = min(len(x), (on[-1] + 1) * fr + int(pad * sr))
    y = x[a:b].copy(); f = int(0.005 * sr)
    y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    return _pcm_to_wav_bytes(y.astype(np.int16).tobytes(), sr)

def wav_duration(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()

def cache_key(model, voice, style, text, take=0):
    h = hashlib.sha256(f"{model}|{voice}|{style}|{text}|l16-24k|take{take}".encode()).hexdigest()
    return h[:20]

def build_style(cfg, seg):
    parts = [cfg.get("base_style", "")]
    if seg.get("delivery"):
        parts.append(seg["delivery"])
    return ", ".join(p for p in parts if p) or None

def cmd_synth(a):
    cfg = json.loads(pathlib.Path(a.config).read_text())
    model, voice = cfg["model"], cfg["voice"]
    outdir = ROOT / cfg.get("out_dir", "audio/narration"); outdir.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    timeline, t = [], 0.0
    for seg in cfg["segments"]:
        sid = seg["id"]; style = build_style(cfg, seg)
        take = seg.get("take", 0)
        if only and sid in only and a.new_take:
            take = int(time.time())  # forces a new generation for this segment only
            seg["take"] = take
        k = cache_key(model, voice, style, seg["text"], take)
        cpath = CACHE / f"{sid}_{k}.wav"
        if not cpath.exists() and (only is None or sid in only or not any(CACHE.glob(f"{sid}_*.wav"))):
            print(f"[synth] {sid} ({len(seg['text'])} chars)")
            cpath.write_bytes(synth_once(seg["text"], voice, model, style))
        elif not cpath.exists():
            print(f"[skip] {sid}: not in --only and no matching cache"); continue
        else:
            print(f"[cache] {sid}")
        out = outdir / f"{sid}.wav"
        out.write_bytes(trim_silence(cpath.read_bytes()) if cfg.get("trim", True) else cpath.read_bytes())
        d = wav_duration(out)
        timeline.append({"id": sid, "scene": seg.get("scene"), "file": str(out.relative_to(ROOT)),
                         "duration": round(d, 3), "cache_key": k, "text": seg["text"]})
    if a.new_take and only:
        pathlib.Path(a.config).write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
    tl = {"model": model, "voice": voice, "base_style": cfg.get("base_style"), "segments": timeline,
          "total_speech": round(sum(s["duration"] for s in timeline), 3)}
    out_tl = ROOT / cfg.get("timeline_out", "audio/narration/durations.json")
    out_tl.write_text(json.dumps(tl, ensure_ascii=False, indent=2))
    print(f"total speech {tl['total_speech']:.1f}s -> {out_tl}")

def cmd_sample(a):
    wavb = synth_once(a.text, a.voice, a.model, a.style)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_bytes(wavb)
    print(f"{a.out} {wav_duration(a.out):.2f}s")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("synth"); s.add_argument("config"); s.add_argument("--only"); s.add_argument("--new-take", action="store_true")
    s.set_defaults(f=cmd_synth)
    p = sp.add_parser("sample"); p.add_argument("text"); p.add_argument("--voice", required=True)
    p.add_argument("--model", default="gemini-3.8-flash-tts"); p.add_argument("--style"); p.add_argument("--out", required=True)
    p.set_defaults(f=cmd_sample)
    a = ap.parse_args(); a.f(a)
