# Audiovisual review loop

The verdicts of this loop are the gates in `qa-gates.md` (blocking). Silent videos skip steps 1's mix, 3 and the audio items.

A rendered MP4 is not a finished video. Loop until the log has no open blocking issues:

1. **Render preview** (`-ql`, all scenes, or scene by scene) and **mix** with real narration/SFX.
2. **Dense contact sheets**: `scripts/contact_sheet.py VIDEO inspection/contact_sheets/<tag> --every 0.5|1.0` for the whole
   video — *open and look at every sheet*. Then spot sheets at higher resolution (`--at t1,t2 --thumb 560`) around
   transitions and fast events (fractions of a second).
3. **Sync sheets**: `scripts/sync_sheet.py VIDEO <prefix> --fracs 0.15,0.5,0.9` shows the frame at each narration cue with
   the words being spoken — check that the named event is visible at that moment.
4. Checklist per scene: overlaps/clipping at frame edges; text size/legibility; leftover objects; popping; motion that
   contradicts physics/biology (direction, order, magnitude, scale); color meaning consistent; camera purpose;
   narration pronunciation (`review_narration.py`); SFX meaning/volume; holds long enough.
5. **Log** every issue → cause → fix → verification in `reports/review_report.md` (template in `templates/`).
6. Fix, re-render the affected scenes only (sections), re-inspect the same timestamps.
7. Final render (`scripts/render_scenes.sh -qh --fps 30`), concat, mix, measure loudness, ffprobe (codec, size, fps, duration),
   then a final full contact sheet pass on the *final* file.
8. Report honestly: what was inspected (how densely), what was measured, what still needs a human eye/ear.
