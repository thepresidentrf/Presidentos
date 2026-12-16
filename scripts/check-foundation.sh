#!/usr/bin/env bash
set -euo pipefail

required_files=(
  "README.md"
  "docs/ARCHITECTURE.md"
  "docs/BUILDING.md"
  "docs/SYSTEM-BASE.md"
  "docs/decisions/0001-linux-kernel.md"
  "docs/decisions/0002-base-userspace.md"
  "docs/platform/DEVICE-BASELINE.md"
  "docs/platform/TARKIN.md"
  "docs/platform/MT8189-UPSTREAM.md"
  "docs/platform/BOOT-CHAIN.md"
  "scripts/build-rootfs.sh"
  "scripts/validate-rootfs.sh"
  "scripts/audit-kernel-tree.sh"
  "scripts/collect-device-baseline.sh"
  "scripts/presidentos-healthcheck.sh"
  "kernel/README.md"
  "kernel/SOURCES.md"
  "docs/platform/KERNEL-BASELINE.md"
  "docs/DESKTOP-PLAN.md"
  "system/desktop/README.md"
  "system/first-config/first_config.py"
  "system/first-config/presidentos-first-config.service"
  "system/identity/presidentos-release"
  "system/identity/issue"
  "system/wallpaper/presidentos-wallpaper.conf"
  "system/wallpaper/README.md"
  "system/desktop/packages.txt"
  "system/desktop/apply-wallpaper.sh"
  "system/desktop/autostart/presidentos-wallpaper.desktop"
  "tests/test_validate_rootfs.py"
  "tests/test_kernel_audit.py"
  "tests/test_wallpaper.py"
  "tests/test_first_config.py"
  "tests/test_healthcheck.py"
)

missing=0
for file in "${required_files[@]}"; do
  if [[ ! -s "$file" ]]; then
    printf "MISSING OR EMPTY: %s\n" "$file"
    missing=1
  else
    printf "OK: %s\n" "$file"
  fi
done

if [[ "$missing" -ne 0 ]]; then
  exit 1
fi

printf "\nRepository foundation checks passed.\n"
