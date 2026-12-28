#!/usr/bin/env python3
"""Builds <project>/timeline.js from <project>/storyboard.json and the measured voice word timings (<project>/vo/words.json).

The voice is the clock: scenes are laid out back-to-back around their voice lines, and every event is a reference to a
spoken word, so animation lands exactly when the word is said.

storyboard.json
  bpm           music tempo (default 128)
  scenes        [{ name, line?, lead?, tail?, dur?, drop?, breakdown?, finale? }]
                  line  = VO key from script.txt; the line starts at scene start + lead (default 0.15)
                  tail  = hold after the line ends (default 0.15); dur = length for a scene with no line
                  drop  = this scene starts on the next beat (music drop + flash); breakdown/finale mark music sections
  events        { name: ref | [ref, ...] | {"series": ref, "count": n, "step": s} }
  sfx           [[ref-or-event-name, type, param?], ...]   types: impact, blip, chime, whoosh, riser, click, thud, swish

refs
  "L3:pairs"        start of the first spoken word that starts with "pairs" in line L3
  "L0:no#2+0.4"     2nd matching word, plus 0.4 s
  "@reveal+0.5"     scene start (+ offset);  "@reveal.end-0.2" scene end;  "@drop", "@finale", "@duration"
  "found"           another event (lists expand)
  12.5              absolute seconds
"""
import json, math, re, sys

proj = sys.argv[1] if len(sys.argv) > 1 else '.'
import os
W = json.load(open(f'{proj}/vo/words.json'))
_norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

def read_script(p):
    # header lines:  # brand: Aurelo Band   # cta: Try it free →   # device: phone|watch|none   # theme: light|dark   # tagline: ...
    hdr, rows = {}, []
    if not os.path.exists(p): return hdr, rows
    for ln in open(p):
        s = ln.strip(); m = re.match(r'#\s*(brand|cta|device|theme|tagline|format)\s*:\s*(.+)', s, re.I)
        if m: hdr[m.group(1).lower()] = re.split(r'\s+#|\s+\(', m.group(2))[0].strip(); continue
        if not s or s.startswith('#'): continue
        k, st, tx = [x.strip() for x in s.split('|', 2)]; rows.append((k, st, tx))
    return hdr, rows
HDR, ROWS = read_script(f'{proj}/script.txt')
NEWS = os.path.exists(f'{proj}/visuals.json')
AUTO = not NEWS and not os.path.exists(f'{proj}/storyboard.json')
SIZES = {'16:9': [1920, 1080], '9:16': [1080, 1920], '1:1': [1080, 1080]}
fmt = HDR.get('format', '9:16' if NEWS else '16:9')
if fmt not in SIZES: sys.exit(f'unknown format {fmt}: use one of {", ".join(SIZES)}')
if fmt != '16:9' and not NEWS: sys.exit(f'format {fmt} needs news mode (reel new <dir> --news)')

def auto_storyboard(rows):
    # just-a-script mode: one scene per line; drop after the opening hook; last line = finale with wordmark + CTA
    scenes, sfx, shots, side = [], [], {}, 0
    for i, (k, st, tx) in enumerate(rows):
        last = i == len(rows) - 1; name = f's{i}'
        sc = {'name': name, 'line': k, 'lead': 0.35 if i == 0 else 0.18, 'tail': 0.3}
        if i == 1 or (i > 1 and rows[i - 1][1] == 'hook' and not any(x.get('drop') for x in scenes)): sc['drop'] = not any(x.get('drop') for x in scenes)
        if last: sc.update(finale=True, lead=0.9, tail=1.8)
        elif st == 'slow': sc['min'] = 2.6; shots[name] = {'type': 'reveal', 'x': 1380}
        elif st in ('line', 'list'): shots[name] = {'type': 'side', 'x': 1500 if side % 2 == 0 else 420}; side += 1
        scenes.append(sc)
    sfx.append([f'@{scenes[-1]["name"]}.end-1.2', 'chime', 0.06])
    return {'bpm': 128, 'scenes': scenes, 'events': {}, 'sfx': sfx, 'shots': shots}

def news_storyboard(rows):
    # footage mode: tight cuts, no beat-snapping (a gap to the next beat is dead air in a Short)
    scenes = [{'name': f's{i}', 'line': k, 'lead': 0.1 if i == 0 else 0.2, 'tail': 0.25} for i, (k, _, _) in enumerate(rows)]
    if len(scenes) > 1: scenes[1].update(drop=True, snap=False)
    scenes[-1].update(finale=True, tail=0.9)
    return {'bpm': 120, 'scenes': scenes, 'events': {}, 'sfx': []}

SB = news_storyboard(ROWS) if NEWS else auto_storyboard(ROWS) if AUTO else json.load(open(f'{proj}/storyboard.json'))
bpm = SB.get('bpm', 128); beat = 60 / bpm
r = lambda x: round(float(x), 3)
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

