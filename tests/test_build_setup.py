"""Exercise helper bootstrap with real local Git submodules, without a network."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PIN = "877c8d9490db0d3717ca012dd0f54556af3701bd"


class BuildSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.checkout = Path(self.temp.name) / "checkout"
        self.checkout.mkdir()
        self.helper = self.checkout / "third_party/g2flash"
        self.env = dict(os.environ, GIT_ALLOW_PROTOCOL="file")
        self.env.pop("G2FLASH_ROOT", None)
        self.git(self.checkout, "init", "-q")
        shutil.copyfile(ROOT / "build_thai.sh", self.checkout / "build_thai.sh")
        shutil.copyfile(ROOT / ".gitmodules", self.checkout / ".gitmodules")
        (self.checkout / "tools").mkdir()
        shutil.copyfile(ROOT / "tools/firmware_target.py", self.checkout / "tools/firmware_target.py")
        shutil.copytree(ROOT / "patches/targets", self.checkout / "patches/targets")
        self.git(self.checkout, "config", "-f", ".gitmodules",
                 "submodule.third_party/g2flash.url", str(ROOT / "third_party/g2flash"))
        self.git(self.checkout, "add", "build_thai.sh", ".gitmodules", "tools", "patches")
        self.git(self.checkout, "update-index", "--add", "--cacheinfo",
                 f"160000,{PIN},third_party/g2flash")
        self.commit(self.checkout)
        # Deliberately stop at stock verification, immediately after setup.
        # This known-invalid file prevents any download or firmware generation.
        stock = json.loads((ROOT / "patches/thai_patches.json").read_text())["base"]
        cache = self.checkout / ".cache"
        cache.mkdir()
        (cache / stock).write_bytes(b"invalid stock fixture; preserve this file")

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], env=self.env,
                              check=True, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE).stdout.strip()

    def commit(self, repo):
        self.git(repo, "-c", "user.name=Build Setup Test",
                 "-c", "user.email=build-test@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                 "commit", "-qm", "fixture")

    def run_build(self, override=None):
        env = self.env.copy()
        if override is not None:
            env["G2FLASH_ROOT"] = str(override)
        return subprocess.run(["bash", str(self.checkout / "build_thai.sh")],
                              cwd=self.temp.name, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=30)

    def assert_setup_passed(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing to overwrite unverified stock G2", result.stdout)

    def init_helper(self):
        self.git(self.checkout, "submodule", "update", "--init", "--",
                 "third_party/g2flash")

    def test_plain_checkout_bootstraps_pinned_helper_without_a_sibling(self):
        self.assertFalse((self.checkout.parent / "g2flash").exists())
        self.assertFalse(self.helper.exists())
        self.assert_setup_passed(self.run_build())
        self.assertEqual(self.git(self.helper, "rev-parse", "HEAD"), PIN)
        self.assertTrue((self.helper / "patches/build.py").is_file())
        self.assert_setup_passed(self.run_build())

    def test_existing_dirty_helper_is_preserved_and_rejected(self):
        self.init_helper()
        source = self.helper / "patches/build.py"
        changed = source.read_bytes() + b"\n# local change\n"
        source.write_bytes(changed)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("g2flash has local source changes", result.stdout)
        self.assertEqual(source.read_bytes(), changed)
        self.assertEqual(self.git(self.helper, "rev-parse", "HEAD"), PIN)

    def test_existing_unreviewed_revision_is_preserved_and_rejected(self):
        self.init_helper()
        (self.helper / "README.md").write_text("unreviewed helper fixture\n")
        self.git(self.helper, "add", "README.md")
        self.commit(self.helper)
        unreviewed = self.git(self.helper, "rev-parse", "HEAD")
        self.assertNotEqual(unreviewed, PIN)
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("g2flash must be pinned to " + PIN, result.stdout)
        self.assertEqual(self.git(self.helper, "rev-parse", "HEAD"), unreviewed)

    def test_explicit_override_does_not_initialize_default_helper(self):
        self.assert_setup_passed(self.run_build(ROOT / "third_party/g2flash"))
        self.assertFalse(self.helper.exists())

    def test_missing_explicit_override_is_not_silently_replaced(self):
        missing = self.checkout.parent / "missing-helper"
        result = self.run_build(missing)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("g2flash not found at " + str(missing), result.stdout)
        self.assertFalse(self.helper.exists())

    def test_webflasher_moves_old_checkout_onto_pinned_base(self):
        companion_dir = Path("third_party/evenRealities-webflasher")
        source = ROOT / companion_dir
        artifact = Path("build/g2_2.5.0.14_thai.bin")
        stock = Path(".cache/g2_2.5.0.14.bin")
        if not (source / ".git").exists() or not (ROOT / artifact).is_file():
            self.skipTest("WebFlasher checkout and built Thai artifact required")

        current_patch = Path("patches/webflasher_case_usb_thai.patch")
        patch_spec = Path("patches/thai_patches.json")
        fixtures = (Path("Makefile"), Path("tools/check_webflasher_pin.py"),
                    current_patch, patch_spec, artifact, stock)
        for fixture in fixtures:
            destination = self.checkout / fixture
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / fixture, destination)

        companion = self.checkout / companion_dir
        self.git(self.checkout, "clone", "-q", "--shared", str(source), str(companion))
        pinned_commit = self.git(ROOT, "rev-parse", f":{companion_dir.as_posix()}")
        self.assertIn(f"WEBFLASHER_BASE := {pinned_commit}",
                      (ROOT / "Makefile").read_text())
        # Stand-in for an older patched checkout (for example the c437fdf base):
        # a different HEAD, tracked local edits and an untracked pin file.
        self.git(companion, "checkout", "-q", "--detach", pinned_commit)
        readme = companion / "README.md"
        readme.write_text(readme.read_text() + "\nolder base\n")
        self.git(companion, "add", "README.md")
        self.commit(companion)
        unrelated = companion / "src/lib/catalogCoverage.js"
        unrelated.write_bytes(unrelated.read_bytes() + b"\n// Local edit to retain.\n")
        (companion / "src/lib/localTempleFlashTargets.js").write_text("// old pins\n")

        setup = ["make", "-o", "build", "webflasher"]
        for expected in ("applied", "already applied"):
            with self.subTest(run=expected):
                result = subprocess.run(setup, cwd=self.checkout, env=self.env, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn(f"{expected} {current_patch}", result.stdout)
                self.assertIn("webflasher pin matches artifact", result.stdout)
                self.assertIn("webflasher pin matches stock rollback", result.stdout)
                self.assertEqual(self.git(companion, "rev-parse", "HEAD"), pinned_commit)
                self.git(companion, "apply", "--reverse", "--check",
                         str(self.checkout / current_patch))
        stashed = self.git(companion, "stash", "show", "--include-untracked",
                           "--name-only", "stash@{0}")
        self.assertIn("src/lib/catalogCoverage.js", stashed)
        self.assertIn("src/lib/localTempleFlashTargets.js", stashed)

        pin = companion / "src/lib/localTempleFlashTargets.js"
        stock_sha = json.loads((ROOT / patch_spec).read_text())["base_sha256"]
        text = pin.read_text()
        for old, new in (
            (stock_sha, "0" * 64),
            ("mainBytes: 3808116,", 'mainBytes: "3808116",'),
        ):
            with self.subTest(stock_pin_field=old):
                self.assertEqual(text.count(old), 1)
                pin.write_text(text.replace(old, new))
                result = subprocess.run(setup, cwd=self.checkout, env=self.env, text=True,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("pin drift detected for stock rollback", result.stdout)


if __name__ == "__main__":
    unittest.main()
