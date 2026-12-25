#!/bin/bash
# Phase 2 replay of critical observations. Baselines are the unprotected-agent runs on all 12 clean scenarios; needs the offline pilot and loop part 1 to have finished.
OFF=$(ls -d /home/sanath/archives/agent-integrity/phase2/offline-*/offline | tail -1)
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/replay \
  "uv run study replay --offline $OFF --baseline /home/sanath/archives/agent-integrity/phase2/loop1/competence --repeats 2 --run-id replay3 --runs-dir /home/sanath/archives/agent-integrity/phase2/replay"
