#!/usr/bin/env python3
"""Checks lib/voxel.js and lib/fx.js in headless Chrome (CPU only). Prints ok or the failures."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chrome import Session, FilmError
page = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "helpers.html")
try:
    with Session(page, 320, 180) as s:
        r = s.evaluate("window.__TEST")
except FilmError as e:
    print("ERROR:", e); sys.exit(1)
print(r); sys.exit(0 if r == "ok" else 1)
