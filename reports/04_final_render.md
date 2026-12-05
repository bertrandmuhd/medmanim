# 04 — Final render (v1)

Forced re-render of all 9 scenes from committed code (after the box reboot), `FORCE=1 tools/render_scenes.sh -qh --fps 30`,
log `tmp/render_final.log` (not versioned). Per-scene stats printed by the wrapper:

| scene | exit | wall | peak RSS |
|---|---|---|---|
| 1 | 0 | 47 s | 679 MB |
| 2 | 0 | 92 s | 664 MB |
| 3 | 0 | 101 s | 655 MB |
| 4 | 0 | 131 s | 646 MB |
| 5 | 0 | 78 s | 620 MB |
| 6 | 0 | 111 s | 645 MB |
| 7 | 0 | 203 s | 690 MB |
| 8 | 0 | 145 s | 645 MB |
| 9 | 0 | 207 s | 632 MB |

Concat (`-c copy`) → `tmp/media_hq/full_video.mp4`, 233.532 s (timeline 233.53 s).
Mix: `tools/mix.py tmp/media_hq/full_video.mp4 final/transmissao_sinaptica_glutamatergica_v1.mp4`
(34 SFX events, sidechain ducking, two-pass loudnorm −16 LUFS / TP −1.5, alimiter, AAC 192k stereo).

ffprobe of `final/transmissao_sinaptica_glutamatergica_v1.mp4`: h264 1920×1080 30/1, AAC 48 kHz 2 ch, 233.532 s, 18 979 563 bytes.

Loudness measured with `ffmpeg -af ebur128=peak=true` **on the MP4**: I = −16.0 LUFS, LRA 4.9 LU, true peak −4.9 dBFS
(`reports/loudness_final.json`, `reports/ebur128_final_v1_truepeak.txt`). Final WAV before AAC: −16.0 LUFS, TP −2.0.
