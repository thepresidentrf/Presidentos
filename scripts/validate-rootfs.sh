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
FIRST_CONFIG_SERVICE="$ROOTFS_DIR/etc/systemd/system/presidentos-first-config.service"
grep -Fxq 'Type=oneshot' "$FIRST_CONFIG_SERVICE" || fail "First Config service must be a one-shot service"
grep -Fxq 'ExecStart=/usr/bin/python3 /usr/lib/presidentos/first_config.py' "$FIRST_CONFIG_SERVICE" || fail "First Config service has an unexpected launcher"
grep -Fxq 'StandardInput=tty' "$FIRST_CONFIG_SERVICE" || fail "First Config service must read from a terminal"
grep -Fxq 'TTYPath=/dev/tty1' "$FIRST_CONFIG_SERVICE" || fail "First Config service must use tty1"
grep -Fxq 'Before=getty@tty1.service' "$FIRST_CONFIG_SERVICE" || fail "First Config must run before the tty1 login prompt"
check_file usr/lib/presidentos/first_config.py
check_exists etc/presidentos/first-boot-pending
check_file etc/presidentos-release
check_file etc/presidentos/build-info
BUILD_INFO="$ROOTFS_DIR/etc/presidentos/build-info"
grep -Fxq 'PROJECT=PRESIDENTOS' "$BUILD_INFO" || fail "build metadata has an invalid project identity"
grep -Fxq 'ARCHITECTURE=arm64' "$BUILD_INFO" || fail "build metadata has an invalid architecture"
grep -Fxq 'BASE_DISTRIBUTION=Debian' "$BUILD_INFO" || fail "build metadata has an invalid base distribution"
grep -Eq '^DEBIAN_SUITE=[a-z0-9-]+$' "$BUILD_INFO" || fail "build metadata has no valid Debian suite"
grep -Eq '^DESKTOP_PROFILE=(minimal|xfce)$' "$BUILD_INFO" || fail "build metadata has no valid desktop profile"
grep -Eq '^BUILD_COMMIT=([0-9a-f]{40}|unknown)$' "$BUILD_INFO" || fail "build metadata has an invalid source commit"
grep -Eq '^BUILD_DATE_UTC=[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$' "$BUILD_INFO" || fail "build metadata has an invalid UTC build date"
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

  DISPLAY_MANAGER="$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  [[ -L "$DISPLAY_MANAGER" ]] || fail "XFCE profile has no enabled display manager"
  DISPLAY_MANAGER_TARGET="$(readlink "$DISPLAY_MANAGER")"
  case "$DISPLAY_MANAGER_TARGET" in
    /lib/systemd/system/lightdm.service|/usr/lib/systemd/system/lightdm.service)
      ;;
    *) fail "display-manager.service does not target LightDM: $DISPLAY_MANAGER_TARGET" ;;
  esac
  [[ -f "$ROOTFS_DIR$DISPLAY_MANAGER_TARGET" ]] || fail "LightDM systemd unit target is missing: $DISPLAY_MANAGER_TARGET"

  DROPIN="$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  grep -Fxq 'After=presidentos-first-config.service' "$DROPIN" || fail "LightDM is not ordered after First Config"
  grep -Fxq 'Requires=presidentos-first-config.service' "$DROPIN" || fail "LightDM does not require First Config"

  DEFAULT_TARGET="$ROOTFS_DIR/etc/systemd/system/default.target"
  [[ -L "$DEFAULT_TARGET" ]] || fail "XFCE profile does not default to graphical.target"
  DEFAULT_TARGET_VALUE="$(readlink "$DEFAULT_TARGET")"
  case "$DEFAULT_TARGET_VALUE" in
    /lib/systemd/system/graphical.target|/usr/lib/systemd/system/graphical.target)
      ;;
    *) fail "default.target does not target graphical.target: $DEFAULT_TARGET_VALUE" ;;
  esac
  [[ -f "$ROOTFS_DIR$DEFAULT_TARGET_VALUE" ]] || fail "graphical.target systemd unit is missing"

  echo "OK: optional XFCE profile and first-boot ordering are internally present"
fi

