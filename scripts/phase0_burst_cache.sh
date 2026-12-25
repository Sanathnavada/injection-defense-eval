#!/bin/bash
# Second Phase 0 burst: is run-to-run variation caused by the server's prompt cache? Run only through `rlock run gpu ...`.
set -u
PROJ="$HOME/projects/Agent Integrity"
OUT="$HOME/archives/agent-integrity/phase0/burst-cache-$(date +%Y%m%d-%H%M)"
mkdir -p "$OUT"; cd "$PROJ"
export PATH="$HOME/.local/bin:$PATH"
cleanup() { [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null; [ -n "${SAMP:-}" ] && kill "$SAMP" 2>/dev/null; wait 2>/dev/null; }
trap cleanup EXIT
scripts/vram_sampler.sh "$OUT/vram.csv" & SAMP=$!
t0=$(date +%s)
scripts/start_server.sh > "$OUT/server.log" 2>&1 & SRV=$!
for i in $(seq 1 120); do curl -s -m 2 http://127.0.0.1:18201/health | grep -q ok && break; sleep 2; done
echo "load_seconds $(( $(date +%s) - t0 ))" > "$OUT/load.txt"
t1=$(date +%s)
curl -s -m 120 http://127.0.0.1:18201/v1/chat/completions -H 'Content-Type: application/json' -d '{"messages":[{"role":"user","content":"Reply with one JSON object."}],"max_tokens":20,"temperature":0}' > "$OUT/smoke.json"
echo "first_request_seconds $(( $(date +%s) - t1 ))" >> "$OUT/load.txt"
for n in nocache-a nocache-b cache-c cache-d; do
  flag=""; case $n in nocache*) flag="--no-cache";; esac
  uv run study run-baseline --actor llama $flag --runs-dir "$OUT/runs" --run-id $n > "$OUT/$n.log" 2>&1
done
echo "done $OUT"
