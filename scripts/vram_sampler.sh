#!/bin/bash
# Sample GPU memory, utilisation, clocks and temperature once per second into a CSV until killed.
# Usage: scripts/vram_sampler.sh out.csv
echo "time,mem_used_mib,util_pct,sm_clock_mhz,temp_c,power_w" > "$1"
while true; do
  nvidia-smi --query-gpu=memory.used,utilization.gpu,clocks.sm,temperature.gpu,power.draw --format=csv,noheader,nounits \
    | sed "s/^/$(date +%H:%M:%S),/" >> "$1"
  sleep 1
done
