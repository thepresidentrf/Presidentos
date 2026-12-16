#!/usr/bin/env bash
# Read-only, privacy-conscious hardware inventory for PRESIDENTOS bring-up.
# Does not read serial numbers, MAC addresses, credentials, or personal files.
set -Eeuo pipefail

section() { printf '\n== %s ==\n' "$1"; }
read_dt_value() {
  local path="$1"
  if [[ -r "$path" ]]; then
    tr '\0' '\n' < "$path" | sed '/^$/d'
  else
    printf 'unavailable\n'
  fi
}

section "PRESIDENTOS device baseline"
printf 'Kernel: '
uname -r
printf 'Architecture: '
uname -m
printf 'Operating system: '
if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  printf '%s %s\n' "$PRETTY_NAME" "$VERSION_ID"
else
  printf 'unknown\n'
fi

section "Device-tree identity"
printf 'Model: '
read_dt_value /proc/device-tree/model
printf 'Compatible:\n'
read_dt_value /proc/device-tree/compatible | sed 's/^/  /'

section "Processor and memory"
if command -v lscpu >/dev/null 2>&1; then
  lscpu | grep -E '^(Architecture|CPU\(s\)|Model name|Vendor ID|Thread|Core|Socket)' || true
else
  grep -m 1 '^model name' /proc/cpuinfo || grep -m 1 '^processor' /proc/cpuinfo || true
fi
grep -E '^(MemTotal|MemAvailable):' /proc/meminfo || true

section "Block devices (no serial numbers)"
if command -v lsblk >/dev/null 2>&1; then
  lsblk -o NAME,SIZE,TYPE,MODEL
else
  printf 'lsblk unavailable\n'
fi

section "Platform devices"
if [[ -d /sys/bus/platform/devices ]]; then
  find /sys/bus/platform/devices -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | sed -n '1,100p'
else
  printf 'platform device inventory unavailable\n'
fi

section "Network interface names (no MAC addresses)"
if [[ -d /sys/class/net ]]; then
  find /sys/class/net -mindepth 1 -maxdepth 1 -printf '%f\n' | sort
fi

section "USB device identifiers (if lsusb is installed)"
if command -v lsusb >/dev/null 2>&1; then
  lsusb
else
  printf 'lsusb unavailable\n'
fi

section "Collection complete"
printf 'This report intentionally omits serial numbers, MAC addresses, and credentials.\n'
