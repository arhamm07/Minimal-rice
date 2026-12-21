from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.app_usage import PAGE, aggregate, read_process, snapshot


class AppUsageTests(unittest.TestCase):
    def test_multi_process_cpu_and_ram(self):
        old = (100, {("1", 1): ("browser", 10, 100), ("2", 1): ("browser", 20, 200)})
        new = (300, {("1", 1): ("browser", 20, 120), ("2", 1): ("browser", 40, 220)})
        self.assertEqual(aggregate(new, old), [
            dict(name="browser", cpu=15, ram=340, count=2)])
        self.assertEqual(aggregate(new, None)[0]["cpu"], -1)

    def test_snapshot_skips_sampler_and_vanished_processes(self):
        with TemporaryDirectory() as folder, patch("scripts.app_usage.PROC", folder), \
                patch("scripts.app_usage.os.getpid", return_value=42):
            root = Path(folder)
            (root / "stat").write_text("cpu  1 2 3 4 5 6 7 8 9 10\n")
            (root / "10").mkdir()  # Process vanished before reading stat.
            for pid in ("42", "43", "self"):
                process = root / pid
                process.mkdir()
                (process / "stat").write_text(pid + " (worker) S " + "1 " * 21)
                (process / "exe").symlink_to("/usr/bin/browser")
            self.assertEqual(snapshot(), (36, {("43", 1): ("browser", 2, PAGE)}))

    def test_pid_reuse(self):
        old = (100, {("1", 1): ("app", 5, 100)})
        new = (200, {("1", 2): ("app", 90, 120)})
        self.assertEqual(aggregate(new, old)[0]["cpu"], 0)

    def test_stat_fields_and_parentheses(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "31"
            p.mkdir()
            fields = ["0"] * 22
            fields[11], fields[12], fields[19], fields[21] = "5", "7", "13", "42"
            (p / "stat").write_text("31 (my ) app) " + " ".join(fields))
            self.assertEqual(read_process(p), (("31", 13), ("my ) app", 12, 42 * PAGE)))
