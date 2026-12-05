# Art direction

Reference bar: the best Manim explainers (3Blue1Brown style; manim.community/awesome). Schematic, precise, calm.
Choose representation and visual language per subject first (`representation.md`); this file is about craft.

## Decide per topic (do not reuse one look)
- **Representation**: what is the *minimal geometry that carries the mechanism*? (membrane = two stacked strokes;
  lung = elastic balloon + pressure graph; heart cycle = pressure–volume loop coupled to a chamber outline;
  PK = compartments + exponential curves; sepsis = network of cascading nodes with flows).
- **World**: one stable composition for a single mechanism. Use a continuous world with nested scales (overview → detail)
  only when the change of scale *is* the content; then budget the moves (`composition-and-camera.md`). Priority when
  rules conflict: focus and legibility > continuity of world > richness of detail.
- **Palette**: dark, low-saturation background; 4–6 semantic colors, each meaning one thing for the whole video
  (e.g. electricity, a specific ion, a ligand, a cell type). Write the palette in a `style.py`.
- **Typography**: one sans family (IBM Plex Sans / Inter), 2 weights; labels short, near the object, thin leader lines;
  no text boxes. Keep effective size ≥ ~18 pt at 1080p — when the camera zooms, scale labels with the frame
  (`frame_label`: font size × frame_width / FRAME_W).
- **Negative space**: one focal action at a time; dim/fade what is not being discussed.

## Craft
- Outlines from splines (`set_points_smoothly`, `lib.geometry.smooth_closed`), unions with normalized winding,
  tubes whose ends penetrate the body (no visible seams). Check junctions at the zoom they are seen.
- Strokes: world-scale under a moving camera — choose widths for the zoom the object is seen at.
- Glow (`lib.geometry.Glow`) only for *states* (depolarized, concentrated, active); levels, not opacity.
- Motion: `smooth` for camera/state changes, `linear` for clocks/fronts, `rate_functions.ease_in_out_cubic` for big moves;
  log-zoom for scale changes (constant perceived speed). No zoom without purpose.
- Particles obey physics: diffusion = random walk with bounds; flux only through open pathways; counts proportional to the story.

## Avoid
PowerPoint look, cards/boxes, decorative particles, crude anatomy, repetitive animations, excessive glow,
generic transitions, too many simultaneous elements, labels that the narration simply reads.

## Style variant (one option, not a template, not a default): thin hollow linework ("ref01")
Learned from a user-supplied reference video (neurophysiology, glutamatergic synapse) and applied as `STYLE=v2`
in `scenes/synapse_glutamate/`. Use it when the topic is a mechanism on a few structures and the audience
benefits from calm, uncluttered pacing; pick something else when density, texture or realism matters.

- **Palette by role, not by object.** Dark navy ground (#0B1320); structural linework one muted blue-grey
  (#7994B5). Saturated colour is reserved for *events*: AP green (#2DC653), depolarized membrane orange (#FCA311),
  Ca²⁺ amber (#FFB703), glutamate cyan (#00B4D8), PSP curve salmon (#FFB5A7). Keep the role table in a
  `style.py` so one switch restyles the whole film.
- **Hollow shapes, thin screen-constant strokes.** Cells and membranes are outlines (2–3 px) with at most a
  barely-tinted fill; only particles and channel bodies get (semi-transparent) fills. In Manim stroke width is
  world-scale and grows with camera zoom — divide by the zoom (`px(w) = w * frame.width / FRAME_W` via an
  updater) to keep lines hair-thin at every scale.
- **State shown by recolouring the structure itself** (membrane outline blue → orange on depolarization,
  back on repolarization) instead of adding an extra label or glow.
- **Glow is rationed.** Only the two energetic events (the travelling AP and the Na⁺ influx as a dark red radial
  gradient in the postsynaptic compartment). Gate glow creation by role so other states cannot "accidentally" glow.
- **One continuous canvas.** MovingCameraScene with simultaneous scale + move (2–3 s, smooth easing), never cuts;
  small diagrams with generous negative space; 2–3 s holds after each event.
- **Curved, drifting motion.** Smooth Brownian tracks (gaussian-filtered) instead of jittery random walks;
  vesicle fusion as a continuous path morph circle + line → omega.
- **Graph synced with mechanism.** The Vm curve is drawn by the same clock that drives the glow/receptor state.
- **Summary as a flowchart in the lower third**, nodes appear with LaggedStart and each node highlights while
  the matching part of the diagram re-animates above a light dimmer (keep explicit z-indices: dimmer < band <
  pills < arrows/braces < labels, or labels end up under the pill fill).
- **Typography:** one clean sans (Inter), clear hierarchy, labels fade/crossfade; avoid screens that turn into
  text slides — text annotates the picture, it is not the picture.

Caveats: thin lines alias at 480p previews (judge at 1080p); low-contrast linework needs a contrast check on
the actual delivery screen; do not copy the reference's layouts or captions — adopt the principles.

### Craft techniques learned on a membrane/synapse subject (reuse the technique, not the drawing)
- Drive state with a single clock, and rebuild shapes with `always_redraw` from functions of t: colour-as-state
  (`interpolate_color`), channel openness and membrane shape all stay in sync.
- Exocytosis as **one** membrane curve: the pocket is an arc of a circle through the pore edges (opening W, depth D,
  R' = (W²+D²)/2D). Start with the vesicle's radius so the hand-over is seamless, then flatten back. Let the cytoplasm
  fill follow the same curve so the open pocket shows extracellular space.
- Stylized bilayer: offset the centre line ±d along normals; bright outer leaflet + dim thin inner leaflet. Scale both
  d and stroke width by `frame.width / FRAME_W` so a camera zoom keeps them constant on screen.
- Channels as two halves rotated about an anchor on the membrane (not about their own centre).
- Particles as core dot + ~0.22-opacity halo dot; scale opacity relative to creation values (never `set_opacity(k)`
  flat on the group, which also makes halos opaque).
- Glow clipped to anatomy: `Intersection(Circle(r_i), cell_shape)` layers (≥20 thin layers, otherwise banding).
