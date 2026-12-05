#!/usr/bin/env python3
"""Narration-first timeline: narration.json (pauses/holds) + durations.json (measured) -> timeline.json.
All times are quantized to the target frame rate so video and audio cannot drift.
Usage: build_timeline.py script/narration.json audio/narration/durations.json config/timeline.json [--fps 30]"""
import json, sys, argparse, math
ap = argparse.ArgumentParser(); ap.add_argument("narr"); ap.add_argument("durs"); ap.add_argument("out"); ap.add_argument("--fps", type=int, default=30)
a = ap.parse_args()
narr = json.load(open(a.narr)); durs = {s["id"]: s for s in json.load(open(a.durs))["segments"]}
q = lambda t: round(t * a.fps) / a.fps
scenes, segs, t = {}, [], 0.0
for s in narr["segments"]:
    sc = s["scene"]
    if sc not in scenes:
        scenes[sc] = {"scene": sc, "start": q(t)}
    t = q(t + s["pause_before"])
    d = durs[s["id"]]["duration"]
    seg = {"id": s["id"], "scene": sc, "start": t, "dur": d, "end": q(t + d), "text": s["text"],
           "file": durs[s["id"]]["file"]}
    t = q(t + d + s["hold_after"])
    seg["hold_end"] = t
    segs.append(seg); scenes[sc]["end"] = t
for sc in scenes.values():
    sc["dur"] = round(sc["end"] - sc["start"], 4)
    for s in segs:
        if s["scene"] == sc["scene"]:
            s["rel_start"] = round(s["start"] - sc["start"], 4); s["rel_end"] = round(s["end"] - sc["start"], 4)
            s["rel_hold_end"] = round(s["hold_end"] - sc["start"], 4)
out = {"fps": a.fps, "total": t, "scenes": list(scenes.values()), "segments": segs}
json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)
print(f"total {t:.2f}s ({int(t//60)}:{t%60:04.1f})")
for sc in scenes.values(): print(f"  scene {sc['scene']}: {sc['start']:7.2f} -> {sc['end']:7.2f}  ({sc['dur']:.2f}s)")
