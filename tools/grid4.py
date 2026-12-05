"""grid4.py out.png img1 img2 ... -> 2-column mosaic at 960x540 per tile"""
import sys
from PIL import Image
out, ims = sys.argv[1], sys.argv[2:]
rows = (len(ims) + 1) // 2
S = Image.new("RGB", (1920, 540 * rows))
for i, p in enumerate(ims): S.paste(Image.open(p).convert("RGB").resize((960, 540)), ((i % 2) * 960, (i // 2) * 540))
S.save(out)
