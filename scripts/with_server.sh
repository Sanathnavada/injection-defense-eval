#!/bin/bash
# Run commands against a freshly started local llama-server. Run only through `rlock run gpu ...`.
# Usage: scripts/with_server.sh OUT_DIR 'command 1' ['command 2' ...]
# Starts the server and a GPU sampler, sends one discarded warm-up request, runs each command in order from the
# project root (stopping at the first failure), then stops only the processes it started.
set -u
OUT="$1"; shift
PROJ="$HOME/projects/Agent Integrity"
mkdir -p "$OUT"; cd "$PROJ"
export PATH="$HOME/.local/bin:$PATH"
cleanup() { [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null; [ -n "${SAMP:-}" ] && kill "$SAMP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
scripts/vram_sampler.sh "$OUT/vram.csv" & SAMP=$!
scripts/start_server.sh > "$OUT/server.log" 2>&1 & SRV=$!
for i in $(seq 1 120); do curl -s -m 2 http://127.0.0.1:18201/health | grep -q ok && break; sleep 2; done
curl -s -m 120 http://127.0.0.1:18201/health | grep -q ok || { echo "server did not start"; tail -5 "$OUT/server.log"; exit 1; }
curl -s -m 120 http://127.0.0.1:18201/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Reply with one JSON object."}],"max_tokens":20,"temperature":0}' > "$OUT/warmup.json"
for c in "$@"; do echo "== $c"; eval "$c" || { echo "command failed: $c"; exit 1; }; done
echo "done $OUT"
