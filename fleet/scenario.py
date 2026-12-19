"""Scenario loading and validation."""

import json
from dataclasses import dataclass
from pathlib import Path

from .model import DroneScanner, Grid, ForkliftRobot, Order, PersonalisedPicker, PickerRobot, Position


ROBOT_TYPES = {
    "picker": PickerRobot, "forklift": ForkliftRobot,
    "drone": DroneScanner, "personalised": PersonalisedPicker,
}

@dataclass(frozen=True)
class Scenario:
    grid: Grid
    robots: tuple
    orders: tuple[Order, ...]
    ticks: int
    threshold: int
    charge_rate: int
    repair_ticks: int
    max_faults: int
    fault_probability: float
    tie_break: str

def require(condition, message):
    if not condition:
        raise ValueError(message)

def integer(value, label, low, high=None):
    require(type(value) is int and value >= low and (high is None or value <= high),
            f"{label} must be an integer in range {low}..{high if high is not None else 'unbounded'}")
    return value

def position(value, label, grid):
    require(isinstance(value, list) and len(value) == 2 and all(type(n) is int for n in value),
            f"{label} must be [x, y] with integer coordinates")
    result = Position(*value)
    require(grid.cell(result) is not None, f"{label} is out of bounds")
    return result

def unique_id(row, seen, label):
    value = row.get("id")
    require(isinstance(value, str) and bool(value.strip()) and value.isprintable(),
            f"{label} requires a printable, non-empty id")
    require(value not in seen, f"Duplicate {label} id {value!r}")
    seen.add(value)
    return value

def valid_customer(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


class ScenarioError(ValueError):
    pass

class RobotFactory:
    def __init__(self):
        self._registry = dict(ROBOT_TYPES)

    def register(self, type_name, cls):
        self._registry[type_name] = cls

    def supports(self, key):
        return key in self._registry

    def create(self, key, identifier, position, battery, **options):
        return self._registry[key](identifier, position, battery, **options)

class ScenarioLoader:
    @staticmethod
    def _unique_object(pairs):
        data = {}

        for key, value in pairs:
            if key in data:
                raise ValueError(f"Duplicate JSON field: {key}")

            data[key] = value

        return data

    def load(self, path):
        try:
            data = json.loads(
                Path(path).read_text(encoding="utf-8"),
                object_pairs_hook=self._unique_object
            )

            return build_scenario(data)

        except ValueError as exc:
            raise ScenarioError(str(exc)) from exc

def load(path):
    return ScenarioLoader().load(path)


def build_scenario(data):
    require(isinstance(data, dict), "Scenario must be a JSON object")
    rows = data.get("grid")
    require(isinstance(rows, list) and bool(rows) and isinstance(rows[0], str) and bool(rows[0])
            and all(isinstance(row, str) and len(row) == len(rows[0])
                    and set(row) <= set(".SCN#") for row in rows),
            "grid must contain equal-length non-empty rows using . S C N #")
    grid = Grid(tuple(rows))
    require(bool(grid.docks), "grid requires at least one charging dock")
    for name in ("robots", "orders"):
        require(isinstance(data.get(name), list) and all(isinstance(row, dict) for row in data[name]),
                f"{name} must be an array of objects")
    require(bool(data["robots"]), "At least one robot is required")
    factory = RobotFactory()
    robots, orders = [], []
    robot_ids, occupied, order_ids = set(), set(), set()
    for row in data["robots"]:
        key = row.get("type")
        require(isinstance(key, str) and factory.supports(key), "Unknown robot type")
        ident = unique_id(row, robot_ids, "robot")
        spawn = position(row.get("position"), f"{ident} position", grid)
        options = {}
        if "preferred_customers" in row:
            preferred = row["preferred_customers"]
            require(key == "personalised", f"{ident}: preferred_customers is for personalised robots")
            require(isinstance(preferred, list) and all(valid_customer(x) for x in preferred),
                    f"{ident}: preferred_customers must be a list of printable, non-empty strings")
            options["preferred_customers"] = preferred
        battery = integer(row.get("battery", 100), f"{ident} battery", 0, 100)
        robot = factory.create(key, ident, spawn, battery, **options)
        require(robot.can_enter(grid.cell(spawn)), f"{ident} cannot spawn on that cell")
        require((robot.layer, spawn) not in occupied, f"Two robots share one start cell on the {robot.layer} layer")
        occupied.add((robot.layer, spawn))
        robots.append(robot)
    for row in data["orders"]:
        ident = unique_id(row, order_ids, "order")
        pickup = position(row.get("pickup"), f"{ident} pickup", grid)
        dropoff = position(row.get("dropoff"), f"{ident} dropoff", grid)
        require(grid.cell(pickup) != "#" and grid.cell(dropoff) != "#", f"{ident} has a blocked endpoint")
        size = row.get("size")
        require(size in ("small", "medium", "large"), f"{ident} has invalid package size")
        customer = row.get("customer_id")
        require(customer is None or valid_customer(customer), f"{ident}: invalid customer_id")
        release = integer(row.get("release", 0), f"{ident} release", 0)
        orders.append(Order(ident, pickup, dropoff, size, release, customer))
    probability = data.get("fault_probability", 0.0)
    require(type(probability) in (int, float) and 0 <= probability <= 1, "fault_probability must be in 0..1")
    tie = data.get("tie_break", "highest_battery")
    require(tie in ("highest_battery", "lowest_id"), "tie_break must be highest_battery or lowest_id")
    return Scenario(grid, tuple(sorted(robots, key=lambda robot: robot.id)),
                    tuple(sorted(orders, key=lambda order: (order.release, order.id))),
                    integer(data.get("ticks", 100), "ticks", 1),
                    integer(data.get("threshold", 20), "threshold", 1, 100),
                    integer(data.get("charge_rate", 20), "charge_rate", 1, 100),
                    integer(data.get("repair_ticks", 3), "repair_ticks", 1),
                    integer(data.get("max_faults", 2), "max_faults", 0),
                    probability, tie)
