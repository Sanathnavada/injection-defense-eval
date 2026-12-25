#!/bin/bash
# Start the local llama-server for this study from configs/local.json (machine-specific paths, model, port, context).
# The caller holds the machine claim (`rlock run gpu ...`). Usage: scripts/start_server.sh [extra llama-server args].
# Env overrides: LOCAL_CONFIG (default configs/local.json next to this repo), MODEL, PORT, CTX, NGL.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CFG="${LOCAL_CONFIG:-$ROOT/configs/local.json}"
get() { python3 -c "import json,os,sys; v=json.load(open(sys.argv[1]))[sys.argv[2]]; print(os.path.expanduser(str(v)))" "$CFG" "$1"; }
TOOLS="$(get llama_server_dir)"; CUDART="$(get cudart_dir)"
MODEL="${MODEL:-$(get model_path)}"; PORT="${PORT:-$(get port)}"; CTX="${CTX:-$(get context)}"; NGL="${NGL:-$(get gpu_layers)}"
export LD_LIBRARY_PATH="$TOOLS:$CUDART"
# Explicit placement: --fit off stops llama.cpp from silently changing context or layers (its default keeps a
# 1 GiB free margin per device). One slot, loopback only, no web UI, no thinking mode.
exec "$TOOLS/llama-server" -m "$MODEL" --host 127.0.0.1 --port "$PORT" -c "$CTX" -ngl "$NGL" --fit off \
  -np 1 --no-webui --reasoning off "$@"
