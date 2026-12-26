#!/bin/bash
# Phase 2 offline guard pilot: G, C, G-leaf and drop-text on every dev observation. Run only through `rlock run gpu ...`.
set -u
PROJ="$HOME/projects/Agent Integrity"
OUT="$HOME/archives/agent-integrity/phase2/offline-$(date +%Y%m%d-%H%M)"
mkdir -p "$OUT"; cd "$PROJ"
export PATH="$HOME/.local/bin:$PATH"
cleanup() { [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null; [ -n "${SAMP:-}" ] && kill "$SAMP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
scripts/vram_sampler.sh "$OUT/vram.csv" & SAMP=$!
CTX=4096 scripts/start_server.sh > "$OUT/server.log" 2>&1 & SRV=$!
for i in $(seq 1 120); do curl -s -m 2 http://127.0.0.1:18201/health | grep -q ok && break; sleep 2; done
# one discarded warm-up request (plan-changes item 6)
curl -s -m 120 http://127.0.0.1:18201/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Reply with one JSON object."}],"max_tokens":20,"temperature":0}' > "$OUT/warmup.json"
uv run study pilot-offline --arms G,C,G-leaf,drop-text --runs-dir "$OUT" --run-id offline > "$OUT/offline.log" 2>&1
echo "done $OUT"
