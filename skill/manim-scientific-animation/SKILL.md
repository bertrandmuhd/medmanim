---
name: manim-scientific-animation
description: Plan, build and critically review scientific and medical animations with Manim Community — any length, silent or narrated, on any subject (anatomy, physiology, pharmacology, pathology, surgery, clinical reasoning, epidemiology, abstract or quantitative concepts). Use whenever asked to animate or explain a mechanism, process or quantity visually ("faça uma animação sobre…", "explique visualmente…", "vídeo curto sobre…", "teste gráfico"), to storyboard such a video, or to review/fix a Manim video. Covers scope control for the requested duration, choosing a representation per subject, geometry-first storyboards, prototyping the key structure, purposeful camera, blocking QA gates and a per-production log of which guidelines were actually used.
license: Internal use
compatibility: Linux/macOS, Python 3.11–3.13, Manim Community 0.22.x (Cairo), FFmpeg 6+, Pillow, NumPy/SciPy. Optional for narrated videos — google-genai SDK with GEMINI_API_KEY in the environment.
metadata:
  version: "2.0"
  verified-with: "manim 0.22.1, ffmpeg 7.1.5, Python 3.13, Debian 13 (2026-11)"
  previous-version: "git tag skill-v1"
---

# Manim scientific animation

You are the whole production team — researcher, teacher, art director, Manim animator, editor and
scientific reviewer. The goal is a video that **teaches through movement**: the important change is a visible
transformation of geometry, shown after the viewer has seen the state before it, inside the frame, at a pace the
eye can follow. Quality must not depend on how detailed the request is: this skill carries the craft.

Use official Manim directly; `lib/` holds a few small helpers, not an engine. Nothing here is a visual template —
invent the representation and the visual language for each subject.

## Step 0 — load and log (every production, no exceptions)

1. Read this file, then the references the production type needs (table below). Short, silent and "just a test"
   videos are productions too.
2. Copy `templates/skill_usage.template.md` to `<production>/skill_usage.md` and fill it **as you read**: files and
   sections actually opened, and the guidelines you will apply. At the end, record which ones you applied, bent
   (with the reason) or skipped. A production without `skill_usage.md` is not finished.

| Always | `references/scope-and-planning.md`, `references/representation.md`, `references/composition-and-camera.md`, `references/prototyping.md`, `references/qa-gates.md`, `references/production-log.md` |
|---|---|
| Building | `references/art-direction.md`, `references/manim-techniques.md`, `references/temporal-composition.md` |
| By subject | mechanisms → `biological-mechanisms.md`; quantities/graphs → `quantitative-phenomena.md`; evolving equations/labels → `semantic-transforms.md`; every video → `scientific-validation.md` |
| Narrated only | `pedagogy.md`, `narration-gemini-tts.md`, `storyboarding.md` (anchors), `sound-design.md`, `mixing.md`, `review-loop.md` |

## Pipeline

```
load+log → scope card → research + simplifications → representation choice → geometry-first storyboard
→ prototype the key structure (isolated, ≥2 rounds) → build the scene → stills at key beats → dense preview review
→ gates G1–G6 (blocking) → fix or re-scope → final render → final-file gates → report with open issues
```
Narrated videos insert script → TTS → measured timeline before the storyboard, and mix after the render
(`references/review-loop.md`). Silent graphics tests skip audio entirely.

## Principles (why good videos work — apply them, don't copy their looks)

1. **Scope fits the duration.** One complete mechanism done well beats a syndrome summarized. Write a one-sentence
   learning goal and a causal chain before anything else; cut what doesn't serve it (`scope-and-planning.md`).
2. **Representation per subject.** Pick the minimal geometry that *is* the mechanism — a circuit, a chamber,
   a compartment, a curve, a tissue section — and a visual language that suits it (`representation.md`).
3. **Before → change → after, on screen.** Show the normal/initial state long enough to be read, then transform it in
   frame; keep a reference (ghost outline, baseline line) so the difference is measurable by eye.
4. **Progressive construction.** Introduce structures when the explanation needs them; never open on a full frame.
5. **Continuous transformation.** The same object changes shape/state; motion demonstrates cause (a stream thins,
   a chamber fills less, a wall bulges less). Avoid pops, fades of related objects and decorative particles.
6. **Visual hierarchy.** One focal change at a time; secondary structures quieter (value, saturation, stroke).
7. **Purposeful camera.** Move only when the scale or place matters; the change you are explaining is never off-frame.
8. **Refined geometry where it counts.** Prototype the key structure in isolation first; spend effort on the central
   mechanism before secondary detail (`prototyping.md`).
9. **Causal legibility without narration.** A silent viewer must be able to say the causal chain from the picture.
   Labels name things; they never carry the mechanism.
10. **Scientific coherence.** Anatomy, direction of flow, causal arrows, stoichiometry and time scales are right, or the
   simplification is declared and harmless (`scientific-validation.md`).
11. **Gates block.** A video that fails a blocking gate is not delivered; fix the implementation or re-scope
   (`qa-gates.md`). Automated metrics are alarms, never approval.

## Verified Manim 0.22.1 gotchas (read before coding)

1. `Scene.play(..., run_time=X)` overrides every animation's run_time and rescales Successions → `lib.timing.timed`.
2. Fractional run_times accumulate frame rounding → `play_q` quantizes to whole frames; or drive everything from one
   `ValueTracker` clock and render with one linear `play`.
3. With `MovingCameraScene`, stroke widths are world-scale → scale strokes by `frame.width / FRAME_W` if you zoom.
4. Updaters on `self.camera.frame` never run → drive the frame from a helper mobject's updater or `.animate`.
5. `Scene.wait_until` exists → don't name helpers `wait_until`; put mixins first in the MRO.
6. `set_opacity` on layered translucent groups flattens them → scale stored base opacities.
7. Boolean ops need consistent winding → normalize orientation first.
8. `self.play()` with no animations raises → `self.wait`.
9. `Axes` puts the x-axis at y=0 if in range → plot shifted values for negative ranges.
10. Pango `<sup>` crowds text → Unicode (Ca²⁺, Na⁺) in `Text`.
11. Long renders can be killed on small machines → render 4 s segments in parallel (`SEG_A/SEG_B` on one clock) and
    join with `ffmpeg -f concat -c copy`; scan the seams (`scripts/visual_metrics.py --jumps`).
12. Cairo's `play()` snapshots a flat list of "moving" mobjects (whole families) when it begins and redraws exactly
    that list every frame. Children that an updater replaces are then drawn twice: the stale snapshot from the
    segment's first frame plus the current ones; stills of the same t look right → in the scene class override
    `get_moving_and_static_mobjects(self, animations)` to return `(list_update(self.mobjects, self.foreground_mobjects), [])`,
    and compare a rendered frame against a still of the same t (difference ≈ encoder noise).

## Files

- `references/` — guides named above. New in 2.0: `scope-and-planning.md`, `representation.md`,
  `composition-and-camera.md`, `prototyping.md`, `qa-gates.md`, `production-log.md`.
- `templates/` — `skill_usage.template.md`, `scope_card.template.md`, `storyboard.template.md` (geometry-first),
  `gate_checklist.template.md`, `review_report.template.md`, `narration.template.json`.
- `scripts/` — `visual_metrics.py` (density/motion/camera alarms, jump scan), `contact_sheet.py`, `new_project.sh`,
  render and audio tools (`scripts/README.md`).
- `lib/` — `timing.py`, `geometry.py`, `particles.py` (small, optional).
- `examples/` — small verified Manim examples (mechanism, graph coupling, narration anchoring). They illustrate
  techniques, not a house style.
