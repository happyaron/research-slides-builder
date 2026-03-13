from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.project_state import commit_confirmed_slide, persist_state, persist_workflow, prepare_project


def parse_slide_id(slide_name: str) -> int:
    if not slide_name.startswith("slide-"):
        raise ValueError("slide name must look like slide-N")
    return int(slide_name.split("-", 1)[1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Confirm a QA-passed slide and commit it into state.json")
    parser.add_argument("project_path", help="Path to the project folder")
    parser.add_argument("slide_name", help="Slide name, e.g. slide-5")
    parser.add_argument("title", help="Committed slide title")
    parser.add_argument("summary", help="Committed slide summary")
    parser.add_argument("--type", default="content", dest="slide_type", help="Committed slide type")
    parser.add_argument("--source", action="append", dest="sources", default=[], help="Source reference; repeatable")
    parser.add_argument("--research-file", help="Research file path relative to the project")
    args = parser.parse_args()

    slide_id = parse_slide_id(args.slide_name)
    result = prepare_project(args.project_path, mode="general")
    blockers = cast(list[dict[str, str]], result.get("blockers") or [])
    if blockers:
        for entry in blockers:
            print(f"BLOCKER: [{entry['code']}] {entry['message']}", file=sys.stderr)
            if entry.get("action"):
                print(f"  Action: {entry['action']}", file=sys.stderr)
        raise SystemExit(1)

    state = cast(dict[str, object], result["state"])
    workflow = cast(dict[str, object], result["workflow"])

    confirmed_at = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        commit_confirmed_slide(
            args.project_path,
            state,
            workflow,
            slide_id,
            title=args.title,
            slide_type=args.slide_type,
            summary=args.summary,
            sources=args.sources,
            research_file=args.research_file,
            confirmed_at=confirmed_at,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    persist_state(args.project_path, state)
    persist_workflow(args.project_path, workflow)
    print(f"Committed slide {slide_id}: {args.title}")


if __name__ == "__main__":
    main()
