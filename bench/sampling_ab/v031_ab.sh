#!/usr/bin/env bash
# v0.3.0 vs v0.3.1 A/B (2026-12-03): same dspark5p config, same prompts; adds flat-logit essay + math prompts to test the
# author's torch.sort-cliff explanation, and a correctness check per build. Stops the server at the end.
set -uo pipefail
cd "$(dirname "$0")/../.."
OUT=data/run/v031_ab; mkdir -p "$OUT"
V030=ghcr.io/hawgauto/vllm-htr@sha256:ab797be6cca6d85c6d17064a4b0688895d6934487eff89f7b20b5c5abc410553
V031=ghcr.io/hawgauto/vllm-htr@sha256:ecb15ba086dcfcf394bc4dccc9174d89b8a7f6af6f212c2d67e0cf6e74b47a08
serve() {   # $1 image
  docker stop ernie55_dspark5p >/dev/null 2>&1; sleep 5
  IMAGE="$1" bash bench/serve_best.sh
  for i in $(seq 120); do curl -sf localhost:8000/v1/models >/dev/null && break; sleep 5; done
  curl -sf localhost:8000/v1/models >/dev/null || { echo "server never came up"; docker logs --tail 50 ernie55_dspark5p; exit 1; }
}
run() {     # $1 tag, $2 prompts
  python3 bench/speed.py --prompts "$2" --sampling baidu,topk40,author --max-tokens 512 --reps 5 --nonce \
    --out "$OUT/$1_speed.json" | tee "$OUT/$1_speed.jsonl"
  python3 bench/correctness.py --reps 2 | tee "$OUT/$1_correct.txt"
}
echo "== v0.3.0 (baseline for the new prompts)"; serve "$V030"; run v030 essay,math
echo "== v0.3.1"; serve "$V031"; run v031 code,prose,essay,math
docker stop ernie55_dspark5p; echo "== done"
