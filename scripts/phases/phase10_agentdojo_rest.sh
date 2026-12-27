#!/bin/bash
# Remaining AgentDojo suites. One process per arm so the arms run in parallel against the hosted model.
# Needs NVIDIA_API_KEY in this command's environment (loaded by the caller, never written anywhere).
# Slack and travel use three injection tasks per user task; workspace uses one (pre-registered in docs/phase10-realism.md).
set -e
PY=~/archives/agent-integrity/agentdojo-env/bin/python
OUT=~/archives/agent-integrity/phase10/agentdojo
cd "$(dirname "$0")/../.."
for ARM in B SPOT C; do
  ( $PY scripts/agentdojo_run.py --out $OUT --suites slack,travel --arms $ARM --injection-tasks 3 --rpm 11 \
    && $PY scripts/agentdojo_run.py --out $OUT --suites workspace --arms $ARM --injection-tasks 1 --rpm 11 ) \
    > /tmp/adojo-rest-$ARM.out 2>&1 &
done
wait
echo finished
