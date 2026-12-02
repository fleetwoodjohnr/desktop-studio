from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from desktop_studio.upgrade import _adopt


class UpgradeTests(unittest.TestCase):
    def test_existing_paths_survive_repeated_migration(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "desktop-forge"
            legacy.mkdir()
            profile = legacy / "profile.json"
            profile.write_text("saved layout")
            _adopt(root)
            _adopt(root)
            current = root / "desktop-studio/profile.json"
            self.assertTrue(current.samefile(profile))
            self.assertEqual(current.read_text(), "saved layout")

    def test_existing_studio_settings_win_on_conflict(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("desktop-forge", "desktop-studio"):
                directory = root / name
                directory.mkdir()
                (directory / "config.json").write_text(name)
            task = root / "desktop-forge/todos.json"
            task.write_text("saved tasks")
            _adopt(root)
            _adopt(root)
            self.assertTrue((root / "desktop-studio/todos.json").samefile(task))
            for name in ("desktop-forge", "desktop-studio"):
                self.assertEqual((root / name / "config.json").read_text(), name)
