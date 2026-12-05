# Narration with Gemini TTS (pt-BR documentary voice)

**Key handling**: `GEMINI_API_KEY` (fallback `GEMINI_API_KEY_2/_3`) read from the environment *inside Python*.
Never echo, print, log, write to files or commit it. Error messages must not include request headers.

## Verified API usage (google-genai 3.6.1, 2026-11)
```python
from google import genai
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})
r = client.interactions.create(
    model="gemini-3.8-flash-tts",
    input=[{"type": "user_input", "content": [{"type": "text", "text": TEXT,
            "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
    response_format={"type": "audio", "mime_type": "audio/l16", "sample_rate": 24000},
    generation_config={"speech_config": [{"voice": VOICE}]})
```
Raw 16-bit PCM → wrap as WAV (see `scripts/tts_gemini.py`). Voice catalogue: `client.voices.list(language_code=["pt-BR"])`
(107 pt-BR voices at the time). **Always re-check the official docs** (ai.google.dev/gemini-api/docs) for current model
names; at writing: `gemini-3.8-flash-tts` (highest fidelity), `gemini-3.8-flash-lite-tts`; older previews exist.

## Voice casting
Synthesize the same ~30 s test paragraph containing the hardest terms with 3–5 voices and 2 style variants;
score with `scripts/audio_review.py --listen` (ASR transcript + per-term pronunciation + naturalness/tone/pace/clarity)
and signal stats (wpm, LUFS, pauses). Pick by naturalness + term accuracy, then *listen yourself if a human is available*.
In the synapse production `pt-br-storyteller-1` with style "calm, measured science documentary narration" won (10/10/10/10).

## Writing for TTS
- One idea per segment (3–10 s). Numbers as words ("menos setenta milivolts"). Acronyms as they are spoken
  ("PPSE" spelled; "AMPA" as a word). Avoid parentheses.
- `narration.json`: `model`, `voice`, `language`, `base_style` + per segment `id, scene, text, pause_before, hold_after,
  delivery` (specific interpretation instruction appended to base style — **fill it for every segment**: intent,
  emphasis word, energy), optional `take` to force a new take.
- Same voice + base style for the whole video for identity; `delivery` only modulates.

## Pipeline
`tts_gemini.py synth narration.json` → cache `audio/narration/cache/<sid>_<sha256(model|voice|style|text|fmt|take)>.wav`
→ silence trim (−45 dB, 80 ms pads, 5 ms fades) → `audio/narration/<sid>.wav` → `durations.json`.
Regenerate selectively: `--only s06,s18 --new-take`. Then `review_narration.py` → `reports/narration_review.json`;
fix wording or re-take segments with wrong stress, odd pauses or low scores; re-run `build_timeline.py`.
Limits: model-based review is an aid; a human listen is still the reference.
