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
  "CONFIG_LP_8250_SERIAL_CONSOLE=y" \
  "CONFIG_LP_USB=y" \
  "CONFIG_LP_USB_XHCI=y" \
  "CONFIG_LP_USB_MSC=y"; do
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

# Generate Depthcharge's FW_CONFIG macros with Coreboot's own pinned sconfig
# utility. This is the same generator invoked by Coreboot's normal build,
# but only the header-generation tool is built; no Coreboot ROM is produced.
SCONFIG_BUILD="$WORK_DIR/coreboot-sconfig"
mkdir -p "$SCONFIG_BUILD"
cp "$COREBOOT_ROOT/util/sconfig/lex.yy.c_shipped" "$SCONFIG_BUILD/lex.yy.c"
cp "$COREBOOT_ROOT/util/sconfig/sconfig.tab.c_shipped" "$SCONFIG_BUILD/sconfig.tab.c"
cp "$COREBOOT_ROOT/util/sconfig/sconfig.tab.h_shipped" "$SCONFIG_BUILD/sconfig.tab.h"
SCONFIG_FLAGS=(
  -I"$COREBOOT_ROOT/util/sconfig"
  -I"$SCONFIG_BUILD"
  -I"$COREBOOT_ROOT/src/commonlib/include"
  -I"$COREBOOT_ROOT/src/commonlib/bsd/include"
)
HOSTCC="${HOSTCC:-gcc}"
"$HOSTCC" "${SCONFIG_FLAGS[@]}" -g -c "$SCONFIG_BUILD/lex.yy.c" -o "$SCONFIG_BUILD/lex.yy.o"
"$HOSTCC" "${SCONFIG_FLAGS[@]}" -g -c "$SCONFIG_BUILD/sconfig.tab.c" -o "$SCONFIG_BUILD/sconfig.tab.o"
"$HOSTCC" "${SCONFIG_FLAGS[@]}" -g -c "$COREBOOT_ROOT/util/sconfig/main.c" -o "$SCONFIG_BUILD/main.o"
"$HOSTCC" "${SCONFIG_FLAGS[@]}" -o "$SCONFIG_BUILD/sconfig" \
  "$SCONFIG_BUILD/lex.yy.o" "$SCONFIG_BUILD/sconfig.tab.o" "$SCONFIG_BUILD/main.o"

FW_CONFIG_DIR="$WORK_DIR/real-tarkin-fw-config"
mkdir -p "$FW_CONFIG_DIR"
(
  cd "$COREBOOT_ROOT"
  "$SCONFIG_BUILD/sconfig" \
    --mainboard_devtree="src/mainboard/google/skywalker/devicetree.cb" \
    --output_c="$FW_CONFIG_DIR/static.c" \
    --output_h="$FW_CONFIG_DIR/static.h" \
    --output_d="$FW_CONFIG_DIR/static_devices.h" \
    --output_f="$FW_CONFIG_DIR/static_fw_config.h"
)
[[ -s "$FW_CONFIG_DIR/static_fw_config.h" ]] || fail "Coreboot sconfig did not generate static_fw_config.h."
for symbol in \
  FW_CONFIG_FIELD_AUDIO_AMP_NAME \
  FW_CONFIG_FIELD_AUDIO_AMP_OPTION_AMP_AW88081_VALUE \
  FW_CONFIG_FIELD_STORAGE_NAME \
  FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_EMMC_VALUE \
  FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS2X_VALUE \
  FW_CONFIG_FIELD_STORAGE_OPTION_STORAGE_UFS3X_VALUE; do
  grep -Eq "^[[:space:]]*#define[[:space:]]+$symbol([[:space:]]|$)" "$FW_CONFIG_DIR/static_fw_config.h" || \
    fail "Coreboot-generated Tarkin FW_CONFIG header is missing $symbol."
done
install -m 0644 "$FW_CONFIG_DIR/static_fw_config.h" "$DEPTHCHARGE_ROOT/src/base/static_fw_config.h"

BUILD_DIR="$WORK_DIR/build"
mkdir -p "$BUILD_DIR"
VENV="$WORK_DIR/kconfig-venv"
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --disable-pip-version-check 'kconfiglib==14.1.0'
export PATH="$VENV/bin:$PATH"

