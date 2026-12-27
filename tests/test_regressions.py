"""Regression checks added after reviewing the supplied project."""
from io import StringIO
import unittest
from fleet.model import Grid, Order, PickerRobot, DroneScanner, Position
from fleet.engine import SimulationEngine
from fleet.navigation import MovementCoordinator, find_path, recursive_route
from fleet.scenario import build_scenario

class RegressionTests(unittest.TestCase):
    def test_grid_defensively_copies_rows(self):
        rows = ["C."]
        grid = Grid(rows)
        rows[0] = "##"
        self.assertEqual(grid.rows, ("C.",))

    def test_invalid_state_operations(self):
        robot = PickerRobot("P", Position(0, 0), 30)
        with self.assertRaises(ValueError):
            robot.charge(20)
        robot.fault(0, 2, 1)
        with self.assertRaises(ValueError):
            robot.seek_charge()
        with self.assertRaises(ValueError):
            robot.fault(1, 2, 1)

    def test_empty_battery_cannot_reserve(self):
        robot = PickerRobot("P", Position(0, 0), 0)
        self.assertEqual(MovementCoordinator(Grid(("C.",)), (robot,))
                         .request_move(robot, Position(1, 0)), "INSUFFICIENT_BATTERY")

    def test_energy_aware_dispatch_recharges_first(self):
        data = {"grid": ["C...."], "robots": [{"id":"P","type":"picker","position":[2,0],"battery":22}],
                "orders": [{"id":"O","pickup":[3,0],"dropoff":[4,0],"size":"small"}],
                "ticks": 30, "threshold": 22}
        output = StringIO()
        SimulationEngine(build_scenario(data), 7, output).run()
        log = output.getvalue()
        self.assertLess(log.index("CHARGED P"), log.index("ASSIGNED O P"))
        self.assertIn("orders_delivered=1", log)

    def test_layer_separation(self):
        p = PickerRobot("P", Position(0, 0), 100)
        d = DroneScanner("D", Position(0, 0), 100)
        coordinator = MovementCoordinator(Grid(("C.",)), (p,d))
        self.assertIsNone(coordinator.request_move(p, Position(1, 0)))
        self.assertIsNone(coordinator.request_move(d, Position(1, 0)))

    def test_planners_reject_invalid_endpoints(self):
        grid = Grid(("C#.",))
        robot = PickerRobot("P", Position(0, 0), 100)
        for planner in (find_path, recursive_route):
            self.assertIsNone(planner(grid, Position(1,0), Position(2,0), robot))
            self.assertIsNone(planner(grid, robot.position, Position(1,0), robot))

    def test_fault_requeue_and_unfinished_accounting(self):
        data = {"grid":["C.."], "robots":[{"id":"P","type":"picker","position":[0,0]}],
                "orders":[{"id":"O","pickup":[0,0],"dropoff":[2,0],"size":"small"}],
                "fault_probability":1, "max_faults":0, "ticks":4}
        output = StringIO()
        SimulationEngine(build_scenario(data), 7, output).run()
        log = output.getvalue()
        self.assertIn("DECOMMISSIONED", log)
        self.assertIn("orders_delivered=0", log)
        self.assertIn("UNFINISHED orders=1", log)

    def test_engine_runs_do_not_mutate_scenario_templates(self):
        scenario = build_scenario({"grid":["C."],"robots":[{"id":"P","type":"picker","position":[0,0]}],
                 "orders":[{"id":"O","pickup":[0,0],"dropoff":[1,0],"size":"small"}],"ticks":4})
        outputs = [StringIO(), StringIO()]
        for out in outputs:
            SimulationEngine(scenario, 7, out).run()
        self.assertEqual(outputs[0].getvalue(), outputs[1].getvalue())
        self.assertEqual(scenario.robots[0].battery, 100)
        self.assertEqual(scenario.robots[0].state, "IDLE")

    def test_duplicate_json_field_rejected(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from fleet.scenario import load, ScenarioError

        with TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.json"

            path.write_text(
                '{"grid":["C."],"robots":[{"id":"P",'
                '"type":"picker","position":[0,0],'
                '"battery":10,"battery":100}],"orders":[]}',
                encoding="utf-8"
            )

            with self.assertRaisesRegex(
                ScenarioError, "Duplicate JSON field: battery"
            ):
                load(path)

    def test_invalid_robot_constructor_values(self):

        for battery in (-1, 101, True, 10.5):
            with self.subTest(battery=battery):
                with self.assertRaisesRegex(ValueError, "battery"):
                    PickerRobot("P", Position(0, 0), battery)

        with self.assertRaisesRegex(ValueError, "Robot ID"):
            PickerRobot("", Position(0, 0), 100)

        with self.assertRaisesRegex(ValueError, "position"):
            PickerRobot("P", Position(1.5, 0), 100)

    def test_same_ground_start_rejected(self):
        data = {
            "grid": ["C."],
            "orders": [],
            "robots": [
                {"id": "P", "type": "picker", "position": [0, 0]},
                {"id": "F", "type": "forklift", "position": [0, 0]}
            ]
        }

        with self.assertRaisesRegex(ValueError, "share one start cell"):
            build_scenario(data)

    def test_ground_and_air_can_share_start(self):
        data = {
            "grid": ["C."],
            "orders": [],
            "robots": [
                {"id": "P", "type": "picker", "position": [0, 0]},
                {"id": "D", "type": "drone", "position": [0, 0]}
            ]
        }

        scenario = build_scenario(data)

        self.assertEqual(
            {r.layer for r in scenario.robots},
            {"ground", "air"}
        )

    def test_forklift_narrow_aisle_start_rejected(self):
        data = {
            "grid": ["CN"],
            "orders": [],
            "robots": [
                {"id": "F", "type": "forklift", "position": [1, 0]}
            ]
        }

        with self.assertRaisesRegex(ValueError, "cannot spawn"):
            build_scenario(data)

    def test_astar_shortest_detour(self):
        grid = Grid(("C#.", "..."))
        start, goal = Position(0, 0), Position(2, 0)

        robot = PickerRobot("P", start, 100)
        route = find_path(grid, start, goal, robot)

        self.assertEqual(len(route), 4)
        self.assertEqual(route[-1], goal)
        self.assertNotIn(Position(1, 0), route)

    def test_astar_unreachable_goal(self):
        grid = Grid(("C#.",))
        start, goal = Position(0, 0), Position(2, 0)

        robot = PickerRobot("P", start, 100)

        self.assertIsNone(
            find_path(grid, start, goal, robot)
        )

    def test_astar_avoids_reserved_cell(self):
        grid = Grid(("C..", "..."))
        start, goal = Position(0, 0), Position(2, 0)

        robot = PickerRobot("P", start, 100)

        route = find_path(
            grid, start, goal, robot, {Position(1, 0)}
        )

        self.assertEqual(route[0], Position(0, 1))
        self.assertEqual(len(route), 4)

    def test_charge_caps_at_100_and_returns_idle(self):
        position = Position(0, 0)
        robot = PickerRobot("P", position, 95)

        robot.seek_charge()
        robot.arrive(position)

        self.assertEqual(robot.state, "CHARGING")

        robot.charge(20)

        self.assertEqual(robot.battery, 100)
        self.assertEqual(robot.state, "IDLE")

    def test_repair_not_before_deadline(self):
        robot = PickerRobot("P", Position(0, 0), 100)

        robot.fault(5, 3, 1)
        robot.repair(7)

        self.assertEqual(robot.state, "FAULTED")

        robot.repair(8)

        self.assertEqual(robot.state, "IDLE")

    def test_decommissioned_robot_stays_unavailable(self):
        robot = PickerRobot("P", Position(0, 0), 100)

        robot.fault(0, 1, 0)
        robot.repair(100)

        self.assertEqual(robot.state, "DECOMMISSIONED")

    def test_fifo_and_requeue_order(self):
        from fleet.model import OrderQueue

        start = Position(0, 0)

        first = Order("A", start, start, "small", 0)
        second = Order("B", start, start, "small", 0)

        queue = OrderQueue()

        queue.enqueue(first)
        queue.enqueue(second)

        self.assertEqual(queue.take(), first)

        queue.requeue(first)

        self.assertEqual(queue.pending(), (second, first))
        self.assertEqual(queue.take(), second)

    def test_filter_busy_and_incompatible_robots(self):
        from fleet.model import Fleet, ForkliftRobot

        start = Position(0, 0)

        picker = PickerRobot("P", start, 100)
        forklift = ForkliftRobot("F", start, 100)

        large = Order("L", start, start, "large", 0)

        fleet = Fleet((picker, forklift))

        self.assertEqual(
            fleet.available_for(large), (forklift,)
        )

        forklift.assign(large)

        self.assertEqual(
            fleet.available_for(large), ()
        )
    def _chosen_robot(self, policy):
        from fleet.navigation import AStarPathFinder
        from fleet.services import NearestSuitableStrategy

        scenario = build_scenario({
            "grid": ["C.."],
            "robots": [
                {
                    "id": "A",
                    "type": "picker",
                    "position": [0, 0],
                    "battery": 50
                },
                {
                    "id": "B",
                    "type": "picker",
                    "position": [2, 0],
                    "battery": 90
                }
            ],
            "orders": [
                {
                    "id": "O",
                    "pickup": [1, 0],
                    "dropoff": [1, 0],
                    "size": "small"
                }
            ],
            "tie_break": policy
        })

        strategy = NearestSuitableStrategy(
            scenario, AStarPathFinder()
        )

        return strategy.select_robot(
            scenario.orders[0], scenario.robots
        ).id
    def test_highest_battery_policy(self):
        self.assertEqual(
            self._chosen_robot("highest_battery"), "B"
        )

    def test_lowest_id_policy(self):
        self.assertEqual(
            self._chosen_robot("lowest_id"), "A"
        )
    def test_statistics_empty_and_per_type(self):
        from fleet.services import StatisticsCollector

        stats = StatisticsCollector()

        self.assertEqual(stats.total, 0)

        self.assertIsNone(
            stats.average_delivery_time("PickerRobot")
        )

        stats.record_delivery("PickerRobot", 2)
        stats.record_delivery("PickerRobot", 6)
        stats.record_delivery("ForkliftRobot", 3)

        self.assertEqual(stats.total, 3)

        self.assertEqual(
            stats.average_delivery_time("PickerRobot"), 4
        )

        self.assertEqual(
            stats.average_delivery_time("ForkliftRobot"), 3
        )

        self.assertIsNone(
            stats.average_delivery_time("DroneScanner")
        )

    def test_log_uses_padded_tick(self):
        from fleet.services import EventLogger

        output = StringIO()

        EventLogger(output).log(12, "QUEUED", "O1")

        self.assertEqual(
            output.getvalue(), "00012 QUEUED O1\n"
        )

    def test_release_and_unfinished_future_order(self):
        from pathlib import Path
        from fleet.scenario import load

        root = Path(__file__).resolve().parents[1]
        scenario = load(root / "scenarios" / "delayed_orders.json")
        output = StringIO()
        SimulationEngine(scenario, 7, output).run()
        log = output.getvalue()

        self.assertIn("00003 QUEUED O1", log)
        self.assertNotIn("QUEUED O2", log)
        self.assertIn("orders_delivered=1", log)
        self.assertIn("UNFINISHED orders=1", log)

    def test_branch_percent_is_not_combined_percent(self):
        from tools.coverage_summary import summarize

        result = summarize({
            "num_branches": 208,
            "covered_branches": 127,
            "missing_branches": 81,
            "num_partial_branches": 27,
            "percent_covered": 71.0
        })

        self.assertAlmostEqual(result["branch_percent"], 61.0576923)
        self.assertEqual(result["combined_percent"], 71.0)

    def test_no_branch_opportunities(self):
        from tools.coverage_summary import summarize

        result = summarize({
            "num_branches": 0,
            "covered_branches": 0,
            "missing_branches": 0,
            "num_partial_branches": 0,
            "percent_covered": 100.0
        })

        self.assertIsNone(result["branch_percent"])
