# Mixing and loudness (FFmpeg)

`scripts/mix.py VIDEO OUT.mp4 [--lufs -16] [--tp -1.5] [--sfx-gain -4] [--no-sfx]`
1. Stems: narration placed at timeline starts (resampled 24k→48k), SFX from `config/sfx_events.json` → `audio/mix/*.wav`.
2. Graph: voice `highpass=70, acompressor(threshold −20 dB, ratio 2.5)`; SFX `highpass=40, lowpass=9000`;
   `sidechaincompress` (SFX ducked by voice); `amix normalize=0`; fade in 0.4 s / fade out 1.4 s.
3. Two-pass `loudnorm` (I = target, TP = −1.5, LRA 11, measured values from pass 1, `linear=true`) + `alimiter`
   as a safety net.
4. Mux AAC 192 kb/s, `-c:v copy` (video untouched), `+faststart`.
5. Measure the *final MP4*: `ebur128=peak=true` → integrated LUFS, LRA, true peak → `reports/loudness.json`.
   Accept: |I − target| ≤ 0.5 LU and TP ≤ −1.0 dBTP (we target −1.5). Report measured numbers, not targets.
Also check intelligibility by ear/ASR at the loudest SFX moments and that nothing clips in stems.
