#!/usr/bin/env python3
"""Local voiceover (Chatterbox TTS) with a speech-to-text check on every line.

Backends (auto, or REEL_BACKEND=mlx|torch):
  mlx   : Apple Silicon Macs. Chatterbox + Parakeet on MLX (GPU).
  torch : Windows / Linux / Intel Macs. Chatterbox on PyTorch (CUDA if available, else CPU) + faster-whisper.

usage:
  $REEL_HOME/.venv/bin/python vo.py <script.txt|script.json> <outDir> [--preset NAME] [--only K1,K2] [--preview]   (REEL_HOME defaults to ~/.local/share/scriptreel)

script.txt: one line per VO line, `KEY | style | text` (styles: line, slow, list, hook). '#' starts a comment.
script.json: [{"key": "L0", "style": "hook", "text": "..."}, ...]

Output (outDir): <KEY>.wav (48 kHz mono float32), words.json (per-line word timings + checks), preview.wav (--preview).
Nothing leaves the machine.
"""
import argparse, json, os, platform, random, re, shutil, subprocess, sys
import numpy as np, scipy.io.wavfile as wavio
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from numbers_spoken import spoken
DEFAULT_HOME = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'scriptreel') if os.name == 'nt' else os.path.expanduser('~/.local/share/scriptreel')
VO_HOME = os.environ.get('REEL_HOME', DEFAULT_HOME)
STRETCH = os.path.join(VO_HOME, 'bin', 'stretch')
BACKEND = os.environ.get('REEL_BACKEND') or ('mlx' if sys.platform == 'darwin' and platform.machine() == 'arm64' else 'torch')
SR = 48000

ap = argparse.ArgumentParser()
ap.add_argument('script'); ap.add_argument('out')
ap.add_argument('--preset', default='launch'); ap.add_argument('--only', default='')
ap.add_argument('--preview', action='store_true')
A = ap.parse_args()
P = json.load(open(os.path.join(HERE, 'presets.json')))[A.preset]
os.makedirs(A.out, exist_ok=True)

ACRONYMS = ['ai']  # plus every acronym in a '# say:' header
SAY, WILD = {}, set()   # pronunciation overrides from the script header; brand words are checked loosely
def read_script(path):
    if path.endswith('.json'): return json.load(open(path))
    rows = []
    for ln in open(path):
        h = re.match(r'#\s*(say|brand)\s*:\s*(.+)', ln.strip(), re.I)
        if h:
            val = re.split(r'\s+#|\s+\(', h.group(2))[0].strip()
            if h.group(1).lower() == 'say':
                for pair in val.split(','):
                    if '=' not in pair: continue
                    a_, b_ = [x.strip() for x in pair.split('=', 1)]; SAY[a_] = b_
                    if re.fullmatch(r'[A-Z]{2,5}', a_): ACRONYMS.append(a_.lower())  # acronyms stay strict: "the eye" is not AI
                    else: WILD.update(re.sub(r'[^a-z0-9 ]', '', a_.lower()).split())
            else: WILD.update(re.sub(r'[^a-z0-9 ]', '', val.lower()).split())
            continue
        ln = ln.split('#', 1)[0].strip() if not ln.strip().startswith('#') else ''
        if not ln: continue
        k, st, tx = [x.strip() for x in ln.split('|', 2)]; rows.append(dict(key=k, style=st, text=tx))
    return rows

def tts_text(t):  # spell acronyms / brand names the way they should be spoken; on-screen text stays normal
    for a, b in {**P.get('spell', {}), **SAY}.items(): t = re.sub(rf'\b{re.escape(a)}\b', b, t)
    return spoken(t)
def same(expected, heard):
    # exact word-by-word match, except brand words (WILD) which may be heard as 1-3 arbitrary tokens
    # "$8" in a transcript may have been spoken as "eight" or "eight dollars": the word dollars is then optional
    e, h = norm(expected), norm(re.sub(r'\$(\d[\d,]*(?:\.\d+)?)(?![\d.,]*\d)(?!\s*(?:bn|[kmbt]|thousand|million|billion|trillion)\b)', r'\1 maybedollars', heard, flags=re.I))
    from functools import lru_cache
    @lru_cache(None)
    def go(i, j):
        if j < len(h) and h[j] == 'maybedollars' and (go(i, j + 1) or (i < len(e) and e[i] in ('dollar', 'dollars') and go(i + 1, j + 1))): return True
        if i == len(e): return j == len(h)
        if e[i] in WILD: return any(go(i + 1, j + k) for k in (1, 2, 3) if j + k <= len(h)) or go(i + 1, j)
        return j < len(h) and e[i] == h[j] and go(i + 1, j + 1)
    return go(0, 0)
