## Development Environment

- Python version: 3.12.10
- IDE: Visual Studio Code
- Testing framework: unittest
- Coverage tool: coverage.py

## Running the Simulation

python -m fleet scenarios/demo.json --seed 7

## Interactive Mode

python -m fleet --interactive

## Automated Testing

python -m unittest discover -s tests -v

## Coverage Testing

python -m coverage run --branch --source=fleet -m unittest discover -s tests -v

python -m coverage report -m

## Route Planner Benchmark

python tools/route_benchmark.py

## Test Results

- Total tests: 21
- Passed: 21
- Failed: 0
- Execution time: 2.080 seconds
- Combined coverage: 71%