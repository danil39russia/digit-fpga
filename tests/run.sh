#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -m tests.vectors
temp=$(mktemp -d)
trap 'rm -f "$temp/core" "$temp/uart" "$temp/all" && rmdir "$temp"' EXIT
for test in core uart; do
    iverilog -g2012 -Wall -s "${test}_tb" -o "$temp/$test" rtl/*.v "tests/${test}_tb.sv"
    vvp "$temp/$test"
done
if [ "${1:-}" = "--full" ]; then
    iverilog -g2012 -s uart_all -o "$temp/all" rtl/*.v tests/uart_all.sv
    vvp "$temp/all"
fi
yosys -s tests/estimate.ys > results/estimate.log
tail -30 results/estimate.log
