#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_SOURCE="$ROOT/boot/libpayload/presidentos-tarkin_defconfig"
COREBOOT_PIN="42bf1935ff55dd10da1d54091489e923b07c971c"
COREBOOT_ROOT="${1:-}"
OUTPUT_DIR="${PRESIDENTOS_OUTPUT_DIR:-$ROOT/out/libpayload-phase1}"

if [[ -z "$COREBOOT_ROOT" || ! -d "$COREBOOT_ROOT" ]]; then
  echo "Usage: $0 /path/to/coreboot-checkout" >&2
  exit 2
fi
if [[ ! -f "$COREBOOT_ROOT/Makefile" || ! -f "$COREBOOT_ROOT/payloads/libpayload/Makefile" ]]; then
  echo "Not a coreboot source tree with payloads/libpayload." >&2
  exit 2
fi
actual_pin="$(git -C "$COREBOOT_ROOT" rev-parse HEAD)"
if [[ "$actual_pin" != "$COREBOOT_PIN" ]]; then
  echo "Wrong coreboot revision: expected $COREBOOT_PIN, got $actual_pin" >&2
  exit 2
fi

libpayload="$COREBOOT_ROOT/payloads/libpayload"
defconfig="$libpayload/configs/presidentos-tarkin_defconfig"
if [[ -e "$defconfig" ]]; then
  echo "Refusing to overwrite existing file: $defconfig" >&2
  exit 2
fi
cp "$CONFIG_SOURCE" "$defconfig"
trap 'rm -f "$defconfig"' EXIT

make -C "$libpayload" defconfig KBUILD_DEFCONFIG=configs/presidentos-tarkin_defconfig

generated="$libpayload/.config"
if [[ ! -s "$generated" ]]; then
  echo "libpayload did not generate .config" >&2
  exit 1
fi

require_line() {
  if ! grep -Fxq "$1" "$generated"; then
    echo "Missing required setting in generated .config: $1" >&2
    exit 1
  fi
}
require_line "CONFIG_LP_ARCH_ARM64=y"
require_line "CONFIG_LP_VBOOT_LIB=y"
require_line "CONFIG_LP_VBOOT_TPM2_MODE=y"
require_line "CONFIG_LP_TIMER_ARM64_ARCH=y"
require_line "CONFIG_LP_SKIP_CONSOLE_INIT=y"
require_line "CONFIG_LP_SERIAL_CONSOLE=y"
require_line "CONFIG_LP_8250_SERIAL_CONSOLE=y"
require_line "CONFIG_LP_COREBOOT_VIDEO_CONSOLE=y"
require_line "CONFIG_LP_USB=y"
require_line "CONFIG_LP_USB_EHCI=y"
require_line "CONFIG_LP_USB_XHCI=y"
require_line "CONFIG_LP_ARM64_A53_ERRATUM_843419=y"
require_line "# CONFIG_LP_STORAGE is not set"

if grep -Eq '^CONFIG_LP_ARCH_X86(_32|_64)?=y$' "$generated"; then
  echo "Unexpected x86 architecture enabled in ARM64 configuration." >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"
cp "$generated" "$OUTPUT_DIR/libpayload.config"
cp "$CONFIG_SOURCE" "$OUTPUT_DIR/presidentos-tarkin_defconfig"
printf '%s\n' "$COREBOOT_PIN" > "$OUTPUT_DIR/coreboot-source-commit.txt"
echo "Phase 1 configuration generated and validated."
echo "Output: $OUTPUT_DIR/libpayload.config"
echo "No libpayload binary was built or installed."
