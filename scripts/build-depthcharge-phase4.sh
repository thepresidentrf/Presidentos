#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COREBOOT_PIN="42bf1935ff55dd10da1d54091489e923b07c971c"
DEPTHCHARGE_PIN="092fd201fa49e5e1dd52afd9b58c574889ef77b1"
EC_PIN="6176b02273789f262bcc32dfe5a30b1dad2b9451"
VBOOT_PIN="7fc655b82135d4c92f0d0fcacec3d956a7fe8cae"
COREBOOT_ROOT="${1:-}"
DEPTHCHARGE_ROOT="${2:-}"
EC_ROOT="${3:-}"
OUTPUT_DIR="${PRESIDENTOS_OUTPUT_DIR:-$ROOT/out/depthcharge-phase4}"
WORK_DIR="${PRESIDENTOS_WORK_DIR:-$ROOT/out/depthcharge-phase4-work}"
JOBS="${PRESIDENTOS_BUILD_JOBS:-2}"

fail() { echo "ERROR: $*" >&2; exit 1; }
[[ -d "$COREBOOT_ROOT" && -d "$DEPTHCHARGE_ROOT" && -d "$EC_ROOT" ]] || fail "Usage: $0 COREBOOT_TREE DEPTHCHARGE_TREE CHROME_EC_TREE"
[[ ! -e "$OUTPUT_DIR" && ! -e "$WORK_DIR" ]] || fail "Refusing to overwrite an existing output or work directory."
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || fail "PRESIDENTOS_BUILD_JOBS must be a positive integer."
[[ "$(git -C "$COREBOOT_ROOT" rev-parse HEAD)" == "$COREBOOT_PIN" ]] || fail "Unexpected coreboot source revision."
[[ "$(git -C "$DEPTHCHARGE_ROOT" rev-parse HEAD)" == "$DEPTHCHARGE_PIN" ]] || fail "Unexpected Depthcharge source revision."
[[ "$(git -C "$EC_ROOT" rev-parse HEAD)" == "$EC_PIN" ]] || fail "Unexpected Chrome EC headers revision."
[[ -s "$EC_ROOT/include/ec_commands.h" ]] || fail "Pinned Chrome EC headers are missing include/ec_commands.h."
[[ "$(git -C "$COREBOOT_ROOT/3rdparty/vboot" rev-parse HEAD)" == "$VBOOT_PIN" ]] || fail "Unexpected vboot_reference revision."
grep -Rqs "void vb2_nv_set" "$COREBOOT_ROOT/3rdparty/vboot/firmware/2lib/include/2nvstorage.h" || fail "Pinned vboot headers do not declare vb2_nv_set."
grep -Rqs "VB2_NV_LOCALIZATION_INDEX" "$COREBOOT_ROOT/3rdparty/vboot/firmware/2lib/include" || fail "Pinned vboot headers lack localization NV parameter."
grep -Rqs "VB2_NV_DIAG_REQUEST" "$COREBOOT_ROOT/3rdparty/vboot/firmware/2lib/include" || fail "Pinned vboot headers lack diagnostics NV parameter."

mkdir -p "$WORK_DIR" "$OUTPUT_DIR"
LP_OUTPUT="$WORK_DIR/libpayload"
PRESIDENTOS_OUTPUT_DIR="$LP_OUTPUT" PRESIDENTOS_BUILD_JOBS="$JOBS" \
  bash "$ROOT/scripts/build-libpayload-phase3.sh" "$COREBOOT_ROOT"
LIBPAYLOAD_DIR="$LP_OUTPUT/stage/libpayload"
[[ -s "$LIBPAYLOAD_DIR/lib/libpayload.a" && -s "$LIBPAYLOAD_DIR/lib/vboot_fw.a" && -s "$LIBPAYLOAD_DIR/lib/tlcl.a" && -s "$LIBPAYLOAD_DIR/libpayload.config" ]] || fail "Phase 3 libpayload install is incomplete or missing vboot/TPM archives."
for setting in \
  "CONFIG_LP_VBOOT_LIB=y" \
  "CONFIG_LP_VBOOT_TPM2_MODE=y" \
  "CONFIG_LP_TIMER_ARM64_ARCH=y" \
  "CONFIG_LP_SERIAL_CONSOLE=y" \
  "CONFIG_LP_8250_SERIAL_CONSOLE=y"; do
  grep -Fxq "$setting" "$LIBPAYLOAD_DIR/libpayload.config" || fail "Phase 3 libpayload is missing required Depthcharge dependency: $setting"
done

# lpgcc uses a controlled include search path and does not forward arbitrary
# Makefile INCLUDES into its final compiler invocation. Stage the two small,
# pinned vboot NV API headers in libpayload's public vboot include directory,
# which lpgcc already exposes to every Depthcharge C compilation.
VBOOT_2LIB_INCLUDE="$COREBOOT_ROOT/3rdparty/vboot/firmware/2lib/include"
[[ -s "$VBOOT_2LIB_INCLUDE/2nvstorage.h" ]] || fail "Missing pinned vboot header: 2nvstorage.h"
# Copy the complete pinned public 2lib include set: the exact vboot revision
# may keep enum declarations in a different header layout.
find "$VBOOT_2LIB_INCLUDE" -maxdepth 1 -type f -name '*.h' -exec install -m 0644 {} "$LIBPAYLOAD_DIR/vboot/include/" \;

