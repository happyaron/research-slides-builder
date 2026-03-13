from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.project_state import load_mutable_project, persist_workflow, record_qa_result


def parse_slide_id(slide_name: str) -> int:
    if not slide_name.startswith("slide-"):
        raise ValueError("slide name must look like slide-N")
    return int(slide_name.split("-", 1)[1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Record QA results and advance workflow state")
    parser.add_argument("project_path", help="Path to the project folder")
    parser.add_argument("slide_name", help="Slide name, e.g. slide-5")
    parser.add_argument("qa_report", help="Path to the QA report relative to the project")
    parser.add_argument("--preview-pdf", help="Preview PDF path relative to the project")
    parser.add_argument("--preview-image", action="append", dest="preview_images", default=[], help="Preview image path relative to the project; repeatable")
    parser.add_argument("--passed", action="store_true", help="Mark QA as passed and advance to confirm_commit")
    args = parser.parse_args()

    slide_id = parse_slide_id(args.slide_name)
    try:
        result = load_mutable_project(args.project_path, mode="general")
    except ValueError as exc:
        print(f"BLOCKER: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    workflow = cast(dict[str, object], result["workflow"])

    record_qa_result(
        workflow,
        slide_id,
        qa_report=args.qa_report,
        preview_pdf=args.preview_pdf,
        preview_images=args.preview_images,
        passed=args.passed,
    )
    persist_workflow(args.project_path, workflow)
    status = "passed" if args.passed else "needs follow-up"
    print(f"Recorded QA for slide {slide_id}: {status}")


if __name__ == "__main__":
    main()
