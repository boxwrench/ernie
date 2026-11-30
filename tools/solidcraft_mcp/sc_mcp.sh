#!/usr/bin/env bash
# SolidCraft MCP server, run on the tool box (default host: nautilus) and spoken to over SSH stdio, so the model's
# machine keeps its memory for the model. Each bench arm gets its own remote folder, named after the arm's isolation
# dir (~/bench-iso/<id>/work -> ~/bench-sc/<id> on the tool box). Exports land there; sync_solidcraft.sh pulls them back.
#   SC_HOST=nautilus SC_BIN='~/.local/bin/solidcraft-cli' bash sc_mcp.sh
H="${SC_HOST:-nautilus}"; BIN="${SC_BIN:-~/.local/bin/solidcraft-cli}"
ID="$(basename "$(dirname "$PWD")")"
exec ssh -o BatchMode=yes -T "$H" "mkdir -p ~/bench-sc/$ID && cd ~/bench-sc/$ID && exec $BIN mcp"
