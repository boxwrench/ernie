#!/usr/bin/env python3
"""Quick look at a scene: N camera angles in one labelled contact sheet (CPU only).

  python3 tools/preview.py template/main.tscn
  python3 tools/preview.py scene.tscn --views 4 --size 320 --out sheet.png
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turntable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--node", default=None)
    ap.add_argument("--group", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--size", type=int, default=640)
    ap.add_argument("--views", type=int, default=1)
    ap.add_argument("--margin", type=float, default=1.2)
    a = ap.parse_args()
    return turntable.run_look(a.scene, node=a.node, group=a.group, out=a.out,
                              size=a.size, views=a.views, silhouette=False,
                              margin=a.margin)


if __name__ == "__main__":
    sys.exit(main())
