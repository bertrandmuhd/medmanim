#!/usr/bin/env python3
"""Objective + model-assisted review of narration WAVs.
Objective: duration, words/min, peak dBFS, RMS, longest internal silence, LUFS (pyloudnorm).
Model-assisted (optional, --listen): Gemini audio understanding transcribes and comments on
pronunciation of listed terms, naturalness, artifacts. This is an aid, NOT a substitute for a human listen.
"""
import argparse, json, os, sys, pathlib
import numpy as np, soundfile as sf, pyloudnorm as pyln

def stats(path, text=None):
    x, sr = sf.read(path)
    if x.ndim > 1: x = x.mean(1)
    dur = len(x) / sr
    peak = 20*np.log10(np.max(np.abs(x)) + 1e-12)
    rms = 20*np.log10(np.sqrt(np.mean(x**2)) + 1e-12)
    frame = int(0.02*sr); e = np.array([np.sqrt(np.mean(x[i:i+frame]**2)) for i in range(0, len(x)-frame, frame)])
    sil = e < 10**(-45/20)
    # longest internal silence (excluding leading/trailing)
    idx = np.where(~sil)[0]; longest = 0.0; lead = trail = 0.0
    if len(idx):
        lead = idx[0]*0.02; trail = (len(sil)-idx[-1]-1)*0.02
        run = 0
        for s in sil[idx[0]:idx[-1]+1]:
            run = run+1 if s else 0; longest = max(longest, run*0.02)
    lufs = pyln.Meter(sr).integrated_loudness(x) if dur > 0.5 else float('nan')
    d = {"file": str(path), "dur": round(dur, 2), "peak_dbfs": round(peak, 1), "rms_dbfs": round(rms, 1),
         "lufs": round(lufs, 1), "lead_sil": round(lead, 2), "trail_sil": round(trail, 2), "longest_pause": round(longest, 2)}
    if text:
        words = len(text.split()); speech = dur - lead - trail
        d["wpm"] = round(60*words/max(speech, .1))
    return d

def listen(path, terms, text):
    from google import genai
    from google.genai import types
    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = ("You are a strict Brazilian Portuguese voice director reviewing TTS narration for a medical science documentary. "
              "1) Transcribe the audio verbatim. 2) For each of these terms say whether it was pronounced correctly in pt-BR: "
              f"{terms}. 3) Rate 1-10: naturalness, documentary tone, pacing comfort, clarity. 4) List any artifacts "
              "(glitches, clipped words, odd intonation, foreign accent, wrong stress) with approximate timestamps. "
              f"Reference script: {text}\nAnswer concisely in JSON with keys transcript, terms, scores, issues.")
    r = c.models.generate_content(model="gemini-3.8-flash", contents=[
        types.Part.from_bytes(data=pathlib.Path(path).read_bytes(), mime_type="audio/wav"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"))
    return r.text

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--text"); ap.add_argument("--terms", default="")
    ap.add_argument("--listen", action="store_true"); a = ap.parse_args()
    for f in a.files:
        print(json.dumps(stats(f, a.text), ensure_ascii=False))
        if a.listen:
            print(listen(f, a.terms, a.text or ""))
