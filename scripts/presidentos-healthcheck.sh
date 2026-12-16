#!/usr/bin/env bash
# Read-only diagnostic summary. Does not change the device or reveal serial/MAC data.
set -Eeuo pipefail

SYSROOT="${PRESIDENTOS_SYSROOT:-/}"
if [[ "$SYSROOT" != "/" ]]; then
  SYSROOT="${SYSROOT%/}"
fi
read_root_file() {
  local path="$1"
  if [[ -r "$SYSROOT$path" ]]; then
    cat "$SYSROOT$path"
  fi
}
section() { printf '\n== %s ==\n' "$1"; }

section "PRESIDENTOS health report"
printf 'Date (UTC): '
date -u '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || printf 'unavailable\n'
printf 'Kernel: '
uname -r 2>/dev/null || printf 'unavailable\n'
printf 'Architecture: '
uname -m 2>/dev/null || printf 'unavailable\n'

section "Operating system"
if [[ -r "$SYSROOT/etc/presidentos-release" ]]; then
  cat "$SYSROOT/etc/presidentos-release"
elif [[ -r "$SYSROOT/etc/os-release" ]]; then
  grep -E '^(PRETTY_NAME|ID|VERSION_ID)=' "$SYSROOT/etc/os-release" || true
else
  printf 'OS release metadata unavailable\n'
fi
if [[ -r "$SYSROOT/etc/presidentos/build-info" ]]; then
  printf '\nBuild provenance:\n'
  cat "$SYSROOT/etc/presidentos/build-info"
fi

section "Device identity"
for file in "$SYSROOT/proc/device-tree/model" "$SYSROOT/sys/firmware/devicetree/base/model"; do
  if [[ -r "$file" ]]; then
    printf 'Device-tree model: '
    tr -d '\0' < "$file"
    printf '\n'
    break
  fi
done
if [[ -r "$SYSROOT/proc/device-tree/compatible" ]]; then
  printf 'Compatible identifiers: '
  tr '\0' ' ' < "$SYSROOT/proc/device-tree/compatible"
  printf '\n'
else
  printf 'Device-tree compatible list unavailable\n'
fi

section "First boot"
if [[ -e "$SYSROOT/etc/presidentos/first-boot-pending" ]]; then
  printf 'First Config: pending\n'
else
  printf 'First Config: marker absent (completed or not installed)\n'
fi

section "Storage summary"
if [[ "$SYSROOT" == "/" ]] && command -v lsblk >/dev/null 2>&1; then
  # Deliberately omit serial numbers, UUIDs and filesystem labels.
  lsblk -dn -o NAME,SIZE,TYPE 2>/dev/null || true
else
  printf 'Live storage inventory not available for this root\n'
fi

section "Core services"
if [[ "$SYSROOT" == "/" ]] && command -v systemctl >/dev/null 2>&1; then
  for service in NetworkManager presidentos-first-config display-manager; do
    state="$(systemctl is-active "$service" 2>/dev/null || true)"
    [[ -n "$state" ]] || state="unknown"
    printf '%-30s %s\n' "$service" "$state"
  done
else
  printf 'Service state requires a live systemd session\n'
fi

section "Disk space"
if [[ "$SYSROOT" == "/" ]]; then
  df -h / 2>/dev/null || true
else
  printf 'Live disk usage unavailable for an offline root\n'
fi

printf '\nDiagnostic complete. This report is informational; it does not prove hardware compatibility.\n'
