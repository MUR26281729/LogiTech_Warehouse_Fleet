# Reviewed implementation — change and evidence summary

The original supplied ZIP had 13 passing tests. The reviewed version keeps the original CLI and architecture, adds eight targeted regression tests, and passes all 21 tests on CPython 3.12.16.

## Corrected
- Grid constructor defensively snapshots row input; invalid direct grids are rejected.
- Robot rejects charging in the wrong state, seeking charge while unavailable, and repeated faulting in a terminal/unavailable state.
- MovementCoordinator rejects insufficient battery before reserving.
- Both route planners reject inaccessible start and goal cells.
- NearestSuitableStrategy checks static energy for pickup, delivery and a dock route, and the engine recharges idle robots when pending work cannot be safely accepted.
- StatisticsCollector owns duration data instead of the engine storing a direct reference.
- The engine reports unfinished orders explicitly.
- RobotFactory is reused for validation and construction in one scenario.
- Rebuilt UML reflects actual code rather than claiming absent managers/enums as implemented.
- Added real logs, deterministic SHA-256 evidence, a CPython 3.12 conditional-bytecode branch audit and route benchmark.

## Evidence
Demo seed 7: 3 delivered, 0 faults, 0 deadlocks. Corridor: 2 delivered, 3 local cycle resolutions. Preferred-customer scenario: O1 assigned to V1. Fault scenario seed 7: 2 delivered, 11 faults, 1 unfinished; seed 8: 3 delivered, 12 faults. Invalid coordinate: exit 2. Core bytecode audit: 336/430 (78.1%), not conventional coverage.py branch coverage. See evidence/.

## Remaining
Original Git history was not present. The reviewer cannot establish variant development chronology. Genuine Git evidence and institutional AI declaration must be added by the student. The routing strategy cannot promise global deadlock freedom or charging access in infeasible layouts; more extensive tests are required for a production system.