# GCC 13 can diagnose kstart as maybe-uninitialized because it does not infer
# that get_kaslr_range() initializes its output pointers whenever it returns
# a positive slot count. Give the outputs a defined zero fallback; valid
# positive-slot ranges still overwrite them in get_kaslr_range().
python3 - "$DEPTHCHARGE_ROOT/src/arch/arm/boot64.c" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
needle = """static void pick_kaslr_slot(uint64_t start, uint64_t end, void *data)
{
\tstruct kaslr_context *ctx = data;
\tuint64_t kstart, kstart_last;
"""
replacement = """static void pick_kaslr_slot(uint64_t start, uint64_t end, void *data)
{
\tstruct kaslr_context *ctx = data;
\tuint64_t kstart = 0, kstart_last = 0;
"""
if text.count(needle) != 1:
    raise SystemExit("Pinned Depthcharge pick_kaslr_slot source did not match expected context")
path.write_text(text.replace(needle, replacement, 1), encoding="utf-8")
PY

# Depthcharge's pinned screens.c uses names from a different vboot API
# generation. The pinned vboot 2lib exports vb2_nv_set() and declares the
# NV parameter enum in 2nvstorage.h; include that API and use its real symbol.
python3 - "$DEPTHCHARGE_ROOT/src/vboot/ui/screens.c" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
include = "#include <vb2_api.h>\n"
include_fixed = include + "#include <2nvstorage.h>\n"
if text.count(include) != 1:
    raise SystemExit("Pinned Depthcharge screens.c did not contain exactly one vb2_api.h include")
if "#include <2nvstorage.h>" not in text:
    text = text.replace(include, include_fixed, 1)
if text.count("vb2api_nv_set(") != 2:
    raise SystemExit("Pinned Depthcharge screens.c did not contain the two expected obsolete vb2api_nv_set calls")
text = text.replace("vb2api_nv_set(", "vb2_nv_set(")
path.write_text(text, encoding="utf-8")
PY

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

# Preserve the resolved libpayload configuration and verify that the final
# AArch64 ELF actually contains the USB mass-storage bridge and MSC driver.
cp "$LIBPAYLOAD_DIR/libpayload.config" "$OUTPUT_DIR/libpayload-resolved.config"
for symbol in usbdisk_create usb_msc_force_init; do
  if ! aarch64-linux-gnu-nm --defined-only "$BINARY" | grep -Eq "[[:space:]]${symbol}$"; then
    fail "Depthcharge ELF is missing required USB mass-storage symbol: ${symbol}"
  fi
done
cp "$BINARY" "$OUTPUT_DIR/depthcharge-compile-validation.elf"
cp "$BUILD_DIR/.config" "$OUTPUT_DIR/depthcharge-tarkin.resolved.config"
cp "$DEPTHCHARGE_ROOT/src/base/static_fw_config.h" "$OUTPUT_DIR/static_fw_config.generated.h"
printf '%s\n' "$COREBOOT_PIN" > "$OUTPUT_DIR/coreboot-source-commit.txt"
printf '%s\n' "$DEPTHCHARGE_PIN" > "$OUTPUT_DIR/depthcharge-source-commit.txt"
printf '%s\n' "$EC_PIN" > "$OUTPUT_DIR/chrome-ec-headers-commit.txt"
printf '%s\n' "$VBOOT_PIN" > "$OUTPUT_DIR/vboot-reference-commit.txt"
cat > "$OUTPUT_DIR/BUILD-STATUS.txt" <<'STATUS'
COMPILE VALIDATION ONLY — NOT FOR DEPLOYMENT OR DEVICE TESTING.
The static_fw_config.h was generated by the pinned Coreboot sconfig utility from the upstream Skywalker/Tarkin devicetree.
A real Tarkin static firmware configuration must be generated from the matching
Coreboot board configuration before any boot image or hardware validation.
No firmware image was produced, no Chromebook was modified, and nothing was flashed.
STATUS
(
  cd "$OUTPUT_DIR"
  sha256sum depthcharge-compile-validation.elf depthcharge-tarkin.resolved.config \
    static_fw_config.generated.h coreboot-source-commit.txt \
    depthcharge-source-commit.txt chrome-ec-headers-commit.txt vboot-reference-commit.txt BUILD-STATUS.txt > SHA256SUMS
)
echo "Depthcharge ARM64 compile-validation succeeded."
echo "This artifact is explicitly non-deployable until real Tarkin static firmware config is integrated."
