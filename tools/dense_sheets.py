"""Dense inspection contact sheets: 0.5 s steps outside [13,18], 0.25 s inside. usage: dense_sheets.py video.mp4 outdir prefix"""
import subprocess, sys, os
from PIL import Image, ImageDraw
v, out, pre = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
ts = [i * 0.5 for i in range(0, 26)] + [13 + i * 0.25 for i in range(1, 20)] + [18 + i * 0.5 for i in range(0, 4)] + [19.95]
ts = sorted(set(round(t, 2) for t in ts))
tmp = "/tmp/dense_frames"; os.makedirs(tmp, exist_ok=True)
ims = []
for t in ts:
    f = f"{tmp}/{pre}_{t:05.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", v, "-frames:v", "1", "-vf", "scale=480:270", f], check=True)
    im = Image.open(f).convert("RGB"); ImageDraw.Draw(im).text((6, 4), f"t={t:.2f}", fill=(255, 230, 120)); ims.append(im)
cols, per = 4, 16
for k in range(0, len(ims), per):
    chunk = ims[k:k + per]; rows = (len(chunk) + cols - 1) // cols
    S = Image.new("RGB", (480 * cols, 270 * rows), (0, 0, 0))
    for i, im in enumerate(chunk): S.paste(im, ((i % cols) * 480, (i // cols) * 270))
    S.save(f"{out}/{pre}_sheet{k // per + 1:02d}.png")
print(len(ts), "frames")
