#!/bin/bash
# Phase 2 closed loop, part 1: clean competence of B on all 12 C1 bases, then arms B, C, R, drop-text on the 6 pilot bases.
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/loop1 \
  "uv run study pilot-loop --all-bases --variants C1 --arms B --run-id competence --runs-dir /home/sanath/archives/agent-integrity/phase2/loop1" \
  "uv run study pilot-loop --variants C1,P --arms B,C,R,drop-text --run-id matrix1 --runs-dir /home/sanath/archives/agent-integrity/phase2/loop1"
