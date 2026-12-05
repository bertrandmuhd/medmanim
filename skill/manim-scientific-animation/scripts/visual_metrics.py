#!/usr/bin/env python3
"""Visual alarms for QA gates G5/G6 (proxies, not quality scores).

usage: visual_metrics.py VIDEO --out metrics.json [--camera cam.json] [--fps 10] [--bg auto|#RRGGBB] [--jumps]

  ink_strong      fraction of pixels far from the background (|pix-BG|max > 40)  -> density / hierarchy
  largest_mass    largest connected high-contrast region (fraction of frame)      -> one dominant mass?
  moving_blobs    connected regions changing between samples 1/fps apart          -> simultaneity proxy
  palette_bins    RGB bins (8 levels/channel) holding >=1% of the ink              -> colour count proxy
  camera (opt.)   cam.json = [[t, cx, cy, width], ...] sampled densely from the scene's own camera function
                  -> peak/mean pan (frame widths/s), zoom (log-width/s), centre travel in mean widths
  jumps (opt.)    full-rate mean abs frame difference; flags steps > 1.6x the local median (seams, pops)
Background is estimated from the frame border (mode) unless --bg is given; works for dark and light grounds.
"""
import argparse, json, subprocess, numpy as np
from scipy import ndimage

def frames(path, fps, W=480, H=270):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if fps: cmd += ["-vf", f"fps={fps},scale={W}:{H}:flags=area"]
    else: cmd += ["-vf", f"scale={W}:{H}:flags=area"]
    p = subprocess.Popen(cmd + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(float)

def est_bg(f):
    border = np.concatenate([f[:4].reshape(-1, 3), f[-4:].reshape(-1, 3), f[:, :4].reshape(-1, 3), f[:, -4:].reshape(-1, 3)])
    q = (border // 8).astype(int); key = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
    k = np.bincount(key).argmax(); return border[key == k].mean(axis=0)

def comps(m, amin):
    lab, n = ndimage.label(m)
    if n == 0: return 0, 0.0
    a = ndimage.sum(np.ones_like(m), lab, range(1, n + 1))
    return int(np.sum(a >= amin)), float(a.max() / m.size)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out", required=True)
    ap.add_argument("--camera"); ap.add_argument("--fps", type=float, default=10); ap.add_argument("--bg", default="auto")
    ap.add_argument("--jumps", action="store_true"); a = ap.parse_args()
    fs = list(frames(a.video, a.fps))
    bg = est_bg(fs[len(fs) // 2]) if a.bg == "auto" else np.array([int(a.bg[i:i + 2], 16) for i in (1, 3, 5)], float)
    rows = []
    for i, f in enumerate(fs):
        m = np.abs(f - bg).max(axis=2) > 40
        _, largest = comps(m, 6)
        mov = 0
        if i + 1 < len(fs):
            d = ndimage.binary_opening(np.abs(fs[i + 1] - f).max(axis=2) > 24); mov, _ = comps(d, 4)
        px = f[m]; pal = 0
        if len(px):
            q = (px // 32).astype(int); c = np.bincount(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], minlength=512); pal = int(np.sum(c >= 0.01 * len(px)))
        rows.append(dict(t=round(i / a.fps, 2), ink_strong=round(float(m.mean()), 4), largest_mass=round(largest, 4), moving_blobs=mov, palette_bins=pal))
    out = dict(video=a.video, background=[round(x) for x in bg], samples=rows,
               summary={k: dict(mean=round(float(np.mean([r[k] for r in rows])), 4), max=round(float(np.max([r[k] for r in rows])), 4))
                        for k in ("ink_strong", "largest_mass", "moving_blobs", "palette_bins")})
    if a.camera:
        C = np.array(json.load(open(a.camera)), float); t, cx, cy, w = C.T
        pan = np.hypot(np.gradient(cx, t), np.gradient(cy, t)) / w; zoom = np.abs(np.gradient(np.log(w), t))
        travel = float(np.sum(np.hypot(np.diff(cx), np.diff(cy))))
        out["camera"] = dict(peak_pan_fw_s=round(float(pan.max()), 3), t_peak_pan=round(float(t[pan.argmax()]), 2), mean_pan_fw_s=round(float(pan.mean()), 3),
                             peak_zoom_logw_s=round(float(zoom.max()), 3), travel_mean_widths=round(travel / float(w.mean()), 3),
                             width_min=round(float(w.min()), 3), width_max=round(float(w.max()), 3))
    if a.jumps:
        prev = None; d = []
        for f in frames(a.video, None):
            if prev is not None: d.append(float(np.abs(f - prev).mean()))
            prev = f
        d = np.array(d); flags = []
        for i in range(len(d)):
            lo, hi = max(0, i - 15), min(len(d), i + 16); med = np.median(d[lo:hi])
            if d[i] > 1.6 * max(med, 0.3) and d[i] > 1.0: flags.append(dict(frame=i + 1, t=round((i + 1) / 30, 3), diff=round(d[i], 3), local_median=round(float(med), 3)))
        out["jumps"] = dict(n_flags=len(flags), flags=flags[:200], max_diff=round(float(d.max()), 3))
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k in ("background", "summary", "camera")}, indent=1))
    if a.jumps: print("jump flags:", out["jumps"]["n_flags"])

if __name__ == "__main__":
    main()
