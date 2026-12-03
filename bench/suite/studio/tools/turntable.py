#!/usr/bin/env python3
"""Look at one hero model on its own: front, side, back, other side, and a solid black silhouette (CPU only).

  python3 tools/turntable.py heroes/godzilla.js                  # -> godzilla_turntable.png
  python3 tools/turntable.py heroes/mothra.js --out m.png --size 300

The module exports build() (or a default function, may be async) returning a three.js Object3D, e.g.
  import { fromProfiles, PALETTE } from '../lib/voxel.js';
  export function build() { return fromProfiles({ side: [...], front: [...], colors: {...} }).toMesh(); }
and film.html imports the same module, so what you check here is what the film shows.
The silhouette test: if you can't tell what it is from the black shape alone, fix the shape before adding detail.
"""
import argparse, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chrome import Session, FilmError, root_for
from PIL import Image, ImageDraw

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "turntable.html")
LABELS = ["front", "side", "back", "other side", "silhouette"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module"); ap.add_argument("--out", default=None); ap.add_argument("--size", type=int, default=400)
    a = ap.parse_args()
    mod = os.path.abspath(a.module); root = root_for(PAGE)
    if not os.path.isfile(mod):
        print(f"ERROR: no such module: {a.module}", file=sys.stderr); return 1
    if os.path.relpath(mod, root).startswith(".."):
        print(f"ERROR: {a.module} must be inside {root} (the folder that holds lib/)", file=sys.stderr); return 1
    out = a.out or os.path.splitext(os.path.basename(mod))[0] + "_turntable.png"
    n = a.size
    try:
        with Session(PAGE, n, n, query="m=/" + os.path.relpath(mod, root)) as s:
            size = s.evaluate("window.__SIZE"); posed = s.evaluate("window.__POSED"); shots = []
            for v in range(9 if posed else 5):
                s.seek(v); shots.append(Image.open(io.BytesIO(s.png())).convert("RGB"))
    except FilmError as e:
        print(f"ERROR loading {a.module}: {e}", file=sys.stderr); return 1
    sheet = Image.new("RGB", (5 * n, 2 * n if posed else n)); d = ImageDraw.Draw(sheet)
    for k, im in enumerate(shots):
        x, y = (k * n, 0) if k < 5 else ((k - 5) * n, n)
        sheet.paste(im, (x, y))
        lab = LABELS[k] if k < 4 else (f"t={(k - 5) * 0.5:.1f} s" if k >= 5 else None)
        if lab: d.rectangle([x, y, x + 80, y + 20], fill="black"); d.text((x + 6, y + 4), lab, fill="white")
    if posed:
        import numpy as np
        a = [np.asarray(im, dtype=np.int16) for im in shots[5:]]
        moved = max(float((np.abs(a[0] - b).max(axis=2) > 24).mean()) for b in a[1:]) * 100
        motion = f"motion strip (bottom row, t = 0 to 1.5 s): {moved:.1f}% of the frame changes between poses"
    else:
        motion = "no userData.pose(t): this model is static"
    sheet.save(out)
    print(f"{out}: {', '.join(LABELS)}\nreal size: {size[0]} wide (x) x {size[1]} tall (y) x {size[2]} deep (z) world units "
          "(the views zoom to fit, so check this against the size you planned)\n" + motion)
    return 0


if __name__ == "__main__":
    sys.exit(main())
