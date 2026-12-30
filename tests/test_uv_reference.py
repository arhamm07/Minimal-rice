import shlex
import tempfile
import unittest
from pathlib import Path

from scripts.uv_reference import catalog


class UvReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / ".venvs"

    def environment(self, name):
        folder = self.root / name
        (folder / "bin").mkdir(parents=True)
        (folder / "pyvenv.cfg").touch()
        (folder / "bin/activate").touch()
        (folder / "bin/python").symlink_to("/usr/bin/python3")
        return folder

    def test_no_env_or_invalid(self):
        self.assertEqual(catalog(self.root)["names"], [])
        (self.environment("broken") / "bin/python").unlink()
        self.environment("bad\nname")
        result = catalog(self.root)
        self.assertEqual(result["names"], [])
        self.assertTrue(
            any(row["command"].startswith("uv venv ") for row in result["rows"][0])
        )
        self.assertFalse(any("uv pip" in row["command"] for row in result["rows"][0]))

    def test_missing_activation(self):
        (self.environment("<b>prod") / "bin/activate").unlink()
        rows = catalog(self.root)["rows"][0]
        self.assertFalse(any(r["command"].startswith("source ") for r in rows))
        self.assertTrue(any("uv pip list" in r["command"] for r in rows))

    def test_multiple_and_quoted(self):
        odd = "odd';$(touch bad) $HOME"
        self.environment(odd)
        self.environment("mlops")
        result = catalog(self.root)
        self.assertEqual(result["names"], ["mlops", odd])
        for name, rows in zip(result["names"], result["rows"], strict=True):
            commands = [shlex.split(row["command"]) for row in rows]
            self.assertIn(["source", f"~/.venvs/{name}/bin/activate"], commands)
            packages = [c for c in commands if c[:2] == ["uv", "pip"]]
            self.assertGreaterEqual(len(packages), 10)
            for cmd in packages:
                self.assertEqual(
                    cmd[cmd.index("--python") + 1], f"~/.venvs/{name}/bin/python"
                )
            self.assertEqual({row["group"] for row in rows}, {0, 1, 2, 3})
            for row in rows:
                if row["command"].startswith("rm ") or "uninstall" in row["command"]:
                    self.assertTrue(row["caution"])
