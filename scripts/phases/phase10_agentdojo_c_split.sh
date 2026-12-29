#!/bin/bash
# Redaction arm (C), remaining AgentDojo work, split over several processes. Finished episodes are cached per file, so this
# continues where earlier processes stopped. Scope is the pre-registered one (travel three injection tasks per user task,
# workspace one). The number of processes and the request rate come from the claim that rlock grants (RLOCK_CONCURRENCY and
# RLOCK_RPM); the rate is divided evenly, so the processes together never exceed what was declared.
# Run it as:  rlock run api --service nvidia-nemotron-3.5-super-120b --rpm R --concurrency N --cores 2 --mem-gb 3.5 ... -- bash <this file>
# Needs NVIDIA_API_KEY in this command's environment (loaded by the caller, never written anywhere).
set -e
PY=~/archives/agent-integrity/agentdojo-env/bin/python
OUT=~/archives/agent-integrity/phase10/agentdojo
N=${RLOCK_CONCURRENCY:-8}
RPM=${RLOCK_RPM:-10}
T=$(( (N * 2 + 4) / 5 ))          # about two fifths of the processes on travel, the rest on workspace
W=$(( N - T ))
PER=$(python3 -c "print(round($RPM / $N, 2))")
cd "$(dirname "$0")/../.."
for i in $(seq 1 $T); do
  $PY scripts/agentdojo_run.py --out $OUT --suites travel --arms C --injection-tasks 3 --rpm $PER --user-shard $i/$T > /tmp/adojo-C-travel$i.out 2>&1 &
done
for i in $(seq 1 $W); do
  $PY scripts/agentdojo_run.py --out $OUT --suites workspace --arms C --injection-tasks 1 --rpm $PER --user-shard $i/$W > /tmp/adojo-C-ws$i.out 2>&1 &
done
wait
echo finished
