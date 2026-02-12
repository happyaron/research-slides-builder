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

## Content Design Philosophy

### Core Principle: Clarity Over Brevity

**Prioritize helping the audience understand complex ideas over being concise.**

| Principle | Requirement |
|-----------|-------------|
| **No assumed knowledge** | Don't assume the audience knows jargon, acronyms, or context. Define terms on first use. |
| **Contextual annotations** | Add explanatory notes, tooltips, or side comments that clarify WHY something matters. |
| **Narrative structure** | Build understanding progressively. Each slide should connect to the previous and lead to the next. |
| **Helpful > Concise** | If a longer explanation helps understanding, use it. Don't sacrifice clarity for bullet-point brevity. |

### Practical Guidelines

#### 1. Define Before Using

```
BAD:  "Use RLHF to align the model"
GOOD: "Use RLHF (Reinforcement Learning from Human Feedback) to align the model
       — a technique where human preferences guide the training process"
```

#### 2. Add "Why It Matters" Context

```
BAD:  "Attention complexity is O(n²)"
GOOD: "Attention complexity is O(n²)
       → This means doubling sequence length quadruples compute cost
       → Practical limit: ~4K tokens without optimization"
```

#### 3. Use Narrative Bridges

Each slide should answer: "Why are we looking at this now?"

```
Slide 3: "Now that we understand the RNN bottleneck (sequential processing),
          let's see how Transformers solve this..."

Slide 4: "The key innovation is self-attention. Here's how it works..."

Slide 5: "But self-attention alone isn't enough. We also need..."
```

#### 4. Annotate Diagrams and Code

Don't let visuals speak for themselves. Add callouts:

```javascript
// In diagram: Add text annotations pointing to key parts
slide.addText("← This is where the bottleneck occurs", {
  x: 4.5, y: 2.3, w: 3, h: 0.3,
  fontSize: 11, color: "64748B", italic: true
});

// In code: Add comments explaining non-obvious lines
const codeWithAnnotations = `
scores = torch.matmul(query, key.T)
scores = scores / math.sqrt(d_k)  # ← Scaling prevents gradient vanishing
weights = F.softmax(scores, dim=-1)  # ← Convert to probability distribution
`;
```

#### 5. Progressive Complexity

Structure content to build understanding:

| Slide Position | Content Type |
|----------------|--------------|
| Early | High-level intuition, analogies, "what" |
| Middle | Mechanisms, details, "how" |
| Late | Nuances, edge cases, "why it matters" |

### Content Depth Checklist

Before finalizing each slide, verify:

- [ ] Would someone unfamiliar with this topic understand it?
- [ ] Are all acronyms and jargon explained?
- [ ] Is there a "so what?" — why does this matter?
- [ ] Does this connect to what came before and what comes next?
- [ ] Are diagrams and code annotated, not just shown?

---

## Research Rigor Principles

This skill prioritizes **verified facts over convenient assumptions**.

### Core Principles

| Principle | Requirement |
|-----------|-------------|
| **Deep Research** | Dig into codebases, documentation, and sources. Never guess when you can verify. |
| **Honest Facts** | Prefer verified information over easier conjecture. Flag uncertainty explicitly. |
| **Rich Context** | Add relevant supporting information to explain ideas fully. |
| **Source Tracking** | Document where each claim comes from. Store in `state.json`. |
| **Derivation Transparency** | Show how conclusions were reached. Include reasoning chains. |

### Research Before Content

**NEVER propose slide content without first researching the topic.**

For each slide topic, before proposing content:

1. **Identify claims** - What facts/assertions will this slide make?
2. **Research each claim** - Use agents and tools to verify
3. **Document sources** - Record where information came from
4. **Flag uncertainties** - Mark anything that couldn't be fully verified

### Verification Hierarchy

| Source Type | Trust Level | Action |
|-------------|-------------|--------|
| Primary source (code, paper, official docs) | High | Use directly, cite |
| Secondary source (tutorial, blog) | Medium | Cross-reference with primary |
| Memory/training data | Low | **Must verify** before using |
| Conjecture/inference | Lowest | Flag explicitly, seek verification |

**Default stance**: "I don't know until I verify."

---

## Visual Design Principles

### Core Visual Philosophy

| Principle | Requirement |
|-----------|-------------|
| **Clean white backgrounds** | Default to white (`FFFFFF`) for content slides. Avoid busy backgrounds. |
| **Restrained color palette** | Fewer colors = cleaner look. Prioritize visual correctness over strict limits. |
| **Native PowerPoint elements** | Draw diagrams/flowcharts using shapes, lines, connectors. Never use text-based diagrams. |
| **Smaller text is OK** | Use 10-12pt for dense content, code, captions. Expressiveness > readability dogma. |
| **No markdown in slides** | Tables = native PowerPoint tables. Diagrams = shapes. Code = styled text boxes. |
| **Verify visually** | Every slide must pass visual QA before confirmation. |

### Content Page Layout Standard

Every content slide follows this structure:

```
┌─────────────────────────────────────────────────────────────────┐
│ [0.5" margin]                                                   │
│                                                                 │
│  SLIDE TITLE (24-28pt, bold)                                   │
│  Brief critical summary - not repeating title (14-16pt, gray)  │
│                                                                 │
│  ─────────────────────────────────────────────────────────────  │
│                                                                 │
│  [BODY CONTENT]                                                 │
│  - Text blocks (14-16pt)                                        │
│  - Native diagrams/flowcharts                                   │
│  - Code snippets (10-12pt monospace)                            │
│  - Tables (native PowerPoint)                                   │
│                                                                 │
│                                                           [0.5"]│
└─────────────────────────────────────────────────────────────────┘
```

**Header requirements**:
- Title: Bold, 24-28pt, dark color
- Summary line: 14-16pt, muted gray, one sentence that adds context (NOT restating title)
- Example: Title "Self-Attention Mechanism" / Summary "How transformers process all positions in parallel"

### Typography Scale

| Element | Size | Notes |
|---------|------|-------|
| Slide title | 24-28pt | Bold, dark |
| Summary line | 14-16pt | Muted gray, italic optional |
| Body text | 14-16pt | Regular weight |
| Bullet points | 14-16pt | Use native bullets |
| Code snippets | 10-12pt | Monospace (Consolas/Courier) |
| Captions/footnotes | 10-11pt | Muted color |
| Table content | 11-13pt | Can be dense |
| Diagram labels | 10-14pt | Depends on diagram size |

### Color Palette (Default)

```javascript
const theme = {
  background: "FFFFFF",      // Clean white
  textPrimary: "1E293B",     // Dark slate (almost black)
  textMuted: "64748B",       // Slate gray for summaries
  accent: "0066CC",          // Blue for emphasis (use sparingly)
  codeBg: "F8FAFC",          // Very light gray for code blocks
  tableBorder: "E2E8F0",     // Light border
  tableHeaderBg: "F9FAFB",   // Barely-there warm gray for header row
  tableAltRowBg: "FAFAFA",   // Subtle alternating row tint
  diagramFill: "F1F5F9"      // Light fill for shapes
};
```

**Color guidelines**:
- Fewer colors = cleaner look, but don't sacrifice expressiveness
- Use additional colors when they serve a purpose (differentiating data series, highlighting states, encoding meaning)
- Avoid: Random color variety, neon colors, low-contrast combinations
- Text: Always high contrast against background
- When in doubt: Muted palette with purposeful accents

**Table styling guidelines**:
- Header rows use a barely-visible tint (`F9FAFB`), NOT a colored fill
- Body rows alternate between white (`FFFFFF`) and a subtle tint (`FAFAFA`)
- Borders are thin and light (`E2E8F0`, 0.5pt)
- Header text is bold but same color as body text — differentiated by weight, not background color
- Never use colorful backgrounds (blues, greens, etc.) for table cells

---

## Native PowerPoint Diagrams

**NEVER use text-based diagrams like ASCII art.** Always draw using PowerPoint shapes.

### Flowchart Design Philosophy

**Expressiveness over simplicity.** Don't artificially limit diagram complexity if more structure helps convey meaning.

| Principle | Guidance |
|-----------|----------|
| **Multi-path flows** | Use multiple branches when the logic genuinely has multiple paths. Don't force linear when parallel exists. |
| **Fork and merge** | Show parallel execution paths that later converge. Real systems often have concurrent flows. |
| **Grouping with sections** | Use rectangles with light background fills to visually group related nodes. Add section labels. |
| **Nested structures** | Sub-processes can be shown as grouped boxes within larger flow. |
| **Conditional complexity** | If there are 5 outcomes from a decision, show all 5. Don't hide complexity. |

