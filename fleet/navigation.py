"""Route planning and movement reservations."""

from heapq import heappop, heappush


def find_path(grid, start, goal, robot, avoid=frozenset()):
    if goal is None or not robot.can_enter(grid.cell(start)) or not robot.can_enter(grid.cell(goal)):
        return None
    frontier = [(start.distance(goal), 0, start)]
    came_from = {}
    cost = {start: 0}
    while frontier:
        _, steps, current = heappop(frontier)
        if steps != cost[current]:
            continue
        if current == goal:
            path = []
            while current != start:
                path.append(current)
                current = came_from[current]
            return tuple(reversed(path))
        for neighbour in current.neighbours():
            if neighbour in avoid or not robot.can_enter(grid.cell(neighbour)):
                continue
            if steps + 1 < cost.get(neighbour, float("inf")):
                cost[neighbour] = steps + 1
                came_from[neighbour] = current
                heappush(frontier, (steps + 1 + neighbour.distance(goal), steps + 1, neighbour))
    return None

def recursive_route(grid, start, goal, robot):
    """Recursive DFS for comparison. Returns a valid route, if one exists."""
    if goal is None or not robot.can_enter(grid.cell(start)) or not robot.can_enter(grid.cell(goal)):
        return None
    seen = set()
    path = []

    def visit(current):
        if current == goal:
            return True
        seen.add(current)
        for neighbour in current.neighbours():
            if neighbour in seen or not robot.can_enter(grid.cell(neighbour)):
                continue
            path.append(neighbour)
            if visit(neighbour):
                return True
            path.pop()
        return False

    return tuple(path) if visit(start) else None

class ReservationTable:
    def __init__(self, robots):
        self._cells = {(r.layer, r.position): r.id for r in robots
                       if r.state != "DECOMMISSIONED"}

    def holder(self, layer, cell):
        return self._cells.get((layer, cell))

    def reserve(self, robot, target):
        # Keep each origin reserved throughout the tick. This also rules out edge swaps.
        self._cells[robot.layer, target] = robot.id

class MovementCoordinator:
    def __init__(self, grid, robots):
        self._grid = grid
        self._reservations = ReservationTable(robots)
        self._waits = {}
        self._approved = set()

    def request_move(self, robot, target):
        if robot.state in ("FAULTED", "DECOMMISSIONED", "CHARGING"):
            return "ROBOT_UNAVAILABLE"
        if robot.battery < robot.move_cost:
            return "INSUFFICIENT_BATTERY"
        if robot.id in self._approved:
            return "ALREADY_MOVED"
        if robot.position.distance(target) != 1 or not robot.can_enter(self._grid.cell(target)):
            return "CELL_INACCESSIBLE"
        if self._reservations.holder(robot.layer, target) is not None:
            return "CELL_RESERVED"
        self._reservations.reserve(robot, target)
        self._approved.add(robot.id)
        return None

    def blocked(self, robot, target):
        blocker = self._reservations.holder(robot.layer, target)
        if blocker is not None and blocker != robot.id:
            self._waits[robot.id] = blocker

    def blocking_ids(self):
        """Return unique blockers in a stable order without exposing the graph."""
        return tuple(sorted(set(self._waits.values())))

    def cycles(self):
        """Return the participant IDs for each wait-for cycle."""
        seen_cycles = set()
        for start in sorted(self._waits):
            chain = []
            node = start
            while node in self._waits and node not in chain:
                chain.append(node)
                node = self._waits[node]
            if node in chain:
                seen_cycles.add(tuple(sorted(chain[chain.index(node):])))
        return sorted(seen_cycles)

from abc import ABC, abstractmethod

class IPathFinder(ABC):
    @abstractmethod
    def find_path(self, grid, start, goal, robot, avoid=frozenset()):
        pass

class AStarPathFinder(IPathFinder):
    def find_path(self, grid, start, goal, robot, avoid=frozenset()):
        return find_path(grid, start, goal, robot, avoid)
