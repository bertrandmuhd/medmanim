# Composition and camera — criteria and calibrated alarms

These are **judgement criteria with reference ranges**, not aesthetic limits. A surgical video may need fast scale
changes; a hemodynamic one may need several simultaneous phenomena. What matters is that each choice is
pedagogically justified and that the viewer can still see the central change. When a value is outside its range,
write one line in the gate checklist saying why it is right for this shot, or change the shot.

## Criteria

| Criterion | Question to ask while watching the dense sheets | Measure (`scripts/visual_metrics.py`) |
|---|---|---|
| Camera speed | Can the eye keep track of what it is following? | pan in frame-widths/s, zoom in log-width/s |
| Spatial continuity | After each move, does the viewer know where they are? | number of places/scale changes |
| Hierarchy | Is the focal structure the most salient thing (contrast, size, saturation)? | focal share vs high-contrast ink |
| Density | Can the changing thing be found in < 1 s? | high-contrast ink fraction, moving blobs |
| Visibility of change | Is the change big enough to see and fully in frame? | change amplitude as % of frame width; on/off-frame |
| Simultaneity | How many independent things change at once? | processes active (from your own timeline) |
| Reading time | Is there time to see before, change and after? | seconds of before-state and hold |
| Camera meaning | Does each move mean something (follow a cause, change scale because scale matters)? | — |

## Reference ranges (measured; use as alarms)

| Signal | Comfortable range seen in a successful mechanism video | Alarm seen in a failed video |
|---|---|---|
| Peak pan | ≈ 0.1–0.3 frame-widths/s | > 0.5 fw/s (1.07 measured) |
| Zoom rate | ≈ 0.1–0.3 log-width/s | ≈ 1 log-width/s |
| Camera centre travel per 20 s | ≈ 1–1.5 mean frame widths | > 3 widths |
| High-contrast ink (pixels far from BG) | ≈ 10–25 % of the frame | > 40 % sustained |
| Independent processes at once | 1–2 | ≥ 4, or any key one off-frame |
| Size of the central change | ≥ ~15–20 % of frame width, or measured against a visible reference | ≤ 5–7 % with no reference |
| Before-state visible | ≥ ~1–1.5 s before the change starts | changes that start before the structure enters |

Light backgrounds invert the ink measure (count pixels far from the background value, which the script does).

## Practices

- **Establish, then change.** Hold the composition still while a state changes; move the camera between changes,
  not during them, unless the move *is* the explanation (following a bolus, zooming into the site of action).
- **Keep a reference.** Ghost outline of the normal shape, a baseline line on a graph, a dashed contour of the
  initial lumen — so the change is legible without a label.
- **Quiet the context.** Secondary structures in lower contrast/saturation; reduce repeated elements (cells,
  particles) to the count the story needs.
- **One continuous world when it helps** — nested scales reached by camera travel are a tool for stories where the
  change of scale *is* the content. For a single mechanism, prefer one stable composition.
- **Couple quantities to pictures.** A small trace or bar driven by the same variable as the drawing makes a
  quantitative change unmistakable (volume trace beside a chamber, concentration curve beside a compartment).
- **Labels** short, near the object, screen-constant size (≥ ~18 px cap height at 1080p), ≤ 2 visible at once
  in short videos, never covering the change.
