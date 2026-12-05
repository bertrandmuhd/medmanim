#!/usr/bin/env python3
"""Sync review: frames at narration cue points (segment start + fractions), labelled with the words
being spoken at that moment (estimated by character proportion). Usage: sync_sheet.py VIDEO OUT_PREFIX [--scenes 1,2,3] [--fracs 0.1,0.5,0.9]"""
import argparse, json, pathlib, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("--scenes", default=None)
ap.add_argument("--fracs", default="0.15,0.5,0.9"); ap.add_argument("--thumb", type=int, default=420); ap.add_argument("--cols", type=int, default=3)
a = ap.parse_args()
tl = json.loads((ROOT / "config/timeline.json").read_text())
sc = set(int(x) for x in a.scenes.split(",")) if a.scenes else None
fracs = [float(f) for f in a.fracs.split(",")]
items = []
for s in tl["segments"]:
    if sc and s["scene"] not in sc: continue
    for f in fracs:
        t = s["start"] + f * s["dur"]; i = int(f * len(s["text"]))
        w = s["text"][max(0, i - 18): i + 18]
        items.append((t, f"{s['id']} {t:6.2f}s  …{w}…"))
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
with tempfile.TemporaryDirectory() as td:
    ims = []
    for k, (t, cap) in enumerate(items):
        p = pathlib.Path(td) / f"{k}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", "-vf", f"scale={a.thumb}:-2", str(p)], check=True)
        ims.append((Image.open(p).convert("RGB"), cap))
    w, h = ims[0][0].size; per = a.cols * 6
    for s0 in range(0, len(ims), per):
        ch = ims[s0:s0 + per]; rows = (len(ch) + a.cols - 1) // a.cols
        sheet = Image.new("RGB", (a.cols * (w + 6) + 6, rows * (h + 26) + 6), (30, 30, 30)); d = ImageDraw.Draw(sheet)
        for j, (im, cap) in enumerate(ch):
            x = 6 + (j % a.cols) * (w + 6); y = 6 + (j // a.cols) * (h + 26)
            d.text((x, y + 3), cap, fill=(255, 220, 120), font=font); sheet.paste(im, (x, y + 22))
        out = f"{a.out}_{s0 // per:02d}.png"; sheet.save(out); print(out)
