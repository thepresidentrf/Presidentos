#!/usr/bin/env bash
set -Eeuo pipefail

readonly BASELINE_URL="https://git.kernel.org/pub/scm/linux/kernel/git/next/linux-next.git"
readonly BASELINE_REF="0caf783ff13f7742f816097f9beab830026a5983"
readonly BASELINE_NAME="next-20261210"

fail() { echo "FAIL: $*" >&2; exit 1; }
[[ $# -eq 1 ]] || fail "usage: $0 /absolute/path/to/empty-output-directory"
command -v git >/dev/null 2>&1 || fail "git is required"
command -v realpath >/dev/null 2>&1 || fail "realpath is required"

requested_out="$1"
mkdir -p "$(dirname "$requested_out")"
OUT_DIR="$(realpath -m "$requested_out")"
[[ "$OUT_DIR" != "/" ]] || fail "refusing to use filesystem root as output"
[[ ! -e "$OUT_DIR" || -d "$OUT_DIR" ]] || fail "output path exists and is not a directory"
if [[ -d "$OUT_DIR" ]] && [[ -n "$(find "$OUT_DIR" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
  fail "output directory must be empty: $OUT_DIR"
fi

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -n "$REPO_ROOT" ]]; then
  REPO_ROOT="$(realpath "$REPO_ROOT")"
  case "$OUT_DIR/" in
    "$REPO_ROOT/"*) fail "output must be outside the PRESIDENTOS repository" ;;
  esac
fi

mkdir -p "$OUT_DIR"
SOURCE_DIR="$OUT_DIR/linux-next"
echo "Fetching linux-next baseline $BASELINE_NAME"
mkdir -p "$SOURCE_DIR"
git -C "$SOURCE_DIR" init
git -C "$SOURCE_DIR" remote add origin "$BASELINE_URL"
git -C "$SOURCE_DIR" fetch --depth=1 --filter=blob:none origin "$BASELINE_REF"
git -C "$SOURCE_DIR" checkout --detach FETCH_HEAD

actual="$(git -C "$SOURCE_DIR" rev-parse HEAD)"
[[ "$actual" == "$BASELINE_REF" ]] || fail "baseline mismatch: expected $BASELINE_REF, got $actual"
git -C "$SOURCE_DIR" cat-file -e "HEAD:Makefile" || fail "kernel Makefile missing"
git -C "$SOURCE_DIR" cat-file -e "HEAD:arch/arm64/Makefile" || fail "ARM64 kernel build files missing"
git -C "$SOURCE_DIR" cat-file -e "HEAD:Next/SHA1s" || fail "linux-next snapshot metadata missing"
git -C "$SOURCE_DIR" cat-file -e "HEAD:Next/merge.log" || fail "linux-next merge log missing"

{
  echo "PRESIDENTOS kernel source baseline"
  echo "baseline_name=$BASELINE_NAME"
  echo "repository=$BASELINE_URL"
  echo "commit=$actual"
  echo "source_date=2026-12-10"
  echo "architecture=arm64"
  echo "checkout=detached"
  echo "working_tree=$(git -C "$SOURCE_DIR" status --porcelain | wc -l | tr -d ' ') modified paths"
  echo "tarkin_board_dts_present=$(git -C "$SOURCE_DIR" cat-file -e 'HEAD:arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dts' 2>/dev/null && echo yes || echo no)"
  echo "scope=source baseline only; no patches applied; no kernel or DTB compiled"
} | tee "$OUT_DIR/kernel-baseline.txt"

echo "Baseline fetch and identity checks passed."
