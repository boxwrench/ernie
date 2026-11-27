#!/usr/bin/env bash
# Serve ERNIE-5.5-HTR with everything measured to help (E030/E034b/E035): deploy config (FP8 KV, 128K context, mbt 1024),
# prefill row thresholds + P7 attention kernels + indexer score kernel (all bit-identical), adaptive DSpark (best short-
# prompt decode in E035). Prefix caching stays on (vLLM default) for multi-turn chat. OpenAI API on http://localhost:${PORT:-8000}/v1
# Needs kernels/build/hca_p7.so (bash bench/build_p7.sh). Stop: docker stop ernie55_<mode>. MODE=dspark5 for the author's default.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f kernels/build/hca_p7.so ] || bash bench/build_p7.sh
docker ps --format '{{.Names}}' | grep -q . && { echo "a container is already running; stop it first"; exit 1; }
export IMAGE="${IMAGE:-ghcr.io/hawgauto/vllm-htr@sha256:ac7d31a9fcf22da19c412f3d2db2192d163a2e0a06d9a40de7f4697542186e5b}"
export MODEL="${MODEL:-$HOME/models/ernie55-htr}" WORKSPACE="${WORKSPACE:-$HOME/vllm-htr-ernie55-workspace}"
export MODE="${MODE:-adaptive}" MAX_MODEL_LEN="${MAX_MODEL_LEN:-131072}" MAX_BATCH="${MAX_BATCH:-1024}" DETACH="${DETACH:-1}"
# ernie5 reasoning + tool parsers (the image registers both): thinking in `reasoning`, tool calls as OpenAI tool_calls, for agent harnesses
export EXTRA_ARGS="--kv-cache-dtype fp8 --enable-prompt-tokens-details --reasoning-parser ernie5 --enable-auto-tool-choice --tool-call-parser ernie5 --served-model-name ${SERVED_NAME:-ernie-5.5} ${EXTRA_ARGS:-}"
O=/opt/vllm-htr
export EXTRA_DOCKER_ARGS="-e ERNIE_DENSE_PREFILL_WMMA_MAX_M=384 -e ERNIE_HCA_P7=1 \
 -v $PWD/overlay/vllm_ernie_htr/attention.py:$O/python/vllm_ernie_htr/attention.py:ro \
 -v $PWD/overlay/vllm_ernie_htr/patches.py:$O/python/vllm_ernie_htr/patches.py:ro \
 -v $PWD/kernels/build/hca_p7.so:$O/native-bin/hca_p7.so:ro ${EXTRA_DOCKER_ARGS:-}"
bash bench/serve_ernie55_nimo.sh
echo "container ernie55_${MODE} starting (takes a few minutes); follow with: docker logs -f ernie55_${MODE}"
echo "ready when: curl -s localhost:${PORT:-8000}/v1/models"
