#!/usr/bin/env python3
"""Initialize a research slides project with state management."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path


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
    
    if state_file.exists():
        print(f"Warning: state.json already exists at {state_file}")
        print("Use --force to overwrite")
        return
    
    # Initial state structure
    state = {
        "title": title,
        "created": datetime.now().strftime("%Y-%m-%d"),
        "last_modified": datetime.now().isoformat(),
        "language": "zh-CN",
        "audience": "internal_technical",
        "template": None,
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
        "status": "initialized"
    }
    
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2)
    
    print(f"Project initialized at: {project_dir}")
    print(f"  - state.json: {state_file}")
    print(f"  - slides/: Individual slide scripts")
    print(f"  - research/: Research notes and sources")
    print(f"  - output/: Rendered previews and final deck")
    print()
    print("Default settings:")
    print("  - Language: 简体中文 (zh-CN)")
    print("  - Audience: Internal technical experts")
    print("  - Font: Microsoft YaHei (fallback: Noto Sans CJK SC)")
    print()
    print("Next steps:")
    print("  1. Confirm language preference with user")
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
    
    init_project(args.title, args.path)


if __name__ == "__main__":
    main()