echo "Root filesystem structural validation passed."
 "$BUILD_INFO" || fail "build metadata has no valid Debian suite"
grep -Eq '^DESKTOP_PROFILE=(minimal|xfce)check_file etc/issue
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

  DISPLAY_MANAGER="$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  [[ -L "$DISPLAY_MANAGER" ]] || fail "XFCE profile has no enabled display manager"
  DISPLAY_MANAGER_TARGET="$(readlink "$DISPLAY_MANAGER")"
  case "$DISPLAY_MANAGER_TARGET" in
    /lib/systemd/system/lightdm.service|/usr/lib/systemd/system/lightdm.service)
      ;;
    *) fail "display-manager.service does not target LightDM: $DISPLAY_MANAGER_TARGET" ;;
  esac
  [[ -f "$ROOTFS_DIR$DISPLAY_MANAGER_TARGET" ]] || fail "LightDM systemd unit target is missing: $DISPLAY_MANAGER_TARGET"

  DROPIN="$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  grep -Fxq 'After=presidentos-first-config.service' "$DROPIN" || fail "LightDM is not ordered after First Config"
  grep -Fxq 'Requires=presidentos-first-config.service' "$DROPIN" || fail "LightDM does not require First Config"

  DEFAULT_TARGET="$ROOTFS_DIR/etc/systemd/system/default.target"
  [[ -L "$DEFAULT_TARGET" ]] || fail "XFCE profile does not default to graphical.target"
  DEFAULT_TARGET_VALUE="$(readlink "$DEFAULT_TARGET")"
  case "$DEFAULT_TARGET_VALUE" in
    /lib/systemd/system/graphical.target|/usr/lib/systemd/system/graphical.target)
      ;;
    *) fail "default.target does not target graphical.target: $DEFAULT_TARGET_VALUE" ;;
  esac
  [[ -f "$ROOTFS_DIR$DEFAULT_TARGET_VALUE" ]] || fail "graphical.target systemd unit is missing"

  echo "OK: optional XFCE profile and first-boot ordering are internally present"
fi

echo "Root filesystem structural validation passed."
 "$BUILD_INFO" || fail "build metadata has no valid desktop profile"
grep -Eq '^BUILD_COMMIT=([0-9a-f]{40}|unknown)check_file etc/issue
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

  DISPLAY_MANAGER="$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  [[ -L "$DISPLAY_MANAGER" ]] || fail "XFCE profile has no enabled display manager"
  DISPLAY_MANAGER_TARGET="$(readlink "$DISPLAY_MANAGER")"
  case "$DISPLAY_MANAGER_TARGET" in
    /lib/systemd/system/lightdm.service|/usr/lib/systemd/system/lightdm.service)
      ;;
    *) fail "display-manager.service does not target LightDM: $DISPLAY_MANAGER_TARGET" ;;
  esac
  [[ -f "$ROOTFS_DIR$DISPLAY_MANAGER_TARGET" ]] || fail "LightDM systemd unit target is missing: $DISPLAY_MANAGER_TARGET"

  DROPIN="$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  grep -Fxq 'After=presidentos-first-config.service' "$DROPIN" || fail "LightDM is not ordered after First Config"
  grep -Fxq 'Requires=presidentos-first-config.service' "$DROPIN" || fail "LightDM does not require First Config"

  DEFAULT_TARGET="$ROOTFS_DIR/etc/systemd/system/default.target"
  [[ -L "$DEFAULT_TARGET" ]] || fail "XFCE profile does not default to graphical.target"
  DEFAULT_TARGET_VALUE="$(readlink "$DEFAULT_TARGET")"
  case "$DEFAULT_TARGET_VALUE" in
    /lib/systemd/system/graphical.target|/usr/lib/systemd/system/graphical.target)
      ;;
    *) fail "default.target does not target graphical.target: $DEFAULT_TARGET_VALUE" ;;
  esac
  [[ -f "$ROOTFS_DIR$DEFAULT_TARGET_VALUE" ]] || fail "graphical.target systemd unit is missing"

  echo "OK: optional XFCE profile and first-boot ordering are internally present"
fi

