#!/usr/bin/env bash
set -Eeuo pipefail

# Configure the standard XFCE panel without replacing the desktop shell.
# This runs inside the user's graphical session; all xfconf values are per-user.
if ! command -v xfconf-query >/dev/null 2>&1; then
  logger -t presidentos-desktop "xfconf-query unavailable; skipping panel setup" || true
  exit 0
fi

set_xfconf() {
  local channel="$1" property="$2" type="$3" value="$4"
  xfconf-query --channel "$channel" --property "$property" \
    --create --type "$type" --set "$value"
}

# A single, full-width bottom panel keeps the interface familiar and usable.
set_xfconf xfce4-panel /panels/panel-1/position string "p=6;x=0;y=0"
set_xfconf xfce4-panel /panels/panel-1/length int 100
set_xfconf xfce4-panel /panels/panel-1/size int 42
set_xfconf xfce4-panel /panels/panel-1/length-adjust bool false
set_xfconf xfce4-panel /panels/panel-1/position-locked bool true
set_xfconf xfce4-panel /panels/panel-1/autohide-behavior int 0
set_xfconf xfce4-panel /panels/panel-1/enter-opacity int 100
set_xfconf xfce4-panel /panels/panel-1/leave-opacity int 92

# Keep the panel visible and restart it so the new geometry is applied.
if command -v xfce4-panel >/dev/null 2>&1; then
  xfce4-panel --restart >/dev/null 2>&1 || true
fi

# Prefer a dark, uncluttered window-button and workspace appearance.
set_xfconf xfwm4 /general/wrap_workspaces bool true
set_xfconf xfwm4 /general/cycle_workspaces bool true
set_xfconf xsettings /Net/EnableEventSounds bool false

logger -t presidentos-desktop "PRESIDENTOS XFCE session configured"
