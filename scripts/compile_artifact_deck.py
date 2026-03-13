#!/usr/bin/env python3

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.compile_deck import merge_slide_content
from scripts.project_state import prepare_project


def blank_layout(prs: Any):
    return min(prs.slide_layouts, key=lambda layout: len(list(layout.placeholders)))


def add_generated_ending(prs: Any, title_font: str | None = None) -> None:
    slide = prs.slides.add_slide(blank_layout(prs))
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    shape = slide.shapes.add_textbox(Inches(0), Inches(2.5), Inches(13.33), Inches(1.0))
    paragraph = shape.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = "Thank you."
    run.font.size = Pt(40)
    if title_font:
        run.font.name = title_font
    run.font.bold = True
    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    paragraph.alignment = PP_ALIGN.CENTER


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 compile_artifact_deck.py <project-path>", file=sys.stderr)
        raise SystemExit(1)

    project_path = Path(sys.argv[1])
    result = cast(dict[str, Any], prepare_project(project_path, mode="compile_js"))
    for group in ("notes", "repairs", "warnings"):
        for entry in cast(list[dict[str, str]], result[group]):
            print(f"{entry['severity'].upper()}: [{entry['code']}] {entry['message']}")
    blockers = cast(list[dict[str, str]], result["blockers"])
    if blockers:
        for entry in blockers:
            print(f"BLOCKER: [{entry['code']}] {entry['message']}", file=sys.stderr)
            if "action" in entry:
                print(f"  Action: {entry['action']}", file=sys.stderr)
        raise SystemExit(1)

    state = cast(dict[str, Any], result["state"])
    output_dir = project_path / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "final.pptx"

    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)
    slides = cast(list[dict[str, Any]], result["slides"])
    base_layout = blank_layout(prs)
    for slide_info in slides:
        slide = prs.slides.add_slide(base_layout)
        merge_slide_content(slide, project_path / cast(str, slide_info["rendered_pptx"]))
        print(f"Added slide {slide_info['id']}: {slide_info['title']}")

    if cast(dict[str, Any], result["ending"])["mode"] == "generated":
        theme = cast(dict[str, Any], state.get("theme") or {})
        add_generated_ending(prs, cast(str | None, theme.get("headerFont")))
        print("Added ending slide")

    prs.save(str(output_file))
    total = len(slides) + (1 if cast(dict[str, Any], result["ending"])["mode"] == "generated" else 0)
    print()
    print(f"Compiled {total} slides to: {output_file}")


if __name__ == "__main__":
    main()
