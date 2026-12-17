"""Interactive menu and built-in scenarios."""

import sys
from pathlib import Path

from .engine import SimulationEngine
from .scenario import load


PRESETS = {
    "1": ("Normal deliveries", "demo.json"),
    "2": ("Fault recovery", "faults.json"),
    "3": ("Deadlock recovery", "deadlock.json"),
    "4": ("Single-cell charging", "boundary.json"),
}

def _select_scenario():
    print("\nChoose a warehouse scenario")
    for key, (label, _) in PRESETS.items():
        print(f"  {key}. {label}")
    print("  5. Open your own JSON scenario")
    print("  0. Exit")
    while True:
        choice = input("Scenario number: ").strip()
        if choice == "0":
            return None
        if choice == "5":
            entered = input("Enter the JSON file path (blank to go back): ").strip().strip('"')
            if not entered:
                return ""
            return Path(entered)
        if choice in PRESETS:
            return Path(__file__).resolve().parent.parent / "scenarios" / PRESETS[choice][1]
        print("Invalid selection. Enter a number from 0 to 5.")

def _read_seed():
    while True:
        value = input("Enter an integer seed [7], or B to go back: ").strip()
        if value.lower() == "b":
            return None
        try:
            return int(value or "7")
        except ValueError:
            print("Invalid seed. Enter a whole number, such as 7 or 42.")

def _confirm(name, scenario, seed):
    print(f"\nScenario: {name}")
    print(f"Robots: {len(scenario.robots)} | Orders: {len(scenario.orders)} | "
          f"Ticks: {scenario.ticks} | Seed: {seed}")
    print("  1. Run simulation\n  2. Back to scenario selection")
    while True:
        choice = input("Action number: ").strip()
        if choice in ("1", "2"):
            return choice == "1"
        print("Invalid selection. Enter 1 to run or 2 to go back.")

def run_menu():
    """Prompt for a validated configuration before starting each run."""
    print("LogiTech Warehouse Fleet Simulator")
    try:
        while True:
            selection = _select_scenario()
            if selection is None:
                break
            if selection == "":
                continue
            try:
                scenario = load(selection)
                name = selection.name
            except (OSError, ValueError) as exc:
                print(f"Could not open the scenario: {exc}")
                continue
            seed = _read_seed()
            if seed is not None and _confirm(name, scenario, seed):
                print("\nSimulation log")
                SimulationEngine(scenario, seed, sys.stdout).run()
                print("\nSimulation complete.")
    except (EOFError, KeyboardInterrupt):
        print()
    print("Exiting the fleet simulator.")
