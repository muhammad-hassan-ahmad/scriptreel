#!/usr/bin/env python3
"""Contact sheet: every .jpg/.png in <srcDir> (sorted by the time in its name) in a 4-column grid -> <out.png>."""
import glob, os, re, sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
def key(f):
    m = re.findall(r'(\d+\.\d+)', os.path.basename(f)); return float(m[-1]) if m else os.path.basename(f)
fs = sorted([f for f in glob.glob(os.path.join(src, '*')) if f.lower().endswith(('.jpg', '.png'))], key=key)
if not fs: sys.exit('no frames in ' + src)
iw, ih = Image.open(fs[0]).size; cols, w = (4, 480) if iw >= ih else (6, 300); h = round(w * ih / iw); rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h), 'black'); d = ImageDraw.Draw(sheet)
for i, f in enumerate(fs):
    x, y = (i % cols) * w, (i // cols) * h; sheet.paste(Image.open(f).convert('RGB').resize((w, h)), (x, y))
    m = re.findall(r'(\d+\.\d+)', os.path.basename(f)); d.rectangle([x, y, x + 74, y + 24], fill='black'); d.text((x + 6, y + 6), (m[-1] + 's') if m else '', fill='white')
sheet.save(out); print('sheet', out, len(fs), 'frames')
