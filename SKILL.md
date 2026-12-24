---
name: scriptreel
description: Make videos from a script. Creates launch videos, product demos, promo and sale ads, 16:9 social media videos, vertical 9:16 YouTube Shorts and news clips from footage, teasers, announcement and explainer clips as a finished 1080p MP4. Includes a natural AI voiceover (local text-to-speech, checked word by word), word-timed kinetic captions, 3D product shots, particles, music and sound effects. Free and fully local on macOS, Windows and Linux, with no API keys or subscriptions. Use whenever the user asks to create, generate or make a video, promo, ad, trailer, teaser, explainer, voiceover video, text-to-video or script-to-video, or wants a video instead of static images for a launch, sale or announcement.
---

# scriptreel

**Script in, MP4 out.** Everything runs locally: no video or voice cloud services, no subscriptions.

```
script.txt ──► reel voice ──► vo/*.wav + words.json   (local TTS, STT-verified, paced)
           └─► reel timeline ──► timeline.js           (every visual keyed to a spoken word)
                 reel stills ──► contact sheet          (look before the full render)
                 reel audio  ──► mix.wav                (music + sfx + ducking under the voice)
                 reel render ──► out/film-<theme>.mp4 (+ --gif)  and a check sheet from the MP4
```

## First run (do this before anything else)

The CLI lives next to this file: `<skill dir>/bin/reel`. On Windows it is `<skill dir>\bin\reel.cmd`. The skill dir is wherever this SKILL.md is, for example `~/.claude/skills/scriptreel`, or a project's `.claude/skills/scriptreel` when it was installed with `npx skills add muhammad-hassan-ahmad/scriptreel`.

1. Run `<skill dir>/bin/reel doctor`.
2. If anything shows ✗, the one-time setup hasn't run. **Ask the user first**, because it downloads several GB of voice models. Then run:
   - macOS / Linux: `<skill dir>/setup.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File <skill dir>\setup.ps1`

   The setup needs no admin rights and installs only into the user's own folder.
3. Run `reel doctor` again. Every line should show ✓.

## Three ways to make a film

1. **Auto (just a script).** `reel new my-film --auto`, edit `script.txt`, then `reel all my-film`. The engine builds the scenes from the script:
   - `hook` lines slam in one sentence at a time. A sentence that starts with "No / Stop / Don't / Never / Tired" gets a strike.
   - The first `slow` line is the reveal: a music drop, then a 3D device.
   - `line` and `list` lines become kinetic captions, with each word appearing as it is spoken. The 3D device alternates sides.
   - The last line is the finale: the brand wordmark, built from particles, plus the CTA.
2. **Hand-made (custom scenes).** `reel new my-film`. Edit `storyboard.json` (scenes, word-keyed events, sound effects), `film.html` (DOM scenes using the `data-*` animation system) and `world3d.js` (3D props and `SHOTS`). The template is the promo film for this skill; read it as a worked example.

3. **News (vertical Short from real footage).** `reel new my-short --news`. Edit `script.txt` and `visuals.json`, put clips and photos in `media/`, then `reel all my-short`. Default 1080x1920; `# format: 16:9` for widescreen. The shot options are in the README under "News mode". Rules:
   - **Check every fact in the script against a source you read**, and list it in `post.sources`.
   - Use only footage the user owns or that is openly licensed (Wikimedia Commons, NASA, press kits). Never rip someone else's video. Record author and licence in `credits`; `reel package` refuses a shot without one.
   - Set `"file": true` in `credits` for footage that is not from the event being reported.
   - First line: `hook`, the surprising fact, no greeting. Aim for a cut every 1.5-3 s, and one line with your own point, not only a recap.
   - For money or trading topics, do not promise returns or tell viewers what to buy.
   - Look at the contact sheet: the subject must not sit behind the captions, and a clip must not run out (prep prints a warning).

## Writing the script (all modes)

```
# brand: Aurelo Band            wordmark + 3D screen + kicker
# cta: Try it free →           end-card button
# tagline: Made with ScriptReel
# device: phone | watch | none
# theme: dark | light          light = white studio (best when the product is dark)
# say: Aurelo = Or-el-oh          pronunciation for unusual names (screen keeps the real spelling)
L0 | hook | Tired of boring product posts? Stop scrolling.
L1 | slow | Meet *Aurelo Band*.
L2 | line | It tracks your *focus*, your *sleep*, and your *energy*, all day.
L3 | slow | Aurelo Band. Try it free today.
```

- Styles:
  - `hook` is for punch sentences. Each sentence is generated as its own take and joined with natural breaths.
  - `slow` is for the reveal and the CTA, read about 12% slower.
  - `line` is for normal narration, read about 6% slower.
  - `list` is for fast feature lists and acronyms, read at natural speed.
- `*stars*` highlight words on screen. Each starred word also gets a sound blip.
- Keep each line to 15 words or fewer. 4–7 lines make a 12–30 s film; lines are about 2.5–3.5 words per second.
- Acronyms are spelled out for the voice automatically (USB, GPU, 3D, MP4…). Add others to `voice/presets.json → spell`.

## Your job when using this skill

1. **Agree the register first:** launch trailer (energetic, dark, particles) or calm explainer (light). Also ask who watches it, and what they already know. Don't build on assumptions.
2. Write `script.txt`. Prefer auto mode unless the user needs custom scenes such as product UI mock-ups or specific props.
3. `reel voice`. If it prints `NEEDS A LISTEN / REWRITE`, fix the line: add a `# say:` pronunciation, or rewrite it.
4. `reel timeline`, then `reel stills`, then **look at the contact sheet** (Read the PNG). Check contrast: is the product visible on the background? Check overlaps and text sizes.
5. `reel audio`, then `reel render --gif`, then look at `out/check-<theme>.png`. It is built from the final MP4.
6. Report the MP4 path, its duration, and **which lines the user should listen to**. You cannot hear the audio. A pass from the STT check is necessary, but it doesn't prove the line sounds right.

## Rules learned the hard way

- **The voice is the clock.** Never fit the voice to a beat grid. All animation keys off spoken words (`"L2:focus+0.1"` refs, or tokens in auto mode).
- **Never splice silence into a take or stitch single words together.** To get pauses, use `hook` style, which joins full-sentence takes.
- **Pace like a speaker:** slower at the open and the CTA, faster through lists. The pitch-preserving stretch is kept only if the STT check still matches; a stretch once garbled an acronym.
- **Unknown brand names** get mispronounced by the TTS and misheard by the STT. Add `# say:`. The STT check treats brand words as wildcards, but every other word must still match exactly.
- **A dark product on a dark background disappears.** Use `# theme: light`, or keep the rim light and backlight, which are on by default in dark mode.
- In the hand-made mode, event names must not clash with timeline keys (`voice`, `scenes`, `drop`, …). `reel timeline` refuses them.
- ES modules don't load from `file://`, so the renderer serves the project over loopback HTTP.

## Requirements

- macOS on Apple Silicon: MLX runs the voice, and AVFoundation does the encoding and pacing (fastest).
- Windows, Linux, or an Intel Mac: Chatterbox on PyTorch (an NVIDIA GPU if present, else the CPU), faster-whisper for the check, and ffmpeg from the `imageio-ffmpeg` package. `REEL_BACKEND=torch` forces this path anywhere.
- Node 22+, Google Chrome, Xcode command line tools, and `uv`.
- About 10 GB of disk for the voice models, which download on first use into `~/.cache/huggingface`.
