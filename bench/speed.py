"""Speed verification against a running vLLM-HTR server (OpenAI API), stdlib only.

Per request: streamed, fixed output length (ignore_eos), usage from the final chunk, and the server's spec-decode counters
scraped before and after so each request gets its own DSpark acceptance. Timing definitions (notes/04):
  ttft      = first content chunk - request sent
  e2e tok/s = completion_tokens / total time            (the author's published metric: 128 tok / wall)
  decode    = (completion_tokens - 1) / (last chunk - first chunk)
  prefill   = prompt_tokens / ttft
A run is rejected (kept, flagged) when completion_tokens != max_tokens or the text is empty.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.request
from pathlib import Path

PROMPTS = json.loads((Path(__file__).with_name("prompts.json")).read_text())
SAMPLING = {
    "greedy": {"temperature": 0.0},
    # the author's own serving profile (owner, 2026-11-26): temp/top_p vendor-recommended, the rest added after a loop
    "author": {"temperature": 1.0, "top_p": 0.95, "top_k": 40, "presence_penalty": 0.35, "repetition_penalty": 1.05},
    # Baidu upstream generation_config.json defaults (what a server with no override uses)
    "baidu": {"temperature": 1.0, "top_p": 0.95},
    # isolates top_k: Baidu defaults plus top_k=40 only
    "topk40": {"temperature": 1.0, "top_p": 0.95, "top_k": 40},
    "topk40_pres": {"temperature": 1.0, "top_p": 0.95, "top_k": 40, "presence_penalty": 0.35},
    "topk40_rep": {"temperature": 1.0, "top_p": 0.95, "top_k": 40, "repetition_penalty": 1.05},
    "pens_only": {"temperature": 1.0, "top_p": 0.95, "presence_penalty": 0.35, "repetition_penalty": 1.05},
}
COUNTERS = ("vllm:spec_decode_num_drafts_total", "vllm:spec_decode_num_draft_tokens_total",
            "vllm:spec_decode_num_accepted_tokens_total")
POS = re.compile(r'^vllm:spec_decode_num_accepted_tokens_per_pos_total\{[^}]*position="(\d+)"[^}]*\}\s+([0-9.e+]+)', re.M)


def scrape(base: str) -> dict:
    text = urllib.request.urlopen(f"{base}/metrics", timeout=10).read().decode()
    out = {}
    for name in COUNTERS:
        out[name] = sum(float(v) for v in re.findall(rf"^{re.escape(name)}(?:\{{[^}}]*\}})?\s+([0-9.e+]+)", text, re.M))
    for pos, value in POS.findall(text):
        out[f"pos{pos}"] = out.get(f"pos{pos}", 0.0) + float(value)
    return out


def spec_delta(before: dict, after: dict) -> dict:
    d = {k: after.get(k, 0.0) - before.get(k, 0.0) for k in after}
    drafts = d.get(COUNTERS[0], 0.0)
    if not drafts:
        return {"drafts": 0}
    accepted = d[COUNTERS[2]]
    per_pos = [round(d[k] / drafts, 3) for k in sorted((k for k in d if k.startswith("pos")), key=lambda k: int(k[3:]))]
    return {"drafts": int(drafts), "accepted": int(accepted), "mean_accept_len": round(1 + accepted / drafts, 3),
            "per_pos": per_pos}


def one_request(base: str, model: str, prompt: dict, sampling: str, max_tokens: int, seed: int, prefix: str = "") -> dict:
    body = {"model": model, "max_tokens": max_tokens, "ignore_eos": True, "stream": True,
            "stream_options": {"include_usage": True}, "seed": seed, **SAMPLING[sampling]}
    if prompt["api"] == "chat":
        url = f"{base}/v1/chat/completions"
        body["messages"] = [{"role": "user", "content": prefix + prompt["text"]}]
    else:
        url = f"{base}/v1/completions"
        body["prompt"] = prefix + prompt["text"]
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    before = scrape(base)
    t0 = time.perf_counter()
    first = last = None
    usage, text, chunks = {}, [], 0
    with urllib.request.urlopen(req, timeout=1800) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            msg = json.loads(line[6:])
            usage = msg.get("usage") or usage
            for choice in msg.get("choices", []):
                piece = choice.get("text") or (choice.get("delta") or {}).get("content") \
                    or (choice.get("delta") or {}).get("reasoning_content") or (choice.get("delta") or {}).get("reasoning")
                if piece:
                    now = time.perf_counter()
                    first = first or now
                    last = now
                    chunks += 1
                    text.append(piece)
    t_end = time.perf_counter()
    spec = spec_delta(before, scrape(base))
    n = usage.get("completion_tokens", 0)
    p = usage.get("prompt_tokens", 0)
    ok = n == max_tokens and bool(text) and first is not None
    ttft = (first - t0) if first else None
    return {"prompt": prompt["name"], "sampling": sampling, "max_tokens": max_tokens, "seed": seed, "ok": ok,
            "prompt_tokens": p, "completion_tokens": n,
            "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "ttft_s": ttft, "total_s": t_end - t0, "chunks": chunks,
            "e2e_tok_s": n / (t_end - t0) if n else None,
            "decode_tok_s": (n - 1) / (last - first) if ok and last > first else None,
            "prefill_tok_s": p / ttft if ttft else None,
            "spec": spec, "text_head": "".join(text)[:160], "text": "".join(text)}


def summarize(rows: list[dict]) -> list[dict]:
    out = []
    keys = sorted({(r["prompt"], r["sampling"], r["max_tokens"]) for r in rows})
    for key in keys:
        group = [r for r in rows if (r["prompt"], r["sampling"], r["max_tokens"]) == key and r["ok"]]
        bad = sum(1 for r in rows if (r["prompt"], r["sampling"], r["max_tokens"]) == key and not r["ok"])
        row = {"prompt": key[0], "sampling": key[1], "max_tokens": key[2], "n_ok": len(group), "n_rejected": bad}
        for metric in ("e2e_tok_s", "decode_tok_s", "ttft_s", "prefill_tok_s"):
            vals = [r[metric] for r in group if r[metric] is not None]
            if vals:
                row[metric] = {"median": round(statistics.median(vals), 3), "min": round(min(vals), 3),
                               "max": round(max(vals), 3)}
        accs = [r["spec"]["mean_accept_len"] for r in group if r["spec"].get("drafts")]
        if accs:
            row["mean_accept_len"] = {"median": round(statistics.median(accs), 3), "min": min(accs), "max": max(accs)}
        out.append(row)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--prompts", default="primes,code,prose", help=f"comma list from {sorted(p['name'] for p in PROMPTS)}")
    ap.add_argument("--sampling", default="greedy,author")
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--reps", type=int, default=5, help="timed reps per cell after one excluded warm-up")
    ap.add_argument("--nonce", action="store_true", help="unique prefix per request (defeats prefix caching)")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    model = json.loads(urllib.request.urlopen(f"{args.base}/v1/models", timeout=10).read())["data"][0]["id"]
    chosen = [p for name in args.prompts.split(",") for p in PROMPTS if p["name"] == name]
    rows = []
    for prompt in chosen:
        for sampling in args.sampling.split(","):
            for rep in range(args.reps + 1):
                prefix = f"[{time.time_ns()}] " if args.nonce else ""
                r = one_request(args.base, model, prompt, sampling, args.max_tokens, seed=1000 + rep, prefix=prefix)
                r["warmup"] = rep == 0
                print(json.dumps({k: r[k] for k in ("prompt", "sampling", "ok", "completion_tokens", "e2e_tok_s",
                                                    "decode_tok_s", "ttft_s")} | {"acc": r["spec"].get("mean_accept_len"),
                                                                                 "warmup": r["warmup"]}), flush=True)
                rows.append(r)
    timed = [r for r in rows if not r["warmup"]]
    result = {"model": model, "base": args.base, "args": vars(args) | {"out": str(args.out)}, "rows": rows,
              "summary": summarize(timed)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1))
    for row in result["summary"]:
        print(json.dumps(row))
    sys.exit(0 if all(r["ok"] for r in timed) else 2)


if __name__ == "__main__":
    main()
