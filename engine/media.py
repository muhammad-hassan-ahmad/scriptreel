#!/usr/bin/env python3
"""Cross-platform media steps: encode frames + audio to MP4, and probe an MP4 (duration, tracks, check frames).

macOS with the Swift tools built by setup.sh -> AVFoundation (encode / probe).
Everything else (Windows, Linux, or REEL_MEDIA=ffmpeg) -> the ffmpeg binary shipped in the imageio-ffmpeg wheel.

usage:
  media.py encode <framesDir> <audio.wav> <out.mp4> [fps=30] [bitrate=14000000] [loudness, e.g. -14]
  media.py probe  <in.mp4> <outDir> [comma,separated,times]
"""
import json, os, re, shutil, subprocess, sys

DEFAULT_HOME = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'scriptreel') if os.name == 'nt' else os.path.expanduser('~/.local/share/scriptreel')
BIN = os.path.join(os.environ.get('REEL_HOME', DEFAULT_HOME), 'bin')
USE_SWIFT = os.environ.get('REEL_MEDIA') != 'ffmpeg' and sys.platform == 'darwin'

def swift(tool):
    p = os.path.join(BIN, tool)
    return p if USE_SWIFT and os.path.exists(p) else None

def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        if shutil.which('ffmpeg'): return shutil.which('ffmpeg')
        sys.exit('ffmpeg not available: run setup (installs imageio-ffmpeg into the ScriptReel environment)')

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f'{os.path.basename(cmd[0])} failed:\n{r.stderr[-1500:]}')
    return r

def loudness(audio, target):
    # two-pass loudnorm: measure, then one linear gain, so the voice/music balance is untouched
    base = f'loudnorm=I={target}:TP=-1.5:LRA=11'
    m = json.loads(re.findall(r'\{[^{}]*\}', run([ffmpeg(), '-hide_banner', '-nostats', '-i', audio, '-af', base + ':print_format=json', '-f', 'null', '-']).stderr)[-1])
    return f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"

def encode(frames, audio, out, fps='30', bitrate='14000000', loud=''):
    tool = swift('encode')
    if tool and not loud:  # the Swift encoder is fixed at 1920x1080 and does not normalise loudness
        print(run([tool, frames, audio, out, fps, bitrate]).stdout.strip()); return
    br = int(bitrate); af = ['-af', loudness(audio, loud)] if loud else []
    run([ffmpeg(), '-y', '-loglevel', 'error', '-framerate', fps, '-i', os.path.join(frames, 'f_%05d.jpg'), '-i', audio,
         '-c:v', 'libx264', '-preset', 'medium', '-b:v', str(br), '-maxrate', str(int(br * 1.5)), '-bufsize', str(br * 2),
         '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', *af,
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out])
    n = len([f for f in os.listdir(frames) if f.startswith('f_')])
    print(f'wrote {out}: {n} frames @ {fps} fps (ffmpeg)')

def probe(mp4, outdir, times=None):
    os.makedirs(outdir, exist_ok=True)
    tool = swift('probe')
    if tool:
        print(run([tool, mp4, outdir] + ([times] if times else [])).stdout.strip()); return
    info = subprocess.run([ffmpeg(), '-hide_banner', '-i', mp4], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
    print(f'duration {dur:.2f}s')
    for line in info.splitlines():
        if 'Stream #' in line: print(' track', line.split('Stream #', 1)[1].strip()[:110])
    if 'Audio:' not in info: print('WARNING: no audio track')
    ts = [float(x) for x in times.split(',')] if times else [(i + 0.5) * dur / 12 for i in range(12)]
    for i, t in enumerate(ts):
        run([ffmpeg(), '-y', '-loglevel', 'error', '-ss', f'{t:.3f}', '-i', mp4, '-frames:v', '1', os.path.join(outdir, f't_{i:02d}_{t:.2f}.png')])

if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    cmd, *a = sys.argv[1:]
    {'encode': encode, 'probe': probe}[cmd](*a)
