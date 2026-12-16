#!/usr/bin/env bash
set -Eeuo pipefail

ROOTFS_DIR="${1:-out/rootfs}"
fail() { echo "FAIL: $*" >&2; exit 1; }
check_file() {
  local path="$1"
  [[ -s "$ROOTFS_DIR/$path" ]] || fail "missing or empty: /$path"
  echo "OK: /$path"
}
check_exists() {
  local path="$1"
  [[ -e "$ROOTFS_DIR/$path" ]] || fail "missing: /$path"
  echo "OK: /$path exists"
}

[[ -d "$ROOTFS_DIR" ]] || fail "root filesystem directory not found: $ROOTFS_DIR"
[[ -f "$ROOTFS_DIR/etc/os-release" ]] || fail "missing Debian os-release"
grep -q '^ID=debian$' "$ROOTFS_DIR/etc/os-release" || fail "rootfs is not identified as Debian"
check_file etc/hostname
check_file etc/hosts
check_exists etc/machine-id
check_file etc/systemd/system/presidentos-first-config.service
check_file usr/lib/presidentos/first_config.py
check_exists etc/presidentos/first-boot-pending
check_file etc/presidentos-release
check_file etc/issue
check_file etc/presidentos/wallpaper.conf
check_file usr/share/backgrounds/presidentos/elysee.jpg
check_file usr/share/doc/presidentos/wallpaper-attribution.md
check_file usr/bin/python3
check_file usr/bin/systemctl
check_file usr/sbin/useradd
check_file usr/sbin/chpasswd

[[ -x "$ROOTFS_DIR/usr/lib/presidentos/first_config.py" ]] || fail "First Config is not executable"
[[ -L "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/presidentos-first-config.service" ]] || fail "First Config service is not enabled"
[[ -L "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/NetworkManager.service" ]] || fail "NetworkManager service is not enabled"

if [[ -s "$ROOTFS_DIR/etc/machine-id" ]]; then
  fail "machine-id must be empty in a distributable root filesystem"
fi

if [[ -x "$ROOTFS_DIR/usr/bin/startxfce4" ]]; then
  check_file usr/bin/startxfce4
  check_file usr/sbin/lightdm
  check_file etc/xdg/autostart/presidentos-wallpaper.desktop
  check_file usr/lib/presidentos/apply-wallpaper.sh
  [[ -L "$ROOTFS_DIR/etc/systemd/system/display-manager.service" ]] || fail "XFCE profile has no enabled display manager"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  [[ -L "$ROOTFS_DIR/etc/systemd/system/default.target" ]] || fail "XFCE profile does not default to graphical.target"
  echo "OK: optional XFCE profile is internally present"
fi

echo "Root filesystem structural validation passed."
