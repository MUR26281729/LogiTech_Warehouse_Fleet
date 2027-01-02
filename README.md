# LogiTech Warehouse Fleet Simulation Engine

## 1. Project Overview

The LogiTech Warehouse Fleet Simulation Engine is a
Python-based, deterministic, tick-based command-line
application developed to simulate an automated warehouse.

The system manages autonomous robots, package deliveries,
warehouse navigation, battery charging, collision prevention,
deadlock detection and fault recovery.

The application follows object-oriented programming (OOP)
principles to improve maintainability, modularity,
reusability and extensibility.

## 2. Project Information

- University: University College Birmingham
- Programme: MSc Computer Science
- Module: Object-Oriented Programming for Software Development
- Module Code: 2219
- Student Name: Vaishnavi Murugananthan
- Student ID: mur26281729

## 3. Development Environment

| Technology | Description |
|---|---|
| Python | 3.11 or later |
| Visual Studio Code | Development environment |
| unittest | Automated testing framework |
| coverage.py | Code coverage measurement |
| JSON | Scenario configuration |
| Git | Version control |
| GitHub | Source code repository |
| UML | Object-oriented system design |

The simulation uses the Python standard library.
The coverage.py package is only required for coverage testing.

## 4. Main System Features

- Command-line simulation execution.
- Interactive command-line menu.
- JSON-based warehouse configuration.
- Immutable grid and coordinate objects.
- Four different robot types.
- Automated order assignment and delivery.
- A* warehouse route planning.
- Recursive DFS route-planning comparison.
- Battery monitoring and charging.
- Collision prevention using cell reservations.
- Deadlock detection and recovery.
- Robot fault handling and order reassignment.
- Deterministic execution using random seeds.
- Tick-stamped simulation logs.
- Delivery performance statistics.
- Input validation and error handling.
- Automated unit and regression testing.

## 5. Robot Types

| Robot Type | Functionality |
|---|---|
| PickerRobot | Handles small packages |
| ForkliftRobot | Handles small and large packages but cannot enter narrow aisles |
| DroneScanner | Scans warehouse shelves using a separate air layer |
| PersonalisedPicker | Handles small and medium packages and prioritises preferred customers when distances are equal |

### Personalised Robot Variant

The PersonalisedPicker extends the PickerRobot class.

It demonstrates inheritance, polymorphism and method
overriding by extending package-handling capabilities
and introducing a preferred-customer tie-breaking rule.

## 6. Project Structure

```text
LogiTech_Warehouse_Fleet/
│
├── fleet/
│   ├── __init__.py
│   ├── __main__.py
│   ├── engine.py
│   ├── model.py
│   ├── navigation.py
│   ├── scenario.py
│   ├── services.py
│   └── menu.py
│
├── scenarios/
│   ├── demo.json
│   ├── boundary.json
│   ├── deadlock.json
│   ├── faults.json
│   ├── invalid.json
│   ├── preference.json
│   └── delayed_orders.json
│
├── tests/
│   ├── test_fleet.py
│   ├── test_extra.py
│   ├── test_regressions.py
│   ├── test_review.py
│   └── test_interactive_menu.py
│
├── diagrams/
├── evidence/
│
├── tools/
│   ├── branch_audit.py
│   ├── build_uml.py
│   ├── coverage_summary.py
│   └── route_benchmark.py
│
├── README.md
├── ALIGNMENT.md
├── coverage.json
├── sample.log
├── submission-demo.log
├── test-results.txt
└── .gitignore
```

## 7. Installation and Setup

Open the project folder using Visual Studio Code.

Ensure that Python 3.11 or later is installed.

Check the Python version:

```powershell
python --version
```

Install the optional coverage testing package:

```powershell
python -m pip install coverage
```

All commands should be executed from the project root
directory.

## 8. Running the Simulation

### 8.1 Normal Command-Line Execution

```powershell
python -m fleet scenarios/demo.json --seed 7
```

The simulation runs automatically without requiring
user interaction.

### 8.2 Interactive Mode

```powershell
python -m fleet --interactive
```

The interactive menu allows users to select scenarios
and configure the simulation seed.

### 8.3 Save Simulation Logs

```powershell
python -m fleet scenarios/demo.json --seed 7 --log demo-run.log
```

The log file contains tick-stamped simulation events
and the final performance summary.

