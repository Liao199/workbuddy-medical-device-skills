#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for the WorkBuddy adapter; uses only the Python standard library."""

from __future__ import annotations

import hashlib
import json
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
from _expert import (  # noqa: E402
    EXPERT_NAME,
    install_expert,
    package_expert_zip,
    validate_expert_package,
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

    def test_native_expert_validates_with_five_bundled_skills(self) -> None:
        report = validate_expert_package(ROOT)
        self.assertEqual(report.name, EXPERT_NAME)
        self.assertEqual(report.display_name_zh, "BHKY合规领航员")
        self.assertEqual(set(report.skills), set(SKILL_NAMES))
        self.assertEqual((report.avatar_width, report.avatar_height), (512, 512))
        self.assertLessEqual(report.avatar_bytes, 500 * 1024)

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

    def test_expert_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            result = install_expert(ROOT, home, dry_run=True)
            self.assertTrue(result["dry_run"])
            self.assertEqual(result["name"], EXPERT_NAME)
            self.assertFalse(home.exists())

    def test_fresh_expert_install_registers_native_marketplace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            result = install_expert(ROOT, home, session_id="test-session-marker")
            target = home / "plugins" / "marketplaces" / "my-experts" / "plugins" / EXPERT_NAME
            manifest_path = home / "plugins" / "marketplaces" / "my-experts" / ".codebuddy-plugin" / "marketplace.json"
            self.assertEqual(Path(result["target"]), target)
            self.assertIsNone(result["backup_root"])
            self.assertEqual((target / ".created-by-session").read_text(encoding="utf-8"), "test-session-marker")
            source_digests = tree_digests(ROOT / "expert" / EXPERT_NAME)
            installed_digests = tree_digests(target)
            installed_digests.pop(".created-by-session")
            self.assertEqual(source_digests, installed_digests)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "my-experts")
            self.assertEqual(len(manifest["plugins"]), 1)
            self.assertEqual(manifest["plugins"][0]["name"], EXPERT_NAME)
            self.assertEqual(manifest["plugins"][0]["source"], f"./plugins/{EXPERT_NAME}")

    def test_expert_update_preserves_other_marketplace_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "workbuddy-home"
            marketplace = home / "plugins" / "marketplaces" / "my-experts"
            old_expert = marketplace / "plugins" / EXPERT_NAME
            old_expert.mkdir(parents=True)
            (old_expert / "stale.txt").write_text("old expert", encoding="utf-8")
            manifest_path = marketplace / ".codebuddy-plugin" / "marketplace.json"
            manifest_path.parent.mkdir(parents=True)
            manifest_path.write_text(
                json.dumps(
                    {
                        "name": "my-experts",
                        "description": "test",
                        "plugins": [
                            {"name": "other-expert", "source": "./plugins/other-expert", "description": "keep"},
                            {"name": EXPERT_NAME, "source": f"./plugins/{EXPERT_NAME}", "description": "old"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = install_expert(ROOT, home, session_id="update-session")
            backup_root = Path(result["backup_root"])
            self.assertEqual((backup_root / EXPERT_NAME / "stale.txt").read_text(encoding="utf-8"), "old expert")
            self.assertTrue((backup_root / "marketplace.json.before").is_file())
            self.assertFalse((old_expert / "stale.txt").exists())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual([p["name"] for p in manifest["plugins"]], ["other-expert", EXPERT_NAME])
            self.assertEqual(manifest["plugins"][0]["description"], "keep")
            self.assertNotEqual(manifest["plugins"][1]["description"], "old")

    def test_expert_zip_is_native_and_self_contained(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive_path = package_expert_zip(ROOT, Path(temporary))
            self.assertEqual(archive_path.name, f"{EXPERT_NAME}.zip")
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
                top_levels = {name.split("/", 1)[0] for name in names}
                self.assertEqual(top_levels, {EXPERT_NAME})
                self.assertIn(f"{EXPERT_NAME}/.codebuddy-plugin/plugin.json", names)
                self.assertIn(f"{EXPERT_NAME}/agents/{EXPERT_NAME}.md", names)
                self.assertIn(f"{EXPERT_NAME}/avatars/expert.png", names)
                self.assertIn(f"{EXPERT_NAME}/skills/jim-checkshelf/SKILL.md", names)
                self.assertFalse(any(".created-by-session" in name or "__pycache__" in name for name in names))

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
                self.assertIn(f"{PACKAGE_NAME}/expert/{EXPERT_NAME}/.codebuddy-plugin/plugin.json", names)
                self.assertFalse(any("/dist/" in name or "/.git/" in name for name in names))
            checksums = (output / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(checksums), 7)
            for line in checksums:
                digest, relative = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((output / relative).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
