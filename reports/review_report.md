# Review report — transmissão sináptica glutamatérgica

Method: frame review on dense contact sheets (`tools/contact_sheet.py`) and narration-synced sheets (`tools/sync_sheet.py`,
frames at the cue words), viewed image by image; objective audio checks with ffmpeg `ebur128`; a model-assisted listen
(Gemini) as an aid only. **No human scientific or aesthetic review has been done yet** — automated checks passing is not
approval.

Note on file names: `inspection/contact_sheets/v2_dense_*` and `preview_v2_1080p.mp4` belong to *iteration 2 of the v1
look* (bug-fix pass), not to the v2 style below.

## Issues found and fixed (v1, iterations 1–2)
The original report was lost in the box reboot; this table is reconstructed from the fix log and commit history (short descriptions).
| # | issue (how seen) | fix |
|---|---|---|
| 1 | union of membrane shapes showed inverted fill (winding) — preview frames | rebuilt as single outline paths |
| 2 | seams at axon / spine-neck joins — zoomed frames | overlapping joins, matched stroke |
| 3 | camera zoom via updater on the frame never ran | explicit `frame.animate` moves |
| 4 | reserve vesicles: `set_opacity` also killed strokes wrongly | separate fill/stroke opacity |
| 5 | glow layers ignored `set_opacity` | glow driven by its own tracker |
| 6 | Unicode ion superscripts missing in font | font with glyph coverage, checked in frames |
| 7 | label/label and label/structure collisions | re-laid out labels per scene |
| 8 | s05 depolarization flip happened before the words | re-timed to the cue |
| 9 | `play(run_time=X)` rescaled Successions (moves 1.0–1.5 s ran 2–3 s; `tests/verify_runtime_override.py`) | `timed()` helper |
| 10 | mix script kwargs bug | fixed |
| 11 | `play()` with no animations crashed | `play_q` waits instead |
| 12 | s08 repolarization not shown | added repolarization |
| 13 | electrode drawing unclear | redrawn |
| 14 | Axes drew x-axis at the top (range end nearest 0) | explicit axis config |
| 15 | scene 8 framing clipped a label | reframed |
| 16 | myelin segments overlapped | spacing 0.72 |
| 17 | SFX list overwritten by per-scene renders | partial file; full list only on scene 9 |
| 18 | final fade flashed the world back (dimmer faded too) | opaque veil on top |
| 19 | spike/AHP clipped by the graph | AHP −78 mV, label "disparo (pico fora de escala)" |
| 20 | mono audio | `-ac 2` stereo |

## Final v1 verification (on the delivered file)
- `final/transmissao_sinaptica_glutamatergica_v1.mp4`: 1920×1080, 30 fps, h264 + AAC 48 kHz stereo, 233.532 s.
- Loudness on the MP4 (ebur128): **−16.0 LUFS integrated, LRA 4.9 LU, true peak −4.9 dBFS**.
- Frames viewed: `inspection/contact_sheets/final_v1_1s_00..03.png` (every 1 s, 234 frames). Seen: title, neuron
  with travelling AP, zoom to terminal, Vm inset, VGCC/Ca²⁺ entry, vesicle docking/fusion, glutamate crossing,
  AMPA opening, Na⁺ arrow, PPSE graph, astrocyte/EAAT clearance, summary chain and fade. No missing scenes, black gaps
  or broken frames seen at that sampling; thumbnails are small, so fine text legibility was judged on earlier full-size
  frames of the same code, not re-checked frame by frame here.
- Model-assisted listen (`reports/final_mix_listen_review.json`): reported script match and no issues (scores 10/10).
  This is an uncritical aid; it does not replace a human listen.

## v2 style (ref01-inspired), `STYLE=v2`
Same code, timeline (233.53 s), narration and SFX list as v1 (`config/sfx_events.json` unchanged by the v2 render);
only the look and some motion details change: ref01 palette by role, screen-constant thin hollow membranes (px-scaled
strokes), Inter font, semi-transparent channel bodies, glow only for the AP and the Na⁺ influx, gaussian-smoothed
particle drift, presynaptic membrane recolouring blue→orange on depolarization and back on repolarization, and a
lower-third summary flowchart whose nodes light up while the matching diagram parts re-animate.