def word_time(line, word, nth=1):
    if line not in W: sys.exit(f'line {line} has no voice yet (run the voice step)')
    k = 0
    for w, s, e in W[line]['words']:
        if norm(w).startswith(norm(word)):
            k += 1
            if k == nth: return s
    sys.exit(f'word "{word}" #{nth} not found in {line}: {" ".join(w for w, _, _ in W[line]["words"])}')

TL = {'bpm': bpm, 'scenes': {}, 'voice': []}
t = 0.0; line_start = {}
for i, sc in enumerate(SB['scenes']):
    start = t
    if sc.get('drop'):
        start = math.ceil((t - 1e-6) / beat) * beat if sc.get('snap', True) else t; TL['drop'] = r(start)
        if i: TL['scenes'][SB['scenes'][i - 1]['name']][1] = r(start)
    for flag in ('breakdown', 'finale'):
        if sc.get(flag): TL[flag] = r(start)
    if sc.get('line'):
        L = sc['line']; ls = start + sc.get('lead', 0.15); line_start[L] = ls; TL['voice'].append([L, r(ls)])
        end = max(ls + W[L]['dur'] + sc.get('tail', 0.15), start + sc.get('min', 0))
    else:
        end = start + sc.get('dur', 2.0)
    TL['scenes'][sc['name']] = [r(start), r(end)]; t = end
TL['duration'] = r(t)
TL.setdefault('drop', TL['scenes'][SB['scenes'][1]['name']][0] if len(SB['scenes']) > 1 else 0)
TL.setdefault('finale', TL['scenes'][SB['scenes'][-1]['name']][0])
TL.setdefault('breakdown', TL['finale'])

REF = re.compile(r'^(?:@(\w+)(\.end)?|(\w+):([^#+\-]+)(?:#(\d+))?|(\w+))([+-][\d.]+)?$')
def resolve(ref, events):
    if isinstance(ref, (int, float)): return [r(ref)]
    m = REF.match(ref.replace(' ', ''))
    if not m: sys.exit(f'bad ref: {ref}')
    scene, is_end, line, word, nth, name, off = m.groups(); off = float(off or 0)
    if scene:
        if scene in TL['scenes']: base = TL['scenes'][scene][1 if is_end else 0]
        elif scene in TL and isinstance(TL[scene], (int, float)): base = TL[scene]
        else: sys.exit(f'unknown scene/marker @{scene}')
        return [r(base + off)]
    if line:
        if line not in line_start: sys.exit(f'line {line} is not placed in any scene')
        toks = [t for tok, t in ALIGNED[line] if _norm(tok).startswith(_norm(word))]  # the script's spelling (14, $5B) first
        if len(toks) >= int(nth or 1): return [r(toks[int(nth or 1) - 1] + off)]
        return [r(line_start[line] + word_time(line, word, int(nth or 1)) + off)]
    if name in events: v = events[name]; return [r(x + off) for x in (v if isinstance(v, list) else [v])]
    sys.exit(f'unknown event: {ref}')

def align(text, words, start):
    # map each displayed token (with *emphasis* markers) to the time its word is spoken
    toks, out, j = text.split(), [], 0
    for tok in toks:
        n, t = _norm(tok), None
        for jj in range(j, min(j + 3, len(words))):
            w = _norm(words[jj][0])
            if n and w and (w.startswith(n[:3]) or n.startswith(w[:3])): t = words[jj][1]; j = jj + 1; break
        out.append([tok, None if t is None else r(start + t)])
    for i, x in enumerate(out):
        if x[1] is None: x[1] = r((out[i - 1][1] + 0.18) if i else start)
    return out
ALIGNED = {k: align(tx, W[k]['words'], line_start[k]) for k, _, tx in ROWS if k in line_start}

RESERVED = {'bpm', 'scenes', 'voice', 'duration', 'drop', 'finale', 'breakdown', 'sfx'}
events = {}
for name, spec in SB.get('events', {}).items():
    if name in RESERVED or name in TL['scenes']: sys.exit(f'event name "{name}" is reserved or clashes with a scene; rename it')
    if isinstance(spec, dict) and 'series' in spec:
        b = resolve(spec['series'], events)[0]; events[name] = [r(b + i * spec.get('step', 0.1)) for i in range(spec['count'])]
    elif isinstance(spec, list): events[name] = [x for s in spec for x in resolve(s, events)]
    else: events[name] = resolve(spec, events)[0]
TL.update(events)

TL['lines'] = {k: {'text': tx, 'style': st, 'dur': W[k]['dur'], 'tokens': ALIGNED[k]} for k, st, tx in ROWS if k in line_start}
for key in ('brand', 'cta', 'device', 'theme', 'tagline'):
    if key in HDR: TL[key] = HDR[key]
