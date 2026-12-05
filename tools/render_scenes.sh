#!/usr/bin/env bash
# Render each scene in its own manim process (bounded RAM; an interruption loses one scene), then concatenate.
# usage: tools/render_scenes.sh [quality flags...]   e.g. tools/render_scenes.sh -qh --fps 30
# env: SCENE_FILE (scene .py), SCENE_CLASS, N_SCENES (default 9), SCENE_LIST="1 2 ... 9" (default all), OUT=tmp/media_hq, FORCE=1 to re-render existing scenes
set -euo pipefail
cd "$(dirname "$0")/.."
Q=("$@"); [ ${#Q[@]} -eq 0 ] && Q=(-qh --fps 30)
SCENE_FILE=${SCENE_FILE:-scenes/synapse_glutamate/synapse.py}; SCENE_CLASS=${SCENE_CLASS:-SynapticTransmission}; N=${N_SCENES:-9}
OUT=${OUT:-tmp/media_hq}; LIST=${SCENE_LIST:-$(seq -s " " 1 $N)}
mkdir -p "$OUT/logs"
for k in $LIST; do
  f=$(find "$OUT/videos" -name "scene$k.mp4" 2>/dev/null | head -1 || true)
  if [ -n "$f" ] && [ -z "${FORCE:-}" ]; then echo "scene$k exists ($f), skip"; continue; fi
  echo "[$(date +%H:%M:%S)] render scene$k"
  # python wrapper reports wall time + peak RSS (GNU time is not installed on every box)
  SCENES=$k STOP_AFTER=$k .venv/bin/python - "${Q[@]}" --disable_caching --media_dir "$OUT" -o "scene$k" \
     "$SCENE_FILE" "$SCENE_CLASS" > "$OUT/logs/scene$k.log" 2>&1 <<'PY'
import resource, subprocess, sys, time
t = time.time(); r = subprocess.run([".venv/bin/manim", *sys.argv[1:]])
print(f"RENDER_STATS exit={r.returncode} wall={time.time()-t:.0f}s peak_rss={resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024:.0f}MB")
sys.exit(r.returncode)
PY
  grep RENDER_STATS "$OUT/logs/scene$k.log" | sed "s/^/  scene$k /"
done
d=$(dirname "$(find "$OUT/videos" -name scene1.mp4 | head -1)")
: > "$OUT/concat.txt"; for k in $(seq 1 $N); do echo "file '$PWD/$d/scene$k.mp4'" >> "$OUT/concat.txt"; done
ffmpeg -v error -y -f concat -safe 0 -i "$OUT/concat.txt" -c copy "$OUT/full_video.mp4"
echo "concat -> $OUT/full_video.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/full_video.mp4") s)"
