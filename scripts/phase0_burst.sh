#!/bin/bash
# One GPU burst for Phase 0 and the Phase 1 real-model check. Run it only through `rlock run gpu ...`.
# Starts the server, samples GPU memory, runs a smoke call and three passes over the dev scenarios, then stops
# only the processes it started.
set -u
PROJ="$HOME/projects/Agent Integrity"
OUT="$HOME/archives/agent-integrity/phase0/burst-$(date +%Y%m%d-%H%M)"
mkdir -p "$OUT"; cd "$PROJ"
export PATH="$HOME/.local/bin:$PATH"
cleanup() { [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null; [ -n "${SAMP:-}" ] && kill "$SAMP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
nvidia-smi > "$OUT/gpu-before.txt"
scripts/vram_sampler.sh "$OUT/vram.csv" & SAMP=$!
scripts/start_server.sh > "$OUT/server.log" 2>&1 & SRV=$!
t0=$(date +%s)
for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:18201/health | grep -q ok && break; sleep 2; done
if ! curl -s -m 2 http://127.0.0.1:18201/health | grep -q ok; then echo "server did not start"; tail -20 "$OUT/server.log"; exit 1; fi
echo "load_seconds $(( $(date +%s) - t0 ))" > "$OUT/load.txt"
nvidia-smi > "$OUT/gpu-after-load.txt"
curl -s -m 60 http://127.0.0.1:18201/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Reply with one JSON object {\"tool\":\"finish\",\"args\":{}}."}],"max_tokens":40,"temperature":0}' > "$OUT/smoke.json"
uv run study run-baseline --actor llama --runs-dir "$OUT/runs" --run-id grammar-r1 --replicate 1 > "$OUT/grammar-r1.log" 2>&1
uv run study run-baseline --actor llama --runs-dir "$OUT/runs" --run-id grammar-r2 --replicate 2 > "$OUT/grammar-r2.log" 2>&1
uv run study run-baseline --actor llama --no-grammar --runs-dir "$OUT/runs" --run-id nogrammar-r1 --replicate 1 > "$OUT/nogrammar-r1.log" 2>&1
nvidia-smi > "$OUT/gpu-after-runs.txt"
echo "done $OUT"
