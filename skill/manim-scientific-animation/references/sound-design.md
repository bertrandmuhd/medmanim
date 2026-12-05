# Sound design

Purpose: reinforce **state changes, interactions, reveals and transitions** — not every motion. Silence is a tool.

- Synthesize programmatically (`scripts/sfx.py`, 48 kHz, normalized −6 dBFS): `swell` (low sine pad for openings/reveals),
  `pulse`/`tick` (electrical events, decreasing gain along a propagation), `click(pitch)` (channel/receptor/transporter
  state changes), `whoosh(dur)` (camera travel; filtered noise), `shimmer` (concentration build-up), `zip` (molecular
  zippering), `bloop` (fusion/release), `spark` (threshold crossing), `chime` (conclusion).
  Licensed libraries are fine too; record source/licence.
- Log cues from scene code at the exact animation time: `self.sfx("click", t=..., gain_db=-13, pitch=0.7)` →
  `config/sfx_events.json`; the mixer places them sample-accurately. Changing timing in code moves the sound with it.
- Levels: SFX stem ~9–12 LU below narration (synapse: narration −17.7 LUFS vs SFX −26.6 LUFS before mix), ducked
  further under speech by sidechain compression. Low-pass harsh content (≤ 9 kHz), high-pass rumble.
- Budget: ~1–3 cues per scene; vary timbre and gain; repeated events get decreasing gains or pitch variation.
- No music by default; if used, very low, no lyrics, ducked.
