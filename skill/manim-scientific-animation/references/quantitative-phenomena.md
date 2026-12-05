# Quantitative phenomena

- **Build graphs live**: `Axes` + `always_redraw(lambda: ax.plot(f, x_range=[0, T.get_value()]))` + a dot; the camera
  gives the viewer time to read axes before the curve starts.
- **Couple graph and picture to one tracker**: compartment fill level / glow / particle count / channel state read the
  same variable that drives the curve. Optionally a faint dashed link from object to curve point.
- **Read results off the curve** (construction lines for half-life, threshold crossings, peak) instead of stating them.
- **Families of curves** for graded/dose-dependent effects: draw successively, dim the previous (opacity 0.3), annotate the
  driving quantity with icons (2 / 4 / 8 molecules) rather than numbers when numbers are not the point.
- **Models are labeled as models**: e.g. EPSP as difference of exponentials (τr≈1.2, τd≈8 ms) or one-compartment
  PK; say "modelo ilustrativo" in notes; never present illustrative parameters as clinical references or doses.
- **Units and axes**: label units, keep ticks sparse; avoid numbers unless taught.
- **Never rewind time** to point at an earlier value (it un-does the process visually); use a separate read-out tracker.
- Equations evolve with `TransformMatchingTex` (split into matching tokens) so structure persists.
Example: `examples/quantitative_coupling.py`.