Issue found in the v2 test render and fixed: summary labels drawn *under* the pill fill (several nodes almost
invisible, `inspection/contact_sheets/v2test_s9_00.png`) → explicit z-indices (dimmer < band < pills < arrows/braces
< labels; veil on top). Re-render checked at full frame size (4 frames, 23–31.5 s of scene 9).

Final v2 verification:
- `final/transmissao_sinaptica_glutamatergica_v2.mp4`: 1920×1080, 30 fps, h264 + AAC 48 kHz stereo (ffprobe below in README).
- Render: 9/9 scenes exit 0, peak RSS 646–733 MB, 51–234 s per scene; concat 233.531 s.
- Loudness on the MP4 (ebur128): **−16.0 LUFS, LRA 4.9 LU, true peak −4.9 dBFS** (`reports/ebur128_final_v2.txt`).
- Frames viewed: `inspection/contact_sheets/final_v2_1s_00..03.png` (every 1 s) and
  `inspection/contact_sheets/compare_v1_v2_ref.png` (7 matched moments, v1 | v2 | reference).

Honest comparison with the reference (from the side-by-side sheet):
- Closer: palette, thin outline look, orange depolarized membrane and capsule-like VGCC colours, cyan glutamate,
  dark-red Na⁺ glow, salmon PSP curve, lower-third flowchart.
- Still different: the reference is far sparser (a handful of vesicles/channels, small diagram, lots of empty space,
  bottom caption line); v2 keeps v1's denser scene (many vesicles, membrane charges, 6–8 channels) because the
  narration and timeline were kept fixed. The Na⁺ glow in v2 lingers faintly into the astrocyte scene.
- The re-animating flowchart parts are brief and faint at 1 s sampling; their visibility was not judged frame by frame.
- No human aesthetic or scientific sign-off yet.

## MedManim reference + 20 s drawing-craft test
- The MedManim reference is now on disk; `video_synaptic_transmission.mp4` is byte-identical to `ref01.mp4`. Analysis
  of the video, the two 17 s benchmarks and the source code: `research/style_refs/medmanim_analysis.md`.
  (No earlier "reference not available" note existed in these reports, so nothing needed replacing.)
- Test: `scenes/craft_test/craft20.py` → `final/tests/craft20_test_1080p30.mp4` (1920×1080, 30 fps, 20.0 s, silent;
  rendered in 55 s). Frames viewed: `inspection/contact_sheets/craft20_hq_00..01.png` (every 0.5 s), full-size frames
  `inspection/frames/craft20_hq_{2,7.6,8.6,12.5,15,18}.png`, side by side `inspection/contact_sheets/compare_craft20_ref.png`.
- Fixed during the test: (1) the fused pocket showed cytoplasm colour inside → terminal fill now follows the fusing
  membrane, so the open pocket shows the cleft; (2) PPSE drawn as a square plateau → Vm is a first-order membrane
  filter (τ 1.1 s, slowed-down time) of the AMPA conductance, and the AMPA open window was shortened; (3) Na⁺ glow showed 9 visible
  bands and was too strong → 22 thin layers at 0.032 opacity, clipped to the spine outline.
- What it does better than the reference: continuous zoom from axon to active zone (no cut); bilayer double contour
  with screen-constant strokes; Ω pocket that is a geometric circle of the vesicle's radius, opens then flattens back;
  anchored channel gating (VGCC halves, AMPA clamshell with ligand lobes); curved, staggered Brownian drift; Na⁺ glow
  clipped to the cell shape; Vm curve tied to the same clock as the channels.
- Still weaker or unresolved: small kink where the terminal wall bilayer meets the active-zone bilayer; VGCC halves
  look a little like blobs at a distance; the AP is a dot travelling down a straight axon (no membrane wave);
  there are no captions or pill tags yet, and no narration (it's a silent drawing test); Na⁺ dots linger in the spine
  for about 2 s after the glow fades. Not reviewed by a human.
