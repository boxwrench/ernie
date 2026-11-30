#!/usr/bin/env bash
# Copy everything SolidCraft wrote for this arm on the tool box into ./solidcraft_out/ (run from the arm's work dir).
H="${SC_HOST:-nautilus}"; ID="$(basename "$(dirname "$PWD")")"
mkdir -p solidcraft_out && scp -q -r -o BatchMode=yes "$H:bench-sc/$ID/." solidcraft_out/ && ls -la solidcraft_out
