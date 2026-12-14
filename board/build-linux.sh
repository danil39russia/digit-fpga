#!/bin/bash
# Keep the compiler away from the original directory. Only copy RTL into the build.
set -euo pipefail
cd "$(dirname "$0")/.."
engine=${ENGINE:-podman}
image=docker.io/raetro/quartus@sha256:817a783727492269d33aa98c903e8efc216e95d785ee76bfc8f426eddee98d0b
work=$(mktemp -d)
echo "Build directory: $work"
mkdir -p "$work/board" "$work/rtl" results firmware
cp digit.qpf digit.qsf "$work/"
cp board/timing.sdc "$work/board/"
cp rtl/*.v rtl/weights.hex "$work/rtl/"
"$engine" run --rm --network none --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$work:/build" -w /build "$image" quartus_sh --flow compile digit 2>&1 | tee results/quartus.log
"$engine" run --rm --network none --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$work:/build" -w /build "$image" quartus_cpf -c -q 12.0MHz -g 3.3 -n p output_files/digit.sof output_files/digit.svf
for ext in sof svf; do
    test -s "$work/output_files/digit.$ext"
    cp "$work/output_files/digit.$ext" firmware/
done
cp "$work"/output_files/digit.*.summary results/
cp "$work"/output_files/digit.{fit.rpt,pin,sta.rpt} results/
cp "$work"/db/*.hdl.mif results/weights.mif
sha256sum firmware/digit.{sof,svf} > results/firmware.sha256
sha256sum firmware/digit.svf > results/svf.sha256
