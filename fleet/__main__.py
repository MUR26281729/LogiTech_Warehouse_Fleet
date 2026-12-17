"""Command-line entry point."""

import argparse
import sys

from .engine import SimulationEngine
from .menu import run_menu
from .scenario import load


def main():
    parser = argparse.ArgumentParser(description="Simulate the LogiTech warehouse fleet.")
    parser.add_argument("scenario", nargs="?", help="JSON scenario file")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--interactive", action="store_true", help="Open the guided terminal menu")
    parser.add_argument("--log", metavar="PATH", help="Save the tick log to a new UTF-8 file")
    args = parser.parse_args()
    if args.interactive or (args.scenario is None and args.seed is None):
        if args.scenario is not None or args.seed is not None or args.log is not None:
            parser.error("use a scenario and --seed with --log, or run the guided menu without those options")
        run_menu()
        return
    if args.scenario is None or args.seed is None:
        parser.error("provide a scenario path and --seed for a direct run")
    try:
        scenario = load(args.scenario)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Scenario error: {exc}\n")
    if args.log is None:
        SimulationEngine(scenario, args.seed, sys.stdout).run()
        return
    try:
        with open(args.log, "x", encoding="utf-8", newline="\n") as log:
            SimulationEngine(scenario, args.seed, log).run()
    except OSError as exc:
        parser.exit(2, f"Log error: {exc}\n")
    print(f"Simulation log saved to {args.log}")

if __name__ == "__main__":
    main()
