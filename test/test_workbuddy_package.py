#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the WorkBuddy adapter; uses only the Python standard library."""

from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from _common import (  # noqa: E402
    PACKAGE_NAME,
    PACKAGE_VERSION,
    SKILL_NAMES,
    install_skills,
    package_all,
    package_skill_zip,
    validate_package,
)


def tree_digests(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


class WorkBuddyPackageTests(unittest.TestCase):
    def test_package_validates_with_all_five_skills(self) -> None:
        report = validate_package(ROOT)
        self.assertEqual(set(skill.name for skill in report.skills), set(SKILL_NAMES))
        self.assertGreater(report.local_links, 20)
        self.assertEqual(report.manifest_files, 4)

    def test_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            result = install_skills(ROOT, home, dry_run=True)
            self.assertTrue(result["dry_run"])
            self.assertEqual(len(result["planned"]), 5)
            self.assertFalse(home.exists())

    def test_fresh_install_copies_all_skills_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            result = install_skills(ROOT, home)
            self.assertEqual(set(result["installed"]), set(SKILL_NAMES))
            self.assertIsNone(result["backup_root"])
            for name in SKILL_NAMES:
                self.assertEqual(
                    tree_digests(ROOT / "skills" / name),
                    tree_digests(home / "skills" / name),
                    f"{name} was changed during installation",
                )

    def test_update_backs_up_old_skill_and_preserves_unrelated(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            old_skill = home / "skills" / "jim-checkshelf"
            old_skill.mkdir(parents=True)
            (old_skill / "SKILL.md").write_text("old version", encoding="utf-8")
            (old_skill / "stale.txt").write_text("keep in backup", encoding="utf-8")
            unrelated = home / "skills" / "my-other-skill"
            unrelated.mkdir()
            (unrelated / "SKILL.md").write_text("unrelated", encoding="utf-8")

            result = install_skills(ROOT, home)
            self.assertIn("jim-checkshelf", result["backups"])
            backup_root = Path(result["backup_root"])
            self.assertEqual((backup_root / "jim-checkshelf" / "SKILL.md").read_text(encoding="utf-8"), "old version")
            self.assertTrue((backup_root / "jim-checkshelf" / "stale.txt").is_file())
            self.assertFalse((home / "skills" / "jim-checkshelf" / "stale.txt").exists())
            self.assertEqual((unrelated / "SKILL.md").read_text(encoding="utf-8"), "unrelated")
            self.assertEqual(
                tree_digests(ROOT / "skills" / "jim-checkshelf"),
                tree_digests(home / "skills" / "jim-checkshelf"),
            )
            self.assertEqual(len(result["installed"]), 5)

    def test_single_skill_zip_has_workbuddy_layout(self) -> None:
        report = validate_package(ROOT)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for skill in report.skills:
                archive_path = package_skill_zip(skill, output)
                with zipfile.ZipFile(archive_path) as archive:
                    names = archive.namelist()
                    self.assertIn(f"{skill.name}/SKILL.md", names)
                    self.assertEqual({name.split("/", 1)[0] for name in names}, {skill.name})
                    self.assertTrue(all("\\" not in name for name in names))
                    self.assertFalse(any("__pycache__" in name for name in names))

    def test_full_bundle_and_checksums(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "dist"
            outputs = package_all(ROOT, output)
            bundle = output / f"{PACKAGE_NAME}-{PACKAGE_VERSION}.zip"
            self.assertIn(bundle, outputs)
            with zipfile.ZipFile(bundle) as archive:
                names = archive.namelist()
                self.assertIn(f"{PACKAGE_NAME}/install.ps1", names)
                self.assertIn(f"{PACKAGE_NAME}/install-online.ps1", names)
                self.assertIn(f"{PACKAGE_NAME}/skills/jim-checkshelf/SKILL.md", names)
                self.assertFalse(any("/dist/" in name or "/.git/" in name for name in names))
            checksums = (output / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(checksums), 6)
            for line in checksums:
                digest, relative = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((output / relative).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
