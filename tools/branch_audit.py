"""Measure conditional bytecode branch outcomes in core modules, CPython 3.12 (monitoring API).

This is a standard-library diagnostic, not coverage.py line-arc coverage.
It counts taken/fall-through outcomes of conditional jumps and FOR_ITER.
Runs the unit suite in-process and executes each CLI scenario in-process as
well, since child process traces do not propagate. Excludes menu and __init__.
"""
import dis
import io
import json
from pathlib import Path
import sys
import types
import unittest
from contextlib import redirect_stdout, redirect_stderr
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
files = sorted(p for p in (ROOT / "fleet").glob("*.py")
               if p.name not in {"menu.py", "__init__.py"})
# Index code with filename, definition line, qualified name and jump offset.
def code_key(code):
    return (str(Path(code.co_filename).resolve()), code.co_firstlineno, code.co_qualname)
opportunities = {}
def index(code):
    instructions = list(dis.get_instructions(code))
    for i, inst in enumerate(instructions[:-1]):
        if ("JUMP" in inst.opname and "IF" in inst.opname) or inst.opname == "FOR_ITER":
            opportunities[(code_key(code), inst.offset)] = {
                inst.argval, instructions[i+1].offset}
    for obj in code.co_consts:
        if isinstance(obj, types.CodeType):
            index(obj)
for path in files:
    index(compile(path.read_text(), str(path), "exec"))
paths = {str(p.resolve()) for p in files}
seen = set()
# CPython 3.12 monitoring reports the branch instruction and actual target.
def branch(code, offset, destination):
    if code.co_filename not in paths:
        return
    key = (code_key(code), offset)
    if key in opportunities:
        targets = opportunities[key]
        if destination in targets:
            seen.add((key, destination))
        else:
            # FOR_ITER exhaustion skips END_FOR on 3.12. Treat this as the
            # taken branch (jump target), not the loop-body fall-through.
            if len(targets) == 2:
                instructions = list(dis.get_instructions(code))
                inst = next(i for i in instructions if i.offset == offset)
                if inst.opname == "FOR_ITER":
                    seen.add((key, inst.argval))
tool_id = 4
sys.monitoring.use_tool_id(tool_id, "fleet-branch-audit")
sys.monitoring.register_callback(tool_id, sys.monitoring.events.BRANCH, branch)
sys.monitoring.set_events(tool_id, sys.monitoring.events.BRANCH)
try:
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    results = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if not results.wasSuccessful():
        raise RuntimeError("Tests failed during audit")
    from fleet.__main__ import main
    cases = [[str(p), "--seed", "7"] for p in sorted((ROOT / "scenarios").glob("*.json"))]
    cases.extend([[], ["--seed","7"], ["missing.json","--seed","7"]])
    # Avoid the optional interactive menu; direct scenario mode only.
    with TemporaryDirectory() as tmp:
        export = str(Path(tmp) / "new.log")
        cases.extend([[str(ROOT/"scenarios/demo.json"), "--seed","7","--log",export]]*2)
        for args in cases:
            if not args:
                continue
            sys.argv = ["fleet", *args]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                try:
                    main()
                except SystemExit:
                    pass
finally:
    sys.monitoring.set_events(tool_id, 0)
    sys.monitoring.free_tool_id(tool_id)

report = {}
for p in files:
    filename = str(p.resolve())
    possible = sum(len(targets) for (key, _), targets in opportunities.items() if key[0] == filename)
    executed = sum(1 for ((key, _), _) in seen if key[0] == filename)
    report[p.name] = [executed, possible, round(100 * executed / possible, 1) if possible else None]
covered = sum(r[0] for r in report.values())
total = sum(r[1] for r in report.values())
report["TOTAL"] = [covered,total,round(100*covered/total,1)]
print(json.dumps(report, indent=2))