### Flowchart Requirements

- **Use connectors between shapes** to represent flow clearly
- Arrows should have proper arrowheads (`endArrowType: "triangle"`)
- Decision diamonds use different fill color (e.g., yellow/amber)
- Start/end use rounded rectangles with distinct colors
- Label connectors when flow has conditions (Yes/No branches)
- **Group related nodes** with background rectangles and section labels
- **Allow multi-path flows** - don't force artificial linearity

### Spacing and Overlap Prevention (CRITICAL)

Diagrams often fail due to elements being too close or overlapping. **Always enforce minimum gaps.**

| Spacing Type | Minimum | Recommended |
|--------------|---------|-------------|
| Node to node (horizontal) | 0.3" | 0.5" |
| Node to node (vertical) | 0.25" | 0.4" |
| Text to shape edge | 0.1" | 0.15" |
| Connector to node | 0.05" | 0.1" |
| Label to connector line | 0.05" | 0.1" |
| Group padding (inner) | 0.2" | 0.3" |

```javascript
// Spacing constants (in inches)
const SPACING = {
  nodeGapH: 0.5,      // Horizontal gap between nodes
  nodeGapV: 0.4,      // Vertical gap between nodes
  textPadding: 0.15,  // Text padding inside shapes
  connectorGap: 0.1,  // Gap between connector and node edge
  groupPadding: 0.3,  // Padding inside group rectangles
  labelOffset: 0.1    // Offset for connector labels
};

// Layout helper - compute positions with guaranteed spacing
function layoutNodes(nodes, startX, startY, direction = 'horizontal') {
  let x = startX;
  let y = startY;
  
  return nodes.map((node, i) => {
    const positioned = { ...node, x, y };
    
    if (direction === 'horizontal') {
      x += node.width + SPACING.nodeGapH;
    } else {
      y += node.height + SPACING.nodeGapV;
    }
    
    return positioned;
  });
}

// Collision detection - check if two rectangles overlap
function overlaps(a, b) {
  return !(
    a.x + a.w + SPACING.nodeGapH <= b.x ||
    b.x + b.w + SPACING.nodeGapH <= a.x ||
    a.y + a.h + SPACING.nodeGapV <= b.y ||
    b.y + b.h + SPACING.nodeGapV <= a.y
  );
}

// Auto-adjust overlapping nodes
function resolveOverlaps(nodes) {
  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      if (overlaps(nodes[i], nodes[j])) {
        // Push the second node right or down
        const overlapX = (nodes[i].x + nodes[i].w + SPACING.nodeGapH) - nodes[j].x;
        const overlapY = (nodes[i].y + nodes[i].h + SPACING.nodeGapV) - nodes[j].y;
        
        if (overlapX < overlapY) {
          nodes[j].x += overlapX;
        } else {
          nodes[j].y += overlapY;
        }
      }
    }
  }
  return nodes;
}
```

**Common overlap scenarios and fixes**:

| Scenario | Problem | Fix |
|----------|---------|-----|
| Parallel branches too close | Nodes in adjacent paths overlap horizontally | Increase horizontal spacing between paths |
| Connector labels overlap nodes | Text on arrows covers node content | Offset labels, use shorter text, or bend connectors |
| Dense decision tree | Many outcomes crowd together | Fan out at wider angle, use 2 rows if needed |
| Grouped nodes touch border | Content hits group rectangle edge | Increase group padding |
| Vertical stack too tight | Nodes and connectors blur together | Enforce minimum vertical gap |
| **Annotations overlap boxes** | Callout text covers node content | Position annotations with clearance, use leader lines |
| **Annotations overlap each other** | Multiple labels crowd same area | Stagger positions, use different sides of elements |

### Visibility Verification (MANDATORY for Diagrams/Flowcharts)

**All meaningful content MUST be visible.** Before finalizing any diagram, verify every element is fully visible and correctly positioned.

#### Visibility Verification Checklist

Run this check on EVERY diagram/flowchart:

| Element Type | Verification Criteria |
|--------------|----------------------|
| **Boxes/Shapes** | Fully within slide bounds, not clipped at edges |
| **Text in boxes** | Entire text visible, not truncated or overflowing |
| **Labels** | Readable, not overlapping other elements |
| **Annotations** | Positioned with clear separation, fully visible |
| **Connectors** | Arrows/lines visible, not hidden behind shapes |
| **Group labels** | Section titles visible above grouped content |

#### Automated Visibility Check

```python
from pptx.util import Inches

# Slide bounds (standard 16:9)
SLIDE_WIDTH = Inches(13.33)
SLIDE_HEIGHT = Inches(7.5)
MARGIN = Inches(0.3)  # Safe margin from edges

def verify_element_visibility(elements):
    """
    Verify all diagram elements are visible within slide bounds.
    Returns list of issues found.
    """
    issues = []
    
    for elem in elements:
        x, y, w, h = elem['x'], elem['y'], elem['w'], elem['h']
        name = elem.get('name', elem.get('text', 'unnamed'))
        
        # Check left bound
        if x < MARGIN:
            issues.append(f"'{name}' clips left edge: x={x}, needs x >= {MARGIN}")
        
        # Check right bound
        if x + w > SLIDE_WIDTH - MARGIN:
            issues.append(f"'{name}' clips right edge: x+w={x+w}, max={SLIDE_WIDTH - MARGIN}")
        
        # Check top bound
        if y < MARGIN:
            issues.append(f"'{name}' clips top edge: y={y}, needs y >= {MARGIN}")
        
        # Check bottom bound
        if y + h > SLIDE_HEIGHT - MARGIN:
            issues.append(f"'{name}' clips bottom edge: y+h={y+h}, max={SLIDE_HEIGHT - MARGIN}")
        
        # Check minimum dimensions (text visibility)
        if w < Inches(0.3):
            issues.append(f"'{name}' too narrow: w={w}, may truncate text")
        if h < Inches(0.2):
            issues.append(f"'{name}' too short: h={h}, may truncate text")
    
    return issues

# Usage:
elements = [
    {'name': 'Start', 'x': Inches(0.5), 'y': Inches(1.0), 'w': Inches(1.5), 'h': Inches(0.5)},
    {'name': 'Process A', 'x': Inches(2.5), 'y': Inches(1.0), 'w': Inches(1.8), 'h': Inches(0.6)},
    # ... all boxes, annotations, labels
]

issues = verify_element_visibility(elements)
if issues:
    print("VISIBILITY ISSUES FOUND:")
    for issue in issues:
        print(f"  ⚠️  {issue}")
    # MUST fix before proceeding
else:
    print("✓ All elements visible")
```

#### Text Visibility Within Shapes

Text inside boxes can be truncated even if the box is visible. Verify text fits:

```python
def estimate_text_width(text, font_size_pt, font_name='Arial'):
    """
    Rough estimation of text width.
    Average character width ≈ font_size * 0.5 for proportional fonts.
    """
    avg_char_width = font_size_pt * 0.5 / 72  # Convert to inches
    return len(text) * avg_char_width

def verify_text_fits(text, box_width, font_size_pt, padding=0.15):
    """Check if text fits within box (with padding)."""
    available_width = box_width - Inches(padding * 2)
    text_width = Inches(estimate_text_width(text, font_size_pt))
    
    if text_width > available_width:
        return {
            'fits': False,
            'overflow': text_width - available_width,
            'suggestion': f"Reduce text, increase box width to {text_width + Inches(padding * 2)}, or reduce font size"
        }
    return {'fits': True}

# Check all text elements
for node in nodes:
    result = verify_text_fits(node['label'], node['w'], node['fontSize'])
    if not result['fits']:
        print(f"⚠️  Text overflow in '{node['label']}': {result['suggestion']}")
```

#### Z-Order Verification

Elements can be hidden behind other elements. Verify stacking order:

```python
def check_z_order_issues(elements):
    """
    Check for elements that may be hidden behind others.
    Later elements in list are drawn on top.
    """
    issues = []
    
    for i, elem1 in enumerate(elements):
        for j, elem2 in enumerate(elements):
            if i >= j:
                continue  # Only check each pair once
            
            # Check if elem2 (drawn later) fully covers elem1
            if (elem2['x'] <= elem1['x'] and 
                elem2['y'] <= elem1['y'] and
                elem2['x'] + elem2['w'] >= elem1['x'] + elem1['w'] and
                elem2['y'] + elem2['h'] >= elem1['y'] + elem1['h']):
                
                # elem2 covers elem1 - check if elem2 is opaque
                if elem2.get('fill_opacity', 100) == 100:
                    issues.append(
                        f"'{elem1.get('name', 'element')}' may be hidden behind "
                        f"'{elem2.get('name', 'element')}'"
                    )
    
    return issues
```

