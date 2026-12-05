# manim-studio — "Transmissão sináptica glutamatérgica"

Narration-first Manim CE scientific animation (pt-BR, Gemini TTS), 1920×1080 @ 30 fps, 3:53.

## Deliverables
| item | path |
|---|---|
| Final video v1 (shipped look) | `final/transmissao_sinaptica_glutamatergica_v1.mp4` (not versioned: `*.mp4` is git-ignored) |
| Final video v2 (ref01-inspired look) | `final/transmissao_sinaptica_glutamatergica_v2.mp4` (not versioned) |
| 20 s drawing-craft test | `final/tests/craft20_test_1080p30.mp4` (not versioned), code `scenes/craft_test/craft20.py` |
| Reference analyses | `research/style_refs/ref01_analysis.md`, `research/style_refs/medmanim_analysis.md` |
| Agent Skill | `skill/manim-scientific-animation/` (SKILL.md, references/, lib/, scripts/, examples/, templates/) |
| Script / narration | `script/roteiro.md`, `script/narration.json`; audio in `audio/narration/` |
| Storyboard / art direction | `storyboard/storyboard.md`, `storyboard/art_direction.md`; style analysis `research/style_refs/ref01_analysis.md` |
| Scene code | `scenes/synapse_glutamate/` (`synapse.py`, `world.py`, `style.py` — `STYLE=v2` switch), `scenes/lib/` |
| Timeline / SFX | `config/timeline.json`, `config/sfx_events.json`, `audio/sfx/` |
| Tools | `tools/` (render_scenes.sh, mix.py, contact_sheet.py, sync_sheet.py, compare_sheet.py, tts_gemini.py, audio_review.py …) |
| Reports | `reports/01_environment_audit.md`, `02_tech_test.md`, `03_tts_test.md`, `04_final_render.md`, `review_report.md`, `limitations_and_next_steps.md`, loudness JSON/TXT |
| Contact sheets | `inspection/contact_sheets/final_v1_1s_*.png`, `final_v2_1s_*.png`, `compare_v1_v2_ref.png`, `craft20_hq_*.png`, `compare_craft20_ref.png` |

## Reproduce
```bash
uv venv .venv && uv pip install -r requirements.lock.txt      # + apt deps listed in reports/01
FORCE=1 tools/render_scenes.sh -qh --fps 30                    # v1 -> tmp/media_hq/full_video.mp4
STYLE=v2 OUT=tmp/media_v2 FORCE=1 tools/render_scenes.sh -qh --fps 30
.venv/bin/python tools/mix.py tmp/media_hq/full_video.mp4 final/transmissao_sinaptica_glutamatergica_v1.mp4
.venv/bin/python tools/mix.py tmp/media_v2/full_video.mp4 final/transmissao_sinaptica_glutamatergica_v2.mp4
```
TTS needs `GEMINI_API_KEY` in the environment (read inside Python only; never stored in the repo).

## Status
Both MP4s measured −16.0 LUFS / TP −4.9 dBFS on the file. Frames reviewed on contact sheets. **No human scientific or
aesthetic review yet** — see `reports/review_report.md` and `reports/limitations_and_next_steps.md`.
