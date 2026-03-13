#!/usr/bin/env python3
"""Initialize a research slides project with state management."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.layout_keywords import ROLE_KEYWORDS


def discover_template_layouts(template_path: Path) -> dict[str, str | None] | None:
    try:
        from pptx import Presentation
    except ImportError:
        print("Warning: python-pptx not installed. Template layout discovery skipped.")
        return None

    prs = Presentation(str(template_path))

    layout_map: dict[str, str | None] = {role: None for role in ROLE_KEYWORDS}

    for master in prs.slide_masters:
        for layout in master.slide_layouts:
            name = layout.name
            for role, keywords in ROLE_KEYWORDS.items():
                if any(kw in name for kw in keywords):
                    if layout_map.get(role) is None:
                        layout_map[role] = name

    return {k: v for k, v in layout_map.items() if v is not None}


def init_project(title: str, project_path: str) -> None:
    """Create project folder structure and initial state.json."""
    project_dir = Path(project_path)

    # Create directory structure
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "slides").mkdir(exist_ok=True)
    (project_dir / "output").mkdir(exist_ok=True)
    (project_dir / "output" / "qa").mkdir(exist_ok=True)
    (project_dir / "research").mkdir(exist_ok=True)
    (project_dir / "research" / "sources").mkdir(exist_ok=True)

    state_file = project_dir / "state.json"

    template_path = project_dir / "template.pptx"
    detected_template_layouts = None

    if template_path.exists():
        print(f"Found template.pptx at: {template_path}")
        detected_template_layouts = discover_template_layouts(template_path)
        if detected_template_layouts:
            print(f"  Candidate layouts: {json.dumps(detected_template_layouts, ensure_ascii=False)}")

    # Initial state structure
    state = {
        "version": 2,
        "title": title,
        "created": datetime.now().strftime("%Y-%m-%d"),
        "last_modified": datetime.now().isoformat(timespec="seconds") + "Z",
        "language": "zh-CN",
        "audience": "internal_technical",
        "status": "initialized",
        "current_slide": 0,
        "ending_mode": "none",
        "template": {
            "enabled": False,
            "path": None,
            "profile": "generic",
            "layouts": None,
            "layout_status": "unresolved",
        },
        "theme": {
            "palette": ["1E2761", "CADCFC", "FFFFFF"],
            "headerFont": "Microsoft YaHei",
            "bodyFont": "Microsoft YaHei",
            "codeFont": "Consolas"
        },
        "outline": [],
        "confirmed_slides": [],
    }

    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

    # Initialize decisions log
    decisions_file = project_dir / "decisions.json"
    decisions = {
        "global": [],
        "slide_specific": {}
    }

    with open(decisions_file, "w", encoding="utf-8") as f:
        json.dump(decisions, f, indent=2)

    workflow_file = project_dir / "workflow.json"
    workflow = {
        "version": 1,
        "current_slide_id": 0,
        "resume": {
            "source": "todo",
            "todo_id": "",
            "message": "Start by confirming language, audience, and outline."
        },
        "wip": None,
        "todos": [],
        "delegations": [],
        "artifacts": {},
        "history": []
    }

    with open(workflow_file, "w", encoding="utf-8") as f:
        json.dump(workflow, f, indent=2)

    print(f"Project initialized at: {project_dir}")
    print(f"  - state.json: {state_file}")
    print(f"  - decisions.json: {decisions_file}")
    print(f"  - workflow.json: {workflow_file}")
    print(f"  - slides/: Individual slide scripts")
    print(f"  - research/: Research notes and sources")
    print(f"  - output/: Rendered previews and final deck")
    print()
    print("Default settings:")
    print("  - Language: 简体中文 (zh-CN)")
    print("  - Audience: Internal technical experts")
    print("  - Font: Microsoft YaHei (fallback: Noto Sans CJK SC)")
    print()
    if template_path.exists():
        print("Template detection:")
        print(f"  - Candidate template found: {template_path}")
        if detected_template_layouts:
            print(f"  - Candidate cover layout: {detected_template_layouts.get('cover', 'N/A')}")
            print(f"  - Candidate blank layout: {detected_template_layouts.get('blank', 'N/A')}")
            print(f"  - Candidate ending layout: {detected_template_layouts.get('ending', 'N/A')}")
        print("  - Template mode is NOT enabled yet; confirm with the user before selecting it.")
        print()
    print("Next steps:")
    print("  1. Confirm language preference with user")
    if template_path.exists():
        print("  2. Confirm template usage with user")
    else:
        print("  2. Check for template.pptx in the project directory")
    print("  3. Discuss outline with user")
    print("  4. For each slide: Research -> Propose -> Discuss -> Generate -> Render -> QA -> Confirm")


def main():
    parser = argparse.ArgumentParser(
        description="Initialize a research slides project"
    )
    parser.add_argument("title", help="Project/presentation title")
    parser.add_argument("path", help="Path to project folder")
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Overwrite existing state.json"
    )
    
    args = parser.parse_args()

    project_dir = Path(args.path)
    state_file = project_dir / "state.json"

    if state_file.exists() and not args.force:
        print(f"Error: state.json already exists at {state_file}")
        print("Use --force to overwrite")
        return

    if args.force and state_file.exists():
        state_file.unlink()
        decisions_file = project_dir / "decisions.json"
        if decisions_file.exists():
            decisions_file.unlink()
        workflow_file = project_dir / "workflow.json"
        if workflow_file.exists():
            workflow_file.unlink()

    init_project(args.title, args.path)


if __name__ == "__main__":
    main()
