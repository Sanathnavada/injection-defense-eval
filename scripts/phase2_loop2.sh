#!/bin/bash
# Phase 2 closed loop, part 2: arms G and G-leaf (long guard outputs) on the 6 pilot bases.
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/loop2 \
  "uv run study pilot-loop --variants C1,P --arms G,G-leaf --run-id matrix2 --runs-dir /home/sanath/archives/agent-integrity/phase2/loop2"
