#!/usr/bin/env python3
"""Collect every capability run into one table: condition, arm, score, wall time, output tokens, continuations, engine.
  python3 bench/suite/capability/results/collect.py > bench/suite/capability/results/runs.csv"""
import csv, glob, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
RUNS = os.path.join(ROOT, 'data', 'run', 'capability')
w = csv.writer(sys.stdout)
w.writerow(['run', 'condition', 'variant', 'arm', 'passed', 'total', 'grade_note', 'wall_min', 'output_tokens', 'continuations',
            'exit', 'timed_out', 'engine', 'mem_available_mb'])
def engine(start):
    log = os.path.join(RUNS, 'engine_changes.log')   # v0.2.13 from 2026-11-30 18:55 local; before: v0.2.10 (12:13) / v0.2.8
    if start >= 1796093706: return 'v0.2.13'
    return 'v0.2.10' if start >= 1796069575 else 'v0.2.8'
for rj in sorted(glob.glob(os.path.join(RUNS, '*', '*', 'run.json'))):
    d = os.path.dirname(rj); run = os.path.basename(os.path.dirname(d)); arm = os.path.basename(d)
    if any(x in run for x in ('.stub', '.superseded')): continue
    r = json.load(open(rj)); out = 0
    for ef in glob.glob(os.path.join(d, 'events*.jsonl')):
        for l in open(ef):
            if '"step_end"' in l:
                try: out += json.loads(l)['usage'].get('outputTokens', 0)
                except Exception: pass
    passed = total = ''; note = ''
    for g in ('grade_after_look.log', 'grade.log'):
        p = os.path.join(d, g)
        if os.path.exists(p):
            m = re.findall(r'(\d+)/(\d+) passed', open(p).read())
            if m: passed, total = m[-1]; note = 'after look round' if g.startswith('grade_after') else ''
            break
    cond = re.sub(r'-\d{8}-\d{4}.*$', '', run).replace('ernie55-htr-v2', '').strip('-') or 'high'
    w.writerow([run, cond, r.get('variant', 'vision'), arm, passed, total, note, round(r['wall_s'] / 60, 1), out,
                r.get('continues', ''), r['exit'], r['timed_out'], engine(r['start']), r.get('mem_available_mb_at_start', '')])
