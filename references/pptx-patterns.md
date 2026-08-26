# PowerPoint Code Patterns

Native diagram patterns, code snippet rendering, spacing/visibility helpers, cumulative layout, and overflow rescue strategies for pptxgenjs and python-pptx.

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
|--------------|-----------------------|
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

### Shape Preset Names (CRITICAL — PowerPoint rejects invalid presets)

`addShape()` writes string arguments **verbatim** into the OOXML `prst` attribute with no
validation. Human-readable names like `"oval"` and `"roundedRectangle"` are NOT valid OOXML
presets — PowerPoint strips or mangles those shapes during a forced "repair", while
LibreOffice renders them fine (so preview QA will NOT catch this).

```javascript
// ❌ WRONG - emits prst="oval" / prst="roundedRectangle" (invalid OOXML)
slide.addShape("oval", { ... });
slide.addShape("roundedRectangle", { ... });

// ✅ CORRECT - enum constants resolve to valid presets
slide.addShape(pres.shapes.OVAL, { ... });               // -> "ellipse"
slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { ... });  // -> "roundRect"

// ✅ ALSO CORRECT - OOXML preset names as strings
slide.addShape("ellipse", { ... });
slide.addShape("roundRect", { ... });
```

Rule: **always `pres.shapes.*` constants.** Even with correct presets, raw pptxgenjs output
needs `scripts/postprocess_pptx.py` before it opens cleanly in PowerPoint — see
"PptxGenJS PowerPoint Compatibility" in visual-design.md.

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
|--------------|--------------------|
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
