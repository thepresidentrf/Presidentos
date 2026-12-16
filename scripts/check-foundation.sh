#!/usr/bin/env bash
set -euo pipefail

required_files=(
  "README.md"
  "docs/ARCHITECTURE.md"
  "docs/decisions/0001-linux-kernel.md"
  "docs/decisions/0002-base-userspace.md"
  "docs/platform/DEVICE-BASELINE.md"
  "docs/platform/TARKIN.md"
  "docs/platform/MT8189-UPSTREAM.md"
  "docs/platform/BOOT-CHAIN.md"
)

missing=0
for file in "${required_files[@]}"; do
  if [[ ! -s "$file" ]]; then
    printf 'MISSING OR EMPTY: %s\n' "$file"
    missing=1
  else
    printf 'OK: %s\n' "$file"
  fi
done

if [[ "$missing" -ne 0 ]]; then
  exit 1
fi

printf '\nRepository foundation checks passed.\n'
