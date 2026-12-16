#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
OUTPUT_DIR="${2:-}"
CROSS_COMPILE="${CROSS_COMPILE:-aarch64-linux-gnu-}"
JOBS="${JOBS:-2}"
TARGET="arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dtb"

fail() { echo "FAIL: $*" >&2; exit 1; }

[[ -n "$SOURCE_DIR" && -n "$OUTPUT_DIR" ]] || fail "usage: $0 /path/to/linux-source /path/to/empty-output-directory"
[[ -d "$SOURCE_DIR" ]] || fail "kernel source directory does not exist: $SOURCE_DIR"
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

command -v make >/dev/null 2>&1 || fail "make is required"
command -v dtc >/dev/null 2>&1 || fail "device-tree-compiler (dtc) is required"
command -v "${CROSS_COMPILE}gcc" >/dev/null 2>&1 || fail "ARM64 cross compiler not found: ${CROSS_COMPILE}gcc"

bash "$(dirname "$0")/audit-kernel-tree.sh" "$SOURCE_DIR"
mkdir -p "$OUTPUT_DIR"

echo "Configuring isolated ARM64 build directory: $OUTPUT_DIR"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" defconfig

echo "Building only the Tarkin device tree: $TARGET"
make -C "$SOURCE_DIR" O="$OUTPUT_DIR" ARCH=arm64 CROSS_COMPILE="$CROSS_COMPILE" -j"$JOBS" "$TARGET"

DTB="$OUTPUT_DIR/$TARGET"
[[ -s "$DTB" ]] || fail "expected DTB was not produced: $DTB"
sha256sum "$DTB" | tee "$OUTPUT_DIR/tarkin-dtb.sha256"
printf '%s\n' "Build scope: Tarkin DTB only" "Kernel image: not built" "Firmware: not modified" > "$OUTPUT_DIR/BUILD-SCOPE.txt"

echo "Tarkin DTB build completed."
echo "This proves only that the selected source tree can compile the DTB."
echo "It does not prove Chromebook boot, display, input, network, or other hardware operation."
