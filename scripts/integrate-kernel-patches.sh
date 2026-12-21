#!/usr/bin/env bash
set -Eeuo pipefail

SOURCE_DIR="${1:-}"
PATCH_DIR="${2:-}"
BASELINE="0caf783ff13f7742f816097f9beab830026a5983"

fail() { echo "FAIL: $*" >&2; exit 1; }
[[ -n "$SOURCE_DIR" && -n "$PATCH_DIR" ]] || fail "usage: $0 /path/to/linux-next-source /path/to/empty-patch-work-directory"
[[ -d "$SOURCE_DIR/.git" || -f "$SOURCE_DIR/.git" ]] || fail "kernel source must be a Git checkout"
command -v git >/dev/null 2>&1 || fail "git is required"

SOURCE_DIR="$(cd "$SOURCE_DIR" && pwd -P)"
mkdir -p "$(dirname "$PATCH_DIR")"
PATCH_PARENT="$(cd "$(dirname "$PATCH_DIR")" && pwd -P)"
PATCH_DIR="$PATCH_PARENT/$(basename "$PATCH_DIR")"
[[ ! -e "$PATCH_DIR" ]] || {
  [[ -d "$PATCH_DIR" ]] || fail "patch work path exists and is not a directory"
  [[ -z "$(find "$PATCH_DIR" -mindepth 1 -maxdepth 1 -print -quit)" ]] || fail "patch work directory must be empty"
}
mkdir -p "$PATCH_DIR"
command -v b4 >/dev/null 2>&1 || fail "b4 is required (install it in a Python virtual environment)"

actual="$(git -C "$SOURCE_DIR" rev-parse HEAD)"
[[ "$actual" == "$BASELINE" ]] || fail "unexpected kernel base: expected $BASELINE, got $actual"
[[ -z "$(git -C "$SOURCE_DIR" status --porcelain)" ]] || fail "kernel source tree must be clean before patch integration"

# git am creates commits in the temporary upstream checkout; define an explicit
# local identity so CI runners do not depend on host-level Git configuration.
git -C "$SOURCE_DIR" config user.name "PRESIDENTOS Kernel Integration"
git -C "$SOURCE_DIR" config user.email "presidentos-kernel-integration@users.noreply.github.com"

git -C "$SOURCE_DIR" switch -c presidentos/tarkin-kernel-integration
REPORT="$PATCH_DIR/PATCH-APPLICATION-REPORT.txt"
: > "$REPORT"
echo "baseline=$actual" >> "$REPORT"

fetch_series() {
  local name="$1" msgid="$2" expected_count="$3" selected_patch="${4:-}"
  local mbox="$PATCH_DIR/$name.mbx"
  echo "Fetching $name ($msgid)"
  b4 am --no-cover -o "$PATCH_DIR" -n "$name.mbx" "$msgid"
  [[ -s "$mbox" ]] || fail "b4 did not create patch mailbox for $name"
  local split="$PATCH_DIR/$name-split"
  mkdir -p "$split"
  local count
  count="$(git mailsplit -o"$split" "$mbox")"
  [[ "$count" == "$expected_count" ]] || fail "$name: expected $expected_count patch messages, got $count"
  if [[ -n "$selected_patch" ]]; then
    [[ "$selected_patch" =~ ^[0-9]+$ ]] || fail "$name: selected patch index must be numeric"
    (( selected_patch >= 1 && selected_patch <= count )) || fail "$name: selected patch index $selected_patch is outside 1..$count"
    local selected_file
    printf -v selected_file "%s/%04d" "$split" "$selected_patch"
    [[ -s "$selected_file" ]] || fail "$name: selected patch message $selected_patch is missing"
    find "$split" -maxdepth 1 -type f ! -name "$(basename "$selected_file")" -delete
    echo "$name: selected patch $selected_patch/$count from the fetched series" | tee -a "$REPORT"
  fi
  echo "$name: fetched $count patch(es)" | tee -a "$REPORT"
}

apply_series() {
  local name="$1"
  local split="$PATCH_DIR/$name-split"
  local number=0
  for mail in "$split"/*; do
    [[ -f "$mail" ]] || continue
    number=$((number + 1))
    local msgfile="$PATCH_DIR/message.tmp"
    local patchfile="$PATCH_DIR/patch.tmp"
    git mailinfo "$msgfile" "$patchfile" < "$mail" >/dev/null
    [[ -s "$patchfile" ]] || fail "$name patch $number contains no parseable diff"
    local patch_id
    patch_id="$(git patch-id --stable < "$patchfile" | awk 'NR == 1 {print $1}')"
    [[ -n "$patch_id" ]] || fail "$name patch $number has no patch-id"

    if git -C "$SOURCE_DIR" apply --reverse --check "$patchfile" >/dev/null 2>&1; then
      echo "$name patch $number: already present ($patch_id)" | tee -a "$REPORT"
      continue
    fi
    if ! git -C "$SOURCE_DIR" apply --check "$patchfile" >/dev/null 2>&1; then
      echo "$name patch $number: CONFLICT ($patch_id)" | tee -a "$REPORT"
      fail "patch $name/$number neither applies cleanly nor matches an already-present change"
    fi

    git -C "$SOURCE_DIR" am "$mail"
    local commit
    commit="$(git -C "$SOURCE_DIR" rev-parse HEAD)"
    echo "$name patch $number: applied patch_id=$patch_id commit=$commit" | tee -a "$REPORT"
  done
  rm -f "$PATCH_DIR/message.tmp" "$PATCH_DIR/patch.tmp"
}

# The order follows the Genio v4 cover letter and the Tarkin v2 dependency.
fetch_series pinmux "20251205064357.13591-1-ot_cathy.xu@mediatek.com" 1
apply_series pinmux

fetch_series timer "20250825033136.7705-1-zhanzhan.ge@mediatek.com" 1
apply_series timer

fetch_series uart "20261201-mt8189-dt-bindings-uart-v1-1-fc430da08e05@collabora.com" 1
apply_series uart

fetch_series xsphy "75ad0788-985f-4405-883e-c56b280c8c50@collabora.com" 1
apply_series xsphy

# b4 resolves this Message-ID to the complete 15-patch series. The required
# ports binding is patch 10/15; apply only that message, not unrelated series
# changes for other boards and subsystems.
fetch_series xhci-ports "20260916075745.3549953-11-wenst@chromium.org" 15 10
apply_series xhci-ports

fetch_series mt8189-usb-v3 "20261210-mt8189-add-usb-support-v3-0-c013073fe561@collabora.com" 4
apply_series mt8189-usb-v3

fetch_series genio-mt8189-v4 "20261211-add-mediatek-genio-520-720-evk-v4-0-4f5a980f5f61@collabora.com" 3
apply_series genio-mt8189-v4

fetch_series tarkin-skywalker-v2 "20261211133756.18950-1-sinha.aryan03@gmail.com" 3
apply_series tarkin-skywalker-v2

# Enable only the USB controller/PHY pair confirmed in the live CM1406 DTB.
python3 "$(dirname "$0")/enable-tarkin-usb-port3.py" --source "$SOURCE_DIR"

bash "$(dirname "$0")/audit-kernel-tree.sh" "$SOURCE_DIR"
{
  echo
  echo "result=success"
  echo "integrated_head=$(git -C "$SOURCE_DIR" rev-parse HEAD)"
  echo "working_tree_clean=$(test -z "$(git -C "$SOURCE_DIR" status --porcelain)" && echo yes || echo no)"
  echo "scope=source patches only; no kernel compile or device test"
} | tee -a "$REPORT"

echo "Patch integration and Tarkin source audit passed."
