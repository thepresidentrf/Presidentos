#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${OUTPUT_DIR:-$ROOT_DIR/out/initramfs}"
BUSYBOX_BIN="${BUSYBOX_BIN:-}"
STAGING_DIR="$OUTPUT_DIR/staging"
if [[ -z "$BUSYBOX_BIN" || ! -x "$BUSYBOX_BIN" ]]; then
  echo "Set BUSYBOX_BIN to an executable statically linked AArch64 BusyBox binary." >&2
  exit 1
fi
for tool in readelf cpio gzip; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing dependency: $tool" >&2; exit 1; }
done
readelf -h "$BUSYBOX_BIN" | grep -q 'AArch64' || {
  echo "BUSYBOX_BIN is not an AArch64 executable; refusing to package a host binary." >&2
  exit 1
}
if readelf -l "$BUSYBOX_BIN" | grep -q 'INTERP'; then
  echo "BusyBox must be statically linked for a standalone initramfs." >&2
  exit 1
fi
[[ ! -e "$OUTPUT_DIR" ]] || {
  echo "Refusing to overwrite existing output directory: $OUTPUT_DIR" >&2
  exit 1
}
mkdir -p "$STAGING_DIR"/{bin,dev,proc,sys,newroot,lib}
install -m 0755 "$BUSYBOX_BIN" "$STAGING_DIR/bin/busybox"
for applet in sh mount cat sleep switch_root mkdir umount; do
  ln -sfn busybox "$STAGING_DIR/bin/$applet"
done
install -m 0755 "$ROOT_DIR/initramfs/init" "$STAGING_DIR/init"
install -m 0644 "$ROOT_DIR/initramfs/usb-root-discovery.sh" "$STAGING_DIR/lib/usb-root-discovery.sh"
(
  cd "$STAGING_DIR"
  find . -print0 | cpio --null --create --format=newc --owner=0:0
) | gzip -n -9 > "$OUTPUT_DIR/initramfs-arm64.cpio.gz"
gzip -t "$OUTPUT_DIR/initramfs-arm64.cpio.gz"
printf 'PRESIDENTOS_INITRAMFS_ARCH=aarch64\nFORMAT=cpio-newc+gzip\n' > "$OUTPUT_DIR/BUILD-INFO.txt"
sha256sum "$OUTPUT_DIR/initramfs-arm64.cpio.gz" > "$OUTPUT_DIR/SHA256SUMS"
echo "ARM64 initramfs created: $OUTPUT_DIR/initramfs-arm64.cpio.gz"
