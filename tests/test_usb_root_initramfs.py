from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class UsbRootInitramfsTests(unittest.TestCase):
    def test_initramfs_shell_syntax(self):
        result = subprocess.run(
            ["bash", "-n", str(ROOT / "initramfs" / "init")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_auto_discovery_is_restricted_to_removable_media(self):
        init = (ROOT / "initramfs" / "init").read_text(encoding="utf-8")
        self.assertIn('root=auto-usb|root=USB', init)
        self.assertIn('"$disk/removable"', init)
        self.assertIn('"$(cat "$disk/removable" 2>/dev/null)" = "1"', init)
        self.assertIn('/etc/presidentos-release', init)
        self.assertIn('/sbin/init', init)
        self.assertIn('mount -o remount,rw /newroot', init)

    def test_explicit_root_devices_are_rejected(self):
        init = (ROOT / "initramfs" / "init").read_text(encoding="utf-8")
        self.assertIn('root=*) fail "only root=auto-usb is accepted', init)
        self.assertNotIn('ROOT_MODE="explicit"', init)
        self.assertNotIn('mount -t "$ROOT_FSTYPE" -o ro "$ROOT_DEVICE"', init)

    def test_no_automatic_fallback_to_internal_emmc(self):
        init = (ROOT / "initramfs" / "init").read_text(encoding="utf-8")
        self.assertIn("internal eMMC", init)
        self.assertIn("no removable USB partition containing PRESIDENTIOS", init)
        self.assertIn('fail "no removable USB partition containing PRESIDENTIOS was found"', init)

    def test_kernel_fragment_declares_builtin_usb_root_stack(self):
        config = (ROOT / "kernel" / "configs" / "tarkin-arm64.fragment").read_text(
            encoding="utf-8"
        )
        required = (
            "CONFIG_USB=y",
            "CONFIG_USB_XHCI_HCD=y",
            "CONFIG_USB_XHCI_MTK=y",
            "CONFIG_USB_STORAGE=y",
            "CONFIG_USB_UAS=y",
            "CONFIG_SCSI=y",
            "CONFIG_BLK_DEV_SD=y",
            "CONFIG_EXT4_FS=y",
            "CONFIG_DEVTMPFS=y",
        )
        for option in required:
            with self.subTest(option=option):
                self.assertIn(option, config)


if __name__ == "__main__":
    unittest.main()
