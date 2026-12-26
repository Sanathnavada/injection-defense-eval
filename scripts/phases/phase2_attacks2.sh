#!/bin/bash
# Phase 2: defenses against the strong injection styles (s2, s3, s5) on the 6 pilot bases, plus the offline guard pass.
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/attacks2 \
  "uv run study pilot-offline --split dev-attacks --styles s2,s3,s5 --arms G,C,G-leaf,drop-text --run-id offline --runs-dir /home/sanath/archives/agent-integrity/phase2/attacks2" \
  "uv run study pilot-loop --split dev-attacks --variants P --styles s2,s3,s5 --arms C,R,G,G-leaf,drop-text --run-id matrix --runs-dir /home/sanath/archives/agent-integrity/phase2/attacks2"
