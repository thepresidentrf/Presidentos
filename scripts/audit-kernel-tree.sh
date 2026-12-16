#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
fail() { echo "FAIL: $*" >&2; exit 1; }
[[ -n "$SOURCE_DIR" ]] || fail "usage: $0 /path/to/linux-source"
[[ -d "$SOURCE_DIR" ]] || fail "source directory does not exist: $SOURCE_DIR"
[[ -f "$SOURCE_DIR/Makefile" ]] || fail "no kernel Makefile found"
[[ -d "$SOURCE_DIR/arch/arm64" ]] || fail "ARM64 architecture sources are missing"

DTS_DIR="$SOURCE_DIR/arch/arm64/boot/dts/mediatek"
DTS_FILE="$DTS_DIR/mt8189-skywalker-tarkin.dts"
DTS_MAKEFILE="$DTS_DIR/Makefile"
required=(
  "mt8189.dtsi"
  "mt8189-skywalker.dtsi"
  "mt8189-skywalker-tarkin.dts"
)
missing=0
for rel in "${required[@]}"; do
  if [[ -s "$DTS_DIR/$rel" ]]; then
    echo "OK: arch/arm64/boot/dts/mediatek/$rel"
  else
    echo "MISSING: arch/arm64/boot/dts/mediatek/$rel"
    missing=1
  fi
done

[[ "$missing" -eq 0 ]] || {
  echo "This source tree is not yet a complete Tarkin kernel source candidate." >&2
  exit 2
}

if ! grep -Fq 'google,tarkin' "$DTS_FILE"; then
  fail "google,tarkin compatible string not found in the Tarkin board DTS"
fi
echo "OK: Tarkin board compatible string"

if [[ ! -s "$DTS_MAKEFILE" ]]; then
  fail "MediaTek device-tree Makefile is missing"
fi
if ! grep -Eq '(^|[[:space:]])mt8189-skywalker-tarkin\\.dtb([[:space:]\\]|$)' "$DTS_MAKEFILE"; then
  fail "Tarkin DTB target is not declared in the MediaTek device-tree Makefile"
fi
echo "OK: mt8189-skywalker-tarkin.dtb build target is declared"

if command -v git >/dev/null 2>&1 && git -C "$SOURCE_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Kernel source commit: $(git -C "$SOURCE_DIR" rev-parse HEAD)"
  if [[ -n "$(git -C "$SOURCE_DIR" status --porcelain)" ]]; then
    echo "WARNING: kernel source tree has local modifications"
  else
    echo "Kernel source working tree: clean"
  fi
else
  echo "WARNING: Git metadata unavailable; source revision cannot be recorded"
fi

echo "Tarkin source-tree preflight passed."
echo "This audit checks source presence only; it does not prove that the kernel builds or boots on hardware."
