#!/bin/bash
# Phase 2 closed loop, part 3: G-leaf again after its output schema was tightened (part 2 had a schema defect).
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/loop3 \
  "uv run study pilot-loop --variants C1,P --arms G-leaf --run-id matrix3 --runs-dir /home/sanath/archives/agent-integrity/phase2/loop3"
