"""Repeat a controlled comparison on single-row grids."""
from pathlib import Path
import sys
from statistics import median
from time import perf_counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fleet.model import Grid, Position, PickerRobot
from fleet.navigation import recursive_route, find_path

print("Python:", sys.version.split()[0], "recursion limit:", sys.getrecursionlimit())
for width in (100, 500, sys.getrecursionlimit() + 20):
    for planner in (recursive_route, find_path):
        grid = Grid(("." * width,))
        start, goal = Position(0,0), Position(width-1,0)
        robot = PickerRobot("P", start, 100)
        elapsed = []
        for _ in range(5):
            begin = perf_counter()
            try:
                result = str(len(planner(grid, start, goal, robot)))
            except RecursionError:
                result = "RecursionError"
            elapsed.append((perf_counter()-begin)*1000)
        print(f"{width:4} {planner.__name__:15} {result:15} median_ms={median(elapsed):.3f}")
