#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/data/runs"
mkdir -p "$OUT"
cd "$ROOT"
iverilog -g2012 -I rtl -o "$OUT/dual_books.vvp" \
  rtl/dual_lane.v rtl/batch_lane.v tb/tb_dual_books.v
vvp "$OUT/dual_books.vvp" | tee "$OUT/dual_books.log"
grep -q "TB_PASS" "$OUT/dual_books.log"
echo "DUAL_BOOKS_PASS" | tee -a "$OUT/dual_books.log"
