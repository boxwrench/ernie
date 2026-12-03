#!/usr/bin/env python3
"""Render a seekable film to MP4, frame by frame, on the CPU (SwiftShader).

  python3 tools/render_film.py film.html                       # 854x480, 30 fps, 4 workers -> film.mp4 + poster.png
  python3 tools/render_film.py film.html --proxy               # quick cut: 640x360, 12 fps -> proxy.mp4 (~1/10 the time)
  python3 tools/render_film.py film.html --from 300 --to 420   # re-render only frames 300..420, then re-encode

The full render needs three refinement passes logged in PLAN.md (lines like "Pass 1: what you fixed"); --force
skips that check. Frames go to frames/f_0000.png ... (proxy_frames/ for --proxy) next to the output. Prints
seconds per frame and an ETA after 10 frames and every 30. Exits 1 naming the frame and the JavaScript error if
the page throws. Run it in the foreground with a long enough timeout: a backgrounded render is killed when your
command returns.
"""
import argparse, os, re, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chrome import Session, FilmError


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--w", type=int, default=854); ap.add_argument("--h", type=int, default=480)
    ap.add_argument("--out", default="film.mp4"); ap.add_argument("--poster", type=float, default=None,
                                                                  help="time in s for poster.png (default 70%% of duration)")
    ap.add_argument("--from", dest="frm", type=int, default=0); ap.add_argument("--to", type=int, default=None)
    ap.add_argument("--proxy", action="store_true", help="quick cut: 640x360, 12 fps, proxy.mp4, no poster")
    ap.add_argument("--workers", type=int, default=4, help="parallel headless Chrome renderers (default 4)")
    ap.add_argument("--force", action="store_true", help="full render without the 3 logged passes in PLAN.md")
    a = ap.parse_args()
    if a.proxy:
        a.w, a.h, a.fps = 640, 360, 12
        if a.out == "film.mp4": a.out = os.path.join(os.path.dirname(os.path.abspath(a.html)), "proxy.mp4")
    elif not a.force:
        plan = os.path.join(os.path.dirname(os.path.abspath(a.html)), "PLAN.md")
        txt = open(plan).read() if os.path.exists(plan) else ""
        passes = set(re.findall(r"^\s*[-*]?\s*\**pass\s+(\d+)\**\s*:", txt, re.I | re.M))
        if len(passes) < 3:
            print(f"Not yet: PLAN.md logs {len(passes)} refinement pass(es); the full render needs 3. After each pass "
                  "(preview or --proxy, fix the weakest thing), add a line like 'Pass 3: what you fixed'. "
                  "Use --proxy for a quick cut, or --force to render anyway.", file=sys.stderr)
            return 2
    outdir = os.path.dirname(os.path.abspath(a.out))
    frames = os.path.join(outdir, "proxy_frames" if a.proxy else "frames"); os.makedirs(frames, exist_ok=True)
    try:
        with Session(a.html, a.w, a.h) as s:              # first session: duration, poster, and worker 0's frames
            dur = s.duration(); total = round(dur * a.fps); last = total - 1 if a.to is None else min(a.to, total - 1)
            todo = list(range(a.frm, last + 1)); n = max(1, min(a.workers, len(todo)))
            chunks = [todo[k::n] for k in range(n)]          # interleaved, so every worker gets a mix of easy and heavy shots
            lock, errs, state = threading.Lock(), {}, {"done": 0, "t0": time.time(), "fail_at": 10**9}
            print(f"rendering {len(todo)} frames at {a.w}x{a.h} with {n} worker{'s' if n > 1 else ''}", flush=True)

            def work(sess, idx):
                for i in idx:
                    if i > state["fail_at"]: return            # keep rendering earlier frames so the FIRST failure is reported
                    t = i / a.fps
                    try:
                        sess.seek(t)
                    except FilmError as e:
                        with lock: errs[i] = f"ERROR at frame {i} (t={t:.2f} s): {e}"; state["fail_at"] = min(state["fail_at"], i)
                        return
                    with open(os.path.join(frames, f"f_{i:04d}.png"), "wb") as f:
                        f.write(sess.png())
                    with lock:
                        state["done"] += 1; d = state["done"]
                        if d == 10 or d % 30 == 0:
                            spf = (time.time() - state["t0"]) / d
                            print(f"{d}/{len(todo)} frames, {spf:.2f} s/frame, ETA {spf * (len(todo) - d) / 60:.1f} min", flush=True)

            def extra(idx):
                try:
                    with Session(a.html, a.w, a.h) as s2: work(s2, idx)
                except FilmError as e:
                    with lock: errs[-1] = f"ERROR: worker failed: {e}"; state["fail_at"] = -1
            threads = [threading.Thread(target=extra, args=(c,)) for c in chunks[1:]]
            for th in threads: th.start()
            work(s, chunks[0])
            for th in threads: th.join()
            if errs:
                print(errs[min(errs)] if -1 not in errs else errs[-1], file=sys.stderr); return 1
            done = state["done"]; spf = (time.time() - state["t0"]) / max(done, 1)
            pt = dur * 0.7 if a.poster is None else a.poster
            if not a.proxy:
                s.seek(pt)
                with open(os.path.join(outdir, "poster.png"), "wb") as f:
                    f.write(s.png())
    except FilmError as e:
        print(f"ERROR: {e}", file=sys.stderr); return 1
    missing = [i for i in range(total) if not os.path.exists(os.path.join(frames, f"f_{i:04d}.png"))]
    if missing:
        print(f"rendered {done} frames ({spf:.2f} s/frame); {len(missing)} frames still missing, not encoding "
              f"(first missing: {missing[0]})"); return 0
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(a.fps), "-start_number", "0",
                        "-i", os.path.join(frames, "f_%04d.png"), "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.abspath(a.out)])
    if r.returncode:
        print("ERROR: ffmpeg failed", file=sys.stderr); return 1
    print(f"done: {a.out} ({dur:.1f} s, {total} frames at {a.w}x{a.h}), rendered {done} frames at {spf:.2f} s/frame, "
          + ("" if a.proxy else f"poster.png at t={pt:.1f} s"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
