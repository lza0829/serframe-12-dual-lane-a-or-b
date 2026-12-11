#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
"$ROOT/scripts/run_sim.sh"
"$ROOT/scripts/run_neighbor.sh"
"$ROOT/scripts/run_dual_books.sh"
echo "DUAL_PASS" | tee -a "$ROOT/data/runs/sim.log"
