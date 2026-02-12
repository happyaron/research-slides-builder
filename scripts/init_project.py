#!/usr/bin/env python3
"""Initialize a research slides project with state management."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path


def discover_template_layouts(template_path):
    """Discover layout names for state.json (informational/display only).

    Returns layout NAMES as strings for JSON serialization.
    The runtime version in compile_deck.py returns live layout objects.
    """
    try:
        from pptx import Presentation
    except ImportError:
        print("Warning: python-pptx not installed. Template layout discovery skipped.")
        return None
    
    prs = Presentation(str(template_path))
    
    layout_map: dict[str, str | None] = {
        "cover": None,
        "section": None,
        "content": None,
        "blank": None,
        "title_only": None,
        "ending": None,
    }
    
    ROLE_KEYWORDS = {
        "cover": ["探索", "智能", "创新", "攀登"],
        "section": ["章节"],
        "content": ["标题和内容", "Title and Content"],
        "blank": ["空白", "Blank"],
        "title_only": ["仅标题", "Title Only"],
        "ending": ["结束", "End Page", "Ending", "Thank You"],
    }
    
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
    (project_dir / "research").mkdir(exist_ok=True)
    (project_dir / "research" / "sources").mkdir(exist_ok=True)
    
    state_file = project_dir / "state.json"
    
    template_path = Path.cwd() / "template.pptx"
    template_layouts = None
    template_value = None
    
    if template_path.exists():
        print(f"Found template.pptx at: {template_path}")
        template_value = str(template_path)
        template_layouts = discover_template_layouts(template_path)
        if template_layouts:
            print(f"  Discovered layouts: {json.dumps(template_layouts, ensure_ascii=False)}")
    
    # Initial state structure
    state = {
        "title": title,
        "created": datetime.now().strftime("%Y-%m-%d"),
        "last_modified": datetime.now().isoformat(),
        "language": "zh-CN",
        "audience": "internal_technical",
        "template": template_value,
        "template_layouts": template_layouts,
        "theme": {
            "palette": ["1E2761", "CADCFC", "FFFFFF"],
            "headerFont": "Microsoft YaHei",
            "bodyFont": "Microsoft YaHei",
            "codeFont": "Consolas"
        },
        "outline": [],
        "confirmed_slides": [],
        "research": {},
        "current_slide": 0,
        "wip": None,
        "status": "initialized"
    }
    
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
    
    # Initialize decisions log
    decisions_file = project_dir / "decisions.json"
    decisions = {
        "global": [],
        "slide_specific": {}
    }
    
    with open(decisions_file, "w") as f:
        json.dump(decisions, f, indent=2)
    
    print(f"Project initialized at: {project_dir}")
    print(f"  - state.json: {state_file}")
    print(f"  - decisions.json: {decisions_file}")
    print(f"  - slides/: Individual slide scripts")
    print(f"  - research/: Research notes and sources")
    print(f"  - output/: Rendered previews and final deck")
    print()
    print("Default settings:")
    print("  - Language: 简体中文 (zh-CN)")
    print("  - Audience: Internal technical experts")
    print("  - Font: Microsoft YaHei (fallback: Noto Sans CJK SC)")
    if template_value:
        print(f"  - Template: {template_value}")
        if template_layouts:
            print(f"  - Cover layout: {template_layouts.get('cover', 'N/A')}")
            print(f"  - Content layout: {template_layouts.get('blank', 'N/A')} (blank)")
            print(f"  - Ending layout: {template_layouts.get('ending', 'N/A')}")
    print()
    print("Next steps:")
    print("  1. Confirm language preference with user")
    if template_value:
        print("  2. Confirm template usage with user")
    else:
        print("  2. Check for template.pptx in working directory")
    print("  3. Discuss outline with user")
    print("  4. For each slide: Research -> Propose -> Discuss -> Generate -> Confirm")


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
    
    init_project(args.title, args.path)


if __name__ == "__main__":
    main()
