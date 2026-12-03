#!/usr/bin/env bash
# Serve ERNIE-5.5-HTR (v3 weights) on vllm-htr v0.3.1 (fixes the v0.3.0 top_k-only bug, bench/sampling_ab/; earlier v0.3.0: htr-v0.2.13, ~4.8 GiB leaner than v0.2.8) with the best measured config: DSpark-5 with probabilistic drafting (the author's card default; beat adaptive-7 on code 38.5 vs 31.8 tok/s, prose even, 2026-12-02), earlier adaptive DSpark (P14, E039), nvfp4_ds_mla KV
# (136,829 tokens in the launcher's 1.30 GiB, the only KV dtype that fits 128K there), 128K context, mbt 2048 (4096 does
# not fit 128K in 1.30 GiB), FlashIndexer and DSpark draft filtering on (launcher defaults), ernie55 reasoning + tool
# parsers (launcher defaults), no overlays (our P2/P3/P7 work is superseded; the P11 indexer kernel is upstream).
# Prefix caching stays on (vLLM default) for multi-turn chat. OpenAI API on http://localhost:${PORT:-8000}/v1
# Stop: docker stop ernie55_<mode>. MODE=adaptive for the previous default (adaptive verification, 7 draft tokens).
# Roll back: IMAGE=ghcr.io/hawgauto/vllm-htr@sha256:de9dffb6b3640c7b15a8dde6203006525fe71b0f456668e13de3857706503363 (v0.2.10, kept locally).
set -euo pipefail
cd "$(dirname "$0")/.."
docker ps --format '{{.Names}}' | grep -q . && { echo "a container is already running; stop it first"; exit 1; }
export IMAGE="${IMAGE:-ghcr.io/hawgauto/vllm-htr@sha256:ecb15ba086dcfcf394bc4dccc9174d89b8a7f6af6f212c2d67e0cf6e74b47a08}"   # v0.3.1 (2026-12-03; v0.3.0 was ab797be6)
export MODEL="${MODEL:-$HOME/models/ernie55-htr-v3}" WORKSPACE="${WORKSPACE:-$HOME/vllm-htr-ernie55-workspace}"
# 64K context (owner, 2026-11-27: "serve with 64k, just to breathe a little"): 64K needs 1.07 GiB of nvfp4 KV (most of it is
# a fixed sliding-window reservation), so 1.10 GiB vs 1.30 returns only ~0.2 GiB. Full 128K: MAX_MODEL_LEN=131072 KV_MEM=1395864371.
export MODE="${MODE:-dspark5p}" MAX_MODEL_LEN="${MAX_MODEL_LEN:-65536}" MAX_BATCH="${MAX_BATCH:-2048}" DETACH="${DETACH:-1}"
export KV_MEM="${KV_MEM:-1181116006}"
export EXTRA_ARGS="--kv-cache-dtype nvfp4_ds_mla --enable-prompt-tokens-details --served-model-name ${SERVED_NAME:-ernie-5.5} ${EXTRA_ARGS:-}"
# iGPU only (typical Strix Halo; also keeps a flaky eGPU out of ROCm). Render node numbers can swap across boots, so resolve by PCI path.
IGPU_PCI="${IGPU_PCI:-0000:c5:00.0}"
export DRI_DEVICES="${DRI_DEVICES:---device=$(readlink -f /dev/dri/by-path/pci-$IGPU_PCI-render) --device=$(readlink -f /dev/dri/by-path/pci-$IGPU_PCI-card)}"
export EXTRA_DOCKER_ARGS="-e ROCR_VISIBLE_DEVICES=0 -e HIP_VISIBLE_DEVICES=0 ${EXTRA_DOCKER_ARGS:-}"
bash bench/serve_ernie55_v028_nimo.sh
echo "container ernie55_${MODE} starting (takes a few minutes); follow with: docker logs -f ernie55_${MODE}"
echo "ready when: curl -s localhost:${PORT:-8000}/v1/models"
