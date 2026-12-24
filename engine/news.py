#!/usr/bin/env python3
"""News mode media steps (footage under captions). Needs ffmpeg.

usage:
  news.py prep    <project> [fps=30]   cut, crop and scale every shot in timeline.js to the film size -> .media/
  news.py package <project>            out/captions.srt and out/post.md (title, description, tags, sources, credits)
"""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from media import ffmpeg, run

VIDEO = ('.mp4', '.mov', '.webm', '.mkv', '.m4v')

def load(proj): return json.loads(re.sub(r'^window\.TL\s*=\s*|;\s*$', '', open(f'{proj}/timeline.js').read()))
def save(proj, TL): open(f'{proj}/timeline.js', 'w').write('window.TL = ' + json.dumps(TL, indent=1) + ';\n')

def cover_filter(w, h, focus):
    x, y = focus
    return f'scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1'

def prep(proj, fps='30'):
    TL = load(proj); W, H = TL['size']; fps = float(fps); out = f'{proj}/.media'
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    even = lambda v: int(round(v / 2)) * 2
    for i, s in enumerate(TL['shots'] + [TL['cover']] if TL.get('cover') else TL['shots']):
        if 'scene' in s: continue  # drawn live by the project's scenes.js
        src = f'{proj}/{s["src"]}'
        if not os.path.exists(src): sys.exit(f'missing footage: {src}')
        focus = s.get('focus', [0.5, 0.5]); k = max(1.0, max(s.get('zoom', [1.0]))) # tight zooms keep source detail
        k = min(k, 1.6); w, h = even(W * k), even(H * k)
        if src.lower().endswith(VIDEO):
            if 't0' not in s: sys.exit('the cover must be a photo')
            d = f'{out}/{i:02d}'; os.makedirs(d); dur = s['t1'] - s['t0'] + 0.1
            run([ffmpeg(), '-y', '-loglevel', 'error', '-ss', str(s.get('in', 0)), '-i', src, '-t', f'{dur * s.get("speed", 1):.3f}', '-an',
                 '-vf', f'setpts=PTS/{s.get("speed", 1)},fps={fps},{cover_filter(w, h, focus)}', '-q:v', '3', f'{d}/%05d.jpg'])
            n = len(os.listdir(d)); need = int((s['t1'] - s['t0']) * fps)
            if not n: sys.exit(f'no frames from {src} at {s.get("in", 0)}s: is the clip shorter than that?')
            if n < need - 2: print(f'  ! shot {i} ({s["src"]}) runs out after {n / fps:.1f}s of {need / fps:.1f}s and holds its last frame')
            s.update(dir=f'.media/{i:02d}', frames=n, fps=fps)
        else:
            run([ffmpeg(), '-y', '-loglevel', 'error', '-i', src, '-vf', cover_filter(w, h, focus), '-frames:v', '1', '-q:v', '2', f'{out}/{i:02d}.jpg'])
            s['file'] = f'.media/{i:02d}.jpg'
    save(proj, TL); print(f'media: {len(TL["shots"])} shots ready at {W}x{H}')

def stamp(t): ms = round(t * 1000); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'

def package(proj):
    TL = load(proj); V = json.load(open(f'{proj}/visuals.json')); P = V.get('post', {}); os.makedirs(f'{proj}/out', exist_ok=True)
    starts = dict(TL['voice']); cues = []
    for key, L in TL['lines'].items():
        cur = []
        for i, (tok, t) in enumerate(L['tokens']):
            cur.append((tok.replace('*', ''), t)); last = i == len(L['tokens']) - 1
            if last or len(cur) >= 8 or re.search(r'[.?!,]\*?$', tok):
                end = starts[key] + L['dur'] if last else L['tokens'][i + 1][1]
                cues.append((cur[0][1], end, ' '.join(w for w, _ in cur))); cur = []
    open(f'{proj}/out/captions.srt', 'w').write('\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{x}\n' for i, (a, b, x) in enumerate(cues, 1)))
    used = list(dict.fromkeys([s['src'] for s in TL['shots'] + ([TL['cover']] if TL.get('cover') else []) if 'src' in s] + V.get('scene_media', [])))
    cr = V.get('credits', {}); missing = [u for u in used if u not in cr]
    lines = [f'- {cr[u]["by"]} ({cr[u]["license"]}){", " + cr[u]["note"] if cr[u].get("note") else ""}: {cr[u].get("url", "")}' for u in used if u in cr]
    body = [P.get('description', ''), '', 'Sources:', *[f'- {u}' for u in P.get('sources', [])], '', 'Footage and photos (cropped and edited):', *lines]
    open(f'{proj}/out/post.md', 'w').write(f'# Title\n{P.get("title", "")}\n\n# Description\n' + '\n'.join(body) + f'\n\n# Tags\n{", ".join(P.get("tags", []))}\n')
    if len(P.get('title', '')) > 100: print('  ! title is over YouTube\'s 100 characters')
    if not P.get('sources'): print('  ! no sources listed in visuals.json > post.sources')
    if missing: sys.exit(f'no credit or licence recorded for: {", ".join(missing)}')
    print(f'package: out/captions.srt ({len(cues)} cues), out/post.md ({len(lines)} credits)')

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    {'prep': prep, 'package': package}[sys.argv[1]](*sys.argv[2:])
