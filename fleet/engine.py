"""Simulation engine."""

from collections import defaultdict
from copy import deepcopy
from random import Random

from .model import Position, OrderQueue, Fleet
from .navigation import MovementCoordinator, AStarPathFinder
from .services import OrderDispatcher, NearestSuitableStrategy, EventLogger, StatisticsCollector


class SimulationEngine:
    def __init__(self, scenario, seed, output):
        self._scenario = scenario
        self._fleet = Fleet(deepcopy(scenario.robots))
        self._random = Random(seed)
        self._output = output
        self._queue = OrderQueue()
        self._pathfinder = AStarPathFinder()
        self._strategy = NearestSuitableStrategy(scenario, self._pathfinder)
        self._dispatcher = OrderDispatcher(self._strategy)
        self._logger = EventLogger(output)
        self._stats = StatisticsCollector()
        self._dock_claims = {}
        self._deadlocks = 0
        self._scan_index = defaultdict(int)
        self._waypoints = tuple(Position(x, y) for y, row in enumerate(scenario.grid.rows)
                                for x, cell in enumerate(row) if cell == "S")

    def _log(self, tick, event, detail):
        self._logger.log(tick, event, detail)

    def _release(self, tick, order):
        if order is not None:
            self._queue.add(order)
            self._log(tick, "REQUEUED", order.id)

    def _dispatch(self, tick):
        self._dispatcher.dispatch(self._queue, self._fleet, tick, self._log)

    def _prepare(self, tick, robot):
        s = self._scenario
        initial = robot.state
        if initial == "DECOMMISSIONED":
            return
        if initial == "FAULTED":
            robot.repair(tick)
            if robot.state == "FAULTED":
                return
            self._log(tick, "REPAIRED", robot.id)
        elif self._random.random() < s.fault_probability:
            self._release(tick, robot.fault(tick, s.repair_ticks, s.max_faults))
            self._dock_claims.pop(robot.id, None)
            self._log(tick, "FAULT", f"{robot.id} {robot.state}")
            return
        if robot.state == "CHARGING":
            robot.charge(s.charge_rate)
            if robot.state == "IDLE":
                self._dock_claims.pop(robot.id, None)
                self._log(tick, "CHARGED", robot.id)
        dock_paths = [self._pathfinder.find_path(s.grid, robot.position, dock, robot)
                      for dock in s.grid.docks]
        costs = [len(p) * robot.move_cost for p in dock_paths if p is not None]
        reserve = min(costs) if costs else 0
        needs_charge = robot.battery < s.threshold or (reserve > 0 and robot.battery <= reserve)
        # If an idle robot cannot safely take a reachable pending order, recharge first.
        if robot.state == "IDLE" and robot.battery < 100 and costs:
            candidates = [o for o in self._queue if robot.can_handle(o)]
            strategy = self._strategy
            if candidates and all(strategy.select_robot(o, (robot,)) is None for o in candidates):
                needs_charge = True
        if robot.state in ("IDLE", "ASSIGNED", "DELIVERING") and needs_charge:
            self._release(tick, robot.seek_charge())
            self._log(tick, "SEEKING_CHARGER", robot.id)

    def _dock(self, robot):
        grid = self._scenario.grid
        if robot.id in self._dock_claims:
            return self._dock_claims[robot.id]
        unavailable = {(r.layer, r.position) for r in self._fleet
                       if r is not robot and r.state != "DECOMMISSIONED"}
        unavailable.update((r.layer, self._dock_claims[r.id]) for r in self._fleet
                           if r.id in self._dock_claims)
        choices = []
        for dock in grid.docks:
            if (robot.layer, dock) in unavailable:
                continue
            path = self._pathfinder.find_path(grid, robot.position, dock, robot)
            if path is not None and len(path) * robot.move_cost <= robot.battery:
                choices.append((len(path), dock))
        if choices:
            self._dock_claims[robot.id] = min(choices)[1]
            return self._dock_claims[robot.id]
        return None

    def _goal(self, robot):
        if robot.state == "ASSIGNED":
            return robot.order.pickup
        if robot.state == "DELIVERING":
            return robot.order.dropoff
        if robot.state == "SEEKING_CHARGER":
            return self._dock(robot)
        if robot.state == "IDLE" and robot.layer == "air" and self._waypoints:
            return self._waypoints[self._scan_index[robot.id] % len(self._waypoints)]
        return None

    def _arrive(self, tick, robot, goal):
        before = robot.state
        order = robot.arrive(goal)
        if order is not None:
            self._stats.record_delivery(type(robot).__name__, tick - order.release + 1)
            self._log(tick, "DELIVERED", f"{order.id} {robot.id}")
        elif before == "IDLE" and robot.layer == "air" and robot.position == goal:
            self._scan_index[robot.id] += 1
            self._log(tick, "SCANNED", f"{robot.id} {goal}")
        elif before != robot.state:
            self._log(tick, robot.state, robot.id)

    def _step(self, tick, robot, coordinator):
        goal = self._goal(robot)
        if goal is None:
            return
        if goal == robot.position:
            self._arrive(tick, robot, goal)
            return
        if robot.battery < robot.move_cost:
            return
        grid = self._scenario.grid
        path = self._pathfinder.find_path(grid, robot.position, goal, robot)
        if not path:
            return
        target = path[0]
        reason = coordinator.request_move(robot, target)
        if reason:
            self._log(tick, "MOVE_REFUSED", f"{robot.id} {target} {reason}")
            alternative = self._pathfinder.find_path(grid, robot.position, goal, robot, {target})
            if not alternative or coordinator.request_move(robot, alternative[0]):
                coordinator.blocked(robot, target)
                return
            target = alternative[0]
        robot.move(target)
        self._log(tick, "MOVE_APPROVED", f"{robot.id} {target} battery={robot.battery}")
        self._arrive(tick, robot, goal)

    def _resolve(self, tick, coordinator):
        by_id = {robot.id: robot for robot in self._fleet}
        for cycle in coordinator.cycles():
            self._log(tick, "DEADLOCK_DETECTED", ",".join(cycle))
            for robot_id in reversed(cycle):
                robot = by_id[robot_id]
                if self._yield(tick, robot, coordinator):
                    self._deadlocks += 1
                    self._log(tick, "DEADLOCK_RESOLVED", robot.id)
                    break

        for robot_id in coordinator.blocking_ids():
            robot = by_id[robot_id]
            if robot.state == "IDLE" and robot.layer == "ground":
                self._yield(tick, robot, coordinator)

    def _yield(self, tick, robot, coordinator):
        if robot.state in ("FAULTED", "DECOMMISSIONED", "CHARGING") or robot.battery < robot.move_cost:
            return False
        for target in robot.position.neighbours():
            if coordinator.request_move(robot, target) is None:
                robot.move(target)
                self._log(tick, "YIELD", f"{robot.id} {target}")
                return True
        return False

    def run(self):
        s = self._scenario
        orders = iter(s.orders)
        next_order = next(orders, None)
        for tick in range(s.ticks):
            while next_order is not None and next_order.release == tick:
                self._queue.add(next_order)
                self._log(tick, "QUEUED", next_order.id)
                next_order = next(orders, None)
            for robot in self._fleet:
                self._prepare(tick, robot)
            self._dispatch(tick)
            coordinator = MovementCoordinator(s.grid, self._fleet)
            for robot in self._fleet:
                self._step(tick, robot, coordinator)
            self._resolve(tick, coordinator)
        total = self._stats.total
        self._log(s.ticks, "SUMMARY", f"orders_delivered={total} faults={sum(r.faults for r in self._fleet)} "
                  f"deadlocks_resolved={self._deadlocks}")
        self._log(s.ticks, "UNFINISHED", f"orders={len(s.orders) - total}")
        for robot_type in sorted({type(r).__name__ for r in self._fleet}):
            average = self._stats.average_delivery_time(robot_type)
            mean = f"{average:.2f}" if average is not None else "n/a"
            self._log(s.ticks, "AVERAGE_DELIVERY", f"{robot_type} {mean} ticks")
