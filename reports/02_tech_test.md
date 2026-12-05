# Etapa 2 — Technical render test

- Scene: `tests/tech_test.py::TechTest` (MovingCameraScene), Manim Community 0.22.1, Cairo renderer.
- Command: `manim -qm --disable_caching --media_dir ../tmp/media tech_test.py TechTest` (720p30 preview), wall time ≈ 9.6 s.
- Output: `previews/tech_test/TechTest.mp4` (not versioned); contact sheet `inspection/contact_sheets/tech_test_00.png` (every 0.75 s).

Checked by viewing the contact sheet:

| Requirement | Evidence (time in contact sheet) | Result |
|---|---|---|
| 1. Curve created progressively (`Create`, ParametricFunction) | 0.75 s partial curve, 1.5 s complete | OK |
| 2. Object moving along curve (`MoveAlongPath` + `TracedPath`) | 2.25–5.25 s dot travels L→R with fading trail | OK |
| 3. Geometric transform (`Transform` circle→square, `ApplyMatrix` shear) | 6.0 circle, 6.75 morph, 7.5 square, 8.25 sheared | OK |
| 4. Camera move (`self.camera.frame.animate.scale().move_to()`) | 9.75–10.5 zoomed on dot, 12.0 back | OK |
| 5. Dynamic graph (`Axes` + `ValueTracker` + `always_redraw`, `MathTex`) | 14.25–17.25 frequency k sweeps 0.5→3→0.5, label updates | OK |

LaTeX (MathTex) pipeline also validated (equation top-left).
