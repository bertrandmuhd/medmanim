# QA gates — review with the power to block

A rendered MP4 is not an approved video. Run the gates on the **dense review material** (contact sheets every
0.5 s for the whole video, 0.1–0.25 s around transitions, full-resolution stills of key beats) and record each
verdict in `<production>/gates.md` (`templates/gate_checklist.template.md`).

Verdicts: **PASS**, **PASS-WITH-NOTE** (minor, logged), **FAIL** (blocking). Any FAIL in a blocking gate stops the
final render or the delivery. The fix is a change to the implementation or the storyboard — or a reduction of scope
that keeps the learning goal. **Adding a caption is not a fix** for a blocking failure.

| Gate | Checks | Blocking failures |
|---|---|---|
| **G0 Process** | `skill_usage.md` exists and lists files read; scope card, storyboard and prototype rounds exist | missing skill log or storyboard |
| **G1 Scope & causality** | the learning goal is visible end to end; every causal arrow has a visual carrier; no accidental arrows | chain broken or a misleading causal relation |
| **G2 Scientific accuracy** | anatomy/topology, flow direction, signs of change, stoichiometry, model behaviour, time scale declared | relevant scientific error |
| **G3 Silent legibility** | write, from the sheets only, what a viewer without narration concludes at 3–5 instants; compare with the learning goal | explanation fails to communicate the mechanism; key elements illegible |
| **G4 Before/after & framing** | normal state visible before each key change; key change fully in frame and large enough or referenced | fundamental change off-frame or imperceptible |
| **G5 Geometry & animation** | central geometry refined (silhouette, curvature, strokes, joints); continuity (no pops/jumps, seams scanned); the render matches the scene (a rendered frame vs a still of the same t differs only by encoder noise, at ≥3 times); easing; camera purpose and speed | central geometry clearly insufficient; serious continuity problems |
| **G6 Composition & density** | hierarchy, density, simultaneity, label count/placement; metrics alarms reviewed and justified | focal change cannot be found; overload |
| **G7 Delivery** | ffprobe: codec, resolution, fps, duration, audio streams as requested; final-file sheets viewed | spec mismatch |

## How to run

1. Render a preview of the whole video (can be the full-resolution segment render) and make dense sheets.
2. Run `scripts/visual_metrics.py VIDEO --out metrics.json [--camera cam.json]` for alarms (camera, ink, motion,
   jumps). Read them as questions, not verdicts.
3. Fill the checklist gate by gate, citing timestamps and sheet paths as evidence.
4. FAIL → fix → re-render the affected part → re-inspect the same timestamps → re-run the gate. Log every round.
5. Judge motion and geometry only on renders that passed the frame-vs-still check (renderer caching can make a
   video differ from its stills). After the final render, repeat G5 (seams, frame-vs-still), G7 and a final full-sheet pass on the final file.

## Honesty

Gates are self-review. Say so. Never write "approved" for science or aesthetics on the basis of automated checks;
list what still needs an independent human review.
