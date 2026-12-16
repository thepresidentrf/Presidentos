#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${OUTPUT_DIR:-$ROOT_DIR/out}"
ROOTFS_DIR="${ROOTFS_DIR:-$OUTPUT_DIR/rootfs}"
DEBIAN_SUITE="${DEBIAN_SUITE:-trixie}"
DEBIAN_MIRROR="${DEBIAN_MIRROR:-https://deb.debian.org/debian}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This build step must run as root (or through sudo)." >&2
  exit 1
fi
if ! command -v mmdebstrap >/dev/null 2>&1; then
  echo "Missing dependency: mmdebstrap" >&2
  exit 1
fi
if [[ -e "$ROOTFS_DIR" ]]; then
  echo "Refusing to overwrite existing rootfs directory: $ROOTFS_DIR" >&2
  echo "Choose a fresh OUTPUT_DIR or remove the generated output yourself." >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"
BUILD_FAILED=1
cleanup() {
  if [[ "${BUILD_FAILED:-0}" == "1" ]]; then
    echo "Root filesystem build failed; partial output may remain at $ROOTFS_DIR" >&2
  fi
}
trap cleanup EXIT

export DEBIAN_FRONTEND=noninteractive
mmdebstrap \
  --architectures=arm64 \
  --variant=minbase \
  --include=systemd,systemd-sysv,dbus,sudo,ca-certificates,locales,tzdata,console-setup,keyboard-configuration,network-manager,iproute2,iputils-ping,openssh-client,python3,python3-apt,bash-completion,nano,less,udev,kmod,passwd,login \
  "$DEBIAN_SUITE" "$ROOTFS_DIR" "$DEBIAN_MIRROR"

install -D -m 0644 "$ROOT_DIR/system/first-config/presidentos-first-config.service" \
  "$ROOTFS_DIR/etc/systemd/system/presidentos-first-config.service"
install -D -m 0755 "$ROOT_DIR/system/first-config/first_config.py" \
  "$ROOTFS_DIR/usr/lib/presidentos/first_config.py"
install -D -m 0644 "$ROOT_DIR/system/identity/presidentos-release" \
  "$ROOTFS_DIR/etc/presidentos-release"
install -D -m 0644 "$ROOT_DIR/system/identity/issue" \
  "$ROOTFS_DIR/etc/issue"

mkdir -p "$ROOTFS_DIR/etc/presidentos"
printf '%s\n' "PRESIDENTOS" > "$ROOTFS_DIR/etc/hostname"
printf '%s\n' "127.0.0.1 localhost" "127.0.1.1 presidentos" > "$ROOTFS_DIR/etc/hosts"
mkdir -p "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants"
ln -sf /etc/systemd/system/presidentos-first-config.service \
  "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/presidentos-first-config.service"
ln -sf /lib/systemd/system/NetworkManager.service \
  "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/NetworkManager.service"
: > "$ROOTFS_DIR/etc/presidentos/first-boot-pending"

# Never inherit the build host's machine identity.
: > "$ROOTFS_DIR/etc/machine-id"
rm -f "$ROOTFS_DIR/var/lib/dbus/machine-id"
ln -s /etc/machine-id "$ROOTFS_DIR/var/lib/dbus/machine-id"

BUILD_FAILED=0
echo "Debian ARM64 root filesystem created at: $ROOTFS_DIR"
