# AA-LCR v1.1 — ERNIE-5.5-Flash HTR v2 (local reproduction)

**Score: 79/100** (author's run: 81/100; Baidu card: 79)

| Category | Correct |
|---|---|
| Academia | 4/5 |
| Company_Documents | 52/63 |
| Government_Consultations | 7/11 |
| Industry_Reports | 7/8 |
| Legal | 4/6 |
| Marketing | 4/6 |
| Survey_Reports | 1/1 |

## Setup
- vllm-htr v0.2.8, MODE=dspark5, NVFP4 KV, max_model_len 262144, --max-num-batched-tokens 2048, one request at a time (c1)
- Single 128 GB Strix Halo, iGPU only (GTT cap 112 GiB)
- Sampling: temperature 1.0, top_p 0.95, top_k 40, max_tokens 65536, reasoning effort unset (encoder default: high)
- Official v1.1 prompt template; documents in data_source_filenames order
- Judge: blinded Claude subagents applying the official v1.1 equality-checker system/user prompts (saw only question, official answer, final answer). Official AA judge is GPT-5.6 Luna (medium); verdicts may differ slightly.

## Run stats
- Total wall time (sum of requests): 7.6 h
- Prompt tokens: mean 93,644, max 113,851
- Completion tokens: mean 1,687, median 1,162, max 8,170
- Cold (uncached) requests: 30, mean wall 570 s; prefix-cached repeats much faster
- finish_reason != stop: none; request errors: none

## Notes
- q024 marked INCORRECT: answer $205M (901.170 − 696.604 = 204.566) vs official $204M (official likely rounds each term first). Kept strict.
- Dataset gotcha: one filename in Marketing/mkt_gaming ('...Başev.txt') is NFC in the CSV but NFD in the extracted archive; the runner resolves both forms.

Incorrect ids: 2, 18, 22, 24, 26, 35, 40, 47, 49, 54, 59, 60, 73, 74, 76, 78, 80, 81, 86, 98, 99
