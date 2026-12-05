#!/usr/bin/env python3
"""Build narration + SFX stems from the timeline, mix with FFmpeg (ducking, fades, loudnorm 2-pass),
measure integrated loudness / true peak, and mux with the rendered video.

Usage: mix.py VIDEO OUT.mp4 [--lufs -16] [--tp -1.5] [--no-sfx] [--sfx-gain -4]
Writes stems to audio/mix/, report to reports/loudness.json.
"""
import argparse, json, pathlib, subprocess, sys, re
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sfx as SFX
ROOT = pathlib.Path(__file__).resolve().parents[1]; SR = 48000

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)

def place(buf, x, t, gain_db=0.0):
    i = int(round(t * SR)); x = x * 10 ** (gain_db / 20)
    j = min(len(buf), i + len(x))
    if i < len(buf): buf[i:j] += x[: j - i]

def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)); LRA = float(re.search(r"LRA:\s+([\d.]+) LU", s).group(1))
    TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))
    return {"integrated_lufs": I, "lra_lu": LRA, "true_peak_dbtp": TP}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--lufs", type=float, default=-16.0); ap.add_argument("--tp", type=float, default=-1.5)
    ap.add_argument("--no-sfx", action="store_true"); ap.add_argument("--sfx-gain", type=float, default=-4.0)
    ap.add_argument("--timeline", default=str(ROOT / "config/timeline.json"))
    a = ap.parse_args()
    tl = json.loads(pathlib.Path(a.timeline).read_text())
    vdur = float(json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", a.video]).stdout)["format"]["duration"])
    n = int((vdur + 0.5) * SR)
    narr = np.zeros(n, np.float32)
    for s in tl["segments"]:
        if s["start"] > vdur: continue
        x, sr = sf.read(ROOT / s["file"], dtype="float32")
        if sr != SR: x = resample_poly(x, SR, sr).astype(np.float32)
        place(narr, x, s["start"])
    fx = np.zeros(n, np.float32)
    events = json.loads((ROOT / "config/sfx_events.json").read_text()) if not a.no_sfx else []
    for e in events:
        if e["t"] < vdur:
            place(fx, SFX.make(e["name"], **{k: v for k, v in e.items() if k != "name"}), e["t"], e.get("gain_db", 0.0) + a.sfx_gain)
    md = ROOT / "audio/mix"; md.mkdir(parents=True, exist_ok=True)
    sf.write(md / "narration_stem.wav", narr, SR, subtype="PCM_24")
    sf.write(md / "sfx_stem.wav", fx, SR, subtype="PCM_24")
    # mix: SFX high-passed and ducked under the voice (sidechain), voice gently compressed; then 2-pass loudnorm
    graph = ("[0:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2[v];"
             "[1:a]highpass=f=40,lowpass=f=9000[f];"
             "[v]asplit=2[v1][vsc];[f][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[fd];"
             "[v1][fd]amix=inputs=2:normalize=0:duration=longest,afade=t=in:d=0.4,"
             f"afade=t=out:st={max(0, vdur - 1.5):.2f}:d=1.4[m]")
    pre = md / "premix.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(md / "narration_stem.wav"), "-i", str(md / "sfx_stem.wav"),
         "-filter_complex", graph, "-map", "[m]", "-ar", str(SR), "-c:a", "pcm_s24le", str(pre)])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(pre), "-af", f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rfind("{"): r.stderr.rfind("}") + 1])
    ln = (f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    final_wav = md / "final_mix.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(pre), "-af", ln + ",alimiter=limit=0.79:level=false", "-ar", str(SR), "-c:a", "pcm_s24le", str(final_wav)])
    run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", str(final_wav), "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-t", f"{vdur:.3f}", "-movflags", "+faststart", a.out])
    m_wav = measure(final_wav); m_mp4 = measure(a.out)
    rep = {"video": a.video, "out": a.out, "target_lufs": a.lufs, "target_tp": a.tp, "loudnorm_pass1": js,
           "final_wav": m_wav, "final_mp4_aac": m_mp4, "sfx_events": len(events), "video_duration": vdur}
    (ROOT / "reports/loudness.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({"wav": m_wav, "mp4": m_mp4}, indent=1))

if __name__ == "__main__":
    main()
