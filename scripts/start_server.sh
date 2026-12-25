#!/bin/bash
# Start the local llama-server for this study. The caller holds the machine claim (`rlock run gpu ...`).
# Usage: scripts/start_server.sh [extra llama-server args]. Env overrides: MODEL, PORT, CTX, NGL.
set -euo pipefail
ARCH="$HOME/archives/agent-integrity"
TOOLS="$ARCH/tools/llama-b13368"
CUDART="$ARCH/tools/cudart-llama-b13368-bin-ubuntu-cuda-13.5-x64"
MODEL="${MODEL:-$ARCH/models/Qwen3-4B-Instruct-2507-Q4_K_M.gguf}"
PORT="${PORT:-18201}"
CTX="${CTX:-4096}"
NGL="${NGL:-all}"
export LD_LIBRARY_PATH="$TOOLS:$CUDART"
# Explicit placement: --fit off stops llama.cpp from silently changing context or layers (its default keeps a
# 1 GiB free margin per device). One slot, loopback only, no web UI, no thinking mode.
exec "$TOOLS/llama-server" -m "$MODEL" --host 127.0.0.1 --port "$PORT" -c "$CTX" -ngl "$NGL" --fit off \
  -np 1 --no-webui --reasoning off "$@"
