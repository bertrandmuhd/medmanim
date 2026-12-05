#!/usr/bin/env python3
"""Side-by-side comparison sheet: rows = matched moments, columns = v1 | v2 | reference.
usage: compare_sheet.py V1.mp4 V2.mp4 REF.mp4 OUT.png "ours_t:ref_t:label" ..."""
import sys, subprocess, io
from PIL import Image, ImageDraw, ImageFont
v1, v2, ref, out, *rows = sys.argv[1:]
W = 560; H = W * 9 // 16; PAD = 6; HDR = 26
def grab(path, t):
    png = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", f"scale={W}:{H}",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception: font = ImageFont.load_default()
sheet = Image.new("RGB", (3 * W + 4 * PAD, HDR + len(rows) * (H + HDR + PAD) + PAD), (30, 30, 30))
d = ImageDraw.Draw(sheet)
for j, name in enumerate(["v1 (shipped style)", "v2 (ref01-inspired style)", "reference ref01.mp4"]):
    d.text((PAD + j * (W + PAD) + 4, 5), name, fill=(255, 220, 120), font=font)
for i, r in enumerate(rows):
    ot, rt, lab = r.split(":", 2); y = HDR + i * (H + HDR + PAD)
    d.text((PAD + 4, y + 4), f"{lab}   (ours {float(ot):.1f}s / ref {float(rt):.1f}s)", fill=(230, 230, 230), font=font)
    for j, (p, t) in enumerate([(v1, ot), (v2, ot), (ref, rt)]):
        sheet.paste(grab(p, t), (PAD + j * (W + PAD), y + HDR))
sheet.save(out); print(out)
