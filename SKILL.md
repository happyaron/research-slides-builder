---
name: research-slides-builder
description: |
  Iterative research presentation builder with page-by-page co-authoring workflow. Manages state across sessions to avoid context window exhaustion.
  
  USE WHEN:
  - Creating large research presentations (10+ slides)
  - User wants to discuss/refine each slide before moving on
  - Deep research content requiring iterative refinement
  - Multi-session presentation development
  
  TRIGGERS: "research slides", "research presentation", "deep dive slides", "let's work through this presentation page by page", "create slides for my research", "presentation with discussion"
---

# Research Slides Builder

Build large research presentations iteratively with page-by-page discussion. Uses file-based state to preserve context across sessions.

## Quick Reference

| Phase | What Happens |
|-------|--------------|
| **Setup** | Ask language, check for template.pptx, establish audience |
| **Outline** | Establish structure, themes, color palette |
| **Iterate** | Research -> Propose -> Discuss -> Generate -> Confirm (per slide) |
| **Compile** | Merge all slides, run QA |

---

## Delegation Skill Loading (MANDATORY)

When delegating tasks to subagents, selectively include `"research-slides-builder"` based on task type:

| Task Type | load_skills | Reason |
|-----------|-------------|--------|
| **Slide code generation** | `["research-slides-builder", "pptx"]` | Subagent needs visual design principles, spacing rules, layout patterns |
| **Visual QA** | `["research-slides-builder", "pptx"]` | Subagent needs QA checklists, visibility checks, design consistency rules |
| **Explore (codebase search)** | `[]` | Search agents don't need slide design knowledge |
| **Librarian (external docs)** | `[]` | Research agents don't need slide design knowledge |

```typescript
// CORRECT: Generation/QA tasks get the skill
task(
  category="visual-engineering",
  load_skills=["research-slides-builder", "pptx"],
  prompt="Generate slide script for..."
)

// CORRECT: Search tasks do NOT get the skill
task(
  subagent_type="explore",
  load_skills=[],
  prompt="Find auth implementation..."
)
```

---

## Initial Setup (MANDATORY)

### Step 1: Ask Language Preference

Before any content work, ask the user:

```
What language should the slides be in?
1. 简体中文 (Simplified Chinese) [Default]
2. English

选择幻灯片语言 / Choose slide language:
```

Store in `state.json`:
```json
{
  "language": "zh-CN",  // or "en"
  ...
}
```

### Step 2: Check for Template

Look for `template.pptx` in the current working directory:

```python
import os
from pathlib import Path

template_path = Path.cwd() / "template.pptx"
if template_path.exists():
    # Ask user
    print("Found template.pptx in current directory.")
    print("Would you like to use this template for the presentation?")
    print("1. Yes - use template.pptx")
    print("2. No - create from scratch")
```

If user chooses to use template:
- Load with python-pptx directly
- **Run layout discovery** to map all available layouts across all slide masters
- Do NOT parse theme XML manually
- Store path and layout map in `state.json`

#### Template Layout Discovery (MANDATORY when using template)

Templates typically have multiple slide masters, each containing different layout families.
The flat `prs.slide_layouts` iterator only returns layouts from the **first master**, missing
content layouts, ending pages, and section dividers that live in other masters.

**Always iterate across ALL masters to discover all layouts:**

```python
from pptx import Presentation

def discover_template_layouts(prs):
    """Discover all available layouts across all slide masters.
    
    Common Chinese template layout names:
      - Cover pages: 探索, 智能, 1_创新, 攀登 (typically Master 0)
      - Section dividers: 章节页 (Master 1 or 2)
      - Content: 标题和内容, 仅标题, 空白, 1_仅标题 (content master)
      - Ending: 结束页 (typically last master)
    
    Returns dict mapping role -> layout object (or list for cover variants).
    """
    layout_map = {
        "cover": [],         # Cover/title page variants (with background images)
        "section": [],       # Section divider layouts
        "content": None,     # Title + content body layout (标题和内容)
        "blank": None,       # Blank layout — clean canvas for custom placement (空白)
        "title_only": None,  # Title-only layout (仅标题 or 1_仅标题)
        "ending": None,      # Ending/thank-you page (结束页)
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
                    if role in ("cover", "section"):
                        layout_map[role].append(layout)
                    elif layout_map.get(role) is None:
                        layout_map[role] = layout
    
    return layout_map

# Usage:
prs = Presentation("template.pptx")
layout_map = discover_template_layouts(prs)
```

**Layout role selection for each slide type:**

| Slide Purpose | Layout Role | Why |
|---------------|-------------|-----|
| Title / cover (slide 1) | `cover` (first variant) | Has background image, centered title placeholders |
| Section dividers | `section` | Dark-themed transitional slides |
| **Content pages (DEFAULT)** | **`blank`** | **Clean canvas — inherits master theme (colors, bg) without placeholder conflicts. Content code places elements at absolute positions.** |
| Content with template placeholders | `content` | Only when filling the template's own title + body placeholders |
| **Ending page (last slide)** | **`ending`** | **Pre-styled "Thank you." — add without modification** |

