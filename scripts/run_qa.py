from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.project_state import get_workflow_artifacts, load_mutable_project, persist_workflow, record_qa_result


def parse_slide_id(slide_name: str) -> int:
    if not slide_name.startswith("slide-"):
        raise ValueError("slide name must look like slide-N")
    return int(slide_name.split("-", 1)[1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a simple QA report from current workflow artifacts")
    parser.add_argument("project_path", help="Path to the project folder")
    parser.add_argument("slide_name", help="Slide name, e.g. slide-5")
    parser.add_argument("--preview-pdf", help="Preview PDF path relative to the project")
    parser.add_argument("--preview-image", action="append", dest="preview_images", default=[], help="Preview image path relative to the project; repeatable")
    parser.add_argument("--check", action="append", dest="checks", default=[], help="QA checklist note; repeatable")
    parser.add_argument("--note", action="append", dest="notes", default=[], help="QA note; repeatable")
    parser.add_argument("--fail", action="store_true", help="Mark QA as failed instead of passed")
    args = parser.parse_args()

    slide_id = parse_slide_id(args.slide_name)
    try:
        result = load_mutable_project(args.project_path, mode="general")
    except ValueError as exc:
        print(f"BLOCKER: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    workflow = cast(dict[str, object], result["workflow"])
    artifacts = get_workflow_artifacts(workflow, slide_id)
    rendered = artifacts.get("rendered_pptx")
    if not isinstance(rendered, str):
        raise ValueError(f"slide {slide_id} has no rendered_pptx in workflow artifacts")

    qa_dir = Path(args.project_path) / "output" / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    qa_report_rel = str(Path("output") / "qa" / f"slide-{slide_id}.json")
    qa_report_abs = Path(args.project_path) / qa_report_rel
    passed = not args.fail
    payload = {
        "slide_id": slide_id,
        "rendered_pptx": rendered,
        "status": "pass" if passed else "fail",
        "checks": args.checks,
        "notes": args.notes,
        "preview_pdf": args.preview_pdf,
        "preview_images": args.preview_images,
    }
    qa_report_abs.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    record_qa_result(
        workflow,
        slide_id,
        qa_report=qa_report_rel,
        preview_pdf=args.preview_pdf,
        preview_images=args.preview_images,
        passed=passed,
    )
    persist_workflow(args.project_path, workflow)
    print(f"Generated QA report for slide {slide_id}: {qa_report_rel}")


if __name__ == "__main__":
    main()
