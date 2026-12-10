---
component: script-writing
description: >-
  Write short-form scripts in one of two modes, retention or storytelling. Time narration against the target
  duration and map spoken lines to visuals, caption highlights, and sound cues before animation.
---
# Script writing

## Choose one short-form mode

Follow the user's choice when specified. Otherwise choose by what keeps the viewer watching.

- **[Retention](./retention.md)** for a tip, explainer, comparison, or promo built around an answer or result. Use hook → lock-in → body block → rehook and next block as needed → payoff → optional CTA.
- **[Storytelling](./storytelling.md)** for a narrative built around what happens. Choose the story type → matching structure → story beats → visual format.

Keep the two outlines separate. Both feed the same runtime, beat list, and directing workflow below. For a longer explainer, plan a fresh question or payoff for each section.

## Shared handoff

## Length math (Kokoro af_heart at speed 1.0 speaks ~160-170 wpm including short pauses)
| Target | Words (at 165 wpm) |
|---|---|
| 15 s | ~40 |
| 30 s | ~80 |
| 45 s | ~120 |
| 60 s | ~165 |
| 90 s | ~245 |
`words = seconds * 165 / 60`, then subtract ~2 words per line break (each line adds `gap_s` 0.25 s of silence).
After `make_voice.py`, read `audio/voice_meta.json -> wpm_overall` and duration. Too long: cut words. Too short:
add a concrete detail. Never speed the voice up or time-stretch it to fit.

## Line rules
- Put the hook or compelling story moment in the first 1–2 seconds. Keep the opening line short enough to speak in that time.
- One sentence per `lines` entry, 6-16 words. Short words, active verbs, present tense.
- Write numbers, symbols and abbreviations as spoken ("forty percent", "A I" or a word, "and" not "&"): the aligner
  only matches letters.
- Avoid tongue twisters and lists of names; read every line aloud once.
- Mark 1-2 highlight words per line (nouns/numbers that carry the meaning) for keyword-coloured captions.
- Facts: only claims you can source; keep a `sources.md` next to the project for anything non-obvious.

## Beat list (write before any visuals)
```
| # | line (spoken) | seconds | visual (what moves) | caption keyword | sfx |
```
Put the spoken lines in `project.json` under `lines`. Give each beat a meaningful visual change. Use the [visual beat guide](../master-video/visual-beats.md) to lock cues to aligned speech and the [directing pass](../master-video/directing-pass.md) to plan the key shots.

## Visual safe zones while writing on-screen text
Title/hook text sits in the top card (8-25% height in 9:16), captions in 70-90%; on-screen text <= 6 words and
must not repeat the caption word for word.
