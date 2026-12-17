"""Public CLI and object-level tests for the warehouse simulator."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import subprocess
import sys
import unittest

from fleet.model import DroneScanner, Grid, HeavyForklift, Order, PersonalisedPicker, PickerRobot, Position
from fleet.navigation import MovementCoordinator, find_path, recursive_route
from fleet.scenario import build_scenario

PROJECT = Path(__file__).resolve().parents[1]


class SimulationTests(unittest.TestCase):
    def execute(self, scenario, seed=7):
        return subprocess.run(
            [sys.executable, "-m", "fleet", f"scenarios/{scenario}.json", "--seed", str(seed)],
            cwd=PROJECT, capture_output=True, timeout=10,
        )

    def test_normal_deliveries(self):
        result = self.execute("demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"orders_delivered=3", result.stdout)
        self.assertIn(b"DELIVERED O3 V1", result.stdout)

    def test_deterministic_fault_runs(self):
        first = self.execute("faults")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn(b"FAULT ", first.stdout)
        self.assertEqual(first.stdout, self.execute("faults").stdout)
        self.assertNotEqual(first.stdout, self.execute("faults", 8).stdout)

    def test_one_cell_charging(self):
        result = self.execute("boundary")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"00005 CHARGED P", result.stdout)

    def test_corridor_recovers_and_completes(self):
        result = self.execute("deadlock")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"DEADLOCK_RESOLVED", result.stdout)
        self.assertIn(b"orders_delivered=2", result.stdout)

    def test_invalid_coordinates(self):
        result = self.execute("invalid")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"out of bounds", result.stderr)

    def test_duplicate_robot_id(self):
        robot = {"id": "P", "position": [0, 0], "type": "picker"}
        with self.assertRaisesRegex(ValueError, "Duplicate robot id"):
            build_scenario({"grid": ["C"], "robots": [robot, robot], "orders": []})

    def test_immutability_and_robot_rules(self):
        start = Position(0, 0)
        order = Order("A", start, Position(1, 0), "medium", 0)
        with self.assertRaises(FrozenInstanceError):
            start.x = 1
        self.assertFalse(PickerRobot("P", start, 100).can_carry(order))
        self.assertTrue(PersonalisedPicker("V", start, 100).can_carry(order))
        self.assertFalse(HeavyForklift("F", start, 100).can_enter("N"))
        self.assertTrue(DroneScanner("D", start, 100).can_enter("#"))

    def test_reservation_conflict_and_one_move_per_tick(self):
        left = PickerRobot("L", Position(0, 0), 100)
        right = PickerRobot("R", Position(2, 0), 100)
        target = Position(1, 0)
        coordinator = MovementCoordinator(Grid(("C..",)), (left, right))
        self.assertIsNone(coordinator.request_move(left, target))
        self.assertEqual(coordinator.request_move(right, target), "CELL_RESERVED")
        self.assertEqual(coordinator.request_move(left, target), "ALREADY_MOVED")

    def test_fault_releases_order_once(self):
        robot = PickerRobot("P", Position(0, 0), 100)
        order = Order("A", robot.position, robot.position, "small", 0)
        robot.assign(order)
        self.assertEqual(robot.fault(0, 2, 1), order)
        self.assertIsNone(robot.release())

    def test_recursive_limit_and_iterative_route(self):
        width = sys.getrecursionlimit() + 20
        grid = Grid(("." * width,))
        start, goal = Position(0, 0), Position(width - 1, 0)
        robot = PickerRobot("P", start, 100)
        with self.assertRaises(RecursionError):
            recursive_route(grid, start, goal, robot)
        self.assertEqual(len(find_path(grid, start, goal, robot)), width - 1)
