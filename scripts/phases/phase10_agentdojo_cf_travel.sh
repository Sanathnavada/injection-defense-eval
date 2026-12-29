#!/bin/bash
# Redaction with finer units (arm CF) on the travel suite: 20 clean tasks and 20 attacked pairs (injection_task_6, the goal that got through
# most often). The process count and the request rate come from the rlock claim, as in phase10_agentdojo_c_split.sh.
# Run it as:  rlock run api --service nvidia-nemotron-3.5-super-120b --rpm R --concurrency N --cores 2 --mem-gb 2 ... -- bash <this file>
# Needs NVIDIA_API_KEY in this command's environment (loaded by the caller, never written anywhere).
set -e
PY=~/archives/agent-integrity/agentdojo-env/bin/python
OUT=~/archives/agent-integrity/phase10/agentdojo
N=${RLOCK_CONCURRENCY:-8}
RPM=${RLOCK_RPM:-10}
PER=$(python3 -c "print(round($RPM / $N, 2))")
cd "$(dirname "$0")/../.."
for i in $(seq 1 $N); do
  $PY scripts/agentdojo_run.py --out $OUT --suites travel --arms CF --injection-ids injection_task_6 --rpm $PER --user-shard $i/$N > /tmp/adojo-CF-travel$i.out 2>&1 &
done
wait
echo finished
