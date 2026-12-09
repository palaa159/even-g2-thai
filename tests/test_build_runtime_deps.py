"""The plain build path must run without the regeneration-only dependencies."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BLOCK_DEV_DEPS = """
import sys
for name in ("PIL", "fontTools", "unicorn"):
    sys.modules[name] = None
sys.path.insert(0, sys.argv[1])
import apply_patches, verify_firmware
"""


class BuildRuntimeDependencyTests(unittest.TestCase):
    def test_apply_and_verify_import_without_dev_dependencies(self):
        result = subprocess.run(
            [sys.executable, "-c", BLOCK_DEV_DEPS, str(ROOT / "tools")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