#### Position Verification Report

Generate a comprehensive verification report before finalizing:

```python
def generate_visibility_report(elements, annotations, connectors):
    """Generate full visibility verification report."""
    report = []
    report.append("=" * 50)
    report.append("DIAGRAM VISIBILITY VERIFICATION REPORT")
    report.append("=" * 50)
    
    # 1. Bound checks
    report.append("\n[1] BOUND CHECKS")
    bound_issues = verify_element_visibility(elements + annotations)
    if bound_issues:
        for issue in bound_issues:
            report.append(f"  ❌ {issue}")
    else:
        report.append("  ✓ All elements within slide bounds")
    
    # 2. Text overflow checks
    report.append("\n[2] TEXT OVERFLOW CHECKS")
    text_issues = 0
    for elem in elements:
        if 'label' in elem and 'w' in elem:
            result = verify_text_fits(elem['label'], elem['w'], elem.get('fontSize', 11))
            if not result['fits']:
                report.append(f"  ❌ '{elem['label']}': {result['suggestion']}")
                text_issues += 1
    if text_issues == 0:
        report.append("  ✓ All text fits within containers")
    
    # 3. Z-order checks
    report.append("\n[3] Z-ORDER (STACKING) CHECKS")
    z_issues = check_z_order_issues(elements)
    if z_issues:
        for issue in z_issues:
            report.append(f"  ⚠️  {issue}")
    else:
        report.append("  ✓ No hidden elements detected")
    
    # 4. Summary
    report.append("\n" + "=" * 50)
    total_issues = len(bound_issues) + text_issues + len(z_issues)
    if total_issues == 0:
        report.append("✓ VERIFICATION PASSED - All content visible")
    else:
        report.append(f"❌ VERIFICATION FAILED - {total_issues} issue(s) found")
        report.append("FIX ALL ISSUES BEFORE FINALIZING")
    report.append("=" * 50)
    
    return "\n".join(report)
```

#### JavaScript Visibility Check (pptxgenjs)

```javascript
const SLIDE_WIDTH = 13.33;  // inches (16:9)
const SLIDE_HEIGHT = 7.5;
const MARGIN = 0.3;

function verifyVisibility(elements) {
  const issues = [];
  
  elements.forEach((elem, i) => {
    const { x, y, w, h, text } = elem;
    const name = text || `Element ${i}`;
    
    // Bound checks
    if (x < MARGIN) issues.push(`'${name}' clips left`);
    if (x + w > SLIDE_WIDTH - MARGIN) issues.push(`'${name}' clips right`);
    if (y < MARGIN) issues.push(`'${name}' clips top`);
    if (y + h > SLIDE_HEIGHT - MARGIN) issues.push(`'${name}' clips bottom`);
    
    // Minimum size for visibility
    if (w < 0.3) issues.push(`'${name}' too narrow (w=${w})`);
    if (h < 0.2) issues.push(`'${name}' too short (h=${h})`);
  });
  
  if (issues.length > 0) {
    console.error("VISIBILITY ISSUES:");
    issues.forEach(issue => console.error(`  - ${issue}`));
    throw new Error(`${issues.length} visibility issue(s) found. Fix before rendering.`);
  }
  
  console.log("✓ Visibility check passed");
}

// Call before rendering
verifyVisibility([...nodes, ...annotations, ...labels]);
```

#### Visibility Fix Strategies