if SB.get('shots'): TL['shots'] = SB['shots']
if AUTO:  # hits come from the aligned tokens, so unusual words (brand names) never break the build
    TL['slams'] = []; TL.setdefault('sfx', []); k_ = 0
    for k, L in TL['lines'].items():
        prev_end = True
        for tok, tt in L['tokens']:
            if L['style'] == 'hook' and prev_end: TL['slams'].append(tt); TL['sfx'].append([tt, 'impact', 0.5])
            if tok.startswith('*'): TL['sfx'].append([tt, 'blip', 1320 + 120 * (k_ % 5)]); k_ += 1
            prev_end = bool(re.search(r'[.?!]\*?$', tok))
    TL['sfx'].sort(key=lambda x: x[0])
TL['size'] = SIZES[fmt]
if NEWS:
    V = json.load(open(f'{proj}/visuals.json')); TL['kicker'] = V.get('kicker', ''); TL['music'] = V.get('music', 0.6); TL['beat'] = V.get('beat', False); TL['shots'] = []; TL['sfx'] = []; TL['flashes'] = []
    cred = V.get('credits', {}); at = lambda ref: resolve(ref, events)[0]
    for i, (k, st, tx) in enumerate(ROWS):
        shots = V.get('lines', {}).get(k)
        if not shots: sys.exit(f'visuals.json has no shot for line {k}')
        a, b = TL['scenes'][f's{i}']
        for j, sh in enumerate(shots):
            s = dict(sh); s['t0'] = r(at(s.pop('at')) - 0.04) if 'at' in s else a
            if j == 0: s['t0'] = a
            if TL['shots'] and s['t0'] <= TL['shots'][-1]['t0']: sys.exit(f'{k} shot {j + 1} starts before the shot in front of it')
            if not a <= s['t0'] < b: sys.exit(f'{k} shot {j + 1} starts outside its line')
            s.setdefault('focus', [0.5, 0.5]); s.setdefault('zoom', [1.0, 1.08])
            s['z'] = s['zoom']
            if not s.get('src') and not s.get('scene'): sys.exit(f'{k} shot {j + 1} needs a src or a scene')
            c = cred.get(s['src'], {}) if 'src' in s else {'note': V.get('scene_note', '')}; s['credit'] = ' · '.join(x for x in ('FILE FOOTAGE' if c.get('file') else '', c.get('note'), c.get('by')) if x)  # "file": true = not from the event being reported
            if 'checks' in s: s['checks'] = [{**c, 'at': at(c['at'])} for c in s['checks']]; TL['sfx'] += [[c['at'], 'blip', 1320 + 160 * n] for n, c in enumerate(s['checks'])]
            if 'versus' in s: s['versus_at'] = at(s['versus_at']) if 'versus_at' in s else s['t0'] + 0.4; TL['sfx'].append([s['versus_at'], 'thud'])
            if 'scene' in s: s.update({x: at(v) for x, v in s.items() if x.endswith('_at') and isinstance(v, str)})  # word cues for scenes.js
            if 'stat' in s: TL['sfx'].append([s['t0'], 'thud'])
            if j: TL['sfx'].append([s['t0'], 'swish', 0.14])
            TL['shots'].append(s)
    for s, n in zip(TL['shots'], TL['shots'][1:] + [{'t0': TL['duration']}]): s['t1'] = n['t0']
    first = ROWS[0][0]; punches = [t for i, (tok, t) in enumerate(TL['lines'][first]['tokens']) if i and re.search(r'[.?!]\*?$', TL['lines'][first]['tokens'][i - 1][0])]
    TL['flashes'] = punches + [TL['drop']]; TL['sfx'] += [[0.02, 'impact', 0.6]] + [[t, 'impact', 0.6] for t in punches]
    if V.get('cover'): TL['cover'] = V['cover']
    if V.get('outro'): TL['outro'] = {**V['outro'], 't0': TL['finale']}; TL['sfx'].append([r(TL['finale'] + 0.45), 'blip', 1560])  # brand mark and a like prompt over the last line
    TL['sfx'].sort(key=lambda x: x[0])
TL['sfx'] = TL.get('sfx', []) + [[t, kind, *rest] for ref, kind, *rest in SB.get('sfx', []) for t in resolve(ref, events)]
TL['sfx'].sort(key=lambda x: x[0])

open(f'{proj}/timeline.js', 'w').write('window.TL = ' + json.dumps(TL, indent=1) + ';\n')
print(f'timeline: {TL["duration"]}s, {len(TL["scenes"])} scenes, {len(events)} events, {len(TL["sfx"])} sfx')
for n, (a, b) in TL['scenes'].items(): print(f'  {n:10s} {a:7.2f} - {b:7.2f}')
