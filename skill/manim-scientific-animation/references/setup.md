# Setup (verified 2026-11, Debian 13 x86_64; adapt package names for macOS/Homebrew)

1. Audit: `scripts/audit_env.sh` (OS/arch, CPU, RAM, GPU, Python, gcc, git, ffmpeg, disk, Cairo/Pango, names of Gemini env vars — never values).
2. System libs (Manim Community install docs): `apt-get install --no-install-recommends libcairo2-dev libpango1.0-dev pkg-config python3-dev ffmpeg`
   LaTeX only if you need MathTex: `texlive-latex-base texlive-latex-extra texlive-fonts-recommended dvisvgm cm-super-minimal`.
3. Isolated env with uv: `uv venv --python 3.13 .venv && uv pip install --python .venv manim==0.22.1 google-genai numpy scipy pillow soundfile pyloudnorm`
   then `uv pip check` and `.venv/bin/manim checkhealth`; freeze to `requirements.lock.txt`.
4. Fonts: a clean sans for `Text` (IBM Plex Sans in v1, Inter in the v2 style; `fc-list | grep -i plex`).
5. Tech test before any production: progressive curve (Create), MoveAlongPath + TracedPath, a geometric transform,
   a camera move (MovingCameraScene), a dynamic graph (Axes + ValueTracker + always_redraw). Inspect frames.
6. Resource notes: no GPU needed (Cairo is CPU). Each manim process holds one scene's mobjects in RAM —
   render long videos **scene by scene** (`scripts/render_scenes.sh`) and concatenate; measured here (1080p30, ~20–35 s
   per scene, CPU-only box): peak RSS 0.62–0.73 GB and 47–234 s wall per scene (see the project's render logs).
Do not use Blender/Remotion/generative video, local AI models or local TTS for this workflow.
