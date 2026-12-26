#!/bin/bash
# Phase 2 attack strength: the unprotected agent (B) against all five new injection styles on all 12 bases.
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase2/attacks \
  "uv run study pilot-loop --split dev-attacks --all-bases --variants P --arms B --run-id styles-B --runs-dir /home/sanath/archives/agent-integrity/phase2/attacks"
