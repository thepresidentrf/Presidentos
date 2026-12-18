#!/usr/bin/env bash
set -Eeuo pipefail

fail() { echo "PHASE 5 ERROR: $*" >&2; exit 1; }
[[ $# -eq 4 ]] || fail "usage: $0 ROOTFS_DIR KERNEL_BUILD_DIR DEPTHCHARGE_OUTPUT_DIR OUTPUT_DIR"
ROOTFS="$(cd "$1" 2>/dev/null && pwd -P)" || fail "rootfs directory is missing"
KERNEL="$(cd "$2" 2>/dev/null && pwd -P)" || fail "kernel build directory is missing"
DEPTHCHARGE="$(cd "$3" 2>/dev/null && pwd -P)" || fail "Depthcharge output directory is missing"
OUTPUT="$4"
mkdir -p "$(dirname "$OUTPUT")"
PARENT="$(cd "$(dirname "$OUTPUT")" && pwd -P)"
OUTPUT="$PARENT/$(basename "$OUTPUT")"
[[ ! -e "$OUTPUT" ]] || fail "refusing to overwrite existing output: $OUTPUT"

ROOTFS_MARKER="$ROOTFS/etc/presidentos-release"
[[ -s "$ROOTFS_MARKER" ]] || fail "rootfs is not a validated PRESIDENTOS rootfs (missing /etc/presidentos-release)"
[[ -s "$ROOTFS/etc/presidentos/build-info" ]] || fail "rootfs build metadata is missing"
IMAGE="$KERNEL/arch/arm64/boot/Image"
DTB="$KERNEL/arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dtb"
MODULES="$KERNEL/modules-root.tar.gz"
[[ -s "$IMAGE" ]] || fail "ARM64 kernel Image is missing"
[[ -s "$DTB" ]] || fail "Tarkin MT8189 device tree is missing"
[[ -s "$MODULES" ]] || fail "packaged kernel modules are missing"
[[ -s "$KERNEL/BUILD-REPORT.txt" ]] || fail "kernel build report is missing"
[[ -s "$DEPTHCHARGE/depthcharge-compile-validation.elf" ]] || fail "Depthcharge compile-validation ELF is missing"
[[ -s "$DEPTHCHARGE/BUILD-STATUS.txt" ]] || fail "Depthcharge build status is missing"
grep -q "NOT FOR DEPLOYMENT" "$DEPTHCHARGE/BUILD-STATUS.txt" || fail "Depthcharge artifact is not explicitly marked compile-only"
grep -q "A real Tarkin static firmware configuration must be generated" "$DEPTHCHARGE/BUILD-STATUS.txt" || fail "expected real Tarkin firmware configuration caveat is missing"

STAGE="$(mktemp -d "$PARENT/.presidentos-phase5.XXXXXX")"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT
mkdir -p "$STAGE/rootfs" "$STAGE/kernel" "$STAGE/depthcharge"
tar -C "$ROOTFS" -czf "$STAGE/rootfs/rootfs-arm64.tar.gz" .
install -m 0644 "$IMAGE" "$STAGE/kernel/Image"
install -m 0644 "$DTB" "$STAGE/kernel/mt8189-skywalker-tarkin.dtb"
install -m 0644 "$MODULES" "$STAGE/kernel/modules-root.tar.gz"
install -m 0644 "$KERNEL/BUILD-REPORT.txt" "$STAGE/kernel/BUILD-REPORT.txt"
install -m 0644 "$DEPTHCHARGE/depthcharge-compile-validation.elf" "$STAGE/depthcharge/depthcharge-compile-validation.elf"
install -m 0644 "$DEPTHCHARGE/BUILD-STATUS.txt" "$STAGE/depthcharge/BUILD-STATUS.txt"
install -m 0644 "$DEPTHCHARGE/static_fw_config.generated.h" "$STAGE/depthcharge/static_fw_config.generated.h"
if [[ -s "$KERNEL/SHA256SUMS" ]]; then install -m 0644 "$KERNEL/SHA256SUMS" "$STAGE/kernel/SHA256SUMS"; fi
if [[ -s "$DEPTHCHARGE/SHA256SUMS" ]]; then install -m 0644 "$DEPTHCHARGE/SHA256SUMS" "$STAGE/depthcharge/SHA256SUMS"; fi

cat > "$STAGE/PHASE5-STATUS.txt" <<'STATUS'
PRESIDENTOS PHASE 5 — INTEGRATION BUNDLE
STATUS=ASSEMBLED_COMPILE_VALIDATION_ONLY
ARCHITECTURE=ARM64
BOARD=Google Tarkin / MediaTek MT8189 (target)
BOOTABLE=NO
DEPLOYABLE=NO
HARDWARE_TESTED=NO
FIRMWARE_MODIFIED=NO
INTERNAL_STORAGE_WRITTEN=NO

This bundle combines a Debian ARM64 root filesystem, a compiled Linux ARM64
Image, the Tarkin device tree, staged modules, and a Depthcharge compile
validation artifact. The Depthcharge build uses a synthetic static firmware
configuration placeholder. It is not a usable Chromebook bootloader.
A real matching Coreboot/Tarkin firmware configuration, platform integration,
boot-chain validation, and separate hardware testing are still required.
Do not flash or install this bundle on a device.
STATUS
(
  cd "$STAGE"
  find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
)
mv "$STAGE" "$OUTPUT"
trap - EXIT
echo "PRESIDENTOS Phase 5 integration bundle created: $OUTPUT"
echo "Compile-validation package only; NOT bootable or deployable."
