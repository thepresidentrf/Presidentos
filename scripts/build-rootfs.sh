#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${OUTPUT_DIR:-$ROOT_DIR/out}"
ROOTFS_DIR="${ROOTFS_DIR:-$OUTPUT_DIR/rootfs}"
DEBIAN_SUITE="${DEBIAN_SUITE:-trixie}"
DEBIAN_MIRROR="${DEBIAN_MIRROR:-https://deb.debian.org/debian}"
DESKTOP_PROFILE="${DESKTOP_PROFILE:-minimal}"

WALLPAPER_URL="https://upload.wikimedia.org/wikipedia/commons/f/f1/Facade_cot%C3%A9_jardin_du_palais_de_l%27%C3%89lys%C3%A9e.jpg"
WALLPAPER_SHA1="2786fb032d203bf89391ecfb147bff45e494b5d9"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "This build step must run as root (or through sudo)." >&2
  exit 1
fi
for dependency in mmdebstrap curl sha1sum; do
  command -v "$dependency" >/dev/null 2>&1 || { echo "Missing dependency: $dependency" >&2; exit 1; }
done
if [[ "$DESKTOP_PROFILE" != "minimal" && "$DESKTOP_PROFILE" != "xfce" ]]; then
  echo "Unsupported DESKTOP_PROFILE: $DESKTOP_PROFILE (expected minimal or xfce)." >&2
  exit 1
fi

BASE_PACKAGES="systemd,systemd-sysv,dbus,sudo,ca-certificates,locales,tzdata,console-setup,keyboard-configuration,network-manager,iproute2,iputils-ping,openssh-client,python3,python3-apt,bash-completion,nano,less,udev,kmod,passwd,login"
if [[ "$DESKTOP_PROFILE" == "xfce" ]]; then
  DESKTOP_PACKAGES="$(grep -Ev '^[[:space:]]*(#|$)' "$ROOT_DIR/system/desktop/packages.txt" | paste -sd, -)"
  [[ -n "$DESKTOP_PACKAGES" ]] || { echo "XFCE package manifest is empty." >&2; exit 1; }
  BASE_PACKAGES="$BASE_PACKAGES,$DESKTOP_PACKAGES"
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

WALLPAPER_TMP="$(mktemp "$OUTPUT_DIR/elysee-wallpaper.XXXXXX.jpg")"
trap 'rm -f "$WALLPAPER_TMP"; cleanup' EXIT
curl --fail --location --retry 3 --silent --show-error "$WALLPAPER_URL" -o "$WALLPAPER_TMP"
printf '%s  %s\n' "$WALLPAPER_SHA1" "$WALLPAPER_TMP" | sha1sum --check --status || {
  echo "Élysée wallpaper checksum mismatch; refusing to use downloaded file." >&2
  exit 1
}

export DEBIAN_FRONTEND=noninteractive
mmdebstrap --architectures=arm64 --variant=minbase --include="$BASE_PACKAGES" \
  "$DEBIAN_SUITE" "$ROOTFS_DIR" "$DEBIAN_MIRROR"

install -D -m 0644 "$ROOT_DIR/system/first-config/presidentos-first-config.service" "$ROOTFS_DIR/etc/systemd/system/presidentos-first-config.service"
install -D -m 0755 "$ROOT_DIR/system/first-config/first_config.py" "$ROOTFS_DIR/usr/lib/presidentos/first_config.py"
install -D -m 0644 "$ROOT_DIR/system/identity/presidentos-release" "$ROOTFS_DIR/etc/presidentos-release"
install -D -m 0644 "$ROOT_DIR/system/identity/issue" "$ROOTFS_DIR/etc/issue"
install -D -m 0644 "$WALLPAPER_TMP" "$ROOTFS_DIR/usr/share/backgrounds/presidentos/elysee.jpg"
install -D -m 0644 "$ROOT_DIR/system/wallpaper/presidentos-wallpaper.conf" "$ROOTFS_DIR/etc/presidentos/wallpaper.conf"
install -D -m 0644 "$ROOT_DIR/system/wallpaper/README.md" "$ROOTFS_DIR/usr/share/doc/presidentos/wallpaper-attribution.md"

