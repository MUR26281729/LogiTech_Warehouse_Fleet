"""Warehouse objects and robot classes."""

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Generic, TypeVar


T = TypeVar("T")

class Registry(Generic[T]):
    def __init__(self):
        self._items: deque[T] = deque()

    def add(self, item: T):
        self._items.append(item)

    def all(self):
        return tuple(self._items)

    def remove(self, item):
        self._items.remove(item)

    def __iter__(self):
        return iter(self.all())

    def take(self) -> T:
        return self._items.popleft()

    def __len__(self):
        return len(self._items)

class OrderQueue(Registry[T]):
    enqueue = Registry.add
    requeue = Registry.add
    pending = Registry.all

Queue = OrderQueue

class Fleet(Registry[T]):
    def __init__(self, robots):
        super().__init__()
        for robot in robots:
            self.add(robot)

    def by_type(self, type_name):
        return tuple(r for r in self if type(r).__name__ == type_name)

    def available_for(self, order):
        return tuple(r for r in self if r.state == "IDLE" and r.can_handle(order))

@dataclass(frozen=True, order=True, slots=True)
class Position:
    x: int
    y: int

    def distance(self, other):
        return abs(self.x - other.x) + abs(self.y - other.y)

    def neighbours(self):
        return (Position(self.x + 1, self.y), Position(self.x, self.y + 1),
                Position(self.x - 1, self.y), Position(self.x, self.y - 1))

@dataclass(frozen=True, slots=True)
class Order:
    id: str
    pickup: Position
    dropoff: Position
    size: str
    release: int
    customer_id: str | None = None

@dataclass(frozen=True, slots=True)
class Grid:
    rows: tuple[str, ...]

    def __post_init__(self):
        # A caller may pass a list despite the type hint.
        rows = tuple(self.rows)
        if not rows or not rows[0] or not all(isinstance(r, str) and len(r) == len(rows[0])
                                             and set(r) <= set(".SCN#") for r in rows):
            raise ValueError("Invalid warehouse grid")
        object.__setattr__(self, "rows", rows)

    def cell(self, p):
        if 0 <= p.y < len(self.rows) and 0 <= p.x < len(self.rows[0]):
            return self.rows[p.y][p.x]
        return None

    @property
    def docks(self):
        return tuple(Position(x, y) for y, row in enumerate(self.rows)
                     for x, cell in enumerate(row) if cell == "C")

class Robot(ABC):
    layer = "ground"
    move_cost = 1

        def __init__(self, identifier, position, battery):

        if (
            not isinstance(identifier, str)
            or not identifier.strip()
            or not identifier.isprintable()
        ):
            raise ValueError("Robot ID must be printable and non-empty")

        if (
            not isinstance(position, Position)
            or type(position.x) is not int
            or type(position.y) is not int
        ):
            raise ValueError("Robot position must contain integer coordinates")

        if type(battery) is not int or not 0 <= battery <= 100:
            raise ValueError("Robot battery must be an integer from 0 to 100")

        self._id = identifier
        self._position = position
        self._battery = battery
        self._state = "IDLE"
        self._order = None
        self._fault_count = 0
        self._repair_at = 0

    id = property(lambda self: self._id)
    position = property(lambda self: self._position)
    battery = property(lambda self: self._battery)
    state = property(lambda self: self._state)
    order = property(lambda self: self._order)
    faults = property(lambda self: self._fault_count)

    def __repr__(self):
        return f"{type(self).__name__}({self.id!r}, {self.position!r}, {self.state}, battery={self.battery})"

    def can_enter(self, cell):
        return cell in (".", "S", "C", "N")

    @abstractmethod
    def can_handle(self, order):
        """Return whether the robot can handle the package."""

    def can_carry(self, order):
        return self.can_handle(order)

    def tie_break_key(self, order):
        """Rank an equally close candidate. Lower values have priority."""
        return 0

    def assign(self, order):
        if self.state != "IDLE" or not self.can_handle(order):
            raise ValueError("Robot is unavailable or incompatible")
        self._order = order
        self._state = "ASSIGNED"

    def release(self):
        order = self._order
        self._order = None
        return order

    def seek_charge(self):
        if self.state not in ("IDLE", "ASSIGNED", "DELIVERING"):
            raise ValueError("Robot cannot seek charging from its current state")
        self._state = "SEEKING_CHARGER"
        return self.release()

    def arrive(self, goal):
        if self.position != goal:
            return None
        if self.state == "ASSIGNED":
            self._state = "DELIVERING"
        elif self.state == "DELIVERING":
            self._state = "IDLE"
            return self.release()
        elif self.state == "SEEKING_CHARGER":
            self._state = "CHARGING"
        return None

    def move(self, target):
        if self.state in ("FAULTED", "DECOMMISSIONED", "CHARGING") or self.position.distance(target) != 1 or self.battery < self.move_cost:
            raise ValueError("Invalid move or insufficient battery")
        self._position = target
        self._battery -= self.move_cost

    def charge(self, amount):
        if self.state != "CHARGING" or type(amount) is not int or amount <= 0:
            raise ValueError("Charging requires CHARGING state and positive integer rate")
        self._battery = min(100, self.battery + amount)
        if self.battery == 100:
            self._state = "IDLE"

    def fault(self, tick, repair_ticks, limit):
        if self.state in ("FAULTED", "DECOMMISSIONED"):
            raise ValueError("Robot already unavailable")
        self._fault_count += 1
        self._repair_at = tick + repair_ticks
        self._state = "DECOMMISSIONED" if self.faults > limit else "FAULTED"
        return self.release()

    def repair(self, tick):
        if self.state == "FAULTED" and tick >= self._repair_at:
            self._state = "IDLE"

class PickerRobot(Robot):
    def can_handle(self, order):
        return order.size == "small"

class ForkliftRobot(Robot):
    move_cost = 2

    def can_enter(self, cell):
        return super().can_enter(cell) and cell != "N"

    def can_handle(self, order):
        return order.size in {"small", "large"}

class DroneScanner(Robot):
    layer = "air"

    def can_enter(self, cell):
        return cell is not None

    def can_handle(self, order):
        return False

class PersonalisedPicker(PickerRobot):
    """Picker extension for medium parcels and preferred-customer ties."""

    def __init__(self, identifier, position, battery, preferred_customers=()):
        super().__init__(identifier, position, battery)
        self._preferred_customers = frozenset(preferred_customers)

    def tie_break_key(self, order):
        return -1 if order.customer_id in self._preferred_customers else 0

    def can_handle(self, order):
        return super().can_handle(order) or order.size == "medium"

# Compatibility for existing callers.
HeavyForklift = ForkliftRobot