def norm(s):
    s = s.lower().replace('-', ' ').replace('wifi', 'wi fi')
    for a in ACRONYMS: s = re.sub(r'\b' + r'[. ]*'.join(a) + r'\b\.?', a, s)  # "a.i." and "a i" are both AI
    for a, b in P.get('spell', {}).items(): s = s.replace(b.lower(), a.lower())
    s = spoken(s)
    return re.sub(r'[^a-z0-9 ]', '', s).split()

if BACKEND == 'mlx':
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model as load_tts
    from mlx_audio.stt.utils import load_model as load_stt
    tts = load_tts(P['tts_model']); stt = load_stt(P['stt_model'])
    def seed_all(seed): mx.random.seed(seed)
    def generate(text, s):
        a = np.concatenate([np.array(r.audio, dtype=np.float32) for r in tts.generate(text=text, exaggeration=s['exaggeration'], cfg_weight=s['cfg_weight'], temperature=s['temperature'], verbose=False)])
        return a, tts.sample_rate
    def transcribe(path):
        r = stt.generate(path); words = []
        for s in r.sentences:
            for t in s.tokens:
                if t.text.startswith(' ') or not words: words.append([t.text.strip(), round(float(t.start), 3), round(float(t.end), 3)])
                else: words[-1][0] += t.text; words[-1][2] = round(float(t.end), 3)
        return r.text, words
else:
    import torch
    from chatterbox.tts import ChatterboxTTS
    from faster_whisper import WhisperModel
    DEV = 'cuda' if torch.cuda.is_available() else ('mps' if torch.backends.mps.is_available() and os.environ.get('REEL_MPS') == '1' else 'cpu')
    print(f'voice backend: Chatterbox on PyTorch ({DEV}), check: faster-whisper', flush=True)
    tts = ChatterboxTTS.from_pretrained(device=DEV)
    stt = WhisperModel(P.get('stt_model_portable', 'small.en'), device='cuda' if DEV == 'cuda' else 'cpu', compute_type='float16' if DEV == 'cuda' else 'int8')
    def seed_all(seed): torch.manual_seed(seed); random.seed(seed); np.random.seed(seed)
    def generate(text, s):
        with torch.inference_mode():
            w = tts.generate(text, exaggeration=s['exaggeration'], cfg_weight=s['cfg_weight'], temperature=s['temperature'])
        return w.squeeze(0).detach().float().cpu().numpy().astype(np.float32), tts.sr
    def transcribe(path):
        segs, _ = stt.transcribe(path, language='en', word_timestamps=True, beam_size=5, vad_filter=False)
        text, words = [], []
        for seg in segs:
            text.append(seg.text.strip())
            for w in seg.words or []: words.append([w.word.strip(), round(float(w.start), 3), round(float(w.end), 3)])
        return ' '.join(text), words

def synth(text, s):
    a, sr = generate(tts_text(text), s)
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - int(.015 * sr)): idx[-1] + int(.025 * sr)]
    return resample_poly(a, SR, sr).astype(np.float32) if sr != SR else a

def stretch(src, dst, rate):
    # pitch-preserving slow-down: AVAudioUnitTimePitch on macOS, ffmpeg atempo elsewhere
    if os.path.exists(STRETCH):
        subprocess.run([STRETCH, src, dst, str(rate)], check=True, capture_output=True); return True
    try:
        import imageio_ffmpeg
    except ImportError:
        return False
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', src, '-filter:a', f'atempo={rate}', '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_f32le', dst], check=True)
    return True