if [[ "$DESKTOP_PROFILE" == "xfce" ]]; then
  install -D -m 0755 "$ROOT_DIR/system/desktop/apply-wallpaper.sh" "$ROOTFS_DIR/usr/lib/presidentos/apply-wallpaper.sh"
  install -D -m 0644 "$ROOT_DIR/system/desktop/autostart/presidentos-wallpaper.desktop" "$ROOTFS_DIR/etc/xdg/autostart/presidentos-wallpaper.desktop"
  install -D -m 0755 "$ROOT_DIR/system/desktop/configure-session.sh" "$ROOTFS_DIR/usr/lib/presidentos/configure-session.sh"
  install -D -m 0644 "$ROOT_DIR/system/desktop/autostart/presidentos-session.desktop" "$ROOTFS_DIR/etc/xdg/autostart/presidentos-session.desktop"
  install -D -m 0644 "$ROOT_DIR/system/desktop/lightdm/presidentos-gtk-greeter.conf" "$ROOTFS_DIR/etc/lightdm/lightdm-gtk-greeter.conf.d/50-presidentos.conf"
  install -D -m 0644 "$ROOT_DIR/system/desktop/launchers/files.desktop" "$ROOTFS_DIR/etc/skel/Desktop/01-files.desktop"
  install -D -m 0644 "$ROOT_DIR/system/desktop/launchers/terminal.desktop" "$ROOTFS_DIR/etc/skel/Desktop/02-terminal.desktop"
  install -D -m 0644 "$ROOT_DIR/system/desktop/launchers/settings.desktop" "$ROOTFS_DIR/etc/skel/Desktop/03-settings.desktop"
  install -D -m 0644 "$ROOT_DIR/system/desktop/launchers/applications.desktop" "$ROOTFS_DIR/etc/skel/Desktop/04-applications.desktop"
  chmod 0755 "$ROOTFS_DIR/etc/skel/Desktop/"*.desktop
fi

printf '%s\n' "PRESIDENTOS" > "$ROOTFS_DIR/etc/hostname"
printf '%s\n' "127.0.0.1 localhost" "127.0.1.1 presidentos" > "$ROOTFS_DIR/etc/hosts"
mkdir -p "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants"
ln -sf /etc/systemd/system/presidentos-first-config.service "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/presidentos-first-config.service"
ln -sf /lib/systemd/system/NetworkManager.service "$ROOTFS_DIR/etc/systemd/system/multi-user.target.wants/NetworkManager.service"

if [[ "$DESKTOP_PROFILE" == "xfce" ]]; then
  [[ -x "$ROOTFS_DIR/usr/bin/startxfce4" ]] || { echo "XFCE session binary missing after package install." >&2; exit 1; }
  [[ -f "$ROOTFS_DIR/lib/systemd/system/lightdm.service" || -f "$ROOTFS_DIR/usr/lib/systemd/system/lightdm.service" ]] || {
    echo "LightDM systemd unit missing after package install." >&2; exit 1;
  }
  mkdir -p "$ROOTFS_DIR/etc/systemd/system"
  ln -sfn /lib/systemd/system/lightdm.service "$ROOTFS_DIR/etc/systemd/system/display-manager.service"
  mkdir -p "$ROOTFS_DIR/etc/systemd/system/display-manager.service.d"
  cat > "$ROOTFS_DIR/etc/systemd/system/display-manager.service.d/presidentos-first-config.conf" <<'EOF'
[Unit]
After=presidentos-first-config.service
Requires=presidentos-first-config.service
EOF
  ln -sfn /lib/systemd/system/graphical.target "$ROOTFS_DIR/etc/systemd/system/default.target"
fi

: > "$ROOTFS_DIR/etc/presidentos/first-boot-pending"
BUILD_COMMIT="${GITHUB_SHA:-unknown}"
BUILD_DATE_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cat > "$ROOTFS_DIR/etc/presidentos/build-info" <<EOF
PROJECT=PRESIDENTOS
ARCHITECTURE=arm64
BASE_DISTRIBUTION=Debian
DEBIAN_SUITE=$DEBIAN_SUITE
DESKTOP_PROFILE=$DESKTOP_PROFILE
BUILD_COMMIT=$BUILD_COMMIT
BUILD_DATE_UTC=$BUILD_DATE_UTC
EOF
chmod 0644 "$ROOTFS_DIR/etc/presidentos/build-info"
: > "$ROOTFS_DIR/etc/machine-id"
rm -f "$ROOTFS_DIR/var/lib/dbus/machine-id"
ln -s /etc/machine-id "$ROOTFS_DIR/var/lib/dbus/machine-id"
BUILD_FAILED=0
echo "Debian ARM64 root filesystem created at: $ROOTFS_DIR (profile: $DESKTOP_PROFILE)"