CONFIG_DIR="$WORK_DIR/depthcharge-phase2"
python3 "$ROOT/scripts/prepare-depthcharge-phase2.py" "$DEPTHCHARGE_ROOT" --output "$CONFIG_DIR"
MERGED_CONFIG="$CONFIG_DIR/depthcharge-tarkin.config"

# This header is deliberately synthetic and is used only to test compilation.
# Coreboot has not yet generated the real Tarkin static firmware configuration.
cat > "$DEPTHCHARGE_ROOT/src/base/static_fw_config.h" <<'HEADER'
/*
 * PRESIDENTOS COMPILE-ONLY PLACEHOLDER.
 * NOT a hardware configuration. Never use this header for deployment.
 * All FW_CONFIG probes intentionally evaluate false.
 */
#ifndef PRESIDENTOS_STATIC_FW_CONFIG_H
#define PRESIDENTOS_STATIC_FW_CONFIG_H
#include <stdint.h>
/* UNDEFINED_FW_CONFIG is provided by libpayload's sysinfo.h. */
#define FW_CONFIG_FIELD_AUDIO_AMP_NAME 0
#define FW_CONFIG_FIELD_AUDIO_AMP_MASK 0ULL
#define FW_CONFIG_FIELD_AUDIO_AMP_OPTION_AMP_AW88081_NAME 0
#define FW_CONFIG_FIELD_AUDIO_AMP_OPTION_AMP_AW88081_VALUE 1ULL
#define FW_CONFIG_FIELD_STORAGE_NAME 0
#define FW_CONFIG_FIELD_STORAGE_MASK 0ULL
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_EMMC_NAME 0
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_EMMC_VALUE 1ULL
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS2X_NAME 0
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS2X_VALUE 1ULL
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS3X_NAME 0
#define FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS3X_VALUE 1ULL
#endif
HEADER

# Depthcharge's pinned screens.c uses a non-existent vb2api_nv_set()
# spelling. The pinned vboot 2lib API exposes vb2_nv_set() in 2nvstorage.h.
# Apply this narrow compatibility fix only to the temporary compile checkout.
python3 - "$DEPTHCHARGE_ROOT/src/vboot/ui/screens.c" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
if '#include <2nvstorage.h>' not in text:
    marker = '#include <vb2_api.h>\n'
    if text.count(marker) != 1:
        raise SystemExit("Expected one vb2_api.h include in screens.c")
    text = text.replace(marker, marker + '#include <2nvstorage.h>\n', 1)
count = text.count('vb2api_nv_set(')
if count != 2:
    raise SystemExit(f"Expected two obsolete vb2api_nv_set() calls, found {count}")
text = text.replace('vb2api_nv_set(', 'vb2_nv_set(')
path.write_text(text, encoding="utf-8")
PY

# GCC 13 can conservatively warn that kstart is uninitialized when the
# KASLR range helper returns zero slots. Initialize the locals in this
# temporary checkout only; upstream source remains unchanged.
python3 - "$DEPTHCHARGE_ROOT/src/arch/arm/boot64.c" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
start = text.index("static void pick_kaslr_slot")
end = text.index("\nstatic void *get_kernel_reloc_random_addr", start)
section = text[start:end]
old = "uint64_t kstart, kstart_last;"
if section.count(old) != 1:
    raise SystemExit("Expected one KASLR local declaration in pick_kaslr_slot")
section = section.replace(old, "uint64_t kstart = 0, kstart_last = 0;", 1)
path.write_text(text[:start] + section + text[end:], encoding="utf-8")
PY

cat > "$WORK_DIR/depthcharge-build-only.patch" <<'PATCH'
Temporary CI-only compile compatibility adjustments:
- src/arch/arm/boot64.c: initialize kstart and kstart_last in
  pick_kaslr_slot() to avoid GCC 13 -Werror=maybe-uninitialized.
- For C files using container_of(), include commonlib/helpers.h first,
  with a guarded local fallback for unusual include configurations.
These changes exist only in the temporary CI checkout. They are not committed
to PRESIDENTOS or upstream Depthcharge and are not intended for deployment.
PATCH

# Some pinned Depthcharge drivers use container_of() without directly
# including its commonlib definition. Include the canonical helper first,
# then retain a guarded fallback for unusual include configurations.
python3 - "$DEPTHCHARGE_ROOT/src" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
changed = []
fallback = """#include <commonlib/helpers.h>
#include <stddef.h>
#ifndef container_of
#define container_of(ptr, type, member) \\
    ((type *)((char *)(ptr) - offsetof(type, member)))
#endif
"""
for path in root.rglob("*.c"):
    text = path.read_text(encoding="utf-8")
    if "container_of(" not in text:
        continue
    if "#define container_of(" in text:
        continue
    first_include = text.find("#include ")
    if first_include < 0:
        raise SystemExit(f"container_of() source has no include insertion point: {path}")
    text = text[:first_include] + fallback + text[first_include:]
    path.write_text(text, encoding="utf-8")
    changed.append(str(path.relative_to(root)))
