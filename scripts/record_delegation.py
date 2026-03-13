from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.project_state import load_mutable_project, persist_workflow, record_delegation


def parse_slide_id(slide_name: str) -> int:
    if not slide_name.startswith("slide-"):
        raise ValueError("slide name must look like slide-N")
    return int(slide_name.split("-", 1)[1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or update a workflow delegation record")
    parser.add_argument("project_path", help="Path to the project folder")
    parser.add_argument("slide_name", help="Slide name, e.g. slide-5")
    parser.add_argument("delegation_id", help="Stable delegation identifier")
    parser.add_argument("kind", help="Delegation kind")
    parser.add_argument("status", help="Delegation status")
    parser.add_argument("agent", help="Agent/category name")
    parser.add_argument("spec_version", type=int, help="Delegated spec version")
    parser.add_argument("spec_snapshot_json", help="Compact JSON spec snapshot")
    parser.add_argument("expected_outputs_json", help="JSON array of expected outputs")
    parser.add_argument("--skill", action="append", dest="skills", default=[], help="Skill used by the delegation; repeatable")
    parser.add_argument("--task-ref", help="Background task id")
    parser.add_argument("--session-ref", help="Subagent session id")
    parser.add_argument("--produced-outputs-json", default="[]", help="JSON array of produced outputs")
    parser.add_argument("--retry-count", type=int, default=0, help="Retry count")
    parser.add_argument("--last-error", help="Last error message")
    args = parser.parse_args()

    slide_id = parse_slide_id(args.slide_name)
    try:
        result = load_mutable_project(args.project_path, mode="general")
    except ValueError as exc:
        print(f"BLOCKER: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    workflow = cast(dict[str, object], result["workflow"])
    spec_snapshot = cast(dict[str, object], json.loads(args.spec_snapshot_json))
    expected_outputs = cast(list[str], json.loads(args.expected_outputs_json))
    produced_outputs = cast(list[str], json.loads(args.produced_outputs_json))

    record_delegation(
        workflow,
        delegation_id=args.delegation_id,
        slide_id=slide_id,
        kind=args.kind,
        status=args.status,
        agent=args.agent,
        skills=args.skills,
        spec_version=args.spec_version,
        spec_snapshot=spec_snapshot,
        expected_outputs=expected_outputs,
        task_ref=args.task_ref,
        session_ref=args.session_ref,
        produced_outputs=produced_outputs,
        retry_count=args.retry_count,
        last_error=args.last_error,
    )
    persist_workflow(args.project_path, workflow)
    print(f"Recorded delegation {args.delegation_id} for slide {slide_id}")


if __name__ == "__main__":
    main()