echo "Root filesystem structural validation passed."
 "$BUILD_INFO" || fail "build metadata has an invalid source commit"
grep -Eq '^BUILD_DATE_UTC=[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Zcheck_file etc/issue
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

  DISPLAY_MANAGER="$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  [[ -L "$DISPLAY_MANAGER" ]] || fail "XFCE profile has no enabled display manager"
  DISPLAY_MANAGER_TARGET="$(readlink "$DISPLAY_MANAGER")"
  case "$DISPLAY_MANAGER_TARGET" in
    /lib/systemd/system/lightdm.service|/usr/lib/systemd/system/lightdm.service)
      ;;
    *) fail "display-manager.service does not target LightDM: $DISPLAY_MANAGER_TARGET" ;;
  esac
  [[ -f "$ROOTFS_DIR$DISPLAY_MANAGER_TARGET" ]] || fail "LightDM systemd unit target is missing: $DISPLAY_MANAGER_TARGET"

  DROPIN="$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  grep -Fxq 'After=presidentos-first-config.service' "$DROPIN" || fail "LightDM is not ordered after First Config"
  grep -Fxq 'Requires=presidentos-first-config.service' "$DROPIN" || fail "LightDM does not require First Config"

  DEFAULT_TARGET="$ROOTFS_DIR/etc/systemd/system/default.target"
  [[ -L "$DEFAULT_TARGET" ]] || fail "XFCE profile does not default to graphical.target"
  DEFAULT_TARGET_VALUE="$(readlink "$DEFAULT_TARGET")"
  case "$DEFAULT_TARGET_VALUE" in
    /lib/systemd/system/graphical.target|/usr/lib/systemd/system/graphical.target)
      ;;
    *) fail "default.target does not target graphical.target: $DEFAULT_TARGET_VALUE" ;;
  esac
  [[ -f "$ROOTFS_DIR$DEFAULT_TARGET_VALUE" ]] || fail "graphical.target systemd unit is missing"

  echo "OK: optional XFCE profile and first-boot ordering are internally present"
fi

echo "Root filesystem structural validation passed."
 "$BUILD_INFO" || fail "build metadata has an invalid UTC build date"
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

  DISPLAY_MANAGER="$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  [[ -L "$DISPLAY_MANAGER" ]] || fail "XFCE profile has no enabled display manager"
  DISPLAY_MANAGER_TARGET="$(readlink "$DISPLAY_MANAGER")"
  case "$DISPLAY_MANAGER_TARGET" in
    /lib/systemd/system/lightdm.service|/usr/lib/systemd/system/lightdm.service)
      ;;
    *) fail "display-manager.service does not target LightDM: $DISPLAY_MANAGER_TARGET" ;;
  esac
  [[ -f "$ROOTFS_DIR$DISPLAY_MANAGER_TARGET" ]] || fail "LightDM systemd unit target is missing: $DISPLAY_MANAGER_TARGET"

  DROPIN="$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
  check_file etc/systemd/system/display-manager.service.d/presidentos-first-config.conf
  grep -Fxq 'After=presidentos-first-config.service' "$DROPIN" || fail "LightDM is not ordered after First Config"
  grep -Fxq 'Requires=presidentos-first-config.service' "$DROPIN" || fail "LightDM does not require First Config"

  DEFAULT_TARGET="$ROOTFS_DIR/etc/systemd/system/default.target"
  [[ -L "$DEFAULT_TARGET" ]] || fail "XFCE profile does not default to graphical.target"
  DEFAULT_TARGET_VALUE="$(readlink "$DEFAULT_TARGET")"
  case "$DEFAULT_TARGET_VALUE" in
    /lib/systemd/system/graphical.target|/usr/lib/systemd/system/graphical.target)
      ;;
    *) fail "default.target does not target graphical.target: $DEFAULT_TARGET_VALUE" ;;
  esac
  [[ -f "$ROOTFS_DIR$DEFAULT_TARGET_VALUE" ]] || fail "graphical.target systemd unit is missing"

  echo "OK: optional XFCE profile and first-boot ordering are internally present"
fi

echo "Root filesystem structural validation passed."