Use a new filename when exporting a log because the
application protects existing log files from overwriting.

## 9. Sample Scenarios

| Scenario File | Purpose |
|---|---|
| demo.json | Normal warehouse operation and deliveries |
| boundary.json | Battery charging and boundary conditions |
| deadlock.json | Deadlock detection and recovery |
| faults.json | Robot fault handling and order reassignment |
| invalid.json | Invalid scenario validation |
| preference.json | Personalised robot assignment |
| delayed_orders.json | Delayed order release and unfinished order accounting |

## 10. Manual Simulation Testing

### 10.1 Normal Deliveries

```powershell
python -m fleet scenarios/demo.json --seed 7
```

Expected result: Three successful order deliveries.

### 10.2 Fault Recovery

```powershell
python -m fleet scenarios/faults.json --seed 7
```

Expected result: Robot faults are recorded and unfinished
orders are returned to the queue when required.

### 10.3 Deadlock Recovery

```powershell
python -m fleet scenarios/deadlock.json --seed 7
```

Expected result: Two successful deliveries and three
deadlock resolutions.

### 10.4 Battery Charging

```powershell
python -m fleet scenarios/boundary.json --seed 7
```

Expected result: Successful robot battery charging
at simulation tick 5.

### 10.5 Invalid Scenario Validation

```powershell
python -m fleet scenarios/invalid.json --seed 7
```

Expected result: A meaningful validation error
and exit code 2.

### 10.6 Personalised Robot Testing

```powershell
python -m fleet scenarios/preference.json --seed 7
```

Expected result: The personalised robot V1 is selected
using the preferred-customer tie-breaking rule.

### 10.7 Delayed Orders

```powershell
python -m fleet scenarios/delayed_orders.json --seed 7
```

Expected result: One delivered order and one unfinished
order using the delayed-order test configuration.

## 11. Automated Testing

The automated test suite uses Python's unittest framework.

Run all automated tests:

```powershell
python -m unittest discover -s tests -v
```

The test suite contains 47 tests covering:

- Robot constructor validation.
- Immutable warehouse coordinates.
- Grid and scenario validation.
- Duplicate JSON fields.
- Robot movement restrictions.
- Command-line argument validation.
- Interactive menu operation.
- Battery charging and fault recovery.
- Order queue management.
- A* route planning.
- Collision prevention.
- Deadlock recovery.
- Robot assignment strategies.
- Delayed order release.
- Deterministic simulation execution.
- Statistics and event logging.
- Branch coverage calculation.

All 47 tests are expected to pass when the complete
scenario files are available.

## 12. Code Coverage Testing

Code coverage testing was performed using coverage.py
to evaluate the effectiveness of the automated test suite
and identify untested statements and branches.

Run branch-enabled coverage testing:

```powershell
python -m coverage run --branch --source=fleet -m unittest discover -s tests -v
```

Display the coverage report:

```powershell
python -m coverage report -m
```

Generate a JSON coverage report:

```powershell
python -m coverage json -o coverage.json
```

Generate an HTML coverage report:

```powershell
python -m coverage html
```

Calculate the branch coverage percentage separately:

```powershell
python tools/coverage_summary.py
```

### 12.1 Automated Testing Results

| Metric | Result |
|---|---:|
| Total automated tests | 47 |
| Tests passed | 47 |
| Tests failed | 0 |
| Test errors | 0 |
| Test success rate | 100% |
| Recorded execution time | 3.730 seconds |

### 12.2 Code Coverage Results

| Metric | Result |
|---|---:|
| Total statements | 697 |
| Covered statements | 533 |
| Missing statements | 164 |
| Total branches | 218 |
| Covered branches | 140 |
| Missing branches | 78 |
| Partially covered branches | 26 |
| Statement coverage | 76.47% |
| Branch coverage | 64.22% |
| Combined coverage | 73.55% |

### 12.3 Module Coverage Results

| Module | Combined Coverage |
|---|---:|
| __init__.py | 100% |
| __main__.py | 0% |
| engine.py | 74% |
| menu.py | 0% |
| model.py | 96% |
| navigation.py | 77% |
| scenario.py | 99% |
| services.py | 90% |
| **Overall coverage (rounded)** | **74%** |

### 12.4 Coverage Measurement

Statement coverage measures the proportion of executable
statements executed during automated testing.

Branch coverage measures the proportion of control-flow
branches executed during automated testing.

