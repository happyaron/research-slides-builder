from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.project_state import prepare_project


def validate_project(project_path: str | Path, mode: str = "general") -> dict[str, object]:
    return prepare_project(project_path, mode=mode)


def print_human(result: dict[str, object]) -> int:
    notes = cast(list[dict[str, str]], result.get("notes") or [])
    warnings = cast(list[dict[str, str]], result.get("warnings") or [])
    blockers = cast(list[dict[str, str]], result.get("blockers") or [])
    repairs = cast(list[dict[str, str]], result.get("repairs") or [])

    for label, entries in (("Notes", notes), ("Repairs", repairs), ("Warnings", warnings), ("Blockers", blockers)):
        if not entries:
            continue
        print(f"\n{label}:")
        for entry in entries:
            code = entry.get("code", "UNKNOWN")
            msg = entry.get("message", "")
            action = entry.get("action")
            print(f"  - [{code}] {msg}")
            if action:
                print(f"    Action: {action}")

    if not notes and not warnings and not blockers and not repairs:
        print("\nNo issues found.")

    return 1 if blockers else 0


def main():
    parser = argparse.ArgumentParser(description="Validate and normalize research slides project state")
    parser.add_argument("project_path", help="Path to the project folder")
    parser.add_argument("--mode", default="general", choices=["general", "compile_js", "compile_py"], help="Validation mode")
    parser.add_argument("--json", action="store_true", help="Emit JSON output for machine consumers")
    args = parser.parse_args()

    result = validate_project(Path(args.project_path), mode=args.mode)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(1 if result.get("blockers") else 0)
    sys.exit(print_human(result))


if __name__ == "__main__":
    main()
