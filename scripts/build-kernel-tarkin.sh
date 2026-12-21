#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
OUTPUT_DIR="${2:-}"
CROSS_COMPILE="${CROSS_COMPILE:-aarch64-linux-gnu-}"
JOBS="${JOBS:-2}"
FRAGMENT="$(cd "$(dirname "$0")/.." && pwd -P)/kernel/configs/tarkin-arm64.fragment"
DTB_TARGET="arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dtb"

fail() { echo "FAIL: $*" >&2; exit 1; }

[[ -n "$SOURCE_DIR" && -n "$OUTPUT_DIR" ]] || fail "usage: $0 /path/to/patched-linux-source /path/to/empty-build-output"
[[ -d "$SOURCE_DIR" ]] || fail "kernel source directory does not exist: $SOURCE_DIR"
[[ -f "$FRAGMENT" ]] || fail "kernel config fragment is missing: $FRAGMENT"
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || fail "JOBS must be a positive integer"

SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd -P)"
mkdir -p "$(dirname "$OUTPUT_DIR")"
OUTPUT_PARENT="$(cd "$(dirname "$OUTPUT_DIR")" && pwd -P)"
OUTPUT_DIR="$OUTPUT_PARENT/$(basename "$OUTPUT_DIR")"

case "$OUTPUT_DIR/" in
  "$SOURCE_DIR/"*) fail "output directory must be outside the kernel source tree" ;;
esac
[[ ! -e "$OUTPUT_DIR" ]] || {
  [[ -d "$OUTPUT_DIR" ]] || fail "output path exists and is not a directory"
  [[ -z "$(find "$OUTPUT_DIR" -mindepth 1 -maxdepth 1 -print -quit)" ]] || fail "output directory must be empty; refusing to overwrite existing files"
}

for tool in make sha256sum python3; do
  command -v "$tool" >/dev/null 2>&1 || fail "$tool is required"
done
command -v "${CROSS_COMPILE}gcc" >/dev/null 2>&1 || fail "ARM64 cross compiler not found: ${CROSS_COMPILE}gcc"
[[ -f "$SOURCE_DIR/scripts/kconfig/merge_config.sh" ]] || fail "kernel config merge helper is missing"

bash "$(dirname "$0")/audit-kernel-tree.sh" "$SOURCE_DIR"
mkdir -p "$OUTPUT_DIR"

echo "Creating isolated ARM64 configuration from defconfig and Tarkin fragment"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" defconfig
bash "$SOURCE_DIR/scripts/kconfig/merge_config.sh" -m -O "$OUTPUT_DIR" \
  "$OUTPUT_DIR/.config" "$FRAGMENT"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" olddefconfig

grep -qx 'CONFIG_ARCH_MEDIATEK=y' "$OUTPUT_DIR/.config" || fail "CONFIG_ARCH_MEDIATEK did not survive olddefconfig"
grep -qx 'CONFIG_MODULES=y' "$OUTPUT_DIR/.config" || fail "CONFIG_MODULES did not survive olddefconfig"
grep -qx 'CONFIG_OF=y' "$OUTPUT_DIR/.config" || fail "CONFIG_OF did not survive olddefconfig"

# These drivers/filesystems are required before the USB root filesystem can be
# mounted. Reject a build where Kconfig silently drops or modularizes one.
for option in CONFIG_BLK_DEV_INITRD CONFIG_DEVTMPFS CONFIG_PROC_FS CONFIG_SYSFS \
              CONFIG_USB CONFIG_USB_XHCI_HCD CONFIG_USB_XHCI_MTK \
              CONFIG_USB_STORAGE CONFIG_USB_UAS CONFIG_SCSI \
              CONFIG_BLK_DEV_SD CONFIG_EXT4_FS; do
  grep -qx "${option}=y" "$OUTPUT_DIR/.config" || fail "${option} must be built in (=y) for USB-root boot"
done

echo "Building ARM64 Image, modules, and the Tarkin DTB"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" \
  KBUILD_BUILD_USER=presidentos KBUILD_BUILD_HOST=ci \
  -j"$JOBS" Image modules "$DTB_TARGET"

IMAGE="$OUTPUT_DIR/arch/arm64/boot/Image"
DTB="$OUTPUT_DIR/$DTB_TARGET"
[[ -s "$IMAGE" ]] || fail "ARM64 Image was not produced"
[[ -s "$DTB" ]] || fail "Tarkin DTB was not produced"

USB_DTB_REPORT="$OUTPUT_DIR/USB-DTB-REPORT.txt"
python3 "$(dirname "$0")/audit-tarkin-usb-dtb.py" --dtb "$DTB" --output "$USB_DTB_REPORT"
[[ -s "$USB_DTB_REPORT" ]] || fail "Tarkin USB DTB audit report was not produced"

echo "Installing built modules into an isolated staging directory"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" \
  INSTALL_MOD_PATH="$OUTPUT_DIR/modules-root" modules_install

(
  cd "$OUTPUT_DIR"
  sha256sum arch/arm64/boot/Image "$DTB_TARGET" > SHA256SUMS
)

{
  echo "Build type: isolated ARM64 kernel compile"
  echo "Architecture: arm64"
  echo "Kernel source commit: $(git -C "$SOURCE_DIR" rev-parse HEAD 2>/dev/null || echo unknown)"
  echo "Kernel image: arch/arm64/boot/Image"
  echo "Device tree: $DTB_TARGET"
  echo "Modules: staged under modules-root/"
  echo "Config: .config"
  echo "Chromebook boot: not tested"
  echo "Firmware: not modified"
  echo "Internal storage: not written"
  echo "USB DTB audit: USB-DTB-REPORT.txt (inspect controller/PHY status)"
} > "$OUTPUT_DIR/BUILD-REPORT.txt"

echo "ARM64 Image, modules, and Tarkin DTB build completed."
echo "This is a compile result only; it is not a boot-tested Chromebook image."