Combined coverage considers both executable statements
and branches.

The updated automated test suite successfully passed all
47 tests without failures or errors. The simulation achieved
76.47% statement coverage, 64.22% branch coverage and
73.55% combined coverage.

Although the command-line and interactive menu tests passed,
their subprocess execution was not captured by the current
coverage measurement. Further testing and subprocess coverage
configuration could improve the overall coverage results.

These results provide reproducible evidence of software
testing and quality assurance.

## 13. Determinism Testing

The engine uses a specified random seed, stable execution
ordering and tick-based logging to support reproducibility.

Run the same scenario twice using the same seed:

```powershell
python -m fleet scenarios/faults.json --seed 7 --log run1.log
python -m fleet scenarios/faults.json --seed 7 --log run2.log
```

Compare the SHA-256 hashes using PowerShell:

```powershell
Get-FileHash run1.log -Algorithm SHA256
Get-FileHash run2.log -Algorithm SHA256
```

Identical hashes demonstrate that both execution logs
are byte-identical for the tested scenario and seed.

Changing the seed may produce different fault events
and delivery outcomes.

```powershell
python -m fleet scenarios/faults.json --seed 8
```

## 14. Route Planner Benchmark

The system implements iterative A* and recursive
depth-first search (DFS).

Run the route-planning benchmark:

```powershell
python tools/route_benchmark.py
```

The benchmark compares route correctness, execution
time and recursion-depth limitations.

Iterative A* is used by the simulation engine because
it finds shortest static routes on unit-cost grids
and avoids Python's recursion-depth restriction.

## 15. Object-Oriented Design Principles

### Encapsulation

Robot attributes are managed using protected fields,
read-only properties and controlled methods.

### Inheritance

Different robot types inherit common functionality
from the abstract Robot class.

### Polymorphism

Each robot implements its own package-handling
and movement restrictions.

### Abstraction

Abstract base classes provide common contracts for
robots, pathfinders and assignment strategies.

### Design Patterns

The application uses the following design approaches:

- Factory Pattern: RobotFactory creates robot objects.
- Strategy Pattern: Assignment and navigation contracts
  separate algorithm choices from their callers.
- Coordinator approach: MovementCoordinator manages safe
  movement and prevents conflicting cell reservations.

## 16. UML Diagrams

The diagrams directory contains:

- UML Class Diagram.
- UML State Machine Diagram.
- UML Sequence Diagram.
- Domain Model Diagram.
- Service and Navigation Model Diagram.

These diagrams illustrate the system architecture,
class relationships, robot lifecycle and movement
coordination process.

## 17. Testing and Execution Evidence

The evidence directory includes:

- Normal simulation execution logs.
- Boundary-condition testing logs.
- Deadlock recovery evidence.
- Fault recovery logs.
- Invalid input validation evidence.
- Personalised robot testing logs.
- Determinism SHA-256 hashes.
- Route-planning benchmark results.
- Automated test results.

Testing evidence should be regenerated after changes
to the implementation or test suite.

## 18. Version Control

Git is used to track project development, implementation
changes, documentation improvements and automated tests.

View the commit history:

```powershell
git log --oneline
```

Check the number of commits:

```powershell
git rev-list --count HEAD
```

Check the working directory:

```powershell
git status
```

The updated repository contains 15 recorded commits
at the time of review.

## 19. Current Limitations

- Local deadlock recovery cannot guarantee resolution
  in every possible warehouse layout.
- Charging-dock contention may prevent a low-battery
  robot from accessing an occupied charging dock.
- Static route planning may require replanning when
  other robots block the intended route.
- Python's protected attribute naming convention does
  not provide strict access control.

Future improvements could include dynamic charging-dock
allocation, multi-agent route planning, stronger state
protection and additional automated tests.

## 20. Conclusion

The LogiTech Warehouse Fleet Simulation Engine demonstrates
the practical application of object-oriented programming
principles in a warehouse management environment.

Its modular architecture, deterministic execution,
automated testing, route planning and robot coordination
provide a maintainable and extensible simulation system.

## 21. Author

Vaishnavi Murugananthan

MSc Computer Science

University College Birmingham

Module 2219 - Object-Oriented Programming for
Software Development

Academic Year: 2026/2027

## 22. Academic Purpose

This project was developed for academic assessment
at University College Birmingham.