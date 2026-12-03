# Sampling profiles A/B (2026-12-02)

v3 weights, vllm-htr v0.3.0 (`ab797be6`), single 128 GB Strix Halo (iGPU only), NVFP4 KV, 64K context, one request
at a time. `bench/speed.py`: streamed chat, fixed output length (`ignore_eos`), unique prefix per request, one warm-up
plus timed reps per cell; acceptance from the server's spec-decode counters. One JSON line per request, then one
summary line per cell.

| File | Server | Command |
|---|---|---|
| `adaptive7.jsonl` | adaptive DSpark, 7 draft tokens | `speed.py --prompts primes,code,prose --sampling baidu,topk40,author --max-tokens 512 --reps 5 --nonce` |
| `dspark5_probabilistic.jsonl` | DSpark-5, `draft_sample_method: probabilistic` | `--prompts code,prose --sampling baidu,topk40,author --max-tokens 512 --reps 5 --nonce` |
| `dspark5_probabilistic_penalty_isolation.jsonl` | same | `--prompts code --sampling topk40,topk40_pres,topk40_rep,pens_only --max-tokens 256 --reps 3 --nonce` |

Finding: `top_k` with no penalties under probabilistic drafting drops acceptance to 1.00 (speculation off, ~12 tok/s);
either penalty restores it. DSpark-5 probabilistic beat adaptive-7 on code (38.5 vs 31.8 tok/s), prose even.

## v0.3.0 vs v0.3.1 (2026-12-03)

Same dspark5p server, `speed.py --sampling baidu,topk40,author --max-tokens 512 --reps 5 --nonce`, plus two new prompts:
`essay` (long analytical, flat logits) and `math` (step-by-step). Driver: `v031_ab.sh`. `bench/correctness.py` asks
four known-answer items twice (Baidu sampling, then `top_k=40` only).

| Prompt | v0.3.0 baidu / author / topk40 | v0.3.1 baidu / author / topk40 |
|---|---|---|
| code | 38.5 / 35.9 / 12.0 | 37.7 / 35.3 / 42.4 |
| prose | 32.5 / 32.5 / 12.2 | 32.0 / 33.5 / 33.3 |
| essay | 34.9 / 36.3 / 12.0 | 38.8 / 35.8 / 37.5 |
| math | 60.1 / 63.4 / 12.1 | 61.0 / 61.3 / 62.9 |

Correctness: v0.3.0 4/8 (every `top_k=40` request returned no answer within 8,000 tokens), v0.3.1 8/8. The fix works;
no Baidu-default slowdown on our essay prompt even on v0.3.0; ~60 tok/s on math in both builds, so the high peaks are a
prompt-type effect (acceptance ~4.8 vs ~2.4-3.0), not a sampling one. v0.3.1 is the default.
