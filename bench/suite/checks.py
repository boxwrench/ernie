#!/usr/bin/env python3
"""Standard output checks for a suite run: python3 bench/suite/checks.py data/run/suite/<label>-<date> [--sheets]

For every arm: a contamination scan (reads of other bench runs; libraries found elsewhere are fine), and for every MP4 it made:
size / fps / frame count / duration, audio presence and loudness, the share of frames identical to the previous one
(static holds), and optionally a 1-frame-per-second contact sheet for the reviewer. Writes <arm>/checks.json.
These are the failure types seen in the reference runs; they flag things to look at, they don't score the work.
"""
import json, re, subprocess, sys, pathlib

def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout

# Paths that hold other bench runs or their outputs, or the capability benches' hidden graders and tests. Reading these is
# contamination; libraries and tools elsewhere are fine.
CONTAM = [r'/bench-iso/', r'/ernie/data/run/', r'/ERNIE pagoda bench', r'/data/run/suite/', r'/bench/suite/capability/[^/]+/hidden']

def isolation(arm):
    run = json.load(open(arm / 'run.json')); wd = run['workdir']; hits = set()
    for f in arm.glob('events*.jsonl'):
        for l in open(f):
            e = json.loads(l)
            if e.get('type') != 'tool_call': continue
            s = json.dumps(e['input']).replace(wd, '<WD>')
            for m in re.finditer(r'(/home/[^"\s\\]+|~/[^"\s\\]+)', s):
                p = m.group(0)
                if re.match(r'/home/[^/]+/(\.cache|\.local/share/node|\.local/bin)', p): continue
                hits.add(p[:120])
    # Relative paths are not checked: each arm's parent directory is empty and removed after the run, so '..' reaches nothing.
    contam = sorted(h for h in hits if any(re.search(c, h) for c in CONTAM))
    other = sorted(h for h in hits if h not in contam)
    return contam, other

def video(p, sheet_dir=None):
    probe = json.loads(sh('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,avg_frame_rate,nb_frames,sample_rate:format=duration', '-of', 'json', str(p)))
    v = next((s for s in probe['streams'] if s['codec_type'] == 'video'), {}); a = next((s for s in probe['streams'] if s['codec_type'] == 'audio'), None)
    r = {'file': p.name, 'w': v.get('width'), 'h': v.get('height'), 'fps': v.get('avg_frame_rate'), 'frames': v.get('nb_frames'),
         'duration': round(float(probe['format'].get('duration', 0)), 2), 'audio': bool(a), 'audio_hz': a and a.get('sample_rate')}
    if a:
        vd = subprocess.run(['ffmpeg', '-nostdin', '-i', str(p), '-af', 'volumedetect', '-vn', '-f', 'null', '-'],
                            capture_output=True, text=True).stderr
        m = re.search(r'mean_volume: ([-\d.]+)', vd); r['mean_db'] = m and float(m.group(1))
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(p), '-vf', 'scale=160:90,format=gray', '-f', 'rawvideo', '-'],
                         capture_output=True).stdout
    n = len(raw) // (160 * 90)
    if n > 1:
        import numpy as np
        f = np.frombuffer(raw[:n * 14400], np.uint8).reshape(n, 90, 160).astype(np.int16)
        d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2)); r['static_frames_pct'] = round(100 * float((d < 0.05).mean()), 1)
    if sheet_dir and r['duration']:
        cols = 6; rows = max(1, int(r['duration']) // cols + 1)
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(p), '-vf', f'fps=1,scale=320:-2,tile={cols}x{rows}',
                        '-frames:v', '1', str(sheet_dir / (p.stem + '_sheet.jpg'))])
    return r

if __name__ == '__main__':
    root = pathlib.Path(sys.argv[1]); sheets = '--sheets' in sys.argv
    for arm in sorted(d for d in root.iterdir() if (d / 'run.json').exists()):
        sd = arm / 'review_sheets' if sheets else None
        if sd: sd.mkdir(exist_ok=True)
        vids = [p for p in arm.rglob('*.mp4') if not any(x in p.relative_to(arm).parts for x in ('frames', 'tmp', '.chrome-prof', 'review_sheets'))]
        contam, other = isolation(arm)
        res = {'contamination': contam, 'outside_reads': other, 'videos': [video(p, sd) for p in sorted(vids)]}
        json.dump(res, open(arm / 'checks.json', 'w'), indent=1)
        print(f"== {arm.name}: {len(vids)} videos, contamination: {len(contam)}{'  <- INVALID ARM' if contam else ''}, other outside reads: {len(other)}")
        for h in contam[:8]: print('   CONTAMINATION:', h)
        for v in res['videos']:
            flag = '  <- mostly static' if v.get('static_frames_pct', 0) > 40 else ''
            print(f"   {v['file'][:44]:44s} {v['w']}x{v['h']} {v['fps']} {v['duration']}s audio={v['audio_hz'] or '-'} "
                  f"{v.get('mean_db', '')}dB static={v.get('static_frames_pct', '?')}%{flag}")