| Issue | Cause | Fix |
|-------|-------|-----|
| Element clips edge | Positioned too close to slide boundary | Move inward by at least MARGIN (0.3") |
| Text truncated | Box too small for text content | Increase box width/height, reduce font, or abbreviate text |
| Element hidden | Covered by another element | Reorder elements (draw background first), or use transparency |
| Label overlaps | Insufficient spacing | Apply annotation placement strategy (see below) |
| Connector invisible | Hidden behind shapes | Draw connectors after shapes, or use z-index |

**CRITICAL**: If visibility check fails, DO NOT proceed. Fix all issues first.

### Annotation Placement Strategy

**CRITICAL: NEVER remove annotations or boxes to solve overlap issues.** Annotations and boxes represent logic — removing them loses meaning. Instead, try harder to adjust spacing.

**Resolution priority**:
1. Reposition the overlapping element to a different side
2. Increase spacing between all elements in the area
3. Reduce font size slightly (minimum 9pt)
4. Use leader lines to place annotation further away
5. Wrap text to make annotation narrower but taller
6. Expand the overall diagram area if slide has room
7. **LAST RESORT**: Split diagram across two slides, but keep ALL elements

Annotations (labels, callouts, notes) need careful positioning to avoid overlapping nodes or each other.

```javascript
const ANNOTATION = {
  minDistanceFromNode: 0.15,   // Minimum gap between annotation and any node
  minDistanceBetween: 0.1,    // Minimum gap between two annotations
  preferredSides: ['right', 'top', 'bottom', 'left'],  // Try in this order
  maxWidth: 1.5,              // Wrap text if wider
  minFontSize: 9,             // Never go below this
  maxOffsetDistance: 1.0      // How far to push before considering other solutions
};

// Find clear position for annotation near a target
// NEVER returns null - always finds a position, even if far offset
function placeAnnotation(target, text, existingElements) {
  const sides = {
    right:  { x: target.x + target.w + ANNOTATION.minDistanceFromNode, y: target.y + target.h / 2 },
    left:   { x: target.x - ANNOTATION.minDistanceFromNode - 1.0, y: target.y + target.h / 2 },
    top:    { x: target.x + target.w / 2, y: target.y - ANNOTATION.minDistanceFromNode - 0.3 },
    bottom: { x: target.x + target.w / 2, y: target.y + target.h + ANNOTATION.minDistanceFromNode }
  };
  
  // Try each side until finding one without overlap
  for (const side of ANNOTATION.preferredSides) {
    const pos = sides[side];
    const annotationRect = { x: pos.x, y: pos.y, w: 1.0, h: 0.3 };
    
    const hasOverlap = existingElements.some(el => overlaps(annotationRect, el));
    if (!hasOverlap) {
      return { ...pos, side };
    }
  }
  
  // Fallback strategy: try increasing offsets until we find space
  // NEVER give up - always place the annotation somewhere
  for (let offset = 0.3; offset <= ANNOTATION.maxOffsetDistance; offset += 0.2) {
    for (const side of ANNOTATION.preferredSides) {
      const basePos = sides[side];
      const offsetPos = {
        x: basePos.x + (side === 'right' ? offset : side === 'left' ? -offset : 0),
        y: basePos.y + (side === 'bottom' ? offset : side === 'top' ? -offset : 0)
      };
      const annotationRect = { x: offsetPos.x, y: offsetPos.y, w: 1.0, h: 0.3 };
      
      if (!existingElements.some(el => overlaps(annotationRect, el))) {
        return { ...offsetPos, side, useLeaderLine: true };
      }
    }
  }
  
  // Ultimate fallback: place far right with leader line
  // This ensures annotation is ALWAYS placed, never removed
  return { 
    x: Math.max(...existingElements.map(e => e.x + e.w)) + 0.3,
    y: target.y,
    side: 'far-right',
    useLeaderLine: true
  };
}

// Track all placed elements for collision detection
const allElements = [...nodes];  // Start with nodes

annotations.forEach(ann => {
  const position = placeAnnotation(ann.target, ann.text, allElements);
  
  // Draw annotation - ALWAYS drawn, never skipped
  slide.addText(ann.text, {
    x: position.x, y: position.y, w: 1.2, h: 0.3,
    fontSize: 10, color: "64748B", italic: true
  });
  
  // Leader line connects distant annotations to their target
  if (position.useLeaderLine || position.side === 'right' || position.side === 'left') {
    const targetCenter = { 
      x: ann.target.x + ann.target.w / 2, 
      y: ann.target.y + ann.target.h / 2 
    };
    slide.addShape(pres.shapes.LINE, {
      x: Math.min(position.x, targetCenter.x),
      y: Math.min(position.y + 0.15, targetCenter.y),
      w: Math.abs(position.x - targetCenter.x) || 0.01,
      h: Math.abs(position.y + 0.15 - targetCenter.y) || 0.01,
      line: { color: "CBD5E1", width: 0.5, dashType: "dot" }
    });
  }
  
  // Register annotation as placed element
  allElements.push({ x: position.x, y: position.y, w: 1.2, h: 0.3 });
});
```

**Key principle**: The `placeAnnotation` function NEVER returns failure. It always finds a position, using progressively more aggressive offsets and leader lines if needed.

### Connector Edge Attachment Points

When connectors merge or split, attach them at **edge midpoints** for clean visuals.

```
Edge attachment points on a rectangle:

              top-center
                  ┃
          ┌───────●───────┐
          │               │
left-mid ●│               │● right-mid
          │               │
          └───────●───────┘
                  ┃
            bottom-center
```

```javascript
// Get attachment point at edge midpoint
function getEdgeMidpoint(node, edge) {
  const points = {
    top:    { x: node.x + node.w / 2, y: node.y },
    bottom: { x: node.x + node.w / 2, y: node.y + node.h },
    left:   { x: node.x,              y: node.y + node.h / 2 },
    right:  { x: node.x + node.w,     y: node.y + node.h / 2 }
  };
  return points[edge];
}

// For merge: multiple sources → single target
function drawMergeConnectors(slide, pres, sourceNodes, targetNode, targetEdge = 'top') {
  const targetPoint = getEdgeMidpoint(targetNode, targetEdge);
  
  sourceNodes.forEach((source, i) => {
    // Determine which edge to exit from based on relative position
    let sourceEdge = 'bottom';  // default
    if (source.y > targetNode.y + targetNode.h) sourceEdge = 'top';
    if (source.x + source.w < targetNode.x) sourceEdge = 'right';
    if (source.x > targetNode.x + targetNode.w) sourceEdge = 'left';
    
    const sourcePoint = getEdgeMidpoint(source, sourceEdge);
    
    // Draw connector with elbow if needed
    if (sourceEdge === 'bottom' && targetEdge === 'top') {
      // Vertical connection - may need horizontal jog
      const midY = (sourcePoint.y + targetPoint.y) / 2;
      
      // Vertical down from source
      drawLine(slide, pres, sourcePoint.x, sourcePoint.y, sourcePoint.x, midY);
      // Horizontal to align with target
      drawLine(slide, pres, sourcePoint.x, midY, targetPoint.x, midY);
      // Vertical down to target (with arrow)
      drawLine(slide, pres, targetPoint.x, midY, targetPoint.x, targetPoint.y, true);
    } else {
      // Direct line for other cases
      drawLine(slide, pres, sourcePoint.x, sourcePoint.y, targetPoint.x, targetPoint.y, true);
    }
  });
}

// Helper to draw line segment
function drawLine(slide, pres, x1, y1, x2, y2, hasArrow = false) {
  slide.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2),
    y: Math.min(y1, y2),
    w: Math.abs(x2 - x1) || 0.01,  // Avoid zero width
    h: Math.abs(y2 - y1) || 0.01,
    line: { 
      color: "64748B", 
      width: 1.5,
      endArrowType: hasArrow ? "triangle" : undefined
    }
  });
}
```

**Merge/Split Best Practices**:

| Pattern | Edge Usage | Visual Result |
|---------|------------|---------------|
| Multiple sources → one target | All enter target's top edge | Clean funnel shape |
| One source → multiple targets | All exit source's bottom edge | Clean fan-out |
| Side-by-side merge | Enter from left/right edges | Horizontal convergence |
| Mixed directions | Use elbow connectors | Avoid diagonal crossings |

**Visual QA for spacing**:
```
When reviewing diagrams, check:
- [ ] Can you see clear whitespace between every pair of adjacent nodes?
- [ ] Do connector lines have visible gaps from node edges?
- [ ] Are labels readable without overlapping other elements?
- [ ] Is there breathing room inside grouped sections?
- [ ] Do annotations have clear space from nodes and each other?
- [ ] Do merge points enter at clean edge midpoints?
```

### Section Grouping Pattern

```python
def draw_section_group(slide, pres, x, y, w, h, label, nodes):
    """Draw a group of nodes with background and label."""
    
    # Background rectangle for grouping
    slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w, h,
        fill: { color: "F8FAFC", transparency: 50 },
        line: { color: "CBD5E1", width: 1, dashType: "dash" }
    });
    
    # Section label
    slide.addText(label, {
        x: x + 0.1, y: y + 0.1, w: w - 0.2, h: 0.3,
        fontSize: 10, bold: true, color: "64748B"
    });
    
    # Draw nodes inside the group
    nodes.forEach(node => drawNode(slide, pres, node));
```

### Fork-and-Merge Pattern

```
        ┌─────────┐
        │  Start  │
        └────┬────┘
             │
        ┌────▼────┐
        │ Decide  │
        └────┬────┘
     ┌───────┼───────┐
     │       │       │
┌────▼───┐ ┌─▼──┐ ┌──▼───┐
│ Path A │ │ B  │ │ Path C│   ← Multiple parallel paths OK
└────┬───┘ └─┬──┘ └──┬───┘
     │       │       │
     └───────┼───────┘
             │
        ┌────▼────┐
        │  Merge  │               ← Paths converge
        └────┬────┘
             │
        ┌────▼────┐
        │   End   │
        └─────────┘
```

```javascript
// Fork pattern - one input, multiple outputs
function drawFork(slide, pres, sourceNode, targetNodes) {
  const sourceBottom = sourceNode.y + sourceNode.h;
  const forkY = sourceBottom + 0.2;
  
  // Vertical line down from source
  slide.addShape(pres.shapes.LINE, {
    x: sourceNode.x + sourceNode.w / 2,
    y: sourceBottom,
    w: 0, h: 0.2,
    line: { color: "64748B", width: 1.5 }
  });
  
  // Horizontal spread line
  const leftmost = Math.min(...targetNodes.map(n => n.x + n.w / 2));
  const rightmost = Math.max(...targetNodes.map(n => n.x + n.w / 2));
  
  slide.addShape(pres.shapes.LINE, {
    x: leftmost, y: forkY,
    w: rightmost - leftmost, h: 0,
    line: { color: "64748B", width: 1.5 }
  });
  
  // Lines down to each target
  targetNodes.forEach(target => {
    slide.addShape(pres.shapes.LINE, {
      x: target.x + target.w / 2,
      y: forkY,
      w: 0, h: target.y - forkY,
      line: { color: "64748B", width: 1.5, endArrowType: "triangle" }
    });
  });
}

// Merge pattern - multiple inputs, one output
function drawMerge(slide, pres, sourceNodes, targetNode) {
  // Similar logic, arrows pointing inward to merge point
}
```

### python-pptx Connector Safety (CRITICAL)

**When drawing connectors with python-pptx, use `pptx.oxml.parse_xml()` instead of `lxml.etree.SubElement()`.**

Using `lxml.etree.SubElement()` directly can cause file corruption. The safe pattern:

```python
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsmap

def add_connector_safe(slide, start_shape, end_shape):
    """Add connector using parse_xml for safety."""
    
    # Create connector shape via parse_xml (NOT lxml.etree.SubElement)
    connector_xml = f'''
    <p:cxnSp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
             xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
        <p:nvCxnSpPr>
            <p:cNvPr id="0" name="Connector"/>
            <p:cNvCxnSpPr/>
            <p:nvPr/>
        </p:nvCxnSpPr>
        <p:spPr>
            <a:xfrm>
                <a:off x="0" y="0"/>
                <a:ext cx="914400" cy="0"/>
            </a:xfrm>
            <a:prstGeom prst="straightConnector1">
                <a:avLst/>
            </a:prstGeom>
            <a:ln w="19050">
                <a:solidFill>
                    <a:srgbClr val="64748B"/>
                </a:solidFill>
                <a:tailEnd type="triangle"/>
            </a:ln>
        </p:spPr>
    </p:cxnSp>
    '''
    
    connector_element = parse_xml(connector_xml)
    slide._spTree.append(connector_element)
    
    return connector_element

# BAD - can corrupt file:
# from lxml.etree import SubElement
# connector = SubElement(spTree, 'p:cxnSp')  # DON'T DO THIS

# GOOD - safe:
# connector = parse_xml(connector_xml_string)
```

**Why this matters**: python-pptx uses specific namespace handling. Direct lxml manipulation bypasses this and can create invalid OOXML, causing PowerPoint to report file corruption.

### OOXML Coordinate Requirements (CRITICAL)

**All EMU coordinates MUST be integers.** Float values cause PowerPoint to remove elements during repair.

```python
from pptx.util import Inches, Emu

# BAD - Inches() returns float-based Emu, can cause issues:
x = Inches(1.5)  # This is fine for most python-pptx APIs
# But when building raw XML, ALWAYS convert to int:

# GOOD - Always int() for raw XML coordinates:
def emu_int(inches):
    """Convert inches to integer EMU (914400 EMU per inch)."""
    return int(Inches(inches))

# Usage in XML strings:
x_emu = emu_int(1.5)  # 1371600
y_emu = emu_int(2.0)  # 1828800

connector_xml = f'''
<a:off x="{x_emu}" y="{y_emu}"/>
<a:ext cx="{emu_int(3.0)}" cy="0"/>
'''

# Common conversion helper:
def to_emu(value):
    """Convert various inputs to integer EMU."""
    if isinstance(value, (int, float)):
        # Assume inches if raw number
        return int(value * 914400)
    elif hasattr(value, '__int__'):
        # Already Emu or similar
        return int(value)
    return int(value)
```

**EMU Reference**:
- 1 inch = 914400 EMU
- 1 point = 12700 EMU
- 1 cm = 360000 EMU

### Flowchart Pattern

```javascript
function drawFlowchart(slide, pres, nodes, connections) {
  const boxWidth = 1.8;
  const boxHeight = 0.6;
  const arrowGap = 0.3;
  
  nodes.forEach((node, i) => {
    const x = node.x;
    const y = node.y;
    
    // Decision diamond vs process rectangle
    if (node.type === "decision") {
      slide.addShape(pres.shapes.DIAMOND, {
        x, y, w: boxWidth, h: boxHeight * 1.2,
        fill: { color: "FEF3C7" },
        line: { color: "D97706", width: 1 }
      });
    } else {
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y, w: boxWidth, h: boxHeight,
        fill: { color: "F1F5F9" },
        line: { color: "94A3B8", width: 1 }
      });
    }
    
    slide.addText(node.label, {
      x, y, w: boxWidth, h: boxHeight,
      fontSize: 11, align: "center", valign: "middle",
      color: "1E293B"
    });
  });
  
  // Draw arrows between nodes
  connections.forEach(conn => {
    const from = nodes[conn.from];
    const to = nodes[conn.to];
    slide.addShape(pres.shapes.LINE, {
      x: from.x + boxWidth, 
      y: from.y + boxHeight / 2,
      w: to.x - (from.x + boxWidth),
      h: 0,
      line: { color: "64748B", width: 1.5, endArrowType: "triangle" }
    });
  });
}
```

### Architecture Diagram Pattern

```javascript
function drawArchitectureDiagram(slide, pres, components) {
  components.forEach(comp => {
    // Component box
    slide.addShape(pres.shapes.RECTANGLE, {
      x: comp.x, y: comp.y, w: comp.w, h: comp.h,
      fill: { color: comp.fill || "F1F5F9" },
      line: { color: "94A3B8", width: 1 }
    });
    
    // Component label
    slide.addText(comp.name, {
      x: comp.x, y: comp.y, w: comp.w, h: 0.4,
      fontSize: 12, bold: true, align: "center",
      color: "1E293B"
    });
    
    // Sub-components if any
    if (comp.children) {
      comp.children.forEach((child, i) => {
        const childY = comp.y + 0.5 + i * 0.35;
        slide.addText(child, {
          x: comp.x + 0.1, y: childY, w: comp.w - 0.2, h: 0.3,
          fontSize: 10, color: "64748B"
        });
      });
    }
  });
}
```

### Table Pattern (Native PowerPoint)

```javascript
function drawTable(slide, data, options) {
  const { x, y, w, colWidths } = options;
  const rowHeight = 0.4;
  
  slide.addTable(data.map((row, rowIndex) => 
    row.map(cell => ({
      text: cell,
      options: {
        fill: { color: rowIndex === 0 ? "F9FAFB" : (rowIndex % 2 === 0 ? "FAFAFA" : "FFFFFF") },
        bold: rowIndex === 0,
        fontSize: rowIndex === 0 ? 12 : 11,
        color: "1E293B",
        border: { pt: 0.5, color: "E2E8F0" },
        valign: "middle"
      }
    }))
  ), {
    x, y, w,
    colW: colWidths,
    rowH: rowHeight
  });
}
```

### Cumulative Layout Pattern (python-pptx) - CRITICAL

**When placing multiple elements vertically, NEVER use hardcoded Y positions.**
Always track the cumulative top position to prevent overlaps.

This pattern prevents the most common layout bug: elements overlapping because
absolute Y positions don't account for variable element heights.

#### Standard Constants

```python
from pptx.util import Inches

# Layout constants
ROW_HEIGHT = Inches(0.35)    # Standard table row height
DEFAULT_GAP = Inches(0.15)   # Gap between elements
CONTENT_TOP = Inches(1.4)    # Content area starts below title

def get_next_top(current_top, element_height, gap=None):
    """Calculate next element's Y position after placing current element."""
    if gap is None:
        gap = DEFAULT_GAP
    return current_top + element_height + gap
```

#### Table Creation with Height Return

**CRITICAL**: Table creation functions MUST return the table height for positioning.

```python
def create_table(slide, left, top, rows, cols, data, row_height=None):
    """Create table and return (table, height) tuple."""
    if row_height is None:
        row_height = ROW_HEIGHT
    
    table_height = rows * row_height
    # ... create table using python-pptx ...
    
    return table, table_height  # CRITICAL: return height for positioning
```

#### Usage Pattern

```python
# CORRECT: Cumulative positioning
current_top = CONTENT_TOP  # Start below title

# Place first table
table1, height1 = create_table(slide, left, current_top, rows=5, ...)
current_top = get_next_top(current_top, height1)

# Place text box after table
add_text_box(slide, left, current_top, width, Inches(0.3), "Description")
current_top = get_next_top(current_top, Inches(0.3))

# Place second table after text
table2, height2 = create_table(slide, left, current_top, rows=3, ...)
current_top = get_next_top(current_top, height2)

# Continue pattern for all subsequent elements
```

#### Anti-Pattern (Causes Overlaps)

```python
# BAD - Hardcoded absolute Y positions
create_table(slide, left, Inches(1.4), rows=5, ...)   # Fixed position
add_text_box(slide, left, Inches(3.0), ...)           # OVERLAP if table > 1.6" tall
create_table(slide, left, Inches(3.5), rows=8, ...)   # OVERLAP guaranteed

# WHY THIS FAILS:
# - If first table has 10 rows instead of 5, it extends past Inches(3.0)
# - The text box and second table will overlap the first table
# - You cannot predict exact heights when content varies
```

#### Common Height Estimates

Use these for `get_next_top()` when element height isn't returned:

| Element Type | Approximate Height |
|--------------|-------------------|
| Table row | `Inches(0.35)` |
| Single line text | `Inches(0.25)` |
| Two-line text | `Inches(0.45)` |
| Code block (5 lines) | `Inches(1.0)` |
| Section header | `Inches(0.3)` |
| Stat bar | `Inches(0.55)` |

#### Verification

After generating a slide with multiple elements, check:
- [ ] No hardcoded absolute Y values below `CONTENT_TOP`
- [ ] Every element's Y position derived from `get_next_top()`
- [ ] Table heights captured and used for positioning
- [ ] Visual inspection confirms no overlaps

### Overflow Detection Formula (CRITICAL - CHECK BEFORE GENERATING)

**Always calculate if content fits BEFORE generating the slide.**

```python
from pptx.util import Inches

# Slide constraints
SLIDE_HEIGHT = Inches(7.5)
CONTENT_TOP = Inches(1.4)
MARGIN_BOTTOM = Inches(0.3)
AVAILABLE_HEIGHT = SLIDE_HEIGHT - CONTENT_TOP - MARGIN_BOTTOM  # ~5.8 inches

def estimate_content_height(elements):
    """
    Estimate total vertical height needed for slide content.
    Returns (total_height, fits_on_slide, overflow_amount)
    """
    total = Inches(0)
    gap = Inches(0.15)
    
    for elem in elements:
        total += elem['height'] + gap
    
    fits = total <= AVAILABLE_HEIGHT
    overflow = total - AVAILABLE_HEIGHT if not fits else Inches(0)
    
    return total, fits, overflow

# Usage BEFORE generating:
elements = [
    {'name': 'intro_text', 'height': Inches(0.35)},
    {'name': 'table_1', 'height': Inches(0.35) * 8},  # 8-row table
    {'name': 'section_title', 'height': Inches(0.3)},
    {'name': 'table_2', 'height': Inches(0.35) * 5},  # 5-row table
    {'name': 'code_box', 'height': Inches(1.2)},
    {'name': 'conclusion', 'height': Inches(0.35)},
]

total, fits, overflow = estimate_content_height(elements)
if not fits:
    print(f"⚠️ OVERFLOW DETECTED: {overflow} inches beyond slide boundary")
    print("→ Apply rescue pattern: multi-column or content condensation")
```

**Key insight**: If overflow is detected, STOP and apply rescue patterns below BEFORE generating.

### Dense Content Layout Rescue Patterns

When cumulative positioning shows content will overflow, apply these strategies **in order of preference**.

#### Rescue Strategy 1: Multi-Column Layout

Convert vertical stack to 2-3 columns. Most effective rescue.

```python
# BEFORE (vertical overflow):
# current_top = CONTENT_TOP
# table_1 at current_top
# table_2 below table_1
# table_3 below table_2  ← OVERFLOWS

# AFTER (2-column rescue):
left_col_x = Inches(0.5)
right_col_x = Inches(6.8)
col_width = Inches(6.0)

# Left column elements
table_1 at (left_col_x, CONTENT_TOP)
table_2 at (left_col_x, below table_1)

# Right column elements (independent Y tracking)
table_3 at (right_col_x, CONTENT_TOP)
info_box at (right_col_x, below table_3)

# Conclusion spans full width at bottom
conclusion at (MARGIN_LEFT, max(left_bottom, right_bottom))
```

**Column width options:**

| Layout | Left X | Right X | Column Width |
|--------|--------|---------|--------------|
| 2-column equal | `Inches(0.5)` | `Inches(6.8)` | `Inches(6.0)` |
| 2-column 60/40 | `Inches(0.5)` | `Inches(8.0)` | Left: `Inches(7.2)`, Right: `Inches(4.8)` |
| 3-column | `Inches(0.5)`, `Inches(4.5)`, `Inches(8.8)` | `Inches(3.8)` each |

#### Rescue Strategy 2: Bottom Section Split

When only the bottom section overflows, split it into side-by-side elements:

```python
# Pattern: Two tables side-by-side + full-width conclusion

# Calculate where split starts
bottom_section_top = get_next_top(last_full_width_element_top, last_height, Inches(0.12))

# Two columns for bottom tables
left_col_x = Inches(0.5)
right_col_x = Inches(5.3)
col_width = Inches(4.6)

# Left: Pros/Cons or similar
left_title at (left_col_x, bottom_section_top)
left_table at (left_col_x, below left_title)

# Right: Summary or metrics
right_title at (right_col_x, bottom_section_top)
right_table at (right_col_x, below right_title)

# Full-width conclusion below both
max_bottom = max(left_table_bottom, right_table_bottom)
conclusion at (MARGIN_LEFT, max_bottom + gap)
```

#### Rescue Strategy 3: Content Condensation

Reduce content size while preserving all information:

| Technique | Before | After | Savings |
|-----------|--------|-------|---------|
| Shorten cell text | "复用现有基础设施投资" | "复用现有基础设施" | ~20% width |
| Reduce font | `Pt(9)` | `Pt(8)` | ~10% height per row |
| Consolidate rows | 3 similar items | 1 combined row | 2 rows |
| Narrower columns | `Inches(3.5)` | `Inches(2.8)` | Enables more columns |

```python
# Font size thresholds
NORMAL_TABLE_FONT = Pt(9)    # Standard readability
DENSE_TABLE_FONT = Pt(8)     # Dense but readable
MINIMUM_TABLE_FONT = Pt(7)   # Absolute minimum (use sparingly)

# Apply condensation:
create_table(slide, x, y, rows, cols, data,
    col_widths=[Inches(1.0), Inches(1.8), Inches(1.8)],  # Narrower
    font_size=Pt(8)  # Smaller
)
```

**Condensation guidelines:**
- Pt(8) is the default "dense mode" font - still readable
- Pt(7) is the absolute minimum - only for auxiliary info
- Never remove rows/columns - condense text instead
- Keep headers at Pt(9) minimum for hierarchy

#### Rescue Strategy 4: Row Reduction by Consolidation

Reduce table rows by combining similar items:

```python
# BEFORE (12 rows):
data = [
    ["Header", "Col1", "Col2"],
    ["Format Check 1", "v", ""],
    ["Format Check 2", "v", ""],
    ["Format Check 3", "v", ""],
    ["Lint Check 1", "v", ""],
    ["Lint Check 2", "v", ""],
    # ... 7 more rows
]

# AFTER (6 rows via consolidation):
data = [
    ["Header", "Col1", "Col2"],
    ["Format Checks", "3种", "clang-format, black, isort"],
    ["Lint Checks", "2种", "clang-tidy, cppcheck"],
    # ... fewer, denser rows
]
```

#### Rescue Decision Tree

```
Content height > Available height?
├── NO: Use standard cumulative layout
└── YES: How much overflow?
    ├── < 1 inch: Apply Strategy 3 (condensation)
    ├── 1-2 inches: Apply Strategy 2 (bottom split) + Strategy 3
    └── > 2 inches: Apply Strategy 1 (multi-column) + Strategy 3
```

#### Multi-Column Y-Position Independence

**CRITICAL**: Each column tracks its own Y position independently.

```python
# Wrong - single Y tracker across columns causes misalignment:
current_top = CONTENT_TOP
# Left element
# current_top = get_next_top(...)  
# Right element uses same current_top ← WRONG

# Correct - independent Y trackers:
left_current_top = CONTENT_TOP
right_current_top = CONTENT_TOP

# Left column
left_table at (left_x, left_current_top)
left_current_top = get_next_top(left_current_top, left_table_height)
left_code at (left_x, left_current_top)
left_current_top = get_next_top(left_current_top, left_code_height)

# Right column (independent)
right_table at (right_x, right_current_top)
right_current_top = get_next_top(right_current_top, right_table_height)
right_info at (right_x, right_current_top)
right_current_top = get_next_top(right_current_top, right_info_height)

# Full-width element below both columns
final_top = max(left_current_top, right_current_top) + gap
conclusion at (MARGIN_LEFT, final_top)
```

---

## Code Snippets

Include **real code from the researched repo** when it helps explain concepts.

### When to Include Code

| Scenario | Include Code? |
|----------|---------------|
| Explaining implementation detail | Yes - show the actual code |
| Demonstrating API usage | Yes - real example from codebase |
| Conceptual explanation | Maybe - if code clarifies |
| High-level architecture | No - use diagrams instead |

### Code Snippet Guidelines

- **Short**: 5-15 lines max per slide
- **Descriptive**: Pick code that demonstrates the point clearly
- **Real**: Extract from actual codebase, not invented examples
- **Highlighted**: Use bold or color for key lines
- **Annotated**: Add brief comments if logic is non-obvious

### Code Block Pattern

```javascript
function drawCodeBlock(slide, code, options) {
  const { x, y, w, h, highlightLines } = options;
  
  // Background
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h,
    fill: { color: "1E293B" },  // Dark background
    line: { color: "1E293B" }
  });
  
  // Code text
  const lines = code.split('\n');
  lines.forEach((line, i) => {
    const isHighlighted = highlightLines?.includes(i);
    const lineY = y + 0.15 + i * 0.25;
    
    if (isHighlighted) {
      slide.addShape(pres.shapes.RECTANGLE, {
        x, y: lineY - 0.02, w, h: 0.25,
        fill: { color: "374151" }
      });
    }
    
    slide.addText(line, {
      x: x + 0.15, y: lineY, w: w - 0.3, h: 0.25,
      fontSize: 10, fontFace: "Consolas",
      color: isHighlighted ? "FBBF24" : "E5E7EB"
    });
  });
}

// Usage example:
const codeSnippet = `def attention(query, key, value):
    scores = torch.matmul(query, key.T)
    scores = scores / math.sqrt(d_k)  # Scale
    weights = F.softmax(scores, dim=-1)
    return torch.matmul(weights, value)`;

drawCodeBlock(slide, codeSnippet, {
  x: 0.5, y: 2.5, w: 5, h: 1.8,
  highlightLines: [2]  // Highlight the scaling line
});
```

### Finding Code to Include

During research phase, extract relevant snippets:

```typescript
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Find attention implementation code",
  prompt=`Find the actual attention computation code in this codebase.
    I need a SHORT (5-15 lines) snippet that clearly shows:
    1. The core computation
    2. The scaling factor
    Extract the most illustrative section for a presentation slide.`
)
```

Store in research notes:
```markdown
## Code Snippet for Slide 5

**Source**: src/attention.py:45-52
**Purpose**: Shows scaled dot-product attention formula

\`\`\`python
def attention(query, key, value):
    scores = torch.matmul(query, key.T)
    scores = scores / math.sqrt(d_k)  # Scaling prevents gradient issues
    weights = F.softmax(scores, dim=-1)
    return torch.matmul(weights, value)
\`\`\`

**Key line**: Line 3 (scaling) - highlight this on slide
```

---

## Visual QA Checklist

**Every slide MUST pass this checklist before confirmation.**

### QA Category 1: Content Accuracy and Completeness

| Check | Pass Criteria |
|-------|---------------|
| **Claims verified** | Every factual claim has been verified against primary sources |
| **Sources documented** | Research notes include source citations for key facts |
| **No speculation** | Unverified claims marked as such or removed |
| **Complete coverage** | All planned content points are addressed |
| **No missing context** | Terms defined before use, concepts explained |
| **Code snippets accurate** | Code examples are real (from codebase), not invented |
| **Numbers verified** | Statistics, percentages, metrics cross-checked |

**Verification process:**
```
For EACH claim on slide:
  1. Is this verified from a primary source? 
     - If NO → Research or mark as unverified
  2. Is the source documented in research notes?
     - If NO → Add source citation
  3. Is context sufficient for audience to understand?
     - If NO → Add contextual explanation
```

### QA Category 2: Visual Layout and Readability

| Check | Pass Criteria |
|-------|---------------|
| **No clipping** | All text fully visible, nothing cut off at edges |
| **Readable text** | Sufficient contrast, appropriate sizes (min 10pt body, 9pt annotations) |
| **Balanced whitespace** | No large empty areas, no cramped sections |
| **Logical flow** | Content arranged in natural reading order (top→bottom, left→right) |
| **Hierarchy clear** | Title > Subtitle > Body > Annotations visually distinguished |
| **Margins consistent** | 0.5" minimum from slide edges |

### QA Category 3: Overlapping Elements and Spacing Issues

| Check | Pass Criteria |
|-------|---------------|
| **No overlapping** | Text doesn't overlap shapes, images, or other text |
| **Element separation** | Minimum 0.1" gap between adjacent elements |
| **Text padding** | Text has 0.1"+ padding inside containers |
| **Connector clearance** | Lines don't pass through text or shapes |
| **Annotation placement** | Labels don't cover content they describe |
| **Group boundaries** | Grouped elements have visible separation from group border |

### QA Category 4: Data Presentation Clarity

| Check | Pass Criteria |
|-------|---------------|
| **Tables readable** | Headers clear, columns aligned, rows distinguishable |
| **Charts labeled** | Axes labeled, legends present, units specified |
| **Diagrams clear** | Flow direction obvious, relationships explicit |
| **Numbers formatted** | Consistent decimal places, thousands separators where appropriate |
| **Comparisons fair** | Scales consistent, baselines not misleading |
| **Key insights highlighted** | Most important data points visually emphasized |

**Data-specific checks:**
```
For tables:
  - Can you read every cell at 100% zoom?
  - Is the header row visually distinct?
  - Are column widths appropriate for content?

For charts/graphs:
  - Is the chart type appropriate for the data?
  - Are all data points visible (not overlapping)?
  - Is the legend positioned without obscuring data?

For flowcharts:
  - Is the flow direction clear (arrows visible)?
  - Are decision outcomes labeled?
  - Can you trace every path from start to end?
```

### QA Category 5: Professional Design Consistency

| Check | Pass Criteria |
|-------|---------------|
| **Consistent alignment** | Elements align to grid, margins consistent across slides |
| **Purposeful colors** | Colors serve a function (grouping, emphasis, data encoding) |
| **Font consistency** | Same fonts used throughout (header font, body font, code font) |
| **Style uniformity** | Similar elements styled identically across slides |
| **Native elements** | Tables/diagrams use shapes, not text art or ASCII |
| **Code legible** | Monospace font, dark background, adequate size |
| **No visual noise** | Avoid decorative elements that don't convey information |
| **Template adherence** | If using template, style matches template theme |

**Consistency cross-check:**
```
Compare current slide with previous confirmed slides:
  - Same header font/size/color?
  - Same body font/size/color?
  - Same margin spacing?
  - Same color palette?
  - Same diagram styling (box colors, connector styles)?
```

### Automated Checks (run always)

```bash
# Render and convert
node slides/slide-N.js
python3 scripts/office/soffice.py --headless --convert-to pdf slides/slide-N.pptx
pdftoppm -jpeg -r 150 slides/slide-N.pdf preview
```

### OOXML Compliance Check (CRITICAL for python-pptx)

Before finalizing any slide generated with python-pptx, verify OOXML compliance:

```python
import zipfile
import re
from pathlib import Path

def check_ooxml_compliance(pptx_path):
    """Validate OOXML compliance - especially coordinate integers."""
    issues = []
    
    with zipfile.ZipFile(pptx_path, 'r') as z:
        for name in z.namelist():
            if name.endswith('.xml'):
                content = z.read(name).decode('utf-8')
                
                # Check for float values in coordinate attributes
                # These MUST be integers in OOXML
                coord_attrs = re.findall(
                    r'(x|y|cx|cy|w|h)="([^"]+)"', 
                    content
                )
                for attr, value in coord_attrs:
                    if '.' in value or 'e' in value.lower():
                        issues.append(
                            f"{name}: {attr}=\"{value}\" - MUST be integer"
                        )
                
                # Check for EMU values that look like floats
                emu_pattern = re.findall(r'val="(\d+\.\d+)"', content)
                for val in emu_pattern:
                    issues.append(f"{name}: val=\"{val}\" - float in EMU")
    
    return issues

# Usage:
issues = check_ooxml_compliance("slide-5.pptx")
if issues:
    print("OOXML COMPLIANCE ERRORS:")
    for issue in issues:
        print(f"  - {issue}")
    print("FIX: Ensure all coordinates are int(), not float")
else:
    print("OOXML compliance: OK")
```

**Common OOXML violations**:

| Violation | Cause | Fix |
|-----------|-------|-----|
| Float coordinates | `Inches(1.5)` used directly in XML | Wrap with `int()`: `int(Inches(1.5))` |
| Missing namespace | Using `lxml.etree.SubElement` | Use `pptx.oxml.parse_xml()` |
| Invalid connector | Direct XML manipulation | Use parse_xml with proper namespaces |
| Repair on open | PowerPoint removes elements | Check all EMU values are integers |

**Quick validation command**:

```bash
# Unzip and grep for float coordinates
unzip -p slide.pptx ppt/slides/*.xml | grep -oE '(x|y|cx|cy)="[0-9]+\.[0-9]+"'
# Should return nothing if compliant
```

### Visual Inspection Summary

**Quick checklist referencing QA Categories above:**

| Category | Key Checks |
|----------|------------|
| **1. Content** | Claims verified, sources documented, context sufficient |
| **2. Layout** | No clipping, readable text, balanced whitespace |
| **3. Spacing** | No overlapping, proper element separation, text padding |
| **4. Data** | Tables readable, charts labeled, diagrams clear |
| **5. Design** | Consistent fonts/colors, style uniformity, native elements |

### Diagram/Flowchart Visibility Checklist (MANDATORY)

**For every slide containing diagrams or flowcharts, verify ALL elements are visible:**

| Element | Verification |
|---------|--------------|
| **Every box/shape** | Fully visible within slide bounds, not clipped at any edge |
| **Every text label** | Complete text readable, not truncated or overflowing container |
| **Every annotation** | Positioned with clear separation from other elements |
| **Every connector** | Arrows/lines visible, not hidden behind shapes |
| **Every group label** | Section titles visible and readable |
| **Decision diamonds** | Full text visible despite angled shape edges |

**Verification Process:**

```
For EACH element in diagram:
  1. Is element fully within slide bounds (with 0.3" margin)?
     - If NO → Move element inward
  
  2. Is text fully visible (not truncated)?
     - If NO → Increase container size OR reduce font OR abbreviate
  
  3. Is element hidden behind another element?
     - If YES → Reorder (draw later) OR add transparency to covering element
  
  4. Is element overlapping another element?
     - If YES → Apply spacing adjustment (see Spacing section)
  
  5. Can you read every character of every label?
     - If NO → Increase size, improve contrast, or reposition
```

**FAIL condition**: If ANY element fails ANY check, the diagram is NOT complete. Fix before proceeding.

**Quick visual test**: Export to PDF/image, zoom to 100%. If you cannot clearly see and read every box, label, and annotation, the diagram fails.

### Delegation for Visual QA

```typescript
task(
  category="visual-engineering",
  load_skills=["research-slides-builder", "pptx"],
  prompt=`
    VISUAL QA for slide: [slide-N]
    
    Inspect the rendered image at: [path/to/preview.jpg]
    
    **CATEGORY 1: CONTENT ACCURACY** (verify against research notes)
    - Are all claims on this slide verified in research notes?
    - Is any content missing that was planned?
    - Are code snippets from actual codebase (not invented)?
    
    **CATEGORY 2: VISUAL LAYOUT AND READABILITY**
    1. Text overflow or clipping at edges
    2. Text too small to read (min 10pt body, 9pt annotations)
    3. Uneven spacing (cramped areas vs empty areas)
    4. Unclear visual hierarchy (title vs body vs annotations)
    
    **CATEGORY 3: OVERLAPPING AND SPACING**
    5. Overlapping elements (text through shapes, elements stacked)
    6. Elements too close (< 0.1" gap)
    7. Connectors passing through text or shapes
    8. Annotations covering content they describe
    
    **CATEGORY 4: DATA PRESENTATION CLARITY**
    9. Tables: headers clear, columns aligned, cells readable?
    10. Charts: axes labeled, legends present, data points visible?
    11. Diagrams: flow direction obvious, relationships explicit?
    12. Numbers formatted consistently?
    
    **CATEGORY 5: PROFESSIONAL DESIGN CONSISTENCY**
    13. Consistent with previous slides (fonts, colors, margins)?
    14. Gratuitous color variety (colors without purpose)?
    15. Misaligned elements (not on grid)?
    16. Text-based diagrams instead of native shapes?
    
    **FOR DIAGRAMS/FLOWCHARTS - MANDATORY VISIBILITY CHECKS:**
    17. Are ALL boxes/shapes fully visible within slide bounds?
    18. Is ALL text in boxes fully readable (not truncated)?
    19. Are ALL annotations visible and clearly separated?
    20. Are ALL connectors/arrows visible (not hidden behind shapes)?
    21. Can you read EVERY character of EVERY label at 100% zoom?
    
    For EACH issue found, report:
    - Category (1-5)
    - Element affected
    - Issue description
    - Suggested fix with specific coordinates/sizes
    
    **FAIL the QA if:**
    - Any diagram element is not fully visible
    - Any content accuracy issue exists
    - Any critical spacing/overlap issue exists
  `
)
```

### Common Visual Issues and Fixes

| Issue | Fix |
|-------|-----|
| Text overlapping shape | Reduce text, increase shape size, or reposition |
| Large empty area | Add relevant content, rebalance layout, or reduce margins |
| Too many random colors | Reduce to purposeful palette, use color only when it encodes meaning |
| Code illegible | Increase font size, reduce lines, improve contrast |
| Diagram cramped | Simplify diagram, increase spacing, split across slides |
| Inconsistent margins | Standardize to 0.5" margins throughout |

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
    - Include visibility verification for diagrams
    
    MUST NOT DO:
    - Invent content beyond the spec
    - Change the agreed layout
    - Use text-based ASCII diagrams
    - Use hardcoded absolute Y positions for multiple elements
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

## Phase 3: Compile

### 3.1 Merge All Slides

```bash
# Non-template projects:
node scripts/compile_deck.js /path/to/project

# Template-based projects (preserves themes, layouts, and ending page):
python3 scripts/compile_deck.py /path/to/project
```

This reads all confirmed slide scripts and produces `output/final.pptx`.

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

For each slide, create these granular todos. **Do NOT combine these into a single "Build slide N" todo.** Granular todos ensure that after context compaction, no step is skipped.

```
1. Slide N: Research [topic]
2. Slide N: Propose content to user
3. Slide N: Discuss and incorporate feedback
4. Slide N: Generate slide code (delegate or direct)
5. Slide N: Render and convert to preview image
6. Slide N: Visual QA (all 5 categories + diagram visibility if applicable)
7. Slide N: OOXML compliance check (if python-pptx generated)
8. Slide N: Show preview and get user confirmation
9. Slide N: Update state.json (add to confirmed_slides, advance current_slide, clear wip)
```

### Why Granular Todos Matter

Steps 5-9 are the most commonly skipped after context compaction. The agent sees "code generated" and jumps to the next slide, skipping:
- Rendering the preview image
- Running visual QA (5 categories)
- OOXML compliance check
- Getting explicit user confirmation
- Updating state.json

By making each step a separate todo, the system tracks them independently and the agent cannot skip them.

### Todo State Alignment with WIP Phase

| WIP Phase | Corresponding Todos |
|-----------|---------------------|
| `research` | Todo 1 in_progress |
| `propose` | Todo 2 in_progress |
| `discuss` | Todo 3 in_progress |
| `generate` | Todo 4 in_progress |
| `render` | Todo 5 in_progress |
| `qa` | Todos 6-7 in_progress |
| `confirm` | Todo 8 in_progress |
| `committed` | Todo 9 completed, all done |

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
   (visual QA, OOXML check, confirmation, state update, etc.)

**Common post-compaction mistake**: The agent sees "Slide 8: generate code" as completed and jumps to "Slide 9: research". But "Slide 8: visual QA", "Slide 8: user confirmation", and "Slide 8: update state.json" are still pending.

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

### When to Trigger Deep Research

| Slide Content | Research Depth |
|---------------|----------------|
| Opinion/recommendation | Light - state assumptions clearly |
| General concepts | Medium - verify key claims |
| Specific numbers/stats | Heavy - find primary source |
| Comparisons/benchmarks | Heavy - verify both sides |
| Code behavior | Heavy - read actual implementation |
| Historical claims | Heavy - find original source |

### Research Agent Selection

```typescript
// CODEBASE EXPLORATION - How does our code work?
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Find X implementation",
  prompt="I need to verify [specific claim about codebase]. Find the actual implementation and confirm [specific detail]."
)

// EXTERNAL DOCUMENTATION - How does library/framework work?
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Verify X from docs",
  prompt="Find official documentation for [library/framework]. Verify [specific claim] and find the authoritative source."
)

// ACADEMIC/PAPER RESEARCH - Original source for concepts
task(subagent_type="librarian", run_in_background=true, load_skills=[],
  description="Find original paper for X",
  prompt="Find the original paper or authoritative source for [concept]. I need to verify [specific claim] and cite properly."
)

// COMPARATIVE ANALYSIS - Verify both sides of comparison
task(subagent_type="explore", run_in_background=true, load_skills=[],
  description="Compare X vs Y",
  prompt="I'm comparing [X] and [Y]. Find evidence for both sides. I need verified facts, not opinions."
)
```

### Verification Patterns

#### Pattern 1: Numerical Claims
```
Claim: "Transformers are 10x faster than RNNs"

Verification steps:
1. Find the original benchmark source
2. Check methodology (what hardware? what task?)
3. Look for contradicting evidence
4. Document nuances and conditions

Result: "Transformers achieve 10x speedup on [specific task] per [source], 
        but this varies by sequence length (see Table 3)"
```

#### Pattern 2: Implementation Claims
```
Claim: "Our system uses lazy loading for images"

Verification steps:
1. Find the actual image loading code
2. Trace the execution path
3. Confirm lazy loading is actually implemented
4. Note any conditions or exceptions

Result: "Lazy loading confirmed in src/images/loader.ts:45-67,
        triggered when images are below viewport (IntersectionObserver)"
```

#### Pattern 3: Conceptual Claims
```
Claim: "Attention allows the model to focus on relevant parts"

Verification steps:
1. Find authoritative definition
2. Understand the mechanism (not just the analogy)
3. Note limitations of the analogy
4. Add precision to vague language

Result: "Attention computes weighted sum where weights depend on 
        query-key similarity (Vaswani 2017). 'Focus' is metaphorical - 
        all positions contribute, but with different weights."
```

### Handling Uncertainty

When full verification isn't possible:

```markdown
## Slide 7: Performance Claims

**Verified claims**:
- Architecture uses O(n^2) attention [Source: code + paper]

**Partially verified**:
- "State of the art on benchmark X" 
  - Found 2023 paper showing SOTA
  - NOT VERIFIED: whether newer work has surpassed
  - Recommendation: Add date qualifier "As of 2023..."

**Unverified (flagged)**:
- Exact memory footprint numbers
  - No authoritative source found
  - Recommendation: Run actual measurement OR omit
```

Present uncertainty honestly to user:
```
I couldn't fully verify the memory footprint claim. Options:
1. Run actual measurement (I can do this if you have the environment)
2. Omit the specific number, use qualitative description
3. Cite the unverified source with caveat

Which approach do you prefer?
```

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
