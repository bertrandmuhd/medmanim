# Limitations found and concrete suggestions for the next production

## Limitations
1. **Duration**: 3:53.5 instead of ~2–3 min. 346 words at ~100–130 wpm plus deliberate holds; cutting would have meant
   faster narration (the problem of earlier videos) or dropping content. Next time budget words per scene before TTS
   (≈ 260–290 words for 3 min at this pace).
2. **Per-segment interpretation**: only 6/28 segments have a specific `delivery` instruction; the rest use the base style
   (the brief asked for specific instructions per segment).
3. **No human listen/view yet**: pronunciation/naturalness judged by a model (Gemini 3.8 Flash); this does not replace a
   human ear, nor scientific/aesthetic approval by a qualified person.
4. **Iteration budget**: two fix iterations after the full preview; polish left for v2: title over the drawing in scene 1,
   small labels in wide shots, graded-response demo uses icons instead of changing receptor states.
5. **Model graphs**: EPSP and AP curves are illustrative models; the AP in the summation plot is clipped (labelled
   "pico fora de escala").
6. **Sound**: synthesized cues only, no library foley, no music; mono-sourced mix in a stereo container.
7. **Pipeline**: Cairo CPU renderer, Manim default encoder bitrate (~0.5 Mb/s video); OpenGL renderer not tested.
8. **Process**: the box was interrupted/restored twice during this run, losing uncommitted work; the final render was redone
   from committed code to guarantee provenance.

## Suggestions (concrete)
1. Fill `delivery` for every segment (intent + emphasis word + energy) and A/B two takes for the 5 densest segments.
2. Plan a word budget per scene in the storyboard *before* TTS; target 2:45–3:15 for this depth.
3. Label-size pass: compute effective pixel height of every label per camera state; enforce ≥ 24 px at 1080p.
4. Make the graded-response scene causal: 1 vs 2 vs 4 receptor openings driving the EPSP amplitudes.
5. Add a time scale moment (ms) next to the spatial one (nm) to reinforce the slowdown disclaimer.
6. Encode the final with `-crf 16 -preset slow` from a lossless intermediate to avoid banding in glows.
7. Automatic check flagging mobjects partially outside the frame for more than N frames.
8. Neuroscientist/physician review of `research/scientific_notes.md` and the video; log notes in the review report.
9. Optional subtle music bed (≈ −30 LUFS, ducked) if a human finds the silences too stark.
10. Test the skill on a contrasting topic (e.g. ventilação mecânica: pressure–volume loop coupled to an alveolus).

## Update (after v1/v2 finals and the 20 s craft test)
- v1 and v2 finals were re-rendered from committed code and measured on the MP4 (−16.0 LUFS, TP −4.9 dBFS each).
- v2 is still denser than the reference because narration and timeline were held fixed; a true minimal re-cut
  would need a shorter script.
- The 20 s craft test (`scenes/craft_test/craft20.py`) shows the next drawing level (bilayer, geometric Ω fusion,
  anchored gating, clipped glow). It has **not** been folded into the full film yet. Next step: port
  `omega_centerline`, `bilayer`, the anchored channels and the clipped glow into `world.py`, then re-render.
- Still no human scientific/aesthetic review; model-assisted listen scores (10/10) are not a reliable signal.
