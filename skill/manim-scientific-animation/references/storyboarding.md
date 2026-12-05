# Storyboarding — narration anchors (narrated videos)

First write the geometry-first storyboard (`scope-and-planning.md` §5, `templates/storyboard.template.md`); this file adds
what a narrated video needs on top of it.

For each scene write (template: `templates/storyboard.template.md`):
1. **Learning goal** — one sentence the viewer should be able to say afterwards.
2. **Visual idea** — the representation and why it carries the mechanism (not just depicts the organ).
3. **Causal chain on screen** — ordered state changes (A changes → B becomes possible → C happens → measurable D).
4. **Anchors** — `segment id + fraction` → visual event. Anchor the *start* of an event to the word that names it
   ("se abre" at 70 % of s16 → `self.at("s16", 0.7)`). Estimate fraction by character position; verify with sync sheets.
5. **Camera** — where attention is; scale change only when the scale *matters* (overview → mechanism → consequence).
6. **Holds** — observation time after dense information (graphs need 1.5–3 s).
7. **Sound** — at most 1–3 cues per scene, each tied to a state change.
8. **Continuity in/out** — what persists from the previous scene and what the next scene inherits.

Rules of thumb
- One focal action at a time; new element = new color/label only when introduced by the narration.
- Re-use the same object through the whole video (a vesicle that docks is the one that fuses).
- Plan an integration scene: pull back, replay the chain quickly, transform labels into a summary structure.
- Keep a scene table with start/end from `config/timeline.json`; durations differ by complexity.
