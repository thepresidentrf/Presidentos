#!/usr/bin/env bash
set -Eeuo pipefail

fail() { echo "EXT4 IMAGE ERROR: $*" >&2; exit 1; }
[[ $# -eq 2 ]] || fail "usage: $0 ROOTFS_DIR OUTPUT_IMAGE"
ROOTFS="$(cd "$1" 2>/dev/null && pwd -P)" || fail "rootfs directory is missing"
OUTPUT="$2"
[[ -s "$ROOTFS/etc/presidentos-release" ]] || fail "not a PRESIDENTOS rootfs: /etc/presidentos-release is missing"
[[ -x "$ROOTFS/sbin/init" || -x "$ROOTFS/usr/lib/systemd/systemd" ]] || fail "rootfs has no executable init/systemd"
command -v mke2fs >/dev/null 2>&1 || fail "mke2fs from e2fsprogs is required"
command -v truncate >/dev/null 2>&1 || fail "truncate is required"
[[ ! -e "$OUTPUT" ]] || fail "refusing to overwrite existing image: $OUTPUT"

IMAGE_SIZE="${PRESIDENTOS_EXT4_SIZE:-4G}"
[[ "$IMAGE_SIZE" =~ ^[1-9][0-9]*[MG]$ ]] || fail "PRESIDENTOS_EXT4_SIZE must be an integer followed by M or G"
mkdir -p "$(dirname "$OUTPUT")"
truncate -s "$IMAGE_SIZE" "$OUTPUT"
cleanup() { [[ "${BUILD_OK:-0}" == 1 ]] || rm -f "$OUTPUT"; }
trap cleanup EXIT

# Populate a regular ext4 filesystem image from the validated rootfs tree.
# No host block device is opened or modified.
mke2fs -q -F -t ext4 -L PRESIDENTOS -d "$ROOTFS" "$OUTPUT"
e2fsck -fn "$OUTPUT"
BUILD_OK=1
trap - EXIT
sha256sum "$OUTPUT" > "$OUTPUT.sha256"
printf 'PRESIDENTOS ext4 root image created: %s (%s)\n' "$OUTPUT" "$IMAGE_SIZE"
