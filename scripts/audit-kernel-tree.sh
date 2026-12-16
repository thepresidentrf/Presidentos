#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
fail() { echo "FAIL: $*" >&2; exit 1; }
[[ -n "$SOURCE_DIR" ]] || fail "usage: $0 /path/to/linux-source"
[[ -d "$SOURCE_DIR" ]] || fail "source directory does not exist: $SOURCE_DIR"
[[ -f "$SOURCE_DIR/Makefile" ]] || fail "no kernel Makefile found"
[[ -d "$SOURCE_DIR/arch/arm64" ]] || fail "ARM64 architecture sources are missing"

required=(
  "arch/arm64/boot/dts/mediatek/mt8189.dtsi"
  "arch/arm64/boot/dts/mediatek/mt8189-skywalker.dtsi"
  "arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dts"
)
missing=0
for rel in "${required[@]}"; do
  if [[ -s "$SOURCE_DIR/$rel" ]]; then
    echo "OK: $rel"
  else
    echo "MISSING: $rel"
    missing=1
  fi
done

if [[ "$missing" -ne 0 ]]; then
  echo "This source tree is not yet a complete Tarkin kernel source candidate." >&2
  exit 2
fi

if ! grep -Rqs 'google,tarkin' "$SOURCE_DIR/arch/arm64/boot/dts/mediatek"; then
  fail "Tarkin compatible string not found in MediaTek device trees"
fi

echo "Tarkin source-tree structure looks present."
echo "This audit does not prove that the kernel builds or boots on hardware."
