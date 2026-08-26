# Visual Design

Color palette, typography, spacing rules, layout standards, and visual QA checklists for slide design.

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

### PptxGenJS PowerPoint Compatibility (CRITICAL for pptxgenjs)

**LibreOffice is lenient; PowerPoint is strict.** A pptxgenjs deck that renders perfectly
through the soffice/pdftoppm QA loop can still be REJECTED by PowerPoint ("needs to be
repaired" / refuses to open). Raw pptxgenjs output (verified on 3.x AND 4.0.1) ships five
defect classes — upstream: PptxGenJS issues #1441, #1442, #1444, #1449:

| # | Defect | Trigger |
|---|--------|---------|
| 1 | Invalid shape preset written verbatim to XML | `addShape("oval")` → `prst="oval"` (valid: `ellipse`); `addShape("roundedRectangle")` (valid: `roundRect`) |
| 2 | One phantom `slideMaster` Content-Types override **per slide** (only slideMaster1.xml exists) | any multi-slide deck |
| 3 | Malformed `notesMaster1.xml` (+ per-slide notesSlides) with wrong theme reference | every deck — always generated |
| 4 | `<p:sp>` missing required `<p:txBody>` | every shape added without text (accent bars, dots, dividers) |
| 5 | `<p:bgPr>` missing `<a:effectLst/>` | `slide.background = { color }` |

**Fixes — both are mandatory:**

1. **In slide code**: only use `pres.shapes.*` enum constants with `addShape()` — never the
   strings `"oval"` or `"roundedRectangle"`. (If strings are unavoidable, use the OOXML
   preset names: `"ellipse"`, `"roundRect"`, `"rect"`, `"line"`.)
2. **Post-process every .pptx**: `scripts/postprocess_pptx.py <file.pptx>` remediates
   defects 2–5 in place (strips notes infrastructure, cleans `[Content_Types].xml`,
   injects empty `<p:txBody>` and `<a:effectLst/>`, repacks). `render_slide.js` and
   `compile_deck.js` invoke it automatically; run it manually on any pptxgenjs file
   produced another way.

**Verification snippet** (all counts must be 0 / presets must be valid):

```bash
python3 - file.pptx <<'EOF'
import sys, zipfile, re
z = zipfile.ZipFile(sys.argv[1]); ct = z.read('[Content_Types].xml').decode()
sp = bg = 0; presets = set()
for n in z.namelist():
    if re.fullmatch(r'ppt/slides/slide\d+\.xml', n):
        x = z.read(n).decode()
        presets |= set(re.findall(r'prstGeom prst="([^"]+)"', x))
        sp += sum(1 for s in re.findall(r'<p:sp>.*?</p:sp>', x, re.S) if '<p:txBody>' not in s)
        bg += sum(1 for b in re.findall(r'<p:bgPr>.*?</p:bgPr>', x, re.S) if '<a:effectLst' not in b)
print('presets:', sorted(presets), '| sp w/o txBody:', sp, '| bgPr w/o effectLst:', bg,
      '| master overrides:', len(re.findall(r'slideMasters/slideMaster\d+\.xml', ct)),
      '| notes parts:', len([n for n in z.namelist() if 'notes' in n]))
EOF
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
