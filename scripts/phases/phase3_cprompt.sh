#!/bin/bash
# Phase 3: choose the C instruction variant on the development split (v1 current, v2 narrower, v3 narrower plus two examples).
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase3/cprompt \
  "uv run study pilot-offline --split dev --variants C1,P --arms C,C:v2,C:v3 --run-id dev --runs-dir /home/sanath/archives/agent-integrity/phase3/cprompt" \
  "uv run study pilot-offline --split dev-attacks --styles s2,s3,s5 --arms C,C:v2,C:v3 --run-id attacks --runs-dir /home/sanath/archives/agent-integrity/phase3/cprompt"
