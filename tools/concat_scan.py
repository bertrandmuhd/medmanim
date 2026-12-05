"""concat_scan.py TAG out.mp4 : concat 5 segments (tmp/segs_TAG/<A>/.../seg_A.mp4), then a frame-difference jump scan."""
import subprocess, sys, glob, os
import numpy as np
from PIL import Image
tag, out = sys.argv[1], sys.argv[2]
lst = "/tmp/concat_%s.txt" % tag
with open(lst, "w") as f:
    for A in (0, 4, 8, 12, 16):
        p = glob.glob(f"tmp/segs_{tag}/{A}/videos/*/1080p30/seg_{A}.mp4")[0]
        f.write(f"file '{os.path.abspath(p)}'\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
d = "/tmp/scan_" + tag; os.makedirs(d, exist_ok=True)
for f in glob.glob(d + "/*.png"): os.remove(f)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", "scale=480:270", d + "/f%03d.png"], check=True)
fs = sorted(glob.glob(d + "/*.png"))
L = [np.asarray(Image.open(f), dtype=float) for f in fs]
dd = np.array([np.abs(L[i + 1] - L[i]).mean() for i in range(len(L) - 1)])
print("frames", len(L), "median step", round(float(np.median(dd)), 2))
for s in (120, 240, 360, 480): print("seam", s, dd[s - 2:s + 1].round(2))
sp = [(i + 1, round(i / 30, 2), round(dd[i], 2), round(dd[i] / max(1e-6, np.median(dd[max(0, i - 3):i + 4])), 2)) for i in range(len(dd))]
print("spikes (>1.6x local median):", [x for x in sp if x[3] > 1.6 and x[2] > 1.0])