**CRITICAL: Use `blank` layout for content pages, NOT `cover` or `content`.**
The skill's rendering approach places elements at absolute coordinates. The `blank` layout
provides a clean slate that inherits the template's master theme without placeholder boxes
that conflict with manually-positioned content.

Store discovered layouts in `state.json`:
```json
{
  "template": "template.pptx",
  "template_layouts": {
    "cover": "探索",
    "blank": "空白",
    "content": "标题和内容",
    "title_only": "1_仅标题",
    "ending": "结束页",
    "section": "章节页"
  }
}
```

### Step 3: Confirm Target Audience

Default audience: **Internal technical experts, Core Developers**

```
Target audience: Internal technical experts and core developers.
Is this correct, or should I adjust the technical depth?
```

Store in `state.json`:
```json
{
  "audience": "internal_technical",
  "language": "zh-CN",
  "template": null,
  "template_layouts": null
}
```

---

## Internationalization (i18n)

### Font Selection for Chinese

When `language: "zh-CN"`, use CJK-compatible fonts:

| Priority | Font | Notes |
|----------|------|-------|
| 1 | Microsoft YaHei | Windows default, good readability |
| 2 | SimSun | Traditional, widely available |
| 3 | Noto Sans CJK SC | Cross-platform fallback |

```python
def get_cjk_font(language):
    if language == "zh-CN":
        # Try fonts in order of preference
        preferred = ["Microsoft YaHei", "SimSun", "Noto Sans CJK SC"]
        return preferred[0]  # In practice, check availability
    return "Calibri"  # English default
```

### Code Block Fonts for CJK

For code snippets with potential Chinese comments:

```python
code_fonts = {
    "zh-CN": "Noto Sans Mono CJK SC",  # or "Microsoft YaHei Mono"
    "en": "Consolas"
}
```

---

## Content Philosophy & Research Rigor

See [research-methodology.md](references/research-methodology.md) for:
- Content design philosophy (clarity over brevity, narrative bridges, progressive complexity)
- Research rigor principles (verification hierarchy, source tracking)
- Deep research workflows (agent selection, verification patterns, handling uncertainty)

---

## Visual Design & Code Patterns

Design principles, code patterns, and QA checklists are in separate reference files for efficient context loading.

| Reference File | Contents | Load When |
|----------------|----------|-----------|
| [visual-design.md](references/visual-design.md) | Color palette, typography, spacing, layout standards, visual QA (5 categories), OOXML compliance | Slide generation, visual QA |
| [pptx-patterns.md](references/pptx-patterns.md) | Diagram patterns, flowcharts, connectors, spacing helpers, cumulative layout, overflow rescue, code snippets | Slide code generation |
| [research-slide-types.md](references/research-slide-types.md) | Slide type templates (title, concept, flowchart, data, comparison, architecture, summary, references) | Slide code generation |

---

```
┌─────────────┐    ┌───────────────────────────────────────────┐    ┌─────────────┐
│  OUTLINE    │ -> │  ITERATE (repeat per slide)               │ -> │  COMPILE    │
│             │    │  research -> propose -> discuss -> gen -> confirm│    │             │
└─────────────┘    └───────────────────────────────────────────┘    └─────────────┘
```

### State File: `state.json`

All project state lives in `state.json` within the project folder. This enables:
- Session continuity (pick up where you left off)
- Context efficiency (load summaries, not full content)
- Progress tracking

---

## Phase 1: Outline

### 1.1 Initialize Project

```bash
python3 scripts/init_project.py "Project Title" /path/to/project/folder
```

Creates:
```
project-folder/
├── state.json       # Project state
├── slides/          # Individual slide scripts
└── output/          # Rendered previews and final deck
```

### 1.2 Establish Outline

Discuss with user:
1. **Topic scope** - What's the research about?
2. **Audience** - Technical depth, background assumed
3. **Key sections** - Major themes/chapters
4. **Slide count estimate** - Rough scope

Update `state.json`:
```json
{
  "title": "Transformer Architectures: A Deep Dive",
  "created": "2026-02-08",
  "theme": {
    "palette": ["1E2761", "CADCFC", "FFFFFF"],
    "headerFont": "Georgia",
    "bodyFont": "Calibri"
  },
  "outline": [
    {"section": "Introduction", "slides": ["Title", "Overview", "Key Questions"]},
    {"section": "Background", "slides": ["RNN Limitations", "Attention Basics"]},
    {"section": "Architecture", "slides": ["Self-Attention", "Multi-Head", "Positional Encoding"]},
    {"section": "Results", "slides": ["Benchmarks", "Ablations"]},
    {"section": "Conclusion", "slides": ["Summary", "Future Work", "References"]},
    {"section": "_ending", "slides": ["Ending"]}
  ],
  "confirmed_slides": [],
  "current_slide": 0,
  "status": "outline_confirmed"
}
```

**Checkpoint**: Get explicit user confirmation on outline before proceeding.

**Ending slide**: When using a template with a `结束页` (ending) layout, automatically append
an `_ending` section to the outline. The ending slide requires no research, discussion, or
custom content — it is added automatically during compilation using the template's pre-styled
layout. Do NOT include it in the per-slide iteration cycle.

