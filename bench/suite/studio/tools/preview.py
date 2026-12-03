#!/usr/bin/env python3
"""Quick look at a seekable film: render chosen moments into one labelled contact sheet (CPU only).

  python3 tools/preview.py film.html                     # 8 evenly spaced moments -> preview.png
  python3 tools/preview.py film.html --at 4,12.5,30      # exact times in seconds
  python3 tools/preview.py film.html --at 30 --w 1280    # one full-size frame, for a close look
"""
import argparse, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chrome import Session, FilmError
from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("--at", default=None, help="comma-separated times in seconds")
    ap.add_argument("--w", type=int, default=640, help="width of each frame (16:9)"); ap.add_argument("--out", default="preview.png")
    a = ap.parse_args()
    w, h = a.w, round(a.w * 9 / 16)
    try:
        with Session(a.html, w, h) as s:
            dur = s.duration()
            times = [float(x) for x in a.at.split(",")] if a.at else [dur * (i + 0.5) / 8 for i in range(8)]
            shots = []
            for t in times:
                s.seek(t); shots.append((t, Image.open(io.BytesIO(s.png())).convert("RGB")))
    except FilmError as e:
        print(f"ERROR: {e}", file=sys.stderr); return 1
    cols = min(4, len(shots)); rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), "black"); d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(shots):
        x, y = (k % cols) * w, (k // cols) * h; sheet.paste(im, (x, y))
        d.rectangle([x, y, x + 78, y + 22], fill="black"); d.text((x + 6, y + 5), f"t={t:.2f}s", fill="white")
    sheet.save(a.out); print(f"{a.out}: {len(shots)} frames at {', '.join(f'{t:.2f}' for t, _ in shots)} s (duration {dur:.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
