"""Print branch coverage totals from a JSON report."""

import argparse
import json
from pathlib import Path


def summarize(totals):
    total = totals["num_branches"]
    covered = totals["covered_branches"]

    return {
        "total": total,
        "covered": covered,
        "missing": totals["missing_branches"],
        "partial": totals["num_partial_branches"],
        "branch_percent": (
            100 * covered / total if total else None
        ),
        "combined_percent": totals["percent_covered"]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "report",
        nargs="?",
        type=Path,
        default=Path("coverage.json")
    )

    args = parser.parse_args()

    try:
        data = json.loads(
            args.report.read_text(encoding="utf-8")
        )

        result = summarize(data["totals"])

    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(
            2, f"Unable to read branch coverage report: {error}\n"
        )

    print(f"Total branches: {result['total']}")
    print(f"Covered branches: {result['covered']}")
    print(f"Missing branches: {result['missing']}")
    print(f"Partial branches: {result['partial']}")

    branch = result["branch_percent"]

    print(
        "Branch coverage: "
        + ("n/a" if branch is None else f"{branch:.2f}%")
    )

    print(
        f"Combined coverage: {result['combined_percent']:.2f}%"
    )


if __name__ == "__main__":
    main()