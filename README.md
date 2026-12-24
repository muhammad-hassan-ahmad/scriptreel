# ScriptReel: script to launch video (free, local, AI voiceover + 3D)

[![GitHub stars](https://img.shields.io/github/stars/muhammad-hassan-ahmad/scriptreel?style=social)](https://github.com/muhammad-hassan-ahmad/scriptreel/stargazers)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![macOS · Windows · Linux](https://img.shields.io/badge/runs%20on-macOS%20%C2%B7%20Windows%20%C2%B7%20Linux-1A56A0)
![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Claude%20Code-D97757)

**Stop posting static images for your launch. Turn a short script into a launch video with AI voiceover, 3D models and music, on your own computer.**

https://github.com/user-attachments/assets/a3f4cd88-921b-44ab-85b6-b41a213a051a

▶ The 17-second promo above (720p, with sound) was made with ScriptReel itself, from a 4-line script. It is also on the [promo page](https://muhammad-hassan-ahmad.github.io/scriptreel/), and a download copy is in [`docs/promo.mp4`](docs/promo.mp4).

ScriptReel is a [Claude Code](https://claude.com/claude-code) skill (an Agent Skill, `SKILL.md`) with a small CLI called `reel`. You write 4–5 lines of script, and it makes a finished launch, promo or sale video:

- 🎙️ **A natural AI voiceover** on your own machine. Each line is checked by speech-to-text and regenerated if a word comes out wrong. The pacing follows a human speaker: unhurried at the open and the CTA, quicker through lists.
- 🔤 **Word-timed captions.** Every caption, slam and effect lands on the word that is being spoken. `*Starred*` words light up and get a sound hit.
- 📱 **3D device shots** (three.js), particles, light leaks, crash-zoom cuts and film grain, in dark or white-studio themes.
- 🎵 **Original music and sound design**, synthesized in code and ducked under the voice. No samples, no licensing.
- 🗣️ **Your brand name pronounced right.** One `# say:` line fixes any unusual name; the screen keeps the real spelling.
- 🎬 **A 1080p MP4 and a GIF preview**, plus a contact sheet of frames from the final file so you can check it before posting.

It needs no cloud video or voice service, no API keys and no subscription. Your scripts and videos stay on your machine.

> ⭐ **If ScriptReel saves you time, please star the repo.** Stars help other people (and AI agents) find it.

## What can you do with it?

- 🚀 **Launch videos** for a new product, app or feature
- 🏷️ **Promo and sale ads**: "Stop posting static images, post this instead"
- 📱 **Product demos and teasers** with 3D device shots
- 📣 **Announcement and explainer clips** for LinkedIn, X and YouTube (16:9, 1080p)
- 🎙️ **Voiceover videos** from plain text: a natural AI narrator, no microphone needed

## Install in one line (any agent that supports Agent Skills)

```bash
npx skills add muhammad-hassan-ahmad/scriptreel
```

Then ask your agent: *"make a 20-second launch video for my app"*. On first use, the skill runs its one-time setup (with your OK).

**Claude Code plugin** (one step, Claude Code 2.1.275 or later):

```
/plugin install scriptreel --marketplace muhammad-hassan-ahmad/scriptreel
```

## Quick start

**Claude Code (macOS / Linux)**

```bash
git clone https://github.com/muhammad-hassan-ahmad/scriptreel.git && cd scriptreel
./install.sh                      # installs the skill + one-time setup (no sudo)
```

**Claude Code (Windows, PowerShell)**

```powershell
git clone https://github.com/muhammad-hassan-ahmad/scriptreel.git; cd scriptreel
powershell -ExecutionPolicy Bypass -File install.ps1     # skill + one-time setup, no admin rights
```

1. Create a film: `reel new my-film --auto`. On Windows, use `reel.cmd`. Both are in `~/.claude/skills/scriptreel/bin/`.
2. Write your script in `my-film/script.txt`. See the next section.
3. Run `reel all my-film`. That project folder looks like this:

```
my-film/
  script.txt     your script (the only file you edit in auto mode)
  vo/            voice lines + words.json (word timings and checks)
  timeline.js    scenes and events, keyed to spoken words
  mix.wav        music + sound effects + voice
  out/           film-dark.mp4, film-dark.gif, check-dark.png
```

4. Or just ask Claude Code: *"make a 20-second launch video for my app, here's what it does…"*. The skill writes the script, renders the film and checks the frames.

All commands:

```
reel new <dir> [--auto|--news]  new film (auto: script only; news: vertical Short from footage; default: the promo template)
reel voice <dir>            local AI voice -> vo/*.wav + words.json
reel timeline <dir>         word timings -> timeline.js
reel stills <dir>           a few frames + contact sheet, to check the look fast
reel audio <dir>            music + sfx + voice mix -> mix.wav
reel render <dir> [--theme light|dark] [--gif] [--bitrate 6000000]
reel package <dir>          news mode: cover, captions.srt and post.md
reel all <dir>              everything above, in order
reel doctor                 check the toolchain
```

## The script is the whole input

```text
# brand: Aurelo Band
# cta: Try it free →
# device: phone            # phone | watch | none
# theme: dark              # dark | light (white studio)
# say: Aurelo = Or-el-oh   # pronunciation for unusual names
L0 | hook | Tired of boring product posts? Stop scrolling.
L1 | slow | Meet *Aurelo Band*.
L2 | line | It tracks your *focus*, your *sleep*, and your *energy*, all day.
L3 | line | Set it up in *seconds*, and it learns *your* rhythm.
L4 | slow | Aurelo Band. Try it free today.
```

More `# say:` examples. The names below are made up; each spelling is just a hint for the voice, not any brand's official pronunciation.

| Pattern | Name on screen | Add to `script.txt` |
|---|---|---|
| Acronym, spelled letter by letter | QXLR | `# say: QXLR = Q X L R` |
| Acronym, spelled letter by letter | ZBK | `# say: ZBK = Zee Bee Kay` |
| Name with a silent letter | Psyntra | `# say: Psyntra = Syn-trah` |
| Name with a silent letter | Knovell | `# say: Knovell = No-vell` |
| Product name that contains a number | Velto 8 | `# say: Velto 8 = Velto Eight` |
| Product name that contains a number | Orbin 3 | `# say: Orbin 3 = Orbin Three` |
| Non-English name | Sorynka | `# say: Sorynka = So-rin-kah` |

| style | what you get |
|---|---|
| `hook` | Punch sentences slam onto the screen, each recorded as its own take. Sentences that start with "No / Stop / Don't…" get a red strike. |
| `slow` | The reveal: a music drop, a flash, the 3D device and a big title. The last line becomes the wordmark and CTA end card. |
| `line` | Kinetic captions, with each word appearing as it is spoken, next to a rotating 3D device. |
| `list` | Like `line`, at natural speed. Good for feature lists and acronyms. |

## News mode: vertical Shorts from real footage

`reel new my-short --news` makes a 9:16 video (1080x1920) from your clips and photos, for YouTube Shorts, Reels and TikTok. Add `# format: 16:9` to `script.txt` for a widescreen version of the same film.

1. Write `script.txt`, one line per beat, as in the other modes.
2. Put footage in `my-short/media/` and list the shots in `visuals.json`. A line can have several shots, and each cut lands on a spoken word:

```json
"L2": [ { "src": "media/launch.mp4", "in": 8.5, "focus": [0.5, 0.4], "zoom": [1.0, 1.1] },
        { "at": "L2:14", "src": "media/earth.jpg", "stat": { "value": 14, "label": "orbits of Earth" } } ]
```

3. Run `reel all my-short`.

| In a shot | What it does |
|---|---|
| `in`, `speed` | Where the clip starts (seconds), and how fast it plays |
| `focus`, `zoom` | The point to keep in frame (0-1), and a slow push from one zoom to another |
| `at` | The word this shot cuts in on, such as `"L2:tower"` |
| `stat` | A big number that counts up: `value`, `prefix`, `suffix`, `label` (or `text`) |
| `checks` | A checklist; each item appears on its own word |
| `versus` | Two words with a "not equal" sign between them |
| `scene` | Use instead of `src` when no footage exists: the name of a drawing in the project's own `scenes.js` (`export default async (canvas, W, H) => ({ name(a, p, t, shot) { ... } })`, three.js is bundled). Any `..._at` key takes a word reference. Put `scene_note` in `visuals.json` for the on-screen label, and list images used by scenes in `scene_media` so they are credited |

Add `"outro": {"name": "Your channel", "logo": "media/logo.png", "like": "Like"}` to `visuals.json` to show your name and a like prompt over the last line.

`out/` then holds the MP4 (loudness set to -14 LUFS), `cover.jpg`, `captions.srt`, and `post.md` with the title, description, tags, sources and footage credits. **`reel package` fails if any clip or photo has no author and licence in `credits`.** Use footage you own or that is openly licensed (public domain, CC BY), and set `"file": true` on anything that does not show the event itself, so the screen says FILE FOOTAGE.

Numbers can be written normally (`14`, `22.5`, `$1.5B`, `42%`): the voice says them in words and the check understands both forms.

News mode needs ffmpeg on every platform. Windows and Linux already have it from setup; on a Mac, install it with `brew install ffmpeg`.

**Built with Claude Opus 5.6.** ScriptReel does not call any Claude model when it runs, so changing the model in your agent does not change the renderer. News mode, the vertical layout and spoken numbers were written with Opus 5.6; the launch-film modes were written with Opus 5.5.

## Quality checks

| Check | What happens | Why |
|---|---|---|
| Every voice line | Speech-to-text must hear **exactly** the script. If not, the line is regenerated with a new seed (up to 6 tries). | A neural voice sometimes says the wrong word ("used bundle" for "USB dongle"). |
| Brand names | `# say:` sets the pronunciation, and brand words are checked loosely. | Invented names trip up both the voice and the check. |
| Pace | Lines are slowed or sped up with the pitch kept. The change is kept only if the line still checks out. | Stretching once garbled an acronym. |
| Punch lines | Each sentence is a separate take, joined with natural breaths. | Splicing silence into one take sounds robotic. |
| Audio mix | The voice and music levels are measured. A silent voice track fails the build. | You can't always listen before posting. |
| Final file | A contact sheet is made from frames of the **finished MP4**, not the source. | It catches encode or layout problems before anyone sees them. |

## How it works

```
script.txt ─► Chatterbox TTS ─► speech-to-text check + word timestamps ─► pitch-preserving pace
           ─► timeline.js (scenes + events keyed to spoken words)
           ─► film.html (DOM scenes + canvas FX + three.js) rendered frame-by-frame in headless Chrome / Edge
           ─► synth.mjs (music, sfx, ducking) ─► H.264/AAC ─► MP4

                     Apple Silicon Mac            Windows · Linux · Intel Mac
voice                Chatterbox on MLX (GPU)      Chatterbox on PyTorch (NVIDIA GPU or CPU)
word check           Parakeet (MLX)               faster-whisper
encode / pace        AVFoundation                 ffmpeg (bundled via imageio-ffmpeg)
```

Every frame is a pure function of time `render(t)`, so renders are deterministic and run in parallel.

For custom films with your own UI mock-ups, props and camera moves, use the hand-made mode. `reel new my-film` gives you three files to edit:
- `storyboard.json`, with word-keyed events like `"L2:voice+0.1"`
- `film.html`, with a small `data-in / data-slam / data-shine / data-strike / data-check` animation system
- `world3d.js`, with `SHOTS` per scene

The promo above is that template.

## Requirements

| | macOS (Apple Silicon) | Windows 10/11 | Linux |
|---|---|---|---|
| Node 22+ | ✓ | ✓ | ✓ |
| Browser | Chrome | Chrome or Edge | Chrome / Chromium |
| [uv](https://docs.astral.sh/uv/) | ✓ | ✓ (`winget install --id astral-sh.uv -e`) | ✓ |
| Extra | Xcode command line tools | – | – |
| Voice runs on | Apple GPU (fast) | CPU (works; slower) · NVIDIA GPU if you install a CUDA build of PyTorch | NVIDIA GPU automatically, else CPU |

ffmpeg needs no separate install (except for news mode on a Mac): it comes inside the `imageio-ffmpeg` Python package. Allow about 10 GB of disk for the voice models, which download on first use. On a CPU, a line of voice takes roughly 10–40 s; the render itself is fast everywhere.

## FAQ

**Is it free?**
Yes. It's MIT licensed, with no API keys, no subscriptions and no watermark screens. Everything runs on your machine.

**Does my script leave my computer?**
No. The voice, the speech check, the rendering and the encoding all run locally.

**Does it work on Windows?**
Yes. Use `install.ps1`. The voice runs on the CPU, or on an NVIDIA GPU if you have a CUDA build of PyTorch. Apple Silicon Macs use the Apple GPU and are the fastest.

**How long does a video take?**
A 20 s video renders in about 10–20 s. The voice takes about 1 min per line on a Mac's GPU, or 10–40 s per line on a CPU.

**My brand name is pronounced wrong.**
Add `# say: Aurelo = Or-el-oh` to `script.txt`. The voice uses that spelling, and the screen keeps the real one.

**How do I put the video on GitHub with a player?**
Drag the `.mp4` into the README editor on github.com. GitHub uploads it and shows a player, as at the top of this page. For a preview that autoplays, use `reel render --gif` and commit the GIF.

**Vertical 9:16 reels?**
Yes, in news mode: `reel new my-short --news`. The 3D launch-film modes are 16:9.

**Which agents does it work with?**
Any agent that loads `SKILL.md` skills and can run shell commands. It was built with Claude Code.

## Files

```
SKILL.md                    agent instructions + rules
bin/reel, bin/reel.cmd      the CLI (macOS/Linux, Windows)
engine/render.mjs           headless Chrome / Edge frame renderer
engine/build_timeline.py    script + word timings -> timeline (auto and hand-made modes)
engine/synth.mjs            music, sound design and the voice mix
engine/media.py             encode + check frames (AVFoundation or ffmpeg)
voice/vo.py, presets.json   local voice, speech-to-text check and pacing
engine/news.py              news mode: footage prep and the post package
voice/numbers_spoken.py     numbers as they are spoken
template/, template-auto/   the hand-made promo and the script-only film
template-news/              vertical Shorts from footage
setup.sh, setup.ps1         one-time setup (user scope, pinned packages)
docs/                       promo video, GIF, promo page, social preview
```

## Security

This repo is protected:
- Every change needs a code-owner review.
- There are no force pushes or deletions, and tags are immutable.
- Secret scanning, push protection, Dependabot and CodeQL are on.
- An outside sentinel checks every branch for hidden or auto-running code and puts back any security setting that is changed.

Setup installs only into your user folder, with no sudo or admin rights. Every package is pinned from PyPI or npm, and three.js is integrity-checked. The renderer serves your project on `127.0.0.1` only. See [SECURITY.md](SECURITY.md) for how to report a vulnerability.

## Author

Built by [Muhammad Hassan](https://github.com/muhammad-hassan-ahmad), founder of [Innovator Solution](https://innovatorsolution.com), which builds AI agents and automation for businesses. He uses it for his own product launches. [SafeReach](https://github.com/muhammad-hassan-ahmad/safereach-linkedin)'s launch video was made with it too.

## Licence

MIT, see [LICENSE](LICENSE). Third-party models and libraries are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
