#!/usr/bin/env bash
set -Eeuo pipefail

WALLPAPER="${PRESIDENTOS_WALLPAPER:-/usr/share/backgrounds/presidentos/presidentos-logo-official.png}"

if ! command -v xfconf-query >/dev/null 2>&1; then
  logger -t presidentos-desktop "xfconf-query is unavailable; skipping desktop appearance setup" || true
  exit 0
fi

set_xfconf() {
  local channel="$1" property="$2" type="$3" value="$4"
  xfconf-query --channel "$channel" --property "$property" \
    --create --type "$type" --set "$value"
}

set_xfconf xsettings /Net/ThemeName string Greybird
set_xfconf xsettings /Net/IconThemeName string elementary-xfce
set_xfconf xsettings /Gtk/FontName string "DejaVu Sans 10"
set_xfconf xfwm4 /general/theme string Greybird

if [[ ! -r "$WALLPAPER" ]]; then
  logger -t presidentos-desktop "Wallpaper missing or unreadable: $WALLPAPER" || true
  exit 0
fi

mapfile -t image_properties < <(xfconf-query --channel xfce4-desktop --list 2>/dev/null | grep -E '/backdrop/.*/last-image$' || true)
if (( ${#image_properties[@]} == 0 )); then
  logger -t presidentos-desktop "No XFCE backdrop properties found; leaving wallpaper unchanged" || true
  exit 0
fi

for property in "${image_properties[@]}"; do
  xfconf-query --channel xfce4-desktop --property "$property" --set "$WALLPAPER"
done

mapfile -t style_properties < <(xfconf-query --channel xfce4-desktop --list 2>/dev/null | grep -E '/backdrop/.*/image-style$' || true)
for property in "${style_properties[@]}"; do
  xfconf-query --channel xfce4-desktop --property "$property" --set 5
done
