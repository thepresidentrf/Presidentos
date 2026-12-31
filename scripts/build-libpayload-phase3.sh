#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COREBOOT_PIN="42bf1935ff55dd10da1d54091489e923b07c971c"
COREBOOT_ROOT="${1:-}"
OUTPUT_DIR="${PRESIDENTOS_OUTPUT_DIR:-$ROOT/out/libpayload-phase3}"
JOBS="${PRESIDENTOS_BUILD_JOBS:-2}"

if [[ -z "$COREBOOT_ROOT" || ! -d "$COREBOOT_ROOT" ]]; then
  echo "Usage: $0 /path/to/coreboot-checkout" >&2
  exit 2
fi
if [[ ! "$JOBS" =~ ^[1-9][0-9]*$ ]]; then
  echo "PRESIDENTOS_BUILD_JOBS must be a positive integer." >&2
  exit 2
fi
if [[ -e "$OUTPUT_DIR" ]]; then
  echo "Refusing to overwrite existing output directory: $OUTPUT_DIR" >&2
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
if [[ ! -d "$COREBOOT_ROOT/3rdparty/vboot/firmware/include" ]]; then
  echo "Missing vboot submodule. Run: git submodule update --init 3rdparty/vboot" >&2
  exit 2
fi

libpayload="$COREBOOT_ROOT/payloads/libpayload"
defconfig="$libpayload/configs/presidentos-tarkin_defconfig"
if [[ -e "$defconfig" || -e "$libpayload/.config" ]]; then
  echo "Refusing to overwrite an existing libpayload defconfig or .config." >&2
  exit 2
fi
cp "$ROOT/boot/libpayload/presidentos-tarkin_defconfig" "$defconfig"
trap 'rm -f "$defconfig"' EXIT

export CROSS_COMPILE_arm64="${CROSS_COMPILE_arm64:-aarch64-linux-gnu-}"
make -C "$libpayload" defconfig KBUILD_DEFCONFIG=configs/presidentos-tarkin_defconfig

generated="$libpayload/.config"
if [[ ! -s "$generated" ]]; then
  echo "libpayload did not generate .config" >&2
  exit 1
fi
for setting in \
  "CONFIG_LP_ARCH_ARM64=y" \
  "CONFIG_LP_GPL=y" \
  "CONFIG_LP_VBOOT_LIB=y" \
  "CONFIG_LP_VBOOT_TPM2_MODE=y" \
  "CONFIG_LP_TIMER_ARM64_ARCH=y" \
  "CONFIG_LP_SKIP_CONSOLE_INIT=y" \
  "CONFIG_LP_SERIAL_CONSOLE=y" \
  "CONFIG_LP_8250_SERIAL_CONSOLE=y" \
  "CONFIG_LP_COREBOOT_VIDEO_CONSOLE=y" \
  "CONFIG_LP_USB=y" \
  "CONFIG_LP_USB_EHCI=y" \
  "CONFIG_LP_USB_XHCI=y" \
  "CONFIG_LP_USB_MSC=y" \
  "CONFIG_LP_ARM64_A53_ERRATUM_843419=y" \
  "# CONFIG_LP_STORAGE is not set"; do
  if ! grep -Fxq "$setting" "$generated"; then
    echo "Missing required setting in generated .config: $setting" >&2
    exit 1
  fi
done

mkdir -p "$OUTPUT_DIR"
echo "Building libpayload for ARM64 with $JOBS job(s)..."
make -C "$libpayload" -j"$JOBS" CROSS_COMPILE_arm64="$CROSS_COMPILE_arm64"
echo "Installing libpayload into an isolated staging directory..."
make -C "$libpayload" install \
  CROSS_COMPILE_arm64="$CROSS_COMPILE_arm64" \
  DESTDIR="$OUTPUT_DIR/stage"

installed="$OUTPUT_DIR/stage/libpayload"
for required in \
  "$installed/lib/libpayload.a" \
  "$installed/lib/vboot_fw.a" \
  "$installed/lib/tlcl.a" \
  "$installed/lib/libpayload.ldscript" \
  "$installed/include/libpayload.h" \
  "$installed/bin/lpgcc" \
  "$installed/libpayload.config"; do
  if [[ ! -s "$required" ]]; then
    echo "Missing or empty installed build output: $required" >&2
    exit 1
  fi
done

if ! aarch64-linux-gnu-objdump -f "$installed/lib/libpayload.a" | grep -q 'elf64-littleaarch64'; then
  echo "The resulting libpayload archive does not contain verified AArch64 objects." >&2
  exit 1
fi
cp "$generated" "$OUTPUT_DIR/libpayload.config"
printf '%s\n' "$COREBOOT_PIN" > "$OUTPUT_DIR/coreboot-source-commit.txt"
printf '%s\n' "$CROSS_COMPILE_arm64" > "$OUTPUT_DIR/cross-compiler-prefix.txt"
(
  cd "$OUTPUT_DIR"
  sha256sum libpayload.config coreboot-source-commit.txt cross-compiler-prefix.txt \
    > SHA256SUMS
)
tar -czf "$OUTPUT_DIR/libpayload-arm64-install.tar.gz" -C "$OUTPUT_DIR/stage" libpayload

echo "Phase 3 libpayload ARM64 build and staged installation passed."
echo "Artifacts: $OUTPUT_DIR"
echo "No coreboot firmware or Chromebook storage was built, flashed, or modified."
