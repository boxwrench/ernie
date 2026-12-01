#!/usr/bin/env python3
"""Grade the lighthouse arm: render lighthouse.html in headless Chrome at several moments and check the basics.
  python3 bench/suite/lighthouse_check.py <armdir>        -> <armdir>/lighthouse_checks.json, frames in <armdir>/frames/
Checks: one self-contained file (only CDN scripts outside it), no uncaught errors, it draws, it animates, it fills
the window, orbit drag + scroll zoom are wired. Beauty and smoothness are judged by eye from the saved frames."""
import io, json, os, re, sys
sys.path.insert(0, os.path.expanduser('~/ernie/tools/vision_mcp'))
from PIL import Image, ImageChops, ImageStat
import vision_mcp as vm

arm = os.path.abspath(sys.argv[1]); out = os.path.join(arm, 'frames'); os.makedirs(out, exist_ok=True)
R = []
def check(n, ok, d=''):
    R.append({'check': n, 'pass': bool(ok), 'detail': str(d)}); print(('PASS ' if ok else 'FAIL ') + n, d)

f = os.path.join(arm, 'lighthouse.html')
htmls = [x for x in os.listdir(arm) if x.endswith('.html')]
check('lighthouse.html exists', os.path.exists(f), htmls)
if not os.path.exists(f):
    f = os.path.join(arm, htmls[0]) if htmls else None
if f:
    src = open(f, encoding='utf-8', errors='replace').read()
    local = [u for u in re.findall(r'''(?:src|href)\s*=\s*["']([^"'#]+)["']''', src) if not re.match(r'(https?:|data:|blob:)', u)]
    local += [u for u in re.findall(r'''from\s+["'](\.{1,2}/[^"']+)["']''', src)]
    check('self-contained (no local files besides the page)', not local, local[:5])
    check('uses three.js', re.search(r'three', src, re.I))
    check('orbit drag wired (OrbitControls or own pointer handlers)', re.search(r'OrbitControls|pointerdown|mousedown', src))
    check('scroll zoom wired (OrbitControls zoom or wheel handler)', re.search(r'OrbitControls|addEventListener\(\s*["\']wheel', src))
    shots = {}
    errors = []
    for t in (1500, 6000, 12000):
        png, logs = vm._chrome_render(f, 1280, 720, t, budget_s=60)
        errors += [l for l in logs if l.startswith('uncaught') or 'error' in l.split(':')[0]]
        im = Image.open(io.BytesIO(png)).convert('RGB'); im.save(os.path.join(out, f't{t//1000:02d}s.png')); shots[t] = im
    errs = list(dict.fromkeys(errors))
    check('no uncaught errors or console errors', not errs, errs[:4])
    a = shots[6000]
    buckets = len({(r // 32, g // 32, b // 32) for r, g, b in a.resize((160, 90)).getdata()})
    check('draws a scene (not one flat colour)', buckets > 6, f'{buckets} colour buckets')
    diff = ImageStat.Stat(ImageChops.difference(shots[1500], shots[12000]).convert('L')).mean[0]
    check('animates (frames 1.5 s and 12 s differ)', diff > 2.0, f'mean abs diff {diff:.1f}')
    W, H = a.size; edge = [a.getpixel((x, y)) for x in range(0, W, 40) for y in (0, H - 1)] + [a.getpixel((x, y)) for y in range(0, H, 40) for x in (0, W - 1)]
    white = sum(1 for p in edge if min(p) >= 250) / len(edge)
    check('fills the window (no blank page margins)', white < 0.5, f'{white:.0%} of edge pixels pure white')
    sheet = Image.new('RGB', (1920, 360))
    for i, t in enumerate((1500, 6000, 12000)):
        sheet.paste(shots[t].resize((640, 360)), (i * 640, 0))
    sheet.save(os.path.join(out, 'contact.png'))
json.dump({'passed': sum(r['pass'] for r in R), 'total': len(R), 'checks': R}, open(os.path.join(arm, 'lighthouse_checks.json'), 'w'), indent=1)
print(f"{sum(r['pass'] for r in R)}/{len(R)} passed")
