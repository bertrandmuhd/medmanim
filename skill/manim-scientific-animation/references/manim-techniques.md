# Manim techniques (verified on Manim Community 0.22.1, Cairo renderer)

Choose tools by what the shot must communicate; don't use them all.

| Need | Tool | Note |
|---|---|---|
| draw a structure progressively | `Create`, `DrawBorderThenFill`, `Write` (text) | build complex shapes from simple parts in sequence |
| semantic change of one object | `Transform`, `ReplacementTransform`, `.animate` | keep identity; avoid FadeOut/FadeIn of related objects |
| equations that evolve | `TransformMatchingTex` (split tex into matching parts), `TransformMatchingShapes` | e.g. `dC/dt=-kC` → `C(t)=C0e^{-kt}` |
| orchestrate | `AnimationGroup`, `LaggedStart`, `Succession` | see run_time override below |
| state-driven shapes | `ValueTracker` + `always_redraw(lambda: build(t.get_value()))` | one variable drives shape, graph and glow → visual coupling |
| motion along a path | `MoveAlongPath`, `TracedPath` | trails show diffusion history |
| custom curves | `ParametricFunction`, `CubicBezier`, `VMobject.set_points_smoothly` | |
| live graphs | `Axes.plot` inside `always_redraw`, `Axes.c2p` | grow with `x_range=[0, t]` |
| camera | `MovingCameraScene`, `self.camera.frame.animate.set(width=..).move_to(..)` | |
| easing | `smooth`, `linear`, `there_and_back`, `rate_functions.*` | |

## Verified gotchas
1. **`play(run_time=X)` overrides each passed animation's run_time and rescales Successions.**
   Test `tests/verify_runtime_override.py` (project root): `Succession(Wait(1), move(run_time=.5))` inside
   `play(run_time=3)` moved at 2.0–3.0 s instead of 1.0–1.5 s. Use `lib.timing.timed(total, start, anim, dur)`,
   whose natural length equals `total`, so rescaling is ×1.
2. **Frame quantization**: an animation renders `ceil(run_time*fps)` frames; sums drift. `TimedSceneMixin.play_q`
   plays `n/fps − 1e-4` and advances its own clock by exactly `n/fps`.
3. **World-scale strokes under MovingCamera**: zoom 4× → stroke 4× thicker (`tests/stroke_test.py`).
4. **Camera-frame updaters never run** (frame not in scene). Use `UpdateFromAlphaFunc(frame, f)` (`log_zoom`).
5. **`Scene.wait_until` exists**: name your helper differently (`wait_to`) and put mixins first in the MRO.
6. **`set_opacity` on layered translucent groups** makes every layer the same opacity → solid discs. Store base
   opacities and scale them (`Glow.set_level`), animate with `UpdateFromAlphaFunc` (`glow_to`).
7. **Boolean `Union`** (skia-pathops) with mixed winding leaves holes/caps: normalize orientation (signed area from
   `vm.points` anchors; reverse if clockwise) before `Union`. Sampling with `point_from_proportion` is slow — use points.
8. **`play()` with zero animations raises** `ValueError` → use `wait`.
9. **`Axes` puts the x-axis at y=0 if 0 is in range, otherwise at the range end nearest 0** (for [−80, −40] it is at the
   top). Plot shifted values (`V+80`) and label manually.
10. **`<sup>` in Pango markup crowds following glyphs** → Unicode superscripts.
11. **`FadeIn` of an object whose opacity is 0 stays invisible** (target = current state). Set the final style first.
12. **Sections** (`self.next_section(skip_animations=...)`) + deterministic tracks let a single file render any subset of
    scenes with full state reconstructed: env `SCENES=4 STOP_AFTER=4`. Render scene by scene, then `ffmpeg -f concat -c copy`.
13. Determinism: seed every RNG (`np.random.default_rng(seed)`); never use wall-clock or unseeded randomness.

## Patterns
- **State variable → everything**: `act = ValueTracker(0)`; the channel geometry, ion flux eligibility, the Vm graph point
  and a glow all read `act`. One animation of `act` keeps them causally consistent.
- **Causal order inside one variable**: `s = clip(2a,0,1)` (sensors), `p = clip(2a−1,0,1)` (pore) — sensors visibly lead.
- **Deterministic particles**: `lib.particles.Track` (hold/line/brownian bridge with bounds/fade) + `bind_dot(dot, track, tclock)`.
- **Scale travel**: `log_zoom(frame, c0, w0, c1, w1)` interpolates log(width) and anchors the target.