---

## Phase 2: Iterate (Per-Slide Cycle)

For each slide, follow this cycle:

### 2.0 Research (MANDATORY before proposing)

**Never skip this step.** Research depth should match claim importance.

#### Step 1: Identify Claims

List all factual claims the slide will make:
```
Slide 5: Self-Attention Mechanism
Claims to verify:
1. Self-attention computes Q, K, V from the same input
2. Formula is Attention(Q,K,V) = softmax(QK^T / sqrt(d_k))V
3. This enables O(1) sequential operations vs O(n) for RNNs
4. The sqrt(d_k) scaling prevents gradient issues
```

#### Step 2: Research Each Claim

Launch parallel research agents:

```typescript
// For codebase-related claims
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Verify attention implementation",
  prompt="Find the actual attention computation in this codebase. I need to verify how Q/K/V are computed and confirm the exact formula used."
)

// For external library/paper claims
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Verify attention formula from paper",
  prompt="Find the original Attention Is All You Need paper or authoritative documentation. Verify the exact self-attention formula and the reasoning for sqrt(d_k) scaling."
)

// For comparative claims (RNN vs Transformer)
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Verify parallelization claims",
  prompt="Find documentation or analysis comparing RNN sequential dependency O(n) vs Transformer parallel computation. Need primary source, not blog posts."
)
```

#### Step 3: Document Findings

Create research notes in `project/research/slide-N-research.md`:

```markdown
# Slide 5 Research: Self-Attention Mechanism

## Claim 1: Q/K/V from same input
- **Status**: VERIFIED
- **Source**: Attention Is All You Need (Vaswani et al., 2017), Section 3.2.1
- **Quote**: "In self-attention, all of the keys, values and queries come from the same place"
- **Evidence**: [link or file reference]

## Claim 2: Attention formula
- **Status**: VERIFIED
- **Source**: Original paper, Equation 1
- **Exact formula**: Attention(Q,K,V) = softmax(QK^T / sqrt(d_k))V
- **Note**: d_k is dimension of keys

## Claim 3: O(1) vs O(n) operations
- **Status**: PARTIALLY VERIFIED
- **Source**: Paper Section 4, Table 1
- **Nuance**: O(1) for sequential ops, but O(n^2) for total complexity
- **Correction needed**: Slide should clarify the tradeoff

## Claim 4: sqrt(d_k) prevents gradient issues
- **Status**: VERIFIED
- **Source**: Paper Section 3.2.1
- **Quote**: "We suspect that for large values of d_k, the dot products grow large in magnitude, pushing the softmax into regions where it has extremely small gradients."
```

#### Step 4: Update State with Sources

```json
{
  "research": {
    "slide-5": {
      "claims_verified": 4,
      "claims_corrected": 1,
      "sources": [
        {"type": "paper", "ref": "Vaswani et al., 2017", "sections": ["3.2.1", "4"]},
        {"type": "codebase", "ref": "src/attention.py:45-67"}
      ],
      "research_file": "research/slide-5-research.md",
      "verification_status": "complete"
    }
  }
}
```

### 2.1 Propose (with research context)

Load context efficiently:
```python
# Load state.json
# Build context summary from confirmed_slides (title + summary only, ~50 tokens each)
# Propose content for current slide
```

Present to user (with research backing):
```
## Slide 5: Self-Attention Mechanism

**Research completed**: 4 claims verified, 1 corrected
**Sources**: Vaswani et al. 2017 (Sections 3.2.1, 4), src/attention.py

**Previous context**: 
- Slides 1-4 covered intro, RNN limitations, and attention basics

**Proposed content**:
- Title: "Self-Attention: The Core Innovation"
- Layout: Two-column (diagram left, explanation right)
- Key points:
  1. Query-Key-Value computed from same input sequence
     [Source: Paper 3.2.1 - "all come from the same place"]
  2. Scaled dot-product: softmax(QK^T / sqrt(d_k))V
     [Source: Paper Eq. 1 - exact formula]
  3. Enables parallel computation (O(1) sequential ops)
     [Source: Paper Table 1 - but note O(n^2) total complexity]
- Visual: Attention matrix diagram

**Derivation note**: 
The sqrt(d_k) scaling exists because large d_k values cause dot products to grow, 
pushing softmax into low-gradient regions. This is from the paper's Section 3.2.1.

**Uncertainty flags**: None - all claims verified from primary source.

**Questions**:
1. Should we include the mathematical formulas?
2. Include the O(n^2) complexity caveat in footnote?
```

### 2.2 Discuss

Iterate with user until content is agreed. Update proposal based on feedback.

### 2.3 Generate

**Default behavior: Delegate code generation to a subagent.** The primary agent's role is research, content discussion, and orchestration — not writing slide code.

**Simple slides** (title slides, section dividers, basic text/bullets) MAY be generated directly by the primary agent at its discretion:
```bash
node scripts/render_slide.js /path/to/project slide-5
```

**All other slides** MUST be delegated:

