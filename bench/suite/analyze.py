#!/usr/bin/env python3
"""Per-arm process metrics for a suite run: python3 bench/suite/analyze.py data/run/suite/<label>-<date>

dsh's event log has no timestamps, but every bash call it makes starts a systemd scope whose bwrap command line names the
arm's workdir, so the user journal gives a start (and end) time for each one. Steps are timed by their first bash call;
steps without one inherit the previous minute. Writes <run>/<arm>/metrics.json and prints a summary table.
Token figures are characters / 4. Topic tags come from keywords in the reasoning and are a rough guide only.
"""
import json, re, subprocess, sys, collections, datetime, pathlib

def journal(since, until):
    f = lambda t: datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S')
    return subprocess.run(['journalctl', '--user', '-o', 'short-unix', '--since', f(since - 60), '--until', f(until + 60)],
                          capture_output=True, text=True).stdout.splitlines()

def scopes(lines, workdir):
    starts, ends = {}, {}
    for line in lines:
        m = re.match(r'([\d.]+) \S+ systemd\[\d+\]: (Started )?(dsh-subprocess-\d+-[0-9a-f]+)\.scope(.*)', line)
        if not m: continue
        t, unit = float(m.group(1)), m.group(3)
        if m.group(2):
            if workdir in line: starts[unit] = t
        elif unit in starts and ('Consumed' in m.group(4) or 'Deactivated' in m.group(4)):
            ends[unit] = max(ends.get(unit, 0), t)
    return sorted((s, ends.get(u, s)) for u, s in starts.items())

def analyse(arm_dir):
    run = json.load(open(arm_dir / 'run.json'))
    ev = [json.loads(l) for f in sorted(arm_dir.glob('events*.jsonl')) for l in open(f) if l.strip()]
    sc = scopes(journal(run['start'], run['end']), run['workdir'])
    tools, steps, cur, bi = collections.Counter(), [], None, 0
    for e in ev:
        t = e.get('type')
        if t == 'status' and e.get('phase') == 'step_start':
            cur = {'think': 0, 'out': 0, 'bash': None, 'vision': 0, 'gen': 0}; steps.append(cur)
        elif cur is None: continue
        elif t == 'thinking': cur['think'] += len(e.get('text', ''))
        elif t == 'text': cur['out'] += len(e.get('text', ''))
        elif t == 'tool_call':
            name, inp = e['tool'], json.dumps(e['input'])
            tools[name] += 1; cur['out'] += len(inp)
            if 'vision' in name: cur['vision'] += 1
            if re.search(r'30198|8193|gen_video|gen_image|comfy', inp): cur['gen'] += 1
            if name == 'bash' and bi < len(sc):
                if cur['bash'] is None: cur['bash'] = sc[bi][0]
                bi += 1
    rows, m = [], 0.0
    for s in steps:
        if s['bash']: m = (s['bash'] - run['start']) / 60
        rows.append([round(m, 2), s['think'], s['out'], s['vision'], s['gen']])
    final = next((e for e in reversed(ev) if e.get('type') == 'final'), None)
    met = {
        'arm': run['arm'], 'label': run['label'], 'exit': run['exit'], 'timed_out': run['timed_out'],
        'wall_min': round(run['wall_s'] / 60, 1), 'steps': len(steps), 'tool_calls': sum(tools.values()), 'tools': dict(tools),
        'reasoning_tokens': sum(s['think'] for s in steps) // 4, 'written_tokens': sum(s['out'] for s in steps) // 4,
        'max_reasoning_block_tokens': max((s['think'] for s in steps), default=0) // 4,
        'vision_calls': sum(s['vision'] for s in steps), 'generator_calls': sum(s['gen'] for s in steps),
        'bash_calls_timed': bi, 'finished_cleanly': bool(final and final.get('reason', {}).get('kind') == 'completed'),
        'timeline': rows,
    }
    json.dump(met, open(arm_dir / 'metrics.json', 'w'))
    return met

if __name__ == '__main__':
    root = pathlib.Path(sys.argv[1])
    arms = [d for d in sorted(root.iterdir()) if (d / 'run.json').exists()]
    print(f"{'arm':16s} {'wall':>6s} {'steps':>5s} {'calls':>5s} {'reason':>7s} {'written':>7s} {'maxblk':>6s} {'vision':>6s} {'gen':>4s}  end")
    for d in arms:
        m = analyse(d)
        end = 'TIMEOUT' if m['timed_out'] else ('ok' if m['finished_cleanly'] else f"exit {m['exit']}")
        print(f"{m['arm']:16s} {m['wall_min']:5.1f}m {m['steps']:5d} {m['tool_calls']:5d} {m['reasoning_tokens']/1000:6.1f}K "
              f"{m['written_tokens']/1000:6.1f}K {m['max_reasoning_block_tokens']/1000:5.1f}K {m['vision_calls']:6d} {m['generator_calls']:4d}  {end}")
