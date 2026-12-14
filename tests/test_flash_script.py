"""flash.sh identifies kit images by SHA-256 and refuses to flash without a rollback."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STOCK_BYTES = b"stock image"
THAI_BYTES = b"thai image"
EXIT_FAILURE = 1


class FlashScriptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "patches").mkdir()
        shutil.copy(ROOT / "flash.sh", self.tmp / "flash.sh")
        spec = {
            "base": "g2_9.9.9.9.bin",
            "base_sha256": hashlib.sha256(STOCK_BYTES).hexdigest(),
            "output_sha256": hashlib.sha256(THAI_BYTES).hexdigest(),
        }
        (self.tmp / "patches" / "thai_patches.json").write_text(json.dumps(spec))
        self.kit = self.tmp / "kit"
        self.kit.mkdir()

    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(self.tmp / "flash.sh"), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_verify_identifies_images_by_hash(self) -> None:
        (self.kit / "renamed-stock.bin").write_bytes(STOCK_BYTES)
        (self.kit / "renamed-thai.bin").write_bytes(THAI_BYTES)
        (self.kit / "other.bin").write_bytes(b"other")
        result = self.run_script("verify", str(self.kit))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("stock 9.9.9.9 rollback", result.stdout)
        self.assertIn("Thai 9.9.9.9 build", result.stdout)
        self.assertIn("unknown image", result.stdout)

    def test_flash_refuses_without_rollback_image(self) -> None:
        (self.kit / "thai.bin").write_bytes(THAI_BYTES)
        result = self.run_script("flash", str(self.kit))
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("refusing to flash without a verified rollback image", result.stderr)

    def test_rollback_requires_stock_image(self) -> None:
        (self.kit / "thai.bin").write_bytes(THAI_BYTES)
        result = self.run_script("rollback", str(self.kit))
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("missing stock 9.9.9.9 rollback image", result.stderr)


if __name__ == "__main__":
    unittest.main()
