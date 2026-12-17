
# LogiTech Warehouse Fleet Simulation Engine

## Development Environment

- Python version: 3.12.10
- IDE: Visual Studio Code
- Testing framework: unittest
- Coverage tool: coverage.py
- Version control: Git and GitHub

## Running the Simulation

    python -m fleet scenarios/demo.json --seed 7

## Interactive Mode

    python -m fleet --interactive

## Automated Testing

    python -m unittest discover -s tests -v

## Coverage Testing

    python -m coverage run --branch --source=fleet -m unittest discover -s tests -v

    python -m coverage report -m

## Detailed Coverage Reports

Generate the JSON report:

    python -m coverage json -o coverage.json

Generate the HTML report:

    python -m coverage html

## Route Planner Benchmark

    python tools/route_benchmark.py

## Test Results

- Total tests: 21
- Passed: 21
- Failed: 0
- Execution time: 2.080 seconds
- Total branches: 208
- Covered branches: 127
- Missing branches: 81
- Partially covered branches: 27
- Branch coverage: 61.06%
- Combined coverage: 71%

## Sample Scenarios

- demo.json - Normal warehouse operation
- boundary.json - Boundary conditions
- deadlock.json - Deadlock recovery
- faults.json - Robot fault handling
- invalid.json - Invalid input validation
- preference.json - Personalised robot assignment
