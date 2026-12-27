## Manual Simulation Testing

Manual testing verifies the main operational features
of the warehouse fleet simulation.

### Normal Deliveries

```powershell
python -m fleet scenarios/demo.json --seed 7
```

Expected result: Successful delivery of three orders.

### Fault Recovery

```powershell
python -m fleet scenarios/faults.json --seed 7
```

Expected result: Fault events and recovery behaviour.

### Deadlock Recovery

```powershell
python -m fleet scenarios/deadlock.json --seed 7
```

Expected result: Deadlock detection and resolution.

### Battery Charging

```powershell
python -m fleet scenarios/boundary.json --seed 7
```

Expected result: Successful robot battery charging.

### Invalid Scenario Validation

```powershell
python -m fleet scenarios/invalid.json --seed 7
```

Expected result: Scenario validation error.

### Delayed Orders

```powershell
python -m fleet scenarios/delayed_orders.json --seed 7
```

Expected result: One delivered order and one
unfinished order.

### Automated Regression Testing

```powershell
python -m unittest discover -s tests -v
```

Record the actual test results, execution logs
and screenshots as submission evidence.