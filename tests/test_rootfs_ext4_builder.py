import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Ext4ImageBuilderTests(unittest.TestCase):
    def test_builder_is_non_destructive_and_checks_identity(self):
        script = (ROOT / "scripts/build-rootfs-ext4.sh").read_text()
        self.assertIn('mke2fs -q -F -t ext4 -L PRESIDENTOS -d', script)
        self.assertIn('e2fsck -fn', script)
        self.assertIn('refusing to overwrite existing image', script)
        self.assertIn('/etc/presidentos-release', script)
        self.assertNotIn('mkfs.', script)

    def test_size_is_bounded_to_explicit_megabytes_or_gigabytes(self):
        script = (ROOT / "scripts/build-rootfs-ext4.sh").read_text()
        self.assertIn('PRESIDENTOS_EXT4_SIZE:-4G', script)
        self.assertIn('[[ "$IMAGE_SIZE" =~ ^[1-9][0-9]*[MG]$ ]]', script)


if __name__ == "__main__":
    unittest.main()