def melody(a):
    """How much the pitch moves (semitones) and how fast it is (words are added by the caller): flat or rushed takes lose."""
    x = a[::3]; sr = SR // 3; n = int(.04 * sr); out = []
    for i in range(0, len(x) - n, n // 2):
        w = x[i:i + n] - x[i:i + n].mean()
        if np.sqrt((w * w).mean()) < .03: continue
        c = np.correlate(w, w, 'full')[n - 1:]; lo, hi = sr // 300, sr // 70; k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > .5 * c[0]: out.append(sr / k)
    if len(out) < 5: return 0.0
    o = np.array(out); m = np.median(o); o = o[(o > m * .6) & (o < m * 1.7)]
    return float(np.std(12 * np.log2(o / m)))

def take(text, s, tmp):
    """Generate until the STT transcript matches the script exactly. A preset with "takes" compares that many good takes and keeps the calmest, most melodic one."""
    good = []; words = len(text.split())
    for seed in P['seeds']:
        seed_all(seed); a = synth(text, s); wavio.write(tmp, SR, a); heard, _ = transcribe(tmp)
        ok = same(text, heard); rate = words / (len(a) / SR); mel = melody(a) if ok else 0
        print(f'   seed {seed}: {"ok " if ok else "MISS"} | {heard}' + (f' | {rate:.1f} words/s, pitch {mel:.1f}' if ok else ''), flush=True)
        if ok: good.append((min(mel, 5) * .4 - rate, a, seed))
        if len(good) >= P.get('takes', 1): break
    if not good: return a, seed, False
    _, a, seed = max(good, key=lambda g: g[0]); return a, seed, True

def sentences(text):  # a one word sentence is too short to voice well, so it stays with the next one
    out = []
    for p in re.split(r'(?<=[.?!])\s+', text.strip()):
        if out and len(out[-1].split()) < 2: out[-1] += ' ' + p
        else: out.append(p)
    return out

def vrms(x): v = x[np.abs(x) > 0.02]; return float(np.sqrt((v * v).mean())) if len(v) else 1.0

def syllables(text): return sum(max(1, len(re.findall(r'[aeiouy]+', re.sub(r'e$', '', w)))) for w in re.findall(r'[a-z]+', spoken(text).lower()))

def paces(text, a, s):
    """Speeds to try, best first. With "syllables_per_second" every line is brought to the same calm speed (never below "pace_min"), so no line sounds rushed next to another."""
    goal = s['pace']
    if s.get('syllables_per_second'):
        n = int(.05 * SR); talk = sum(np.abs(a[i:i + n]).max() > .03 for i in range(0, len(a), n)) * .05  # pauses do not count
        goal = min(1.0, max(s.get('pace_min', .82), s['syllables_per_second'] * talk / syllables(text)))
    out = []
    for f in (1, .66, .33):
        r = round(1 + (goal - 1) * f, 2)
        if r != 1.0 and r not in out: out.append(r)
    return out

report_path = os.path.join(A.out, 'words.json')
R = json.load(open(report_path)) if os.path.exists(report_path) else {}
only = set(filter(None, A.only.split(',')))
for row in read_script(A.script):
    k, st, text = row['key'], row['style'], row['text'].replace('*', '')  # *emphasis* is for the screen, not the voice
    if only and k not in only: continue
    s = P['styles'][st]; print(f'{k} [{st}] {text}', flush=True)
    tmp = os.path.join(A.out, f'.{k}_tmp.wav'); final = os.path.join(A.out, f'{k}.wav')
    if s.get('split'):  # punch lines: one full-sentence take each, joined with natural breaths (never splice a run-on take)
        parts = sentences(text); clips = []; seeds = []; ok_all = True
        for p in parts:
            a, seed, ok = take(p, s, tmp); ok_all &= ok; seeds.append(seed); clips.append((a, s['pause_after_question'] if p.endswith('?') else s['pause']))
        ref = float(np.median([vrms(c) for c, _ in clips])); out = []
        for i, (c, pause) in enumerate(clips):
            c = c * (ref / vrms(c)); f = 240; c[:f] *= np.linspace(0, 1, f); c[-f:] *= np.linspace(1, 0, f)
            out += [c] + ([np.zeros(int(pause * SR), np.float32)] if i < len(clips) - 1 else [])
        a = np.concatenate(out); seed = seeds; ok = ok_all
    else:
        a, seed, ok = take(text, s, tmp)
    a = a / (np.abs(a).max() + 1e-9) * 0.9; wavio.write(final, SR, a.astype(np.float32)); pace = 1.0
    for want in paces(text, a, s):  # pitch-preserving pace change (slower or 'fast'), kept only if it still transcribes exactly; a garbled one tries a gentler step
        if not stretch(final, tmp, want): break
        _, x = wavio.read(tmp); x = x.astype(np.float32); idx = np.where(np.abs(x) > 0.01)[0]; x = x[max(0, idx[0] - 720): idx[-1] + 1200]
        wavio.write(tmp, SR, x); heard, _ = transcribe(tmp)
        if same(text, heard): shutil.move(tmp, final); pace = want; break
        print(f'   pace {want} garbled it ("{heard}")', flush=True)
    if os.path.exists(tmp): os.remove(tmp)
    heard, words = transcribe(final); sr_, x = wavio.read(final)
    R[k] = dict(text=text, style=st, seed=seed, pace=pace, ok=ok and same(text, heard), heard=heard, dur=round(len(x) / SR, 3), words=words)
    print(f'   -> {final} {R[k]["dur"]}s ok={R[k]["ok"]}', flush=True)
    json.dump(R, open(report_path, 'w'), indent=1)

if A.preview:
    seq = []
    for row in read_script(A.script):
        f = os.path.join(A.out, row['key'] + '.wav')
        if os.path.exists(f): seq += [wavio.read(f)[1].astype(np.float32), np.zeros(int(.5 * SR), np.float32)]
    if seq: wavio.write(os.path.join(A.out, 'preview.wav'), SR, np.concatenate(seq))
bad = [k for k, v in R.items() if not v['ok']]
print('ALL LINES VERIFIED' if not bad else f'NEEDS A LISTEN / REWRITE: {bad}')
