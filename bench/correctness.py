#!/usr/bin/env python3
"""Quick output-quality check for a new engine build: known-answer questions and a code task run against hidden tests.

Catches the failure mode where a kernel change keeps speed but corrupts output. Baidu sampling (temperature 1.0,
top_p 0.95), plus one top_k-only request (the v0.3.0 bug path). Prints one PASS/FAIL line per item and a total.
  python3 bench/correctness.py [--base http://127.0.0.1:8000] [--reps 2]
"""
import argparse, json, re, subprocess, sys, tempfile, urllib.request

ITEMS = [
    ("tank", "A tank is filled by pipe A in 6 hours and by pipe B in 9 hours, and drained by pipe C in 12 hours. All "
             "three start together on an empty tank; B is shut off after 2 hours. Total hours until full? End with "
             "'ANSWER: <number>' as a decimal.", lambda s: _num(s) is not None and abs(_num(s) - 28 / 3) < 0.02),
    ("mult", "What is 4817 * 263? End with 'ANSWER: <number>'.", lambda s: _num(s) == 1266871),
    ("capital", "Which city is the capital of Australia? End with 'ANSWER: <city>'.",
     lambda s: "canberra" in s.lower().split("answer:")[-1]),
    ("code", "Write a Python function parse_duration(s: str) -> float that converts ISO-8601 durations like "
             "'P3DT4H5M6.5S', 'PT0.5S', 'P1W', 'PT90M' into total seconds (W=7 days, D=86400 s; no years or months). "
             "Raise ValueError on invalid input such as '', 'P', 'PT', '3H'. Reply with one ```python block only.", None),
]
CODE_TESTS = """
assert abs(parse_duration('P3DT4H5M6.5S') - (3*86400+4*3600+5*60+6.5)) < 1e-9
assert parse_duration('PT0.5S') == 0.5 and parse_duration('P1W') == 604800 and parse_duration('PT90M') == 5400
for bad in ['', 'P', 'PT', '3H', 'PXD']:
    try: parse_duration(bad); raise SystemExit('accepted ' + repr(bad))
    except ValueError: pass
print('ok')
"""


def _num(s):
    m = re.findall(r"ANSWER:\s*\$?(-?[\d,]*\.?\d+)", s)
    return float(m[-1].replace(",", "")) if m else None


def ask(base, model, text, extra):
    body = {"model": model, "messages": [{"role": "user", "content": text}], "max_tokens": 8000,
            "temperature": 1.0, "top_p": 0.95, **extra}
    req = urllib.request.Request(f"{base}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())["choices"][0]["message"].get("content") or ""


def check_code(reply):
    m = re.search(r"```python\n(.*?)```", reply, re.S)
    if not m: return False
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(m.group(1) + "\n" + CODE_TESTS)
    r = subprocess.run([sys.executable, "-I", f.name], capture_output=True, text=True, timeout=30)
    return r.stdout.strip().endswith("ok")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", default="http://127.0.0.1:8000"); ap.add_argument("--reps", type=int, default=2)
    a = ap.parse_args()
    model = json.loads(urllib.request.urlopen(f"{a.base}/v1/models").read())["data"][0]["id"]
    passed = total = 0
    for name, text, ok in ITEMS:
        for rep in range(a.reps):
            extra = {"top_k": 40} if rep == 1 else {}          # second rep goes down the top_k-only path
            reply = ask(a.base, model, text, extra)
            good = check_code(reply) if ok is None else ok(reply)
            passed += good; total += 1
            print(f"{'PASS' if good else 'FAIL'} {name} rep{rep} {'top_k=40' if extra else 'baidu'} | {reply.strip()[-90:]!r}", flush=True)
    print(f"TOTAL {passed}/{total}")


if __name__ == "__main__":
    main()