if not changed:
    raise SystemExit("Expected at least one source needing container_of() fallback")
Path(root.parent / "depthcharge-container-of-fallbacks.txt").write_text(
    "\n".join(changed) + "\n", encoding="utf-8")
PY

BUILD_DIR="$WORK_DIR/build"
mkdir -p "$BUILD_DIR"
VENV="$WORK_DIR/kconfig-venv"
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --disable-pip-version-check 'kconfiglib==14.1.0'
export PATH="$VENV/bin:$PATH"

echo "Resolving Depthcharge Kconfig for Skywalker/Tarkin..."
make -C "$DEPTHCHARGE_ROOT" defconfig \
  obj="$BUILD_DIR" DOTCONFIG="$BUILD_DIR/.config" \
  KBUILD_DEFCONFIG="$MERGED_CONFIG"

for setting in \
  'CONFIG_ARCH_ARM_V8=y' \
  'CONFIG_BOARD_DIR="skywalker"' \
  'CONFIG_DRIVER_EC_TPS6699X=y' \
  'CONFIG_DRIVER_INPUT_MKBP_KEYMATRIX_STANDARD_V30=y' \
  'CONFIG_USE_PANEL_BOE_NV140FHM=y'; do
  grep -Fxq "$setting" "$BUILD_DIR/.config" || fail "Resolved Depthcharge config is missing $setting"
done

# Add the vboot 2lib API include directory to Depthcharge's native INCLUDES
# variable. Do not override CFLAGS on the make command line: doing so drops
# Depthcharge's default -I$(src)/src/ path and breaks its own source includes.
python3 - "$DEPTHCHARGE_ROOT/Makefile" "$LIBPAYLOAD_DIR/vboot/firmware/2lib/include" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = """ifdef COREBOOT_HEADERS
INCLUDES += -I$(COREBOOT_HEADERS)
endif
"""
addition = needle + """INCLUDES += -I""" + sys.argv[2] + """
"""
if text.count(needle) != 1:
    raise SystemExit("Expected one canonical COREBOOT_HEADERS include block in Depthcharge Makefile")
path.write_text(text.replace(needle, addition, 1), encoding="utf-8")
PY

echo "Compiling Depthcharge ARM64 (compile-validation only)..."
make -C "$DEPTHCHARGE_ROOT" -j"$JOBS" V=1 depthcharge \
  obj="$BUILD_DIR" DOTCONFIG="$BUILD_DIR/.config" \
  LIBPAYLOAD_DIR="$LIBPAYLOAD_DIR" \
  EC_HEADERS="$EC_ROOT/include" \
  COREBOOT_HEADERS="$COREBOOT_ROOT/src/commonlib/include"

BINARY="$BUILD_DIR/depthcharge.elf"
[[ -s "$BINARY" ]] || fail "Depthcharge target did not produce the expected binary."
if ! aarch64-linux-gnu-readelf -h "$BINARY" | grep -Eq 'Machine:.*AArch64'; then
  fail "Depthcharge output is not an AArch64 ELF."
fi

cp "$BINARY" "$OUTPUT_DIR/depthcharge-compile-validation.elf"
cp "$BUILD_DIR/.config" "$OUTPUT_DIR/depthcharge-tarkin.resolved.config"
cp "$DEPTHCHARGE_ROOT/src/base/static_fw_config.h" "$OUTPUT_DIR/static_fw_config.placeholder.h"
printf '%s\n' "$COREBOOT_PIN" > "$OUTPUT_DIR/coreboot-source-commit.txt"
printf '%s\n' "$DEPTHCHARGE_PIN" > "$OUTPUT_DIR/depthcharge-source-commit.txt"
printf '%s\n' "$EC_PIN" > "$OUTPUT_DIR/chrome-ec-headers-commit.txt"
printf '%s\n' "$VBOOT_PIN" > "$OUTPUT_DIR/vboot-reference-commit.txt"
cat > "$OUTPUT_DIR/BUILD-STATUS.txt" <<'STATUS'
COMPILE VALIDATION ONLY — NOT FOR DEPLOYMENT OR DEVICE TESTING.
The static_fw_config.h used for this build is a synthetic compile-only placeholder.
A real Tarkin static firmware configuration must be generated from the matching
Coreboot board configuration before any boot image or hardware validation.
No firmware image was produced, no Chromebook was modified, and nothing was flashed.
STATUS
(
  cd "$OUTPUT_DIR"
  sha256sum depthcharge-compile-validation.elf depthcharge-tarkin.resolved.config \
    static_fw_config.placeholder.h coreboot-source-commit.txt \
    depthcharge-source-commit.txt chrome-ec-headers-commit.txt vboot-reference-commit.txt BUILD-STATUS.txt > SHA256SUMS
)
echo "Depthcharge ARM64 compile-validation succeeded."
echo "This artifact is explicitly non-deployable until real Tarkin static firmware config is integrated."
