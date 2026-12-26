from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / "initramfs" / "init"
HELPER = ROOT / "initramfs" / "usb-root-discovery.sh"


class UsbRootInitramfsTests(unittest.TestCase):
    def test_shell_syntax(self):
        for path in (INIT, HELPER):
            result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{path}: {result.stderr}")

    def test_init_uses_helper_and_rejects_explicit_root(self):
        init = INIT.read_text(encoding="utf-8")
        self.assertIn("root=auto-usb|root=USB", init)
        self.assertIn('root=*) fail "only root=auto-usb is accepted', init)
        self.assertIn(". /lib/usb-root-discovery.sh", init)
        self.assertIn("presidentos_discover_usb_root /sys/block /dev /newroot 60", init)
        self.assertIn("mount -o remount,rw /newroot", init)
        self.assertNotIn("ROOT_DEVICE=/dev/mmc", init)

    def test_helper_checks_removable_partitions_and_identity_markers(self):
        helper = HELPER.read_text(encoding="utf-8")
        for expected in (
            '"$disk/removable"',
            '"$(cat "$disk/removable" 2>/dev/null)" = "1"',
            '[ -f "$partition/partition" ]',
            'presidentos_is_block_device "$candidate"',
            '[ -x "$newroot/sbin/init" ]',
            '[ -f "$newroot/etc/presidentos-release" ]',
        ):
            self.assertIn(expected, helper)

    def _run_discovery(self, removable="1", partition=True, valid=True):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            disk = base / "sys" / "block" / "sda"
            disk.mkdir(parents=True)
            (disk / "removable").write_text(removable, encoding="ascii")
            if partition:
                part = disk / "sda1"
                part.mkdir()
                (part / "partition").write_text("1", encoding="ascii")
            dev = base / "dev"
            dev.mkdir()
            (dev / "sda1").touch()
            newroot = base / "newroot"
            newroot.mkdir()
            log = base / "mount.log"
            script = r"""
source "$HELPER"
# Test seam only: fixture files represent block devices on the host.
presidentos_is_block_device() { [ -e "$1" ]; }
mount() {
  printf '%s\n' "$5" >> "$MOUNT_LOG"
  if [ "$5" = "$VALID_DEVICE" ]; then
    mkdir -p "$6/sbin" "$6/etc"
    : > "$6/sbin/init"
    chmod +x "$6/sbin/init"
    : > "$6/etc/presidentos-release"
  fi
  return 0
}
umount() { rm -rf "$1/sbin" "$1/etc"; return 0; }
sleep() { :; }
presidentos_discover_usb_root "$SYS_BLOCK" "$DEV_DIR" "$NEWROOT" 1 ext4
"""
            env = os.environ.copy()
            env.update({
                "HELPER": str(HELPER),
                "SYS_BLOCK": str(base / "sys" / "block"),
                "DEV_DIR": str(dev),
                "NEWROOT": str(newroot),
                "MOUNT_LOG": str(log),
                "VALID_DEVICE": str(dev / "sda1") if valid else "__no_match__",
            })
            result = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            attempts = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
            return result, attempts, str(dev / "sda1")

    def test_accepts_valid_presidentos_partition_on_removable_disk(self):
        result, attempts, device = self._run_discovery()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), device)
        self.assertEqual(attempts, [device])

    def test_ignores_non_removable_disk(self):
        result, attempts, _ = self._run_discovery(removable="0")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(attempts, [])

    def test_does_not_probe_whole_disk_without_partition_node(self):
        result, attempts, _ = self._run_discovery(partition=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(attempts, [])

    def test_rejects_partition_without_presidentos_markers(self):
        result, attempts, device = self._run_discovery(valid=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(attempts, [device])


if __name__ == "__main__":
    unittest.main()