```typescript
task(
  category="visual-engineering",
  load_skills=["research-slides-builder", "pptx"],
  prompt=`
    TASK: Generate slide script for slide N: "[title]"
    
    SLIDE SPEC (from discussion with user):
    - Layout: [agreed layout type]
    - Content: [agreed content points, verbatim from discussion]
    - Visual elements: [diagrams, tables, charts, code blocks]
    
    CONTEXT:
    - Theme: [palette, fonts from state.json]
    - Language: [from state.json]
    - Previous slides: [title + summary for each confirmed slide]
    
    OUTPUT: Write to [project]/slides/slide-N.js
    Export render(pres, state) function using pptxgenjs.
    
    MUST DO:
    - Follow cumulative layout pattern (no hardcoded Y positions)
    - Run overflow detection before generating
    - Apply spacing rules (min 0.3" node gaps, 0.15" text padding)
    - Use native PowerPoint elements (shapes, tables, connectors)
    - Use pres.shapes.* enum constants with addShape() (see pptx-patterns.md
      "Shape Preset Names" - invalid preset strings corrupt the file for PowerPoint)
    - Include visibility verification for diagrams
    
    MUST NOT DO:
    - Invent content beyond the spec
    - Change the agreed layout
    - Use text-based ASCII diagrams
    - Use hardcoded absolute Y positions for multiple elements
    - Use addShape("oval") or addShape("roundedRectangle") string literals
  `
)
```

### 2.4 Preview & Confirm

Render preview:
```bash
node slides/slide-5.js  # Creates slides/slide-5.pptx
# Convert to image for visual QA
python3 /path/to/pptx/scripts/office/soffice.py --headless --convert-to pdf slides/slide-5.pptx
pdftoppm -jpeg -r 150 slides/slide-5.pdf slides/slide-5-preview
```

Show preview to user. If approved, update state:

```json
{
  "confirmed_slides": [
    ...existing,
    {
      "id": 5,
      "title": "Self-Attention Mechanism", 
      "type": "concept_explanation",
      "script": "slides/slide-5.js",
      "summary": "Two-column: attention matrix diagram + Q/K/V bullets with formula",
      "confirmed": true,
      "confirmed_at": "2026-02-08T10:30:00Z",
      "sources": ["Vaswani et al. 2017 §3.2.1", "src/attention.py:45-67"],
      "research_file": "research/slide-5-research.md",
      "derivations": ["sqrt(d_k) scaling rationale explained"]
    }
  ],
  "current_slide": 6
}
```

**Checkpoint**: Explicit user confirmation required before moving to next slide.

---

## Phase 2.5: Revise (Edit Confirmed Slides)

When the user wants to revise a previously confirmed slide:

### Triggering Revision

| Trigger | Action |
|---------|--------|
| User says "change slide N" / "update slide N" | Enter revision mode |
| User says "fix the diagram on slide N" | Enter revision mode |
| QA during compilation finds issue | Enter revision mode |

### Revision Workflow

1. **Archive current version**: Copy `slides/slide-N.js` → `slides/slide-N.v{version}.js`
2. **Set WIP state**:
   ```json
   {
     "wip": {
       "slide_id": N,
       "phase": "revise",
       "previous_version": "slides/slide-N.v1.js",
       "revision_reason": "User requested: [reason]"
     }
   }
   ```
