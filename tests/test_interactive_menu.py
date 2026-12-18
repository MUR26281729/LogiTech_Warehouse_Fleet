import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InteractiveMenuTests(unittest.TestCase):

    def run_menu(self, choices):
        return subprocess.run(
            [sys.executable, "-m", "fleet", "--interactive"],
            cwd=ROOT,
            input=choices,
            text=True,
            capture_output=True,
            timeout=10
        )

    def test_invalid_choice_then_exit(self):
        result = self.run_menu("9\n0\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Invalid selection", result.stdout)

    def test_default_seed_and_normal_delivery(self):
        result = self.run_menu("1\n\n1\n0\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Seed: 7", result.stdout)
        self.assertIn("orders_delivered=3", result.stdout)

    def test_invalid_seed_then_cancel(self):
        result = self.run_menu("1\nbanana\nb\n0\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Invalid seed", result.stdout)