#!/usr/bin/env bash
# usage: render_segments.sh SCENE_DIR SCENE_FILE SCENE_CLASS OUT_MP4 [TOTAL=20] [SEG=4] [PAR=3]
# renders [a,a+SEG) segments of a one-clock scene (SEG_A/SEG_B) at 1080p30 in parallel, then concat -c copy.
set -uo pipefail
D=$1; F=$2; C=$3; OUT=$4; TOT=${5:-20}; SEG=${6:-4}; PAR=${7:-3}
TAG=$(basename "$OUT" .mp4); W=${TMPDIR:-/tmp}/seg_$TAG; rm -rf "$W"; mkdir -p "$W"
cd "$D"; starts=$(seq 0 $SEG $((TOT-SEG)))
run() { a=$1; b=$((a+SEG)); SEG_A=$a SEG_B=$b ${MANIM:-manim} -qh --fps 30 --disable_caching --media_dir "$W/m_$a" -o seg_$a "$F" "$C" > "$W/log_$a.txt" 2>&1; echo "seg $a exit $?"; }
export -f run; export SEG F C W
printf "%s\n" $starts | xargs -P $PAR -I{} bash -c 'run {}'
: > "$W/list.txt"
for a in $starts; do f=$(find "$W/m_$a" -name "seg_$a.mp4" | head -1); [ -n "$f" ] || { echo "missing seg $a"; exit 1; }; echo "file '$f'" >> "$W/list.txt"; done
ffmpeg -v error -y -f concat -safe 0 -i "$W/list.txt" -c copy -an "$OUT" && echo "wrote $OUT"
grep -h "Rendered\|Error\|Traceback" "$W"/log_*.txt | sort | uniq -c | head
