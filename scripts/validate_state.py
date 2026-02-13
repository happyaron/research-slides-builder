"""Schema validation for state.json and decisions.json.

Validates structure and types on read. Uses warnings by default
(not errors) to avoid blocking the LLM when it writes slightly
non-conformant state.
"""

import json
import sys
from pathlib import Path
from typing import Any


_SLIDE_PHASES = frozenset({
    "research", "propose", "discuss", "generate",
    "render", "qa", "confirm", "committed",
    "revise",
})

_LANGUAGES = frozenset({"zh-CN", "en"})

_AUDIENCES = frozenset({
    "internal_technical", "external_technical",
    "executive", "general",
})

_STATUSES = frozenset({
    "initialized", "outline_confirmed", "in_progress",
    "compiling", "complete",
})


def _check(obj: dict, key: str, expected_type: type, required: bool = True) -> list[str]:
    warnings: list[str] = []
    if key not in obj:
        if required:
            warnings.append(f"Missing required field: '{key}'")
        return warnings
    val = obj[key]
    if val is not None and not isinstance(val, expected_type):
        warnings.append(
            f"Field '{key}' should be {expected_type.__name__}, got {type(val).__name__}"
        )
    return warnings


def _check_enum(obj: dict, key: str, allowed: frozenset[str]) -> list[str]:
    val = obj.get(key)
    if val is not None and val not in allowed:
        return [f"Field '{key}' value '{val}' not in {sorted(allowed)}"]
    return []


def validate_state(state: dict[str, Any]) -> list[str]:
    warnings: list[str] = []

    warnings += _check(state, "title", str)
    warnings += _check(state, "created", str)
    warnings += _check(state, "language", str)
    warnings += _check_enum(state, "language", _LANGUAGES)
    warnings += _check(state, "audience", str, required=False)
    warnings += _check_enum(state, "audience", _AUDIENCES)
    warnings += _check(state, "status", str, required=False)
    warnings += _check_enum(state, "status", _STATUSES)
    warnings += _check(state, "outline", list)
    warnings += _check(state, "confirmed_slides", list)
    warnings += _check(state, "current_slide", int)
    warnings += _check(state, "template", str, required=False)
    warnings += _check(state, "template_layouts", dict, required=False)

    theme = state.get("theme")
    if theme is not None:
        if not isinstance(theme, dict):
            warnings.append("Field 'theme' should be a dict")
        else:
            for font_key in ("headerFont", "bodyFont"):
                if font_key not in theme:
                    warnings.append(f"theme.{font_key} is missing")

    for i, slide in enumerate(state.get("confirmed_slides", [])):
        if not isinstance(slide, dict):
            warnings.append(f"confirmed_slides[{i}] should be a dict")
            continue
        if "id" not in slide:
            warnings.append(f"confirmed_slides[{i}] missing 'id'")
        if "title" not in slide:
            warnings.append(f"confirmed_slides[{i}] missing 'title'")

    wip = state.get("wip")
    if wip is not None:
        if not isinstance(wip, dict):
            warnings.append("Field 'wip' should be a dict or null")
        else:
            warnings += _check(wip, "slide_id", int)
            warnings += _check(wip, "phase", str)
            warnings += _check_enum(wip, "phase", _SLIDE_PHASES)

    return warnings


def validate_decisions(decisions: dict[str, Any]) -> list[str]:
    warnings: list[str] = []

    if "global" not in decisions:
        warnings.append("Missing required field: 'global'")
    elif not isinstance(decisions["global"], list):
        warnings.append("Field 'global' should be a list")
    else:
        for i, entry in enumerate(decisions["global"]):
            if not isinstance(entry, dict):
                warnings.append(f"global[{i}] should be a dict")
            elif "decision" not in entry:
                warnings.append(f"global[{i}] missing 'decision' field")

    if "slide_specific" not in decisions:
        warnings.append("Missing required field: 'slide_specific'")
    elif not isinstance(decisions["slide_specific"], dict):
        warnings.append("Field 'slide_specific' should be a dict")

    return warnings


def validate_project(project_path: str | Path) -> dict[str, list[str]]:
    project_dir = Path(project_path)
    results: dict[str, list[str]] = {}

    state_file = project_dir / "state.json"
    if state_file.exists():
        with open(state_file) as f:
            state = json.load(f)
        results["state.json"] = validate_state(state)
    else:
        results["state.json"] = ["File not found"]

    decisions_file = project_dir / "decisions.json"
    if decisions_file.exists():
        with open(decisions_file) as f:
            decisions = json.load(f)
        results["decisions.json"] = validate_decisions(decisions)
    else:
        results["decisions.json"] = ["File not found (optional)"]

    return results


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 validate_state.py <project-path>", file=sys.stderr)
        sys.exit(1)

    project_path = Path(sys.argv[1])
    results = validate_project(project_path)

    has_warnings = False
    for filename, warnings in results.items():
        if warnings:
            has_warnings = True
            print(f"\n{filename}:")
            for w in warnings:
                print(f"  ⚠  {w}")
        else:
            print(f"\n{filename}: ✓ valid")

    if not has_warnings:
        print("\n✓ All files valid")


if __name__ == "__main__":
    main()
