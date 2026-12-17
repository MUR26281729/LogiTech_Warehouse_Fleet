"""Dispatch strategy and execution reporting services."""
from abc import ABC, abstractmethod
from collections import defaultdict

class IAssignmentStrategy(ABC):
    @abstractmethod
    def select_robot(self, order, candidates):
        pass

class NearestSuitableStrategy(IAssignmentStrategy):
    def __init__(self, scenario, pathfinder):
        self._scenario = scenario
        self._pathfinder = pathfinder

    def select_robot(self, order, candidates):
        ranked = []
        for robot in candidates:
            pickup = self._pathfinder.find_path(self._scenario.grid, robot.position, order.pickup, robot)
            delivery = self._pathfinder.find_path(self._scenario.grid, order.pickup, order.dropoff, robot)
            if pickup is None or delivery is None:
                continue
            # Check the complete static journey and reserve energy to a reachable dock.
            dock_paths = [self._pathfinder.find_path(self._scenario.grid, order.dropoff, dock, robot)
                          for dock in self._scenario.grid.docks]
            reserves = [len(p) for p in dock_paths if p is not None]
            if not reserves:
                continue
            journey = len(pickup) + len(delivery)
            if robot.battery < (journey + min(reserves)) * robot.move_cost:
                continue
            # A trip that must cross the threshold before its final step would be abandoned.
            if robot.battery - max(0, journey - 1) * robot.move_cost < self._scenario.threshold:
                continue
            tie = -robot.battery if self._scenario.tie_break == "highest_battery" else 0
            ranked.append((len(pickup), robot.tie_break_key(order), tie, robot.id, robot))
        return min(ranked)[-1] if ranked else None

class OrderDispatcher:
    def __init__(self, strategy):
        self._strategy = strategy

    def dispatch(self, queue, fleet, tick, log):
        for _ in range(len(queue)):
            order = queue.take()
            robot = self._strategy.select_robot(order, fleet.available_for(order))
            if robot is None:
                queue.requeue(order)
            else:
                robot.assign(order)
                log(tick, "ASSIGNED", f"{order.id} {robot.id}")

class EventLogger:
    def __init__(self, output):
        self._output = output

    def log(self, tick, source, message):
        print(f"{tick:05d} {source} {message}", file=self._output)

class StatisticsCollector:
    def __init__(self):
        self._durations = defaultdict(list)

    def record_delivery(self, robot_type, duration):
        self._durations[robot_type].append(duration)

    @property
    def total(self):
        return sum(map(len, self._durations.values()))

    def average_delivery_time(self, robot_type):
        values = self._durations.get(robot_type, ())
        return sum(values) / len(values) if values else None
