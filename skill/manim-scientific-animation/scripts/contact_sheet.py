#!/usr/bin/env python3
"""Contact sheets for audiovisual review.

Usage:
  contact_sheet.py VIDEO OUT_PREFIX [--every 0.5] [--start 0] [--end None] [--cols 6] [--thumb 320] [--per-sheet 36]
  contact_sheet.py VIDEO OUT_PREFIX --at 1.0,2.5,3.2   (spot checks at exact times)
Extracts frames with ffmpeg (accurate seek), tiles them with timestamp labels (PIL).
"""
import argparse, json, subprocess, tempfile, pathlib
from PIL import Image, ImageDraw, ImageFont

def duration(video):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", video])
    return float(json.loads(out)["format"]["duration"])

def grab(video, t, path, width):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                    "-vf", f"scale={width}:-2", str(path)], check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("out_prefix")
    ap.add_argument("--every", type=float, default=0.5)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--at", type=str, default=None)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--thumb", type=int, default=320)
    ap.add_argument("--per-sheet", type=int, default=36)
    a = ap.parse_args()
    dur = duration(a.video)
    if a.at:
        times = [float(x) for x in a.at.split(",")]
    else:
        end = min(a.end or dur, dur - 0.05)
        n = int((end - a.start) / a.every) + 1
        times = [a.start + i * a.every for i in range(n)]
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    outs = []
    with tempfile.TemporaryDirectory() as td:
        thumbs = []
        for i, t in enumerate(times):
            p = pathlib.Path(td) / f"{i:05d}.png"
            grab(a.video, t, p, a.thumb)
            thumbs.append((t, Image.open(p).convert("RGB")))
        for s in range(0, len(thumbs), a.per_sheet):
            chunk = thumbs[s:s + a.per_sheet]
            w, h = chunk[0][1].size
            rows = (len(chunk) + a.cols - 1) // a.cols
            sheet = Image.new("RGB", (a.cols * (w + 4) + 4, rows * (h + 22) + 4), (40, 40, 40))
            d = ImageDraw.Draw(sheet)
            for j, (t, im) in enumerate(chunk):
                x = 4 + (j % a.cols) * (w + 4); y = 4 + (j // a.cols) * (h + 22)
                sheet.paste(im, (x, y + 18))
                d.text((x + 2, y + 1), f"{t:7.2f}s", fill=(255, 220, 120), font=font)
            out = f"{a.out_prefix}_{s // a.per_sheet:02d}.png"
            pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
            sheet.save(out); outs.append(out)
    print("\n".join(outs))

if __name__ == "__main__":
    main()
