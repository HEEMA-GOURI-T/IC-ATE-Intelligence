"""Check the test specification for structural and limit errors."""
import sys
from pathlib import Path
from typing import Any

import yaml

DEFAULT = Path(__file__).parent.parent / "config" / "test_specifications.yaml"


def validate(spec: dict[str, Any]) -> list[str]:
    """Return a list of problems; an empty list means the spec is valid."""
    errors: list[str] = []
    tests = {t["id"]: t for t in spec.get("tests", [])}
    if not tests:
        return ["no tests defined"]
    if len(tests) != len(spec["tests"]):
        errors.append("duplicate test id")
    overrides = spec.get("over_temperature_overrides", {})
    errors += [f"{k}: override for unknown test" for k in overrides if k not in tests]
    for tid, test in tests.items():
        for limits in (test, {**test, **overrides.get(tid, {})}):
            lsl, usl = limits.get("lsl"), limits.get("usl")
            if lsl is None and usl is None:
                errors.append(f"{tid}: no limits")
            elif lsl is not None and usl is not None and lsl >= usl:
                errors.append(f"{tid}: LSL must be below USL")
        if not test.get("unit") or test.get("time_ms", 0) <= 0:
            errors.append(f"{tid}: missing unit or invalid time")
    return errors


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    problems = validate(spec)
    for problem in problems:
        print("ERROR:", problem)
    if not problems:
        total = sum(t["time_ms"] for t in spec["tests"] if t["stage"] == "production")
        print(f"OK: {len(spec['tests'])} tests; production test time {total} ms (assumed)")
    sys.exit(1 if problems else 0)
