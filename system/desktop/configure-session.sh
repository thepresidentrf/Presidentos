#!/usr/bin/env bash
set -Eeuo pipefail

# Idempotent per-user XFCE session configuration.
if ! command -v xfconf-query >/dev/null 2>&1; then
  logger -t presidentos-desktop "xfconf-query unavailable; skipping session setup" || true
  exit 0
fi

set_value() {
  local channel="$1" property="$2" type="$3" value="$4"
  xfconf-query --channel "$channel" --property "$property" --create --type "$type" --set "$value"
}

# Brand the desktop consistently.
set_value xsettings /Net/ThemeName string Greybird
set_value xsettings /Net/IconThemeName string elementary-xfce
set_value xsettings /Net/FontName string "DejaVu Sans 10"
set_value xsettings /Gtk/FontName string "DejaVu Sans 10"
set_value xfwm4 /general/theme string Greybird
set_value xfwm4 /general/wrap_workspaces bool true
set_value xfwm4 /general/cycle_workspaces bool true
set_value xsettings /Net/EnableEventSounds bool false

# Configure the standard panel: app menu, running apps, tray and clock.
set_value xfce4-panel /panels/panel-1/position string "p=6;x=0;y=0"
set_value xfce4-panel /panels/panel-1/length int 100
set_value xfce4-panel /panels/panel-1/size int 42
set_value xfce4-panel /panels/panel-1/length-adjust bool false
set_value xfce4-panel /panels/panel-1/position-locked bool true
set_value xfce4-panel /panels/panel-1/autohide-behavior int 0
set_value xfce4-panel /panels/panel-1/enter-opacity int 100
set_value xfce4-panel /panels/panel-1/leave-opacity int 96
set_value xfce4-panel /panels/panel-1/background-style int 0

# Plugin IDs are stable and each plugin has its own xfconf channel path.
xfconf-query --channel xfce4-panel --property /panels/panel-1/plugin-ids \
  --create --type int --set 1 --set 2 --set 3 --set 4 --set 5
set_value xfce4-panel /plugins/plugin-1 string whiskermenu
set_value xfce4-panel /plugins/plugin-2 string tasklist
set_value xfce4-panel /plugins/plugin-3 string separator
set_value xfce4-panel /plugins/plugin-4 string systray
set_value xfce4-panel /plugins/plugin-5 string clock
set_value xfce4-panel /plugins/plugin-1/button-title string PRESIDENTOS
set_value xfce4-panel /plugins/plugin-1/show-button-title bool true
set_value xfce4-panel /plugins/plugin-2/show-handle bool false
set_value xfce4-panel /plugins/plugin-2/grouping int 1
set_value xfce4-panel /plugins/plugin-3/expand bool true
set_value xfce4-panel /plugins/plugin-3/style int 0
set_value xfce4-panel /plugins/plugin-5/ digital-format string "%H:%M"

# Keep a practical workspace layout.
set_value xfwm4 /general/workspace_count int 2
set_value xfce4-desktop /desktop-icons/style int 2

if command -v xfce4-panel >/dev/null 2>&1; then
  xfce4-panel --restart >/dev/null 2>&1 || true
fi
logger -t presidentos-desktop "PRESIDENTOS XFCE panel configured"