3. **Load current slide**: Read the existing script to understand what's there
4. **Discuss changes**: Confirm scope of revision with user
5. **Regenerate**: Delegate code generation with the revision spec
6. **Render + QA + Confirm**: Same as step 5 of the per-slide todo
7. **Update state**: Update `confirmed_slides` entry in-place (don't append a duplicate)

### State Updates for Revision

```json
{
  "confirmed_slides": [
    {
      "id": 5,
      "title": "Self-Attention Mechanism",
      "script": "slides/slide-5.js",
      "revision": 2,
      "revised_at": "2026-02-12T10:00:00Z",
      "revision_history": ["slides/slide-5.v1.js"]
    }
  ]
}
```

### Rules

| Rule | Rationale |
|------|-----------|
| **Never delete old versions** | Enables rollback if revision is worse |
| **Update in-place** | Don't duplicate the entry in `confirmed_slides` |
| **Don't re-research** unless content changes | If only visual tweaks, skip research phase |
| **Always re-render and re-QA** | Visual changes need fresh verification |

---

## Phase 3: Compile

### 3.1 Merge All Slides

```bash
# Non-template projects:
node scripts/compile_deck.js /path/to/project

# Template-based projects (preserves themes, layouts, and ending page):
python3 scripts/compile_deck.py /path/to/project
```

This reads all confirmed slide scripts and produces `output/final.pptx`.

#### PowerPoint Compatibility (automatic post-processing)

Raw pptxgenjs output opens in LibreOffice but triggers PowerPoint's "needs to be
repaired" dialog (phantom Content-Types overrides, malformed notesMaster, shapes
missing `<p:txBody>`, backgrounds missing `<a:effectLst/>` — PptxGenJS issues
#1441/#1442/#1444/#1449). `compile_deck.js` and `render_slide.js` automatically run
`scripts/postprocess_pptx.py` on their output to remediate this. If you produce a
.pptx through pptxgenjs any other way, post-process it manually before delivering:

```bash
python3 scripts/postprocess_pptx.py /path/to/file.pptx
```

Note: the LibreOffice preview loop will NOT catch these defects — LibreOffice is
lenient where PowerPoint is strict. Details and a verification snippet:
[visual-design.md](references/visual-design.md) "PptxGenJS PowerPoint Compatibility".

#### Template-Based Compilation (python-pptx)

When using a template, the compile step uses python-pptx instead of pptxgenjs to preserve
the template's theme, masters, and layout styles. Content is merged from per-slide `.pptx`
files (rendered by pptxgenjs during the iterate phase) onto blank-layout slides in the
template presentation:

```python
from pptx import Presentation
from copy import deepcopy

def compile_with_template(project_path, template_path):
    """Compile all slides by merging per-slide .pptx content into template."""
    prs = Presentation(template_path)
    layout_map = discover_template_layouts(prs)
    state = load_state(project_path)
    
    # 1. Cover slide (first slide uses cover layout)
    add_cover_slide(prs, layout_map, state["title"])
    
    # 2. Content slides — clone shapes from per-slide .pptx onto blank layout
    sorted_slides = sorted(state["confirmed_slides"], key=lambda s: s["id"])
    for slide_info in sorted_slides:
        if slide_info.get("type") == "section_divider":
            add_section_slide(prs, layout_map, slide_info["title"])
        else:
            slide = add_content_slide(prs, layout_map)
            pptx_path = get_rendered_pptx_path(project_path, slide_info)
            merge_slide_content(slide, pptx_path)
    
    # 3. Ending slide (automatic — no content, uses template's ending layout)
    add_ending_slide(prs, layout_map)
    
    output_path = os.path.join(project_path, "output", "final.pptx")
    prs.save(output_path)
    return output_path
```

**Merge strategy**: Each slide is already rendered as an individual `.pptx` during the
per-slide iteration cycle (step 2.3). The compiler opens each per-slide `.pptx`, deep-copies
its shapes (text boxes, tables, images) onto a blank-layout slide in the template. Image and
hyperlink relationships are remapped to the target presentation. See `scripts/compile_deck.py`
for the full implementation.

**Key points:**
- Cover slide → cover layout (with background image)
- ALL content slides → blank layout (clean canvas for custom content)
- Ending slide → ending layout (pre-styled "Thank you.", added automatically)
- The ending slide is ALWAYS the last slide, added after all content

### 3.2 QA Workflow

Follow the PPTX skill's QA process:

1. **Content QA**:
   ```bash
   python3 -m markitdown output/final.pptx
   ```

2. **Visual QA** (delegate for fresh eyes):
   ```bash
   python3 scripts/office/soffice.py --headless --convert-to pdf output/final.pptx
   pdftoppm -jpeg -r 150 output/final.pdf output/slide
   ```
   
   Then delegate visual inspection to a sub-agent.

3. **Fix and re-verify** until clean.

---

## Context Efficiency Strategy

### Loading State

When resuming or continuing:

```python
state = json.load("state.json")
decisions = json.load("decisions.json")
current = state["current_slide"]
theme = state["theme"]
wip = state.get("wip")  # May be None if no slide in progress

# LOAD SUMMARIES ONLY for confirmed slides
context_summary = ""
for slide in state["confirmed_slides"]:
    context_summary += f"- Slide {slide['id']}: {slide['title']} - {slide['summary']}\n"
    # Include source count for research credibility
    if slide.get('sources'):
        context_summary += f"  Sources: {len(slide['sources'])} verified\n"

# LOAD ALL design decisions (they're compact enough)
for decision in decisions["global"]:
    # Apply these to all future slide generation
    pass

# DO NOT load full slide scripts into context unless editing that specific slide
# DO NOT load full research files unless re-verifying claims
```

### Research Folder Structure

```
project-folder/
├── state.json           # Project state + WIP
├── decisions.json       # Design decisions log (survives compaction)
├── slides/
│   ├── slide-1.js
│   └── slide-2.js
├── research/
│   ├── slide-1-research.md
│   ├── slide-2-research.md
│   └── sources/
│       ├── paper-attention.pdf
│       └── codebase-notes.md
└── output/
```

### When to Delegate

| Task | Action |
|------|--------|
| Title slide, section divider, basic text | MAY generate directly (primary agent's discretion) |
| Any slide with charts, tables, diagrams | MUST delegate to sub-agent |
| Multi-section or multi-column layout | MUST delegate to sub-agent |
| Data visualization with legend | MUST delegate to sub-agent |
| **Deep research required** | Delegate to explore/librarian agents |
| **Fact verification** | Delegate to librarian for external sources |
| **Visual QA** | Delegate to sub-agent for fresh-eyes review |

**Default bias: DELEGATE.** The primary agent's value is in research, discussion, and orchestration — not code generation.

---

## Design Decisions Log (`decisions.json`)

Track all design decisions in `decisions.json` (next to `state.json`). This file survives context compaction and enables seamless continuation.

### Schema

```json
{
  "global": [
    {
      "date": "2026-02-11",
      "category": "visual",
      "decision": "Use blue (#0066CC) for primary components, red (#EF4444) for errors",
      "context": "User prefers clear semantic color coding"
    }
  ],
  "slide_specific": {
    "slide-3": [
      {
        "date": "2026-02-11",
        "decision": "Two-column: code left, explanation right",
        "context": "User requested side-by-side code review style"
      }
    ]
  }
}
```

### Categories

| Category | Examples |
|----------|----------|
| `visual` | Color choices, diagram styles, chart preferences |
| `content` | Depth level, code snippet limits, jargon policy |
| `style` | Bullet vs diagrams preference, annotation density |
| `layout` | Column preferences, margin adjustments |
| `scope` | Topics included/excluded, slide count changes |
| `language` | Terminology choices, translation preferences |

### Write Rules (CRITICAL)

- **Write IMMEDIATELY** after any user preference or design decision — do NOT wait for slide confirmation
- Append to `global` for decisions that apply across all slides
- Append to `slide_specific.[slide-N]` for per-slide decisions
- Include `context` to explain WHY the decision was made (helps post-compaction recovery)
- Never delete entries — decisions are append-only

### When to Write

| Trigger | Action |
|---------|--------|
| User states a preference ("I prefer diagrams over bullets") | Append to `global` |
| User corrects a design choice ("make the header smaller") | Append to `global` or `slide_specific` |
| User approves a non-obvious layout ("yes, two-column works") | Append to `slide_specific` |
| User overrides a default ("use dark background for this slide") | Append to `slide_specific` |
| Any decision that future slides should follow | Append to `global` |

---

## Work-In-Progress State (`wip` in `state.json`)

Track in-progress slide work in `state.json` under a `wip` field. This enables recovery after context compaction.

### WIP Schema

```json
{
  "wip": {
    "slide_id": 8,
    "title": "Multi-Head Attention",
    "phase": "discuss",
    "proposed_content": {
      "layout": "two-column",
      "key_points": ["parallel heads", "concatenation", "linear projection"],
      "visual": "diagram showing 8 attention heads"
    },
    "user_feedback": [
      "Add comparison with single-head performance",
      "Include the actual head count from our model (12 heads)"
    ],
    "resolved_feedback": [
      "Added performance comparison data to key_points"
    ],
    "pending_research": ["verify head count in config.py"],
    "iteration": 2
  }
}
```

### Phase Values

| Phase | Meaning | What exists on disk |
|-------|---------|---------------------|
| `research` | Researching claims for this slide | Research notes may be partial |
| `propose` | Preparing content proposal | Research complete, no proposal shown yet |
| `discuss` | Discussing with user, iterating on content | Proposal shown, feedback being incorporated |
| `generate` | Code generation in progress (delegated or direct) | Content agreed, slide script being written |
| `render` | Code written, needs rendering + preview | `slides/slide-N.js` exists |
| `qa` | Rendered, needs visual QA + OOXML check | Preview image exists |
| `confirm` | QA passed, waiting for user confirmation | QA report complete |
| `committed` | User confirmed, state.json updated | Cleared — wip removed |
| `revise` | Re-editing a previously confirmed slide | Previous version archived |

### Update Rules

| Event | Action |
|-------|--------|
| Phase changes | Update `wip.phase` |
| User gives feedback | Append to `wip.user_feedback` |
| Feedback incorporated | Move item from `user_feedback` to `resolved_feedback`, update `proposed_content` |
| Research item completed | Remove from `pending_research` |
| User confirms slide | Move wip contents to `confirmed_slides`, set `wip` to `null` |

---

## Per-Slide Todo Pattern (MANDATORY)

For each slide, create these todos. **Do NOT combine these into a single "Build slide N" todo.** Granular todos ensure that after context compaction, no step is skipped.

```
1. Slide N: Research [topic]
2. Slide N: Propose content to user
3. Slide N: Discuss and incorporate feedback
4. Slide N: Generate slide code (delegate or direct)
5. Slide N: Render, QA, and confirm (render preview → visual QA + OOXML check → show user → update state.json)
```

### Why These Todos Matter

Steps 4-5 are the most commonly skipped after context compaction. The agent sees "code generated" and jumps to the next slide, skipping rendering, QA, confirmation, and state updates.

Step 5 is a single todo but covers multiple sub-actions in sequence:
1. Render the slide script to `.pptx` and convert to preview image
2. Run visual QA (all 5 categories from [visual-design.md](references/visual-design.md)) + OOXML compliance check
3. Show preview to user and get explicit confirmation
4. Update `state.json` (add to `confirmed_slides`, advance `current_slide`, clear `wip`)

**If any sub-action of step 5 fails, the todo stays in_progress until all pass.**

### Todo State Alignment with WIP Phase

| WIP Phase | Corresponding Todos |
|-----------|---------------------|
| `research` | Todo 1 in_progress |
| `propose` | Todo 2 in_progress |
| `discuss` | Todo 3 in_progress |
| `generate` | Todo 4 in_progress |
| `render` / `qa` / `confirm` / `committed` | Todo 5 in_progress |

---

## Recovery After Context Compaction

When the agent has no conversation memory but `state.json` shows progress, context was compacted. Follow this recovery procedure.

### Step 1: Load External State

1. Read `state.json` — get `current_slide`, `wip`, `confirmed_slides`, `outline`
2. Read `decisions.json` — reload ALL design decisions (global + slide-specific)
3. If `wip` exists with `pending_research`, check `research/slide-N-research.md` for partial notes

### Step 2: Re-anchor to Todo List (CRITICAL)

The todo list is your PRIMARY source of truth for what needs doing. It survives compaction.

1. Find any todo marked `in_progress` → resume THAT task immediately
2. If none `in_progress`, find the first `pending` todo → start there
3. **Do NOT skip ahead to the next slide if current slide has pending todos**
   (QA, confirmation, state update are all part of todo 5)

**Common post-compaction mistake**: The agent sees "Slide 8: generate code" as completed and jumps to "Slide 9: research". But "Slide 8: Render, QA, and confirm" is still pending.

**RULE: Complete ALL todos for the current slide before advancing to the next slide.**

### Step 3: Resume from Correct Phase

| WIP Phase | Recovery Action |
|-----------|----------------|
| `research` | Continue research, check `pending_research` for incomplete items |
| `propose` | Re-propose using `wip.proposed_content`, note it's a re-proposal after compaction |
| `discuss` | Show user the current proposal + unresolved feedback, ask to continue discussion |
| `generate` | Delegate code generation using agreed content from `wip.proposed_content` |
| `render` | Render the existing slide script and convert to preview image |
| `qa` | Run visual QA on the rendered preview, including OOXML compliance check |
| `confirm` | Show rendered preview to user, ask for confirmation |
| `committed` | Verify state.json was updated, then advance to next slide |
| `revise` | Load archived version, discuss changes with user, regenerate |

### Step 4: Report to User

```
Context was compacted. Resuming from state:
- Progress: N/M slides confirmed
- Current: Slide K "[title]" (phase: [phase])
- Pending todos: [list first incomplete todo]
- Unresolved feedback: [count] items
- Design decisions loaded: [count] from decisions.json

Continuing from: [specific next action based on first incomplete todo]
```

### Recovery Rules

- NEVER re-discuss confirmed slides unless user asks
- NEVER re-research claims already documented in `research/slide-N-research.md`
- NEVER skip post-generation steps (render, QA, confirm, state update)
- DO re-read `decisions.json` to honor all prior design decisions
- DO inform user that compaction happened (transparency)
- DO re-anchor to the todo list before doing anything else

---

## Deep Research Workflows

See [research-methodology.md](references/research-methodology.md) for:
- When to trigger deep research (light vs heavy verification by claim type)
- Research agent selection (explore, librarian, comparative)
- Verification patterns (numerical, implementation, conceptual claims)
- Handling uncertainty (verified, partially verified, unverified)

---

## Slide Type Reference

See [research-slide-types.md](references/research-slide-types.md) for templates covering:
- Title slides
- Section dividers
- Concept explanations
- Data/chart slides
- Comparison slides
- Timeline/process slides
- Quote/callout slides
- Summary/conclusion slides
- References

## Research Documentation

See [research-template.md](references/research-template.md) for the research note template.

Each slide should have a corresponding `research/slide-N-research.md` documenting:
- Claims verified
- Sources used
- Derivations explained
- Uncertainties flagged

---

## Session Resumption

When returning to an existing project (new session OR after context compaction):

1. Read `state.json` — get progress, theme, wip state
2. Read `decisions.json` — reload all design decisions
3. Check todo list — find first incomplete todo
4. Determine resumption type:

| Signal | Type | Action |
|--------|------|--------|
| No conversation memory + `state.json` shows progress | **Compaction recovery** | Follow "Recovery After Context Compaction" protocol above |
| New session, user explicitly returns | **Session resume** | Report status, ask to continue |
| `wip` exists with incomplete phase | **Mid-slide resume** | Continue from `wip.phase`, honor pending todos |
| No `wip`, all current todos complete | **Next slide** | Start next slide from outline |

5. Report status:
   ```
   Project: "Transformer Architectures: A Deep Dive"
   Progress: 7/12 slides confirmed
   Current: Working on slide 8 "Multi-Head Attention" (phase: qa)
   Pending: Visual QA, user confirmation, state update
   Design decisions: 15 loaded from decisions.json
   
   Continuing with visual QA for slide 8.
   ```
6. Resume from first incomplete todo — NOT from `current_slide` blindly

---

## Common Commands

```bash
# Initialize project
python3 scripts/init_project.py "Title" /path/to/folder

# Render single slide
node scripts/render_slide.js /path/to/project slide-N

# Preview slide
node slides/slide-N.js && soffice --convert-to pdf slides/slide-N.pptx

# Compile final deck (non-template)
node scripts/compile_deck.js /path/to/project

# Compile final deck (template-based — preserves themes + ending page)
python3 scripts/compile_deck.py /path/to/project

# Fix PowerPoint compatibility of any pptxgenjs-made .pptx (render/compile scripts
# run this automatically; needed manually only for files produced another way)
python3 scripts/postprocess_pptx.py /path/to/file.pptx

# Check content
python3 -m markitdown output/final.pptx
```

---

## Dependencies & Environment Setup

### Python Environment

**Always use `python3`.** Set up isolated environment to avoid system conflicts:

```bash
# Option 1: uv (preferred if available)
uv venv .venv
source .venv/bin/activate
uv pip install python-pptx "markitdown[pptx]"

# Option 2: Standard venv
python3 -m venv .venv
source .venv/bin/activate
pip install python-pptx "markitdown[pptx]"

# Option 3: User install (if venv not possible, but be aware of Debian restrictions)
pip3 install --user python-pptx "markitdown[pptx]"
# Note: --user may fail on some Debian systems. Prefer venv.
```

### Node.js Environment

Install to user's local prefix if set, otherwise global:

```bash
# Check if npm prefix is set
npm config get prefix

# Install pptxgenjs (respects user prefix if configured)
npm install pptxgenjs react react-dom sharp react-icons

# Or explicitly to user directory
npm install --prefix ~/.local pptxgenjs react react-dom sharp react-icons
```

### Required Packages

| Package | Purpose | Install |
|---------|---------|---------|
| python-pptx | Template loading, slide manipulation | pip |
| markitdown[pptx] | Text extraction for QA | pip |
| pptxgenjs | Slide generation from scratch | npm |
| react, react-dom | Icon rendering | npm |
| sharp | Image processing | npm |
| react-icons | Icon library | npm |

### System Dependencies

- **LibreOffice** (`soffice`) - PDF conversion
- **Poppler** (`pdftoppm`) - PDF to image extraction
- **CJK fonts** - For Chinese text rendering:
  - `fonts-noto-cjk` (Debian/Ubuntu)
  - Or ensure Microsoft YaHei / SimSun available

### Template Loading with python-pptx

When using `template.pptx`:

```python
from pptx import Presentation
from pptx.util import Inches, Pt

def load_template(template_path):
    """Load template and discover all available layouts."""
    prs = Presentation(template_path)
    layout_map = discover_template_layouts(prs)  # See Step 2 above
    return prs, layout_map

def add_cover_slide(prs, layout_map, title_text=None, subtitle_text=None):
    """Add the cover/title slide using the first cover layout variant."""
    cover_layout = layout_map["cover"][0]  # First cover variant (e.g., "探索")
    slide = prs.slides.add_slide(cover_layout)
    if title_text:
        for ph in slide.placeholders:
            if ph.placeholder_format.idx == 0:
                ph.text = title_text
            elif ph.placeholder_format.idx == 10 and subtitle_text:
                ph.text = subtitle_text
    return slide

def add_content_slide(prs, layout_map):
    """Add a blank content slide for custom element placement.
    
    Uses the 'blank' layout (空白) which inherits the template's master
    theme (colors, background) but provides a clean canvas without
    placeholder boxes that would conflict with absolute positioning.
    """
    blank_layout = layout_map["blank"]
    if blank_layout is None:
        # Fallback: find layout with fewest placeholders (never use slide_layouts[0])
        best, best_count = None, float("inf")
        for master in prs.slide_masters:
            for layout in master.slide_layouts:
                ph_count = len(list(layout.placeholders))
                if ph_count < best_count:
                    best, best_count = layout, ph_count
        if best is None:
            raise ValueError("No slide layouts found in template")
        blank_layout = best
    return prs.slides.add_slide(blank_layout)

def add_ending_slide(prs, layout_map):
    """Add the ending page — pre-styled, no content modification needed."""
    ending_layout = layout_map["ending"]
    if ending_layout is None:
        return None
    return prs.slides.add_slide(ending_layout)

def add_section_slide(prs, layout_map, section_title=None):
    """Add a section divider slide."""
    if not layout_map["section"]:
        return None
    slide = prs.slides.add_slide(layout_map["section"][0])
    if section_title:
        for ph in slide.placeholders:
            if ph.placeholder_format.idx in (0, 1):
                ph.text = section_title
                break
    return slide

def set_cjk_font(run, font_name="Microsoft YaHei"):
    """Set font with CJK support."""
    run.font.name = font_name
    run.font._element.set(
        '{http://schemas.openxmlformats.org/drawingml/2006/main}altLang',
        'zh-CN'
    )
```

### Template Slide Generation Flow

When generating slides with a template, the presentation structure is:

```
1. Cover slide     → add_cover_slide(prs, layout_map, title, subtitle)
2. Content slides  → add_content_slide(prs, layout_map)  # blank layout, then add elements
   ...             → (repeat for each content slide)
N-1. Content slide → add_content_slide(prs, layout_map)
N. Ending slide    → add_ending_slide(prs, layout_map)   # automatic, no content
```

**CRITICAL RULES for template-based generation:**

| Rule | Rationale |
|------|-----------|
| **Use `blank` layout for ALL content pages** | Avoids placeholder conflicts with absolute positioning |
| **NEVER use `prs.slide_layouts[0]` for content** | Index 0 is typically a cover variant with background images |
| **Always iterate across ALL masters** | `prs.slide_layouts` only returns layouts from the first master |
| **Ending slide is automatic** | Just add the layout — it has pre-styled content |
| **Section dividers are optional** | Use when the outline has explicit section breaks |
