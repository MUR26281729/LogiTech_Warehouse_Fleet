"""Check the diagram's personalised tie-break and optional log export."""
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fleet.engine import SimulationEngine
from fleet.scenario import build_scenario

ROOT = Path(__file__).resolve().parents[1]


class ExtraFeatureTests(unittest.TestCase):
    def assignment(self, data):
        output = StringIO()
        SimulationEngine(build_scenario(data), 7, output).run()
        return next(line for line in output.getvalue().splitlines() if " ASSIGNED " in line)

    def test_preferred_customer_breaks_only_equal_distance(self):
        data = json.loads((ROOT / "scenarios/preference.json").read_text(encoding="utf-8"))
        self.assertIn("O1 V1", self.assignment(data))
        data["orders"][0]["customer_id"] = "Other"
        self.assertIn("O1 P1", self.assignment(data))
        data["orders"][0]["customer_id"] = "Priority"
        data["robots"][0]["position"] = [2, 0]
        self.assertIn("O1 P1", self.assignment(data))

    def test_log_export_matches_direct_output_and_preserves_existing_file(self):
        args = [sys.executable, "-m", "fleet", "scenarios/demo.json", "--seed", "7"]
        plain = subprocess.run(args, cwd=ROOT, check=True, capture_output=True).stdout
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo.log"
            cmd = [*args, "--log", str(target)]
            subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
            first = target.read_bytes()
            self.assertEqual(plain.replace(b"\r\n", b"\n"), first)
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"Log error:", result.stderr)
            self.assertEqual(target.read_bytes(), first)

class CommandLineArgumentTests(unittest.TestCase):

    def execute(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "fleet", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=10
        )

    def test_scenario_requires_seed(self):
        result = self.execute("scenarios/demo.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "provide a scenario path and --seed",
            result.stderr
        )

    def test_interactive_rejects_seed(self):
        result = self.execute("--interactive", "--seed", "7")
        self.assertEqual(result.returncode, 2)
        self.assertIn("guided menu", result.stderr)

    def test_missing_file_reports_scenario_error(self):
        result = self.execute(
            "scenarios/not-present.json", "--seed", "7"
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Scenario error:", result.stderr)