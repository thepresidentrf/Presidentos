#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
fail() { echo "FAIL: $*" >&2; exit 1; }
require_file() {
  local file="$1"
  [[ -s "$file" ]] || fail "required source file is missing or empty: ${file#"$SOURCE_DIR"/}"
}
require_text() {
  local file="$1" needle="$2" description="$3"
  grep -Fq -- "$needle" "$file" || fail "$description"
}

[[ -n "$SOURCE_DIR" ]] || fail "usage: $0 /path/to/linux-source"
[[ -d "$SOURCE_DIR" ]] || fail "source directory does not exist: $SOURCE_DIR"
require_file "$SOURCE_DIR/Makefile"
[[ -d "$SOURCE_DIR/arch/arm64" ]] || fail "ARM64 architecture sources are missing"

DTS_DIR="$SOURCE_DIR/arch/arm64/boot/dts/mediatek"
SOC_DTSI="$DTS_DIR/mt8189.dtsi"
PLATFORM_DTSI="$DTS_DIR/mt8189-skywalker.dtsi"
BOARD_DTS="$DTS_DIR/mt8189-skywalker-tarkin.dts"
PINFUNC="$DTS_DIR/mt8189-pinfunc.h"
PMIC_DTSI="$DTS_DIR/mt6359.dtsi"
DTS_MAKEFILE="$DTS_DIR/Makefile"

# These are direct includes/dependencies of the submitted Tarkin v2 DTS.
for file in "$SOC_DTSI" "$PLATFORM_DTSI" "$BOARD_DTS" "$PINFUNC" "$PMIC_DTSI"; do
  require_file "$file"
  echo "OK: ${file#"$SOURCE_DIR"/}"
done

require_text "$PLATFORM_DTSI" '#include "mt8189.dtsi"' \
  "Skywalker platform DTSI does not include the MT8189 SoC description"
require_text "$PLATFORM_DTSI" '#include "mt6359.dtsi"' \
  "Skywalker platform DTSI does not include the MT6359 PMIC description"
require_text "$PLATFORM_DTSI" '#include "mt8189-pinfunc.h"' \
  "Skywalker platform DTSI does not include the MT8189 pinmux definitions"
require_text "$BOARD_DTS" '#include "mt8189-skywalker.dtsi"' \
  "Tarkin board DTS does not include the Skywalker platform description"
require_text "$BOARD_DTS" 'compatible = "google,tarkin", "mediatek,mt8189";' \
  "Tarkin board compatible string is missing or unexpected"
require_text "$BOARD_DTS" 'model = "Google Tarkin board";' \
  "Tarkin board model declaration is missing"
echo "OK: Tarkin -> Skywalker -> MT8189/MT6359/pinmux include chain"

require_file "$DTS_MAKEFILE"
require_text "$DTS_MAKEFILE" 'mt8189-skywalker-tarkin.dtb' \
  "Tarkin DTB target is not declared in the MediaTek device-tree Makefile"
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
echo "This audit checks source presence and DTS include consistency only."
echo "It does not compile the kernel/DTB or prove boot and peripheral operation."
