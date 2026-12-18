#!/usr/bin/env python3
"""check_simplified.py 的基本測試。執行：python3 tests/test_check_simplified.py"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import check_simplified as cs  # noqa: E402

SCRIPT = os.path.join(ROOT, "check_simplified.py")
EX = os.path.join(ROOT, "examples")


class TestFind(unittest.TestCase):
    def test_detect(self):
        hits = cs.find_simplified("遺產税\n这一段")
        self.assertIn("税", hits)
        self.assertEqual(hits["这"], [2])

    def test_traditional_clean(self):
        self.assertEqual(cs.find_simplified("遺產稅的免稅額每年由財政部公告。"), {})

    def test_allow_words(self):
        self.assertEqual(cs.find_simplified("皇后與王后"), {})

    def test_japanese_line_not_flagged(self):
        self.assertEqual(cs.find_simplified("日本語の国会"), {})


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)

    def test_bad_file_exit_1(self):
        r = self.run_cli(os.path.join(EX, "sample_bad.md"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("税", r.stdout)

    def test_ok_file_exit_0(self):
        r = self.run_cli(os.path.join(EX, "sample_ok.md"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_allow_file(self):
        sample = os.path.join(EX, "sample_allow.md")
        self.assertEqual(self.run_cli(sample).returncode, 1)
        self.assertEqual(self.run_cli(sample, "--allow", os.path.join(EX, "allow_words.txt")).returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
