#!/usr/bin/env python3
"""Integration tests for the read-only root filesystem validator."""

import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = REPO_ROOT / "scripts" / "validate-rootfs.sh"


class RootfsValidatorTests(unittest.TestCase):
    def make_rootfs(self, base: Path) -> Path:
        root = base / "rootfs"
        files = {
            "etc/os-release": "ID=debian\n",
            "etc/hostname": "PRESIDENTOS\n",
            "etc/hosts": "127.0.0.1 localhost\n",
            "etc/systemd/system/presidentos-first-config.service": "[Unit]\nBefore=getty@tty1.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 /usr/lib/presidentos/first_config.py\nStandardInput=tty\nTTYPath=/dev/tty1\n",
            "usr/lib/presidentos/first_config.py": "#!/usr/bin/env python3\n",
            "etc/presidentos-release": "NAME=PRESIDENTOS\n",
            "etc/presidentos/build-info": "PROJECT=PRESIDENTOS\nARCHITECTURE=arm64\nBASE_DISTRIBUTION=Debian\nDEBIAN_SUITE=trixie\nDESKTOP_PROFILE=minimal\nBUILD_COMMIT=unknown\nBUILD_DATE_UTC=2026-12-16T00:00:00Z\n",
            "etc/issue": "PRESIDENTOS\n",
            "etc/presidentos/wallpaper.conf": "WALLPAPER=/usr/share/backgrounds/presidentos/presidentos-logo-official.png\n",
            "usr/share/backgrounds/presidentos/presidentos-logo-official.png": "test-image-data\n",
            "usr/share/doc/presidentos/wallpaper-attribution.md": "Attribution\n",
            "usr/bin/python3": "placeholder\n",
            "usr/bin/systemctl": "placeholder\n",
            "usr/sbin/useradd": "placeholder\n",
            "usr/sbin/chpasswd": "placeholder\n",
        }
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        (root / "etc/machine-id").touch()
        (root / "etc/presidentos/first-boot-pending").touch()

        wants = root / "etc/systemd/system/multi-user.target.wants"
        wants.mkdir(parents=True, exist_ok=True)
        (wants / "presidentos-first-config.service").symlink_to(
            "/etc/systemd/system/presidentos-first-config.service"
        )
        (wants / "NetworkManager.service").symlink_to(
            "/lib/systemd/system/NetworkManager.service"
        )
        (root / "usr/lib/presidentos/first_config.py").chmod(0o755)
        return root

    def run_validator(self, root: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(VALIDATOR), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_accepts_valid_rootfs_structure(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = self.run_validator(self.make_rootfs(Path(temporary)))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("validation passed", result.stdout)

    def add_xfce_profile(self, root: Path) -> None:
        files = {
            "usr/bin/startxfce4": "#!/bin/sh\n",
            "usr/sbin/lightdm": "#!/bin/sh\n",
            "etc/xdg/autostart/presidentos-wallpaper.desktop": "[Desktop Entry]\n",
            "usr/lib/presidentos/apply-wallpaper.sh": "#!/bin/sh\n",
            "etc/systemd/system/display-manager.service.d/presidentos-first-config.conf": (
                "[Unit]\nAfter=presidentos-first-config.service\n"
                "Requires=presidentos-first-config.service\n"
            ),
            "lib/systemd/system/lightdm.service": "[Unit]\nDescription=LightDM\n",
            "lib/systemd/system/graphical.target": "[Unit]\nDescription=Graphical target\n",
        }
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        (root / "usr/bin/startxfce4").chmod(0o755)
        (root / "usr/sbin/lightdm").chmod(0o755)
        (root / "usr/lib/presidentos/apply-wallpaper.sh").chmod(0o755)
        (root / "etc/systemd/system/display-manager.service").symlink_to(
            "/lib/systemd/system/lightdm.service"
        )
        (root / "etc/systemd/system/default.target").symlink_to(
            "/lib/systemd/system/graphical.target"
        )

    def test_accepts_complete_xfce_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            self.add_xfce_profile(root)
            result = self.run_validator(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("optional XFCE profile", result.stdout)

    def test_rejects_xfce_without_first_config_ordering(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            self.add_xfce_profile(root)
            (root / "etc/systemd/system/display-manager.service.d/"
             "presidentos-first-config.conf").unlink()
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("presidentos-first-config.conf", result.stderr)

    def test_rejects_lightdm_without_first_config_requirement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            self.add_xfce_profile(root)
            dropin = root / "etc/systemd/system/display-manager.service.d/presidentos-first-config.conf"
            dropin.write_text("[Unit]\nAfter=presidentos-first-config.service\n", encoding="utf-8")
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("does not require First Config", result.stderr)

    def test_rejects_broken_display_manager_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            self.add_xfce_profile(root)
            link = root / "etc/systemd/system/display-manager.service"
            link.unlink()
            link.symlink_to("/lib/systemd/system/missing.service")
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("does not target LightDM", result.stderr)

    def test_rejects_first_config_without_terminal_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            service = root / "etc/systemd/system/presidentos-first-config.service"
            service.write_text(
                "[Unit]\nBefore=getty@tty1.service\n[Service]\n"
                "Type=oneshot\nExecStart=/usr/bin/python3 /usr/lib/presidentos/first_config.py\n"
                "StandardInput=null\nTTYPath=/dev/tty1\n",
                encoding="utf-8",
            )
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must read from a terminal", result.stderr)

    def test_rejects_first_config_after_getty(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            service = root / "etc/systemd/system/presidentos-first-config.service"
            service.write_text(
                "[Unit]\nAfter=getty@tty1.service\n[Service]\n"
                "Type=oneshot\nExecStart=/usr/bin/python3 /usr/lib/presidentos/first_config.py\n"
                "StandardInput=tty\nTTYPath=/dev/tty1\n",
                encoding="utf-8",
            )
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must run before the tty1 login prompt", result.stderr)

    def test_rejects_nonempty_machine_id(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            (root / "etc/machine-id").write_text("host-specific-id\n")
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("machine-id must be empty", result.stderr)

    def test_rejects_missing_first_config_enablement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            (root / "etc/systemd/system/multi-user.target.wants/"
             "presidentos-first-config.service").unlink()
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("First Config service is not enabled", result.stderr)

    def test_rejects_missing_wallpaper(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.make_rootfs(Path(temporary))
            (root / "usr/share/backgrounds/presidentos/presidentos-logo-official.png").unlink()
            result = self.run_validator(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("presidentos-logo-official.png", result.stderr)


    def test_rejects_invalid_build_metadata_fields(self):
        invalid_cases = [
            ("PROJECT=OTHER", "invalid PROJECT"),
            ("ARCHITECTURE=amd64", "invalid ARCHITECTURE"),
            ("BASE_DISTRIBUTION=Ubuntu", "invalid BASE_DISTRIBUTION"),
            ("DEBIAN_SUITE=not valid", "valid Debian suite"),
            ("DESKTOP_PROFILE=unknown", "valid desktop profile"),
            ("BUILD_COMMIT=not-a-commit", "invalid source commit"),
            ("BUILD_DATE_UTC=not-a-date", "invalid UTC build date"),
        ]
        for invalid_line, expected_error in invalid_cases:
            with self.subTest(invalid_line=invalid_line):
                with tempfile.TemporaryDirectory() as temporary:
                    root = self.make_rootfs(Path(temporary))
                    metadata = root / "etc/presidentos/build-info"
                    lines = metadata.read_text(encoding="utf-8").splitlines()
                    key = invalid_line.split("=", 1)[0]
                    lines = [line for line in lines if not line.startswith(key + "=")]
                    lines.append(invalid_line)
                    metadata.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    result = self.run_validator(root)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected_error, result.stderr)


if __name__ == "__main__":
    unittest.main()
